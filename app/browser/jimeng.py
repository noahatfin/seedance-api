from __future__ import annotations

import base64
import json
import logging
import tempfile
from pathlib import Path

import httpx

from app.browser.selectors import (
    JIMENG_URL,
    MODEL_OPTIONS,
    MODE_OPTIONS,
    ASPECT_RATIO_OPTIONS,
    DURATION_OPTIONS,
    MODERATION_ERRORS,
    LOGIN_INDICATOR,
    API_ENDPOINTS,
    TASK_STATUS_GENERATING,
    ITEM_STATUS_COMPLETED,
    REVIEW_STATUS_APPROVED,
)

logger = logging.getLogger(__name__)


class JimengAPIClient:
    """Calls Jimeng internal APIs using cookies from the browser session."""

    def __init__(self, cookies: list[dict]):
        cookie_header = "; ".join(f"{c['name']}={c['value']}" for c in cookies)
        self._headers = {
            "Content-Type": "application/json",
            "Cookie": cookie_header,
            "Referer": JIMENG_URL,
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        }

    async def poll_queue_info(self, task_id: str) -> dict:
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                API_ENDPOINTS["get_history_queue_info"],
                headers=self._headers,
                json={"history_ids": [task_id]},
                timeout=15.0,
            )
            resp.raise_for_status()
            data = resp.json()
            if data.get("ret") != "0":
                raise RuntimeError(f"API error: {data.get('errmsg')}")
            return data["data"].get(task_id, {})

    async def get_history(self, task_id: str) -> dict:
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                API_ENDPOINTS["get_history_by_ids"],
                headers=self._headers,
                json={"history_ids": [task_id]},
                timeout=15.0,
            )
            resp.raise_for_status()
            data = resp.json()
            if data.get("ret") != "0":
                raise RuntimeError(f"API error: {data.get('errmsg')}")
            return data["data"].get(task_id, {})

    async def get_credits(self) -> int:
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                API_ENDPOINTS["user_credit"],
                headers=self._headers,
                json={},
                timeout=10.0,
            )
            resp.raise_for_status()
            data = resp.json()
            return data.get("data", {}).get("credit", 0)

    def parse_result(self, history: dict) -> dict:
        if not history or "item_list" not in history or not history["item_list"]:
            return {"status": "failed", "error_code": "no_result", "error_message": "No items in history"}

        item = history["item_list"][0]
        common = item.get("common_attr", {})
        status = common.get("status")
        review = common.get("review_info", {})
        review_status = review.get("review_status")

        if review_status and review_status != REVIEW_STATUS_APPROVED:
            return {
                "status": "failed",
                "error_code": "content_moderated",
                "error_message": "Content review rejected the input. Change prompt or images and retry.",
            }

        if status != ITEM_STATUS_COMPLETED:
            return {"status": "processing"}

        video = item.get("video", {})
        transcoded = video.get("transcoded_video", {})

        video_urls = {}
        for res, info in transcoded.items():
            video_urls[res] = {
                "url": info.get("video_url", ""),
                "width": info.get("width", 0),
                "height": info.get("height", 0),
            }

        # Prefer 720p, then origin, then highest available
        best_url = ""
        for pref in ["720p", "origin", "480p", "360p"]:
            if pref in video_urls and video_urls[pref]["url"]:
                best_url = video_urls[pref]["url"]
                break

        return {
            "status": "completed",
            "video_url": best_url,
            "video_urls": video_urls,
            "cover_url": common.get("cover_url", ""),
            "video_id": video.get("video_id", ""),
            "duration": video.get("duration", 0),
        }


class JimengAutomation:
    """Automates the Jimeng video generation page using Playwright role-based locators."""

    def __init__(self, page):
        self._page = page

    async def dismiss_modals(self) -> None:
        """Dismiss any popup modals (e.g. Jianying binding promo) that block interaction."""
        try:
            modal = self._page.locator(".lv-modal-wrapper")
            for _ in range(3):  # Handle up to 3 stacked modals
                if await modal.count() == 0:
                    break
                close_btn = modal.first.locator("[class*='close']").first
                if await close_btn.count() > 0:
                    await close_btn.click()
                    await self._page.wait_for_timeout(500)
                else:
                    # Try pressing Escape as fallback
                    await self._page.keyboard.press("Escape")
                    await self._page.wait_for_timeout(500)
        except Exception:
            logger.debug("No modals to dismiss")

    async def select_model(self, model: str) -> None:
        display_name = MODEL_OPTIONS[model]
        model_combo = self._page.get_by_role("combobox").filter(has_text="Seedance")
        await model_combo.click()
        await self._page.wait_for_timeout(500)
        await self._page.get_by_role("option", name=display_name).click()
        await self._page.wait_for_timeout(500)

    async def select_mode(self, mode: str) -> None:
        display_name = MODE_OPTIONS[mode]
        # The mode combobox shows one of: 全能参考, 首尾帧, 智能多帧
        # Try each possible current text to find the right combobox
        mode_combo = None
        for label in MODE_OPTIONS.values():
            candidate = self._page.get_by_role("combobox").filter(has_text=label)
            if await candidate.count() > 0:
                mode_combo = candidate.first
                break
        if mode_combo is None:
            raise RuntimeError("Could not find mode combobox")
        await mode_combo.click()
        await self._page.wait_for_timeout(500)
        await self._page.get_by_role("option", name=display_name).click()
        await self._page.wait_for_timeout(500)

    async def _download_to_temp(self, image_sources: list) -> tuple[list[str], list[str]]:
        """Download images from URLs/base64 to temp files. Returns (file_paths, tmp_files)."""
        file_paths = []
        tmp_files = []

        for src in image_sources:
            if src.startswith("data:"):
                header, data = src.split(",", 1)
                ext = "png" if "png" in header else "jpg"
                tmp = tempfile.NamedTemporaryFile(suffix=f".{ext}", delete=False)
                tmp.write(base64.b64decode(data))
                tmp.close()
                file_paths.append(tmp.name)
                tmp_files.append(tmp.name)
            else:
                async with httpx.AsyncClient(follow_redirects=True) as client:
                    resp = await client.get(src, timeout=30.0)
                    resp.raise_for_status()
                    ext = "png" if "png" in src else "jpg"
                    tmp = tempfile.NamedTemporaryFile(suffix=f".{ext}", delete=False)
                    tmp.write(resp.content)
                    tmp.close()
                    file_paths.append(tmp.name)
                    tmp_files.append(tmp.name)

        return file_paths, tmp_files

    def _cleanup_temp_files(self, tmp_files: list[str]) -> None:
        for f in tmp_files:
            try:
                Path(f).unlink(missing_ok=True)
            except Exception:
                pass

    async def upload_reference_images(self, image_sources: list) -> None:
        """Upload reference images for universal (全能参考) mode.

        Clicks the '参考内容' button to trigger a file chooser dialog,
        then sets all files at once. Images are auto-numbered as 图片1, 图片2, etc.
        Use @图片1 in the prompt to reference them.
        """
        file_paths, tmp_files = await self._download_to_temp(image_sources)
        try:
            async with self._page.expect_file_chooser() as fc_info:
                await self._page.get_by_text("参考内容", exact=True).click()
            file_chooser = await fc_info.value
            await file_chooser.set_files(file_paths)
            await self._page.wait_for_timeout(2000)
        finally:
            self._cleanup_temp_files(tmp_files)

    async def upload_first_frame(self, image_source: str) -> None:
        """Upload a first frame image for first_last_frame (首尾帧) mode.

        Clicks the '首帧' area to trigger a file chooser, then sets the file.
        """
        file_paths, tmp_files = await self._download_to_temp([image_source])
        try:
            async with self._page.expect_file_chooser() as fc_info:
                await self._page.get_by_text("首帧", exact=True).click()
            file_chooser = await fc_info.value
            await file_chooser.set_files(file_paths)
            await self._page.wait_for_timeout(2000)
        finally:
            self._cleanup_temp_files(tmp_files)

    async def upload_last_frame(self, image_source: str) -> None:
        """Upload a last frame image for first_last_frame (首尾帧) mode.

        Clicks the '尾帧' area to trigger a file chooser, then sets the file.
        """
        file_paths, tmp_files = await self._download_to_temp([image_source])
        try:
            async with self._page.expect_file_chooser() as fc_info:
                await self._page.get_by_text("尾帧", exact=True).click()
            file_chooser = await fc_info.value
            await file_chooser.set_files(file_paths)
            await self._page.wait_for_timeout(2000)
        finally:
            self._cleanup_temp_files(tmp_files)

    async def fill_prompt(self, prompt: str) -> None:
        """Fill the prompt textbox. Works for both universal and first_last_frame modes."""
        # The textbox placeholder text differs by mode, so match broadly
        textbox = self._page.get_by_role("textbox").last
        await textbox.click()
        await textbox.fill(prompt)

    async def set_aspect_ratio(self, ratio: str) -> None:
        display_name = ASPECT_RATIO_OPTIONS[ratio]
        # Click the ratio button to open the tooltip with radio options
        ratio_button = self._page.get_by_role("button", name=ratio).or_(
            self._page.get_by_role("button", name="自动匹配")
        )
        await ratio_button.click()
        await self._page.wait_for_timeout(500)
        # The radio inputs are hidden; click the visible label wrapper instead
        # The tooltip contains a radiogroup with labeled items
        label = self._page.locator(f"label:has-text('{display_name}'), [class*='radio']:has-text('{display_name}')")
        if await label.count() > 0:
            await label.first.click()
        else:
            # Fallback: use force click on the radio
            await self._page.get_by_role("radio", name=display_name).click(force=True)
        await self._page.wait_for_timeout(300)

    async def set_duration(self, duration: int) -> None:
        display_name = DURATION_OPTIONS[duration]
        # Match the duration combobox by looking for current value pattern (e.g. "4s", "5s", "10s")
        duration_combo = None
        for d in DURATION_OPTIONS.values():
            candidate = self._page.get_by_role("combobox").filter(has_text=d)
            if await candidate.count() == 1:
                duration_combo = candidate
                break
        if duration_combo is None:
            raise RuntimeError("Could not find duration combobox")
        await duration_combo.click()
        await self._page.wait_for_timeout(300)
        await self._page.get_by_role("option", name=display_name, exact=True).click()
        await self._page.wait_for_timeout(300)

    async def click_generate_and_get_task_id(self) -> str:
        """Click generate and intercept the response to extract task_id.

        Installs a JS interceptor to capture the task ID from the submit response,
        then clicks the submit button and waits for the task ID.
        """
        # Install JS interceptor to capture ALL jimeng API responses
        await self._page.evaluate("""() => {
            window.__jimeng_task_id = null;
            window.__jimeng_responses = [];
            const origFetch = window.fetch;
            window.__origFetch = origFetch;
            window.fetch = async function(...args) {
                const response = await origFetch.apply(this, args);
                const url = typeof args[0] === 'string' ? args[0] : args[0]?.url || '';
                if (url.includes('jimeng.jianying.com')) {
                    try {
                        const clone = response.clone();
                        const body = await clone.json();
                        window.__jimeng_responses.push({url: url.split('?')[0], keys: body.data ? Object.keys(body.data) : []});
                        if (body.data) {
                            const ids = Object.keys(body.data);
                            for (const id of ids) {
                                if (/^\\d{10,}$/.test(id) && !window.__jimeng_task_id) {
                                    window.__jimeng_task_id = id;
                                }
                            }
                        }
                    } catch(e) {}
                }
                return response;
            };
        }""")

        # Click the submit button
        submit_btn = self._page.locator("[class*='submit']").or_(
            self._page.locator("button:not([disabled])").filter(has=self._page.locator("svg[class*='arrow'], svg[class*='send']"))
        ).last
        try:
            await submit_btn.click(timeout=5000)
        except Exception:
            toolbar_btns = self._page.locator("[class*='toolbar'] button:not([disabled]), [class*='input-area'] button:not([disabled])")
            await toolbar_btns.last.click(timeout=5000)

        # Wait for task_id from JS interceptor (up to 30 seconds)
        for _ in range(60):
            await self._page.wait_for_timeout(500)
            task_id = await self._page.evaluate("() => window.__jimeng_task_id")
            if task_id:
                await self._page.evaluate("() => { if (window.__origFetch) window.fetch = window.__origFetch; }")
                return task_id

        # Fallback: wait for the generation to appear in the page, then extract task ID
        # from the "详细信息" section or the queue polling that the page does automatically
        await self._page.evaluate("() => { if (window.__origFetch) window.fetch = window.__origFetch; }")
        logger.warning("JS interceptor failed, waiting for page to show generation status")

        # Wait a bit for the page to start polling and show the new task
        await self._page.wait_for_timeout(5000)

        # Re-install interceptor to catch the automatic queue polling
        await self._page.evaluate("""() => {
            window.__jimeng_task_id = null;
            const origFetch = window.fetch;
            window.__origFetch2 = origFetch;
            window.fetch = async function(...args) {
                const response = await origFetch.apply(this, args);
                const url = typeof args[0] === 'string' ? args[0] : args[0]?.url || '';
                if (url.includes('jimeng.jianying.com')) {
                    try {
                        const clone = response.clone();
                        const body = await clone.json();
                        if (body.data) {
                            for (const id of Object.keys(body.data)) {
                                if (/^\\d{10,}$/.test(id)) {
                                    window.__jimeng_task_id = id;
                                }
                            }
                        }
                    } catch(e) {}
                }
                return response;
            };
        }""")

        # The page automatically polls get_history_queue_info every 30s
        # Wait up to 40s for it to fire
        for _ in range(80):
            await self._page.wait_for_timeout(500)
            task_id = await self._page.evaluate("() => window.__jimeng_task_id")
            if task_id:
                await self._page.evaluate("() => { if (window.__origFetch2) window.fetch = window.__origFetch2; }")
                logger.info("Got task ID from second interceptor: %s", task_id)
                return task_id

        await self._page.evaluate("() => { if (window.__origFetch2) window.fetch = window.__origFetch2; }")
        raise RuntimeError("Failed to capture task ID")

    async def wait_for_result_via_api(self, task_id: str, timeout: int = 600) -> dict:
        """Poll internal API for result instead of watching the DOM."""
        cookies = await self._page.context.cookies()
        api = JimengAPIClient(cookies)

        poll_interval = 30
        elapsed = 0

        while elapsed < timeout:
            try:
                queue_info = await api.poll_queue_info(task_id)
                status = queue_info.get("status")

                if status != TASK_STATUS_GENERATING:
                    # Task finished (success or failure), fetch full result
                    history = await api.get_history(task_id)
                    return api.parse_result(history)

            except Exception as e:
                logger.warning("Error polling task %s: %s", task_id, e)

            import asyncio
            await asyncio.sleep(poll_interval)
            elapsed += poll_interval

        return {
            "status": "failed",
            "error_code": "generation_timeout",
            "error_message": f"Video generation exceeded {timeout}s timeout",
        }

    async def reset_page(self) -> None:
        try:
            await self._page.goto(JIMENG_URL, wait_until="domcontentloaded", timeout=30000)
        except Exception:
            logger.warning("Failed to reset page")

    async def check_login(self) -> bool:
        indicator = self._page.get_by_text(LOGIN_INDICATOR)
        return await indicator.count() > 0

    async def get_credits(self) -> int:
        cookies = await self._page.context.cookies()
        api = JimengAPIClient(cookies)
        return await api.get_credits()

    async def generate_video(
        self,
        model: str,
        mode: str,
        prompt: str,
        aspect_ratio: str,
        duration: int,
        reference_images: list,
        first_frame: str | None = None,
        last_frame: str | None = None,
        timeout: int = 600,
    ) -> dict:
        """Full flow: set params via UI → upload → submit → poll via API → return result.

        For 'universal' mode: pass reference_images (list of URLs/base64).
        For 'first_last_frame' mode: pass first_frame and optionally last_frame.
        For 'smart_multi_frame' mode: pass reference_images.
        """
        try:
            await self.dismiss_modals()
            await self.select_model(model)
            await self.select_mode(mode)

            if mode == "first_last_frame":
                if first_frame:
                    await self.upload_first_frame(first_frame)
                if last_frame:
                    await self.upload_last_frame(last_frame)
            elif reference_images:
                await self.upload_reference_images(reference_images)

            await self.fill_prompt(prompt)
            await self.set_aspect_ratio(aspect_ratio)
            await self.set_duration(duration)

            task_id = await self.click_generate_and_get_task_id()
            logger.info("Task submitted: %s", task_id)

            result = await self.wait_for_result_via_api(task_id, timeout=timeout)
            result["task_id"] = task_id
            return result

        except Exception as e:
            logger.exception("Error during video generation")
            return {
                "status": "failed",
                "error_code": "page_error",
                "error_message": str(e),
            }

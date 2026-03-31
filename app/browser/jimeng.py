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

    async def select_model(self, model: str) -> None:
        display_name = MODEL_OPTIONS[model]
        model_combo = self._page.get_by_role("combobox").filter(has_text="Seedance")
        await model_combo.click()
        await self._page.wait_for_timeout(500)
        await self._page.get_by_role("option", name=display_name).click()
        await self._page.wait_for_timeout(500)

    async def select_mode(self, mode: str) -> None:
        display_name = MODE_OPTIONS[mode]
        mode_combo = self._page.get_by_role("combobox").filter(has_text="全能参考|首尾帧|智能多帧")
        await mode_combo.click()
        await self._page.wait_for_timeout(500)
        await self._page.get_by_role("option", name=display_name).click()
        await self._page.wait_for_timeout(500)

    async def upload_reference_images(self, image_sources: list) -> None:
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
                async with httpx.AsyncClient() as client:
                    resp = await client.get(src, timeout=30.0)
                    resp.raise_for_status()
                    ext = "png" if "png" in src else "jpg"
                    tmp = tempfile.NamedTemporaryFile(suffix=f".{ext}", delete=False)
                    tmp.write(resp.content)
                    tmp.close()
                    file_paths.append(tmp.name)
                    tmp_files.append(tmp.name)

        try:
            file_input = self._page.locator("input[type='file']").first
            await file_input.set_input_files(file_paths)
            await self._page.wait_for_timeout(1000)
        finally:
            for f in tmp_files:
                try:
                    Path(f).unlink(missing_ok=True)
                except Exception:
                    pass

    async def fill_prompt(self, prompt: str) -> None:
        textarea = self._page.get_by_role("textbox").filter(has_text="输入文字")
        await textarea.click()
        await textarea.fill(prompt)

    async def set_aspect_ratio(self, ratio: str) -> None:
        display_name = ASPECT_RATIO_OPTIONS[ratio]
        ratio_button = self._page.get_by_role("button", name=ratio)
        await ratio_button.click()
        await self._page.wait_for_timeout(300)
        await self._page.get_by_role("radio", name=display_name).click()
        await self._page.wait_for_timeout(300)

    async def set_duration(self, duration: int) -> None:
        display_name = DURATION_OPTIONS[duration]
        duration_combo = self._page.get_by_role("combobox").filter(has_text="s")
        await duration_combo.click()
        await self._page.wait_for_timeout(300)
        await self._page.get_by_role("option", name=display_name).click()
        await self._page.wait_for_timeout(300)

    async def click_generate_and_get_task_id(self) -> str:
        """Click generate and intercept the response to extract task_id.

        Installs a JS interceptor to capture the task ID from the submit response,
        then clicks the submit button and waits for the task ID.
        """
        await self._page.evaluate("""() => {
            window.__jimeng_task_id = null;
            const origFetch = window.fetch;
            window.__origFetch = origFetch;
            window.fetch = async function(...args) {
                const response = await origFetch.apply(this, args);
                const url = typeof args[0] === 'string' ? args[0] : args[0]?.url || '';
                if (url.includes('get_history_queue_info') || url.includes('generate')) {
                    try {
                        const clone = response.clone();
                        const body = await clone.json();
                        if (body.data) {
                            const ids = Object.keys(body.data);
                            if (ids.length > 0 && !window.__jimeng_task_id) {
                                window.__jimeng_task_id = ids[0];
                            }
                        }
                    } catch(e) {}
                }
                return response;
            };
        }""")

        # Click the submit button
        submit_btn = self._page.locator("button").filter(has=self._page.locator("svg")).last
        await submit_btn.click()

        # Wait for task_id to be captured (up to 30 seconds)
        for _ in range(60):
            await self._page.wait_for_timeout(500)
            task_id = await self._page.evaluate("() => window.__jimeng_task_id")
            if task_id:
                # Restore original fetch
                await self._page.evaluate("() => { if (window.__origFetch) window.fetch = window.__origFetch; }")
                return task_id

        await self._page.evaluate("() => { if (window.__origFetch) window.fetch = window.__origFetch; }")
        raise RuntimeError("Failed to capture task ID from submit response")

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
        timeout: int = 600,
    ) -> dict:
        """Full flow: set params via UI → submit → poll via API → return result."""
        try:
            await self.select_model(model)
            await self.select_mode(mode)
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

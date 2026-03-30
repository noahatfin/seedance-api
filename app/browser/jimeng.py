from __future__ import annotations

import base64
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
)

logger = logging.getLogger(__name__)


class JimengAutomation:
    """Automates the Jimeng video generation page using Playwright role-based locators.

    All interactions use accessibility roles (combobox, listbox, option, button,
    textbox, radio) rather than CSS selectors, making the automation resilient
    to CSS class changes.
    """

    def __init__(self, page):
        self._page = page

    async def select_model(self, model: str) -> None:
        """Click the model combobox and select the target model from the listbox."""
        display_name = MODEL_OPTIONS[model]
        # The model combobox shows the current model name (e.g. "Seedance 2.0 Fast")
        model_combo = self._page.get_by_role("combobox").filter(has_text="Seedance")
        await model_combo.click()
        await self._page.wait_for_timeout(500)
        # Select the option from the listbox
        await self._page.get_by_role("option", name=display_name).click()
        await self._page.wait_for_timeout(500)

    async def select_mode(self, mode: str) -> None:
        """Click the reference mode combobox and select the target mode."""
        display_name = MODE_OPTIONS[mode]
        # The mode combobox shows current mode (e.g. "首尾帧", "全能参考")
        mode_combo = self._page.get_by_role("combobox").filter(
            has_text="全能参考|首尾帧|智能多帧"
        )
        await mode_combo.click()
        await self._page.wait_for_timeout(500)
        await self._page.get_by_role("option", name=display_name).click()
        await self._page.wait_for_timeout(500)

    async def upload_reference_images(self, image_sources: list) -> None:
        """Download images from URLs/base64 and upload via the file input.

        The page has hidden file inputs that are triggered by clicking the
        upload areas (首帧/尾帧 or the + button). We use set_input_files
        on the file input directly.
        """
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
            # The file input is hidden; Playwright can set files on it directly.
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
        """Fill the prompt textbox."""
        textarea = self._page.get_by_role("textbox").filter(has_text="输入文字")
        # If the textbox has placeholder text, click first to focus, then fill
        await textarea.click()
        await textarea.fill(prompt)

    async def set_aspect_ratio(self, ratio: str) -> None:
        """Click the aspect ratio button to open tooltip, then select the radio."""
        display_name = ASPECT_RATIO_OPTIONS[ratio]
        # The ratio button shows current ratio like "16:9"
        ratio_button = self._page.get_by_role("button", name=ratio)
        await ratio_button.click()
        await self._page.wait_for_timeout(300)
        # Select from the radiogroup inside the tooltip
        await self._page.get_by_role("radio", name=display_name).click()
        await self._page.wait_for_timeout(300)

    async def set_duration(self, duration: int) -> None:
        """Click the duration combobox and select the target duration."""
        display_name = DURATION_OPTIONS[duration]
        # The duration combobox shows current duration like "5s"
        duration_combo = self._page.get_by_role("combobox").filter(has_text="s")
        await duration_combo.click()
        await self._page.wait_for_timeout(300)
        await self._page.get_by_role("option", name=display_name).click()
        await self._page.wait_for_timeout(300)

    async def click_generate(self) -> None:
        """Click the submit/generate button."""
        # The submit button is the last button in the toolbar, often disabled
        # until inputs are provided. We wait for it to become enabled.
        submit_btn = self._page.locator("[class*='submit']").or_(
            self._page.locator("button").filter(has=self._page.locator("svg")).last
        )
        await submit_btn.wait_for(state="visible", timeout=5000)
        await submit_btn.click()

    async def wait_for_result(self, timeout: int = 300) -> dict:
        """Poll the page for generation result, moderation error, or timeout."""
        poll_interval = 5000
        elapsed = 0

        while elapsed < timeout * 1000:
            # Check for moderation errors
            for error_text in MODERATION_ERRORS:
                error_el = self._page.get_by_text(error_text)
                if await error_el.count() > 0:
                    return {
                        "status": "failed",
                        "error_code": "content_moderated",
                        "error_message": "Content review rejected the input. Change prompt or images and retry.",
                    }

            # Check for completed video in the latest result
            # Results appear as entries with "重新编辑" and "再次生成" buttons.
            # The video element or a download link indicates completion.
            video = self._page.locator("video")
            if await video.count() > 0:
                # Try to get the video src
                video_src = await video.first.get_attribute("src")
                if video_src:
                    return {"status": "completed", "video_url": video_src}

            await self._page.wait_for_timeout(poll_interval)
            elapsed += poll_interval

        return {
            "status": "failed",
            "error_code": "generation_timeout",
            "error_message": f"Video generation exceeded {timeout}s timeout",
        }

    async def reset_page(self) -> None:
        """Navigate back to the video generation page to prepare for next task."""
        try:
            await self._page.goto(JIMENG_URL, wait_until="domcontentloaded", timeout=30000)
        except Exception:
            logger.warning("Failed to reset page")

    async def check_login(self) -> bool:
        """Check if the page is still logged in by looking for membership indicator."""
        indicator = self._page.get_by_text(LOGIN_INDICATOR)
        return await indicator.count() > 0

    async def generate_video(
        self,
        model: str,
        mode: str,
        prompt: str,
        aspect_ratio: str,
        duration: int,
        reference_images: list,
        timeout: int = 300,
    ) -> dict:
        """Full video generation flow: set params → upload → fill prompt → submit → wait."""
        try:
            await self.select_model(model)
            await self.select_mode(mode)
            await self.upload_reference_images(reference_images)
            await self.fill_prompt(prompt)
            await self.set_aspect_ratio(aspect_ratio)
            await self.set_duration(duration)
            await self.click_generate()
            return await self.wait_for_result(timeout=timeout)
        except Exception as e:
            logger.exception("Error during video generation")
            return {
                "status": "failed",
                "error_code": "page_error",
                "error_message": str(e),
            }

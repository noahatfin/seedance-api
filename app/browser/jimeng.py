from __future__ import annotations

import base64
import logging
import tempfile
from pathlib import Path
from typing import Optional

import httpx

from app.browser.selectors import (
    SELECTORS,
    MODE_SELECTOR_MAP,
    ASPECT_SELECTOR_MAP,
    DURATION_SELECTOR_MAP,
    JIMENG_URL,
)

logger = logging.getLogger(__name__)


class JimengAutomation:
    def __init__(self, page):
        self._page = page

    async def select_model(self, model: str) -> None:
        await self._page.locator(SELECTORS["model_button"]).click()
        await self._page.wait_for_timeout(500)
        if model == "seedance-2.0":
            await self._page.locator(SELECTORS["model_option_2_0"]).click()
        else:
            await self._page.locator(SELECTORS["model_option_2_0_fast"]).click()
        await self._page.wait_for_timeout(500)

    async def select_mode(self, mode: str) -> None:
        selector_key = MODE_SELECTOR_MAP[mode]
        await self._page.locator(SELECTORS["mode_dropdown"]).click()
        await self._page.wait_for_timeout(500)
        await self._page.locator(SELECTORS[selector_key]).click()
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
            file_input = self._page.locator(SELECTORS["upload_area"])
            await file_input.set_input_files(file_paths)
            await self._page.wait_for_timeout(1000)
        finally:
            for f in tmp_files:
                try:
                    Path(f).unlink(missing_ok=True)
                except Exception:
                    pass

    async def fill_prompt(self, prompt: str) -> None:
        textarea = self._page.locator(SELECTORS["prompt_input"])
        await textarea.click()
        await textarea.fill(prompt)

    async def set_aspect_ratio(self, ratio: str) -> None:
        selector_key = ASPECT_SELECTOR_MAP[ratio]
        await self._page.locator(SELECTORS[selector_key]).click()
        await self._page.wait_for_timeout(300)

    async def set_duration(self, duration: int) -> None:
        selector_key = DURATION_SELECTOR_MAP[duration]
        await self._page.locator(SELECTORS[selector_key]).click()
        await self._page.wait_for_timeout(300)

    async def click_generate(self) -> None:
        await self._page.locator(SELECTORS["generate_button"]).click()

    async def wait_for_result(self, timeout: int = 300) -> dict:
        poll_interval = 5000
        elapsed = 0

        while elapsed < timeout * 1000:
            moderation = self._page.locator(SELECTORS["moderation_error"])
            if await moderation.count() > 0:
                return {
                    "status": "failed",
                    "error_code": "content_moderated",
                    "error_message": "Content review rejected the input. Change prompt or images and retry.",
                }

            video = self._page.locator(SELECTORS["video_result"])
            if await video.count() > 0:
                video_url = await video.first.get_attribute("src")
                if video_url:
                    return {"status": "completed", "video_url": video_url}

            await self._page.wait_for_timeout(poll_interval)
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
        login_indicator = self._page.locator(SELECTORS["login_indicator"])
        return await login_indicator.count() > 0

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

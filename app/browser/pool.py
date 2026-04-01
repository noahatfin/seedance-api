from __future__ import annotations

import asyncio
import logging
from typing import Any, Optional

from app.browser.selectors import JIMENG_URL

logger = logging.getLogger(__name__)

CHROMIUM_ARGS = [
    "--disable-dev-shm-usage",
    "--disable-gpu",
    "--disable-extensions",
    "--disable-background-networking",
    "--disable-default-apps",
    "--no-first-run",
    "--disable-translate",
    "--disable-sync",
    "--metrics-recording-only",
    "--no-sandbox",
    "--single-process",
    "--js-flags=--max-old-space-size=512",
    "--window-size=1280,720",
]


class BrowserPool:
    def __init__(self, playwright_browser):
        self._browser = playwright_browser
        self._entries: dict[str, dict[str, Any]] = {}
        self._lock = asyncio.Lock()

    @property
    def size(self) -> int:
        return len(self._entries)

    @property
    def available(self) -> int:
        return sum(1 for e in self._entries.values() if e["status"] == "idle")

    async def init(self, accounts: list) -> None:
        for account in accounts:
            await self._create_entry(account)

    async def _create_entry(self, account: dict) -> None:
        cookies = self._parse_cookies(account["cookies"])
        context = await self._browser.new_context()
        if cookies:
            await context.add_cookies(cookies)
        page = await context.new_page()
        try:
            await page.goto(JIMENG_URL, wait_until="domcontentloaded", timeout=30000)
            await page.wait_for_timeout(3000)
            # Dismiss any popup modals (e.g. Jianying binding promo)
            for _ in range(3):
                modal = page.locator(".lv-modal-wrapper")
                if await modal.count() == 0:
                    break
                close_btn = modal.first.locator("[class*='close']").first
                if await close_btn.count() > 0:
                    await close_btn.click()
                    await page.wait_for_timeout(500)
                    logger.info("Dismissed popup modal for account %s", account["id"])
                else:
                    break
        except Exception:
            logger.warning("Failed to load Jimeng page for account %s", account["id"])

        self._entries[account["id"]] = {
            "id": account["id"],
            "account": account,
            "context": context,
            "page": page,
            "status": "idle",
        }
        logger.info("Browser context created for account %s", account["id"])

    def _parse_cookies(self, cookie_str: str) -> list:
        cookies = []
        for pair in cookie_str.split(";"):
            pair = pair.strip()
            if "=" not in pair:
                continue
            name, value = pair.split("=", 1)
            cookies.append({
                "name": name.strip(),
                "value": value.strip(),
                "domain": ".jianying.com",
                "path": "/",
            })
        return cookies

    async def acquire(self) -> Optional[dict]:
        async with self._lock:
            for entry in self._entries.values():
                if entry["status"] == "idle":
                    entry["status"] = "busy"
                    return entry
            return None

    async def release(self, entry_id: str) -> None:
        async with self._lock:
            if entry_id in self._entries:
                self._entries[entry_id]["status"] = "idle"

    async def destroy(self, entry_id: str) -> None:
        async with self._lock:
            entry = self._entries.pop(entry_id, None)
            if entry:
                try:
                    await entry["context"].close()
                except Exception:
                    logger.exception("Error closing context for %s", entry_id)

    async def rebuild(self, account: dict) -> None:
        await self._create_entry(account)

    async def close_all(self) -> None:
        for entry_id in list(self._entries.keys()):
            await self.destroy(entry_id)

import pytest
from unittest.mock import AsyncMock

from app.browser.pool import BrowserPool


@pytest.fixture
def mock_browser():
    browser = AsyncMock()
    context = AsyncMock()
    page = AsyncMock()

    browser.new_context = AsyncMock(return_value=context)
    context.new_page = AsyncMock(return_value=page)
    context.add_cookies = AsyncMock()
    context.close = AsyncMock()
    page.goto = AsyncMock()

    return browser


class TestBrowserPool:
    async def test_init_creates_contexts(self, mock_browser):
        accounts = [
            {"id": "acc_1", "cookies": "session=abc", "name": "Acc 1"},
            {"id": "acc_2", "cookies": "session=def", "name": "Acc 2"},
        ]

        pool = BrowserPool(playwright_browser=mock_browser)
        await pool.init(accounts)

        assert mock_browser.new_context.call_count == 2
        assert pool.size == 2

    async def test_acquire_and_release(self, mock_browser):
        accounts = [{"id": "acc_1", "cookies": "session=abc", "name": "Acc 1"}]

        pool = BrowserPool(playwright_browser=mock_browser)
        await pool.init(accounts)

        entry = await pool.acquire()
        assert entry is not None
        assert pool.available == 0

        await pool.release(entry["id"])
        assert pool.available == 1

    async def test_acquire_none_available(self, mock_browser):
        pool = BrowserPool(playwright_browser=mock_browser)
        await pool.init([])

        entry = await pool.acquire()
        assert entry is None

    async def test_destroy_and_rebuild(self, mock_browser):
        accounts = [{"id": "acc_1", "cookies": "session=abc", "name": "Acc 1"}]

        pool = BrowserPool(playwright_browser=mock_browser)
        await pool.init(accounts)

        entry = await pool.acquire()
        await pool.destroy(entry["id"])
        assert pool.size == 0

        await pool.rebuild(accounts[0])
        assert pool.size == 1

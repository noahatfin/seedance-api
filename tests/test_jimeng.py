import pytest
from unittest.mock import AsyncMock

from app.browser.jimeng import JimengAutomation


@pytest.fixture
def mock_page():
    page = AsyncMock()
    # locator returns a mock that supports chaining
    locator_mock = AsyncMock()
    locator_mock.click = AsyncMock()
    locator_mock.fill = AsyncMock()
    locator_mock.set_input_files = AsyncMock()
    locator_mock.count = AsyncMock(return_value=0)
    locator_mock.first = AsyncMock()
    locator_mock.first.get_attribute = AsyncMock(return_value=None)
    page.locator = lambda sel: locator_mock
    page.wait_for_timeout = AsyncMock()
    return page


class TestJimengAutomation:
    def test_init(self, mock_page):
        auto = JimengAutomation(mock_page)
        assert auto._page is mock_page

    async def test_select_model(self, mock_page):
        auto = JimengAutomation(mock_page)
        await auto.select_model("seedance-2.0-fast")

    async def test_select_mode(self, mock_page):
        auto = JimengAutomation(mock_page)
        await auto.select_mode("universal")

    async def test_fill_prompt(self, mock_page):
        auto = JimengAutomation(mock_page)
        await auto.fill_prompt("A cat dancing on a table")

    async def test_set_aspect_ratio(self, mock_page):
        auto = JimengAutomation(mock_page)
        await auto.set_aspect_ratio("16:9")

    async def test_set_duration(self, mock_page):
        auto = JimengAutomation(mock_page)
        await auto.set_duration(4)

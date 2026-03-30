import pytest
from unittest.mock import AsyncMock, MagicMock

from app.browser.jimeng import JimengAutomation


@pytest.fixture
def mock_page():
    """Create a mock Playwright page that supports role-based locators."""
    page = AsyncMock()

    # Mock for get_by_role, get_by_text, locator — all return a chainable mock
    chain_mock = AsyncMock()
    chain_mock.click = AsyncMock()
    chain_mock.fill = AsyncMock()
    chain_mock.set_input_files = AsyncMock()
    chain_mock.count = AsyncMock(return_value=0)
    chain_mock.wait_for = AsyncMock()
    chain_mock.first = AsyncMock()
    chain_mock.first.get_attribute = AsyncMock(return_value=None)
    chain_mock.filter = MagicMock(return_value=chain_mock)
    chain_mock.or_ = MagicMock(return_value=chain_mock)
    chain_mock.last = chain_mock

    page.get_by_role = MagicMock(return_value=chain_mock)
    page.get_by_text = MagicMock(return_value=chain_mock)
    page.locator = MagicMock(return_value=chain_mock)
    page.wait_for_timeout = AsyncMock()

    return page


class TestJimengAutomation:
    def test_init(self, mock_page):
        auto = JimengAutomation(mock_page)
        assert auto._page is mock_page

    async def test_select_model(self, mock_page):
        auto = JimengAutomation(mock_page)
        await auto.select_model("seedance-2.0-fast")
        # Should have called get_by_role("combobox") and get_by_role("option")
        mock_page.get_by_role.assert_any_call("combobox")
        mock_page.get_by_role.assert_any_call("option", name="Seedance 2.0 Fast")

    async def test_select_mode(self, mock_page):
        auto = JimengAutomation(mock_page)
        await auto.select_mode("universal")
        mock_page.get_by_role.assert_any_call("option", name="全能参考")

    async def test_select_mode_first_last_frame(self, mock_page):
        auto = JimengAutomation(mock_page)
        await auto.select_mode("first_last_frame")
        mock_page.get_by_role.assert_any_call("option", name="首尾帧")

    async def test_fill_prompt(self, mock_page):
        auto = JimengAutomation(mock_page)
        await auto.fill_prompt("A cat dancing on a table")

    async def test_set_aspect_ratio(self, mock_page):
        auto = JimengAutomation(mock_page)
        await auto.set_aspect_ratio("16:9")
        mock_page.get_by_role.assert_any_call("button", name="16:9")
        mock_page.get_by_role.assert_any_call("radio", name="16:9")

    async def test_set_duration(self, mock_page):
        auto = JimengAutomation(mock_page)
        await auto.set_duration(10)
        mock_page.get_by_role.assert_any_call("option", name="10s")

    async def test_check_login(self, mock_page):
        auto = JimengAutomation(mock_page)
        result = await auto.check_login()
        mock_page.get_by_text.assert_called_with("基础会员")
        assert result is False  # count returns 0

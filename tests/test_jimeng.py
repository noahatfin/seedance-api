import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from app.browser.jimeng import JimengAutomation, JimengAPIClient


@pytest.fixture
def mock_page():
    page = AsyncMock()
    chain_mock = AsyncMock()
    chain_mock.click = AsyncMock()
    chain_mock.fill = AsyncMock()
    chain_mock.set_input_files = AsyncMock()
    chain_mock.count = AsyncMock(return_value=1)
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
    page.evaluate = AsyncMock(return_value=None)

    context = AsyncMock()
    context.cookies = AsyncMock(return_value=[{"name": "session", "value": "abc"}])
    page.context = context

    return page


class TestJimengAutomation:
    def test_init(self, mock_page):
        auto = JimengAutomation(mock_page)
        assert auto._page is mock_page

    async def test_select_model(self, mock_page):
        auto = JimengAutomation(mock_page)
        await auto.select_model("seedance-2.0-fast")
        mock_page.get_by_role.assert_any_call("combobox")
        mock_page.get_by_role.assert_any_call("option", name="Seedance 2.0 Fast")

    async def test_select_mode(self, mock_page):
        auto = JimengAutomation(mock_page)
        await auto.select_mode("universal")
        mock_page.get_by_role.assert_any_call("option", name="全能参考")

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
        # Override count to return 0 for login check (not logged in)
        login_mock = AsyncMock()
        login_mock.count = AsyncMock(return_value=0)
        mock_page.get_by_text = MagicMock(return_value=login_mock)

        auto = JimengAutomation(mock_page)
        result = await auto.check_login()
        mock_page.get_by_text.assert_called_with("基础会员")
        assert result is False


class TestJimengAPIClient:
    def test_parse_result_completed(self):
        api = JimengAPIClient([{"name": "session", "value": "abc"}])
        history = {
            "item_list": [{
                "common_attr": {
                    "status": 144,
                    "review_info": {"review_status": 1, "review_code_list": []},
                    "cover_url": "https://example.com/cover.jpg",
                    "prompt": "test prompt",
                },
                "video": {
                    "video_id": "vid123",
                    "duration": 5,
                    "transcoded_video": {
                        "720p": {"video_url": "https://example.com/720.mp4", "width": 1280, "height": 720},
                        "360p": {"video_url": "https://example.com/360.mp4", "width": 640, "height": 360},
                    },
                },
            }],
        }
        result = api.parse_result(history)
        assert result["status"] == "completed"
        assert result["video_url"] == "https://example.com/720.mp4"
        assert result["video_id"] == "vid123"
        assert result["duration"] == 5
        assert "720p" in result["video_urls"]
        assert "360p" in result["video_urls"]

    def test_parse_result_moderated(self):
        api = JimengAPIClient([{"name": "session", "value": "abc"}])
        history = {
            "item_list": [{
                "common_attr": {
                    "status": 100,
                    "review_info": {"review_status": 2, "review_code_list": [101]},
                    "cover_url": "",
                    "prompt": "bad prompt",
                },
                "video": None,
            }],
        }
        result = api.parse_result(history)
        assert result["status"] == "failed"
        assert result["error_code"] == "content_moderated"

    def test_parse_result_no_items(self):
        api = JimengAPIClient([{"name": "session", "value": "abc"}])
        result = api.parse_result({"item_list": []})
        assert result["status"] == "failed"
        assert result["error_code"] == "no_result"

import pytest
from fastapi.testclient import TestClient
from fakeredis import FakeAsyncRedis

from app.main import create_app
from app.storage.task_store import TaskStore
from app.storage.account_store import AccountStore
from app.storage.api_key_store import ApiKeyStore
from app.auth.api_key import create_api_key_dependency
from app.api import generations, admin
from app.config import settings


@pytest.fixture
async def full_setup(fake_redis):
    app = create_app(redis=fake_redis)

    # Wire stores manually
    ts = TaskStore(fake_redis)
    acs = AccountStore(fake_redis)
    aks = ApiKeyStore(fake_redis)
    verify = create_api_key_dependency(aks)

    generations._task_store = ts
    generations._account_store = acs
    generations._verify_api_key = verify
    generations._submit_task = None

    admin._account_store = acs
    admin._api_key_store = aks
    admin._verify_api_key = verify

    client = TestClient(app)
    admin_headers = {"Authorization": f"Bearer {settings.admin_api_key}"}

    # Create an account
    client.post(
        "/v1/admin/accounts",
        json={"name": "Test Account", "cookies": "session=test123"},
        headers=admin_headers,
    )

    # Create an API key
    key_resp = client.post(
        "/v1/admin/api-keys",
        json={"name": "Test User"},
        headers=admin_headers,
    )
    user_key = key_resp.json()["key"]
    user_headers = {"Authorization": f"Bearer {user_key}"}

    return {
        "client": client,
        "admin_headers": admin_headers,
        "user_headers": user_headers,
        "redis": fake_redis,
    }


class TestFullFlow:
    def test_submit_and_query(self, full_setup):
        s = full_setup

        # Submit
        resp = s["client"].post(
            "/v1/generations",
            json={
                "model": "seedance-2.0-fast",
                "mode": "universal",
                "prompt": "A robot dancing in the rain",
                "aspect_ratio": "16:9",
                "duration": 4,
                "reference_images": ["https://example.com/robot.png"],
                "webhook_url": "https://myapp.com/callback",
                "webhook_secret": "secret123",
            },
            headers=s["user_headers"],
        )
        assert resp.status_code == 202
        task_id = resp.json()["id"]

        # Query — should be pending
        resp = s["client"].get(
            f"/v1/generations/{task_id}",
            headers=s["user_headers"],
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == "pending"

    async def test_completed_flow(self, full_setup):
        s = full_setup

        # Submit
        resp = s["client"].post(
            "/v1/generations",
            json={
                "model": "seedance-2.0",
                "mode": "universal",
                "prompt": "test",
                "reference_images": ["https://example.com/img.png"],
            },
            headers=s["user_headers"],
        )
        task_id = resp.json()["id"]

        # Simulate completion
        task_store = TaskStore(s["redis"])
        await task_store.update(task_id, status="completed", video_url="https://jimeng.example.com/v.mp4")

        # Query — should be completed
        resp = s["client"].get(
            f"/v1/generations/{task_id}",
            headers=s["user_headers"],
        )
        data = resp.json()
        assert data["status"] == "completed"
        assert data["video_url"] == "https://jimeng.example.com/v.mp4"

    def test_admin_manages_accounts(self, full_setup):
        s = full_setup

        resp = s["client"].get("/v1/admin/accounts", headers=s["admin_headers"])
        assert resp.status_code == 200
        accounts = resp.json()
        assert len(accounts) >= 1

        acc_id = accounts[0]["id"]
        resp = s["client"].get(f"/v1/admin/accounts/{acc_id}/health", headers=s["admin_headers"])
        assert resp.status_code == 200
        assert resp.json()["status"] == "healthy"

    async def test_content_moderation_error(self, full_setup):
        s = full_setup

        resp = s["client"].post(
            "/v1/generations",
            json={
                "model": "seedance-2.0",
                "mode": "universal",
                "prompt": "test",
                "reference_images": ["https://example.com/img.png"],
            },
            headers=s["user_headers"],
        )
        task_id = resp.json()["id"]

        task_store = TaskStore(s["redis"])
        await task_store.update(
            task_id,
            status="failed",
            error_code="content_moderated",
            error_message="Content review rejected the input",
        )

        resp = s["client"].get(f"/v1/generations/{task_id}", headers=s["user_headers"])
        data = resp.json()
        assert data["status"] == "failed"
        assert data["error"]["code"] == "content_moderated"

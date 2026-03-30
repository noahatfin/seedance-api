import pytest
from fastapi.testclient import TestClient
from fakeredis import FakeAsyncRedis

from app.main import create_app
from app.storage.api_key_store import ApiKeyStore
from app.storage.account_store import AccountStore
from app.storage.task_store import TaskStore


@pytest.fixture
async def setup(fake_redis):
    app = create_app(redis=fake_redis)

    # Manually trigger startup since TestClient doesn't always fire lifespan
    from app.storage.task_store import TaskStore
    from app.storage.account_store import AccountStore
    from app.storage.api_key_store import ApiKeyStore
    from app.auth.api_key import create_api_key_dependency
    from app.api import generations

    ts = TaskStore(fake_redis)
    acs = AccountStore(fake_redis)
    aks = ApiKeyStore(fake_redis)
    verify = create_api_key_dependency(aks)

    generations._task_store = ts
    generations._account_store = acs
    generations._verify_api_key = verify
    generations._submit_task = None  # No celery in tests

    key_data = await aks.create(name="Test Key")
    await acs.add(name="Test Account", cookies="session=test")

    return {
        "app": app,
        "client": TestClient(app),
        "api_key": key_data["key"],
        "redis": fake_redis,
    }


class TestSubmitGeneration:
    async def test_submit_success(self, setup):
        s = setup
        resp = s["client"].post(
            "/v1/generations",
            json={
                "model": "seedance-2.0-fast",
                "mode": "universal",
                "prompt": "A cat dancing",
                "reference_images": ["https://example.com/img.png"],
            },
            headers={"Authorization": f"Bearer {s['api_key']}"},
        )
        assert resp.status_code == 202
        data = resp.json()
        assert data["status"] == "pending"
        assert data["id"].startswith("gen_")

    async def test_submit_missing_auth(self, setup):
        s = setup
        resp = s["client"].post(
            "/v1/generations",
            json={
                "model": "seedance-2.0-fast",
                "mode": "universal",
                "prompt": "test",
                "reference_images": ["https://example.com/img.png"],
            },
        )
        assert resp.status_code == 401

    async def test_submit_invalid_model(self, setup):
        s = setup
        resp = s["client"].post(
            "/v1/generations",
            json={
                "model": "invalid",
                "mode": "universal",
                "prompt": "test",
                "reference_images": ["https://example.com/img.png"],
            },
            headers={"Authorization": f"Bearer {s['api_key']}"},
        )
        assert resp.status_code == 422


class TestGetGeneration:
    async def test_get_existing(self, setup):
        s = setup
        task_store = TaskStore(s["redis"])
        task_id = await task_store.create(
            model="seedance-2.0",
            mode="universal",
            prompt="test",
            aspect_ratio="16:9",
            duration=4,
            reference_images=["https://example.com/img.png"],
            api_key_id="key_1",
        )

        resp = s["client"].get(
            f"/v1/generations/{task_id}",
            headers={"Authorization": f"Bearer {s['api_key']}"},
        )
        assert resp.status_code == 200
        assert resp.json()["id"] == task_id

    async def test_get_nonexistent(self, setup):
        s = setup
        resp = s["client"].get(
            "/v1/generations/gen_nonexistent",
            headers={"Authorization": f"Bearer {s['api_key']}"},
        )
        assert resp.status_code == 404


class TestListGenerations:
    async def test_list_empty(self, setup):
        s = setup
        resp = s["client"].get(
            "/v1/generations",
            headers={"Authorization": f"Bearer {s['api_key']}"},
        )
        assert resp.status_code == 200
        assert resp.json() == []

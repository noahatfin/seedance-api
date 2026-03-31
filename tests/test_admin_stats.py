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
def setup(fake_redis):
    app = create_app(redis=fake_redis)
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
    admin._task_store = ts
    admin._verify_api_key = verify

    return {
        "client": TestClient(app),
        "headers": {"Authorization": f"Bearer {settings.admin_api_key}"},
        "redis": fake_redis,
        "task_store": ts,
        "account_store": acs,
    }


class TestAdminStats:
    async def test_stats_empty(self, setup):
        resp = setup["client"].get("/v1/admin/stats", headers=setup["headers"])
        assert resp.status_code == 200
        data = resp.json()
        assert data["accounts"]["total"] == 0
        assert data["tasks"]["pending"] == 0

    async def test_stats_with_data(self, setup):
        acs = setup["account_store"]
        ts = setup["task_store"]

        await acs.add(name="Acc1", cookies="c1")
        acc2 = await acs.add(name="Acc2", cookies="c2")
        await acs.update_status(acc2, "unhealthy")

        tid1 = await ts.create(
            model="seedance-2.0", mode="universal", prompt="t1",
            aspect_ratio="16:9", duration=5,
            reference_images=["https://example.com/img.png"],
            api_key_id="key_1",
        )
        await ts.create(
            model="seedance-2.0", mode="universal", prompt="t2",
            aspect_ratio="16:9", duration=5,
            reference_images=["https://example.com/img.png"],
            api_key_id="key_2",
        )
        await ts.update(tid1, status="completed", video_url="https://example.com/v.mp4")

        resp = setup["client"].get("/v1/admin/stats", headers=setup["headers"])
        data = resp.json()
        assert data["accounts"]["total"] == 2
        assert data["accounts"]["healthy"] == 1
        assert data["accounts"]["unhealthy"] == 1
        assert data["tasks"]["completed"] == 1
        assert data["tasks"]["pending"] == 1


class TestAdminTasks:
    async def test_list_all_tasks(self, setup):
        ts = setup["task_store"]
        await ts.create(
            model="seedance-2.0", mode="universal", prompt="task from key1",
            aspect_ratio="16:9", duration=5,
            reference_images=["https://example.com/img.png"],
            api_key_id="key_1",
        )
        await ts.create(
            model="seedance-2.0-fast", mode="universal", prompt="task from key2",
            aspect_ratio="16:9", duration=5,
            reference_images=["https://example.com/img.png"],
            api_key_id="key_2",
        )

        resp = setup["client"].get("/v1/admin/tasks", headers=setup["headers"])
        assert resp.status_code == 200
        tasks = resp.json()
        assert len(tasks) == 2

    async def test_list_tasks_filter_status(self, setup):
        ts = setup["task_store"]
        tid = await ts.create(
            model="seedance-2.0", mode="universal", prompt="t",
            aspect_ratio="16:9", duration=5,
            reference_images=["https://example.com/img.png"],
            api_key_id="key_1",
        )
        await ts.create(
            model="seedance-2.0", mode="universal", prompt="t2",
            aspect_ratio="16:9", duration=5,
            reference_images=["https://example.com/img.png"],
            api_key_id="key_1",
        )
        await ts.update(tid, status="completed", video_url="https://example.com/v.mp4")

        resp = setup["client"].get(
            "/v1/admin/tasks?status=completed", headers=setup["headers"]
        )
        tasks = resp.json()
        assert len(tasks) == 1
        assert tasks[0]["status"] == "completed"

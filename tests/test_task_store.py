import pytest
from fakeredis import FakeAsyncRedis

from app.storage.task_store import TaskStore


@pytest.fixture
def store(fake_redis):
    return TaskStore(fake_redis)


class TestTaskStore:
    async def test_create_and_get(self, store):
        task_id = await store.create(
            model="seedance-2.0-fast",
            mode="universal",
            prompt="A cat dancing",
            aspect_ratio="16:9",
            duration=4,
            reference_images=["https://example.com/img.png"],
            api_key_id="key_1",
        )
        assert task_id.startswith("gen_")

        task = await store.get(task_id)
        assert task is not None
        assert task["status"] == "pending"
        assert task["model"] == "seedance-2.0-fast"
        assert task["prompt"] == "A cat dancing"

    async def test_get_nonexistent(self, store):
        task = await store.get("gen_nonexistent")
        assert task is None

    async def test_update_status(self, store):
        task_id = await store.create(
            model="seedance-2.0",
            mode="universal",
            prompt="test",
            aspect_ratio="16:9",
            duration=4,
            reference_images=["https://example.com/img.png"],
            api_key_id="key_1",
        )
        await store.update(task_id, status="completed", video_url="https://jimeng.example.com/v.mp4")

        task = await store.get(task_id)
        assert task["status"] == "completed"
        assert task["video_url"] == "https://jimeng.example.com/v.mp4"

    async def test_update_failed_with_error(self, store):
        task_id = await store.create(
            model="seedance-2.0",
            mode="universal",
            prompt="test",
            aspect_ratio="16:9",
            duration=4,
            reference_images=["https://example.com/img.png"],
            api_key_id="key_1",
        )
        await store.update(
            task_id,
            status="failed",
            error_code="content_moderated",
            error_message="Content review rejected the input",
        )

        task = await store.get(task_id)
        assert task["status"] == "failed"
        assert task["error_code"] == "content_moderated"

    async def test_list_tasks(self, store):
        for i in range(3):
            await store.create(
                model="seedance-2.0",
                mode="universal",
                prompt=f"test {i}",
                aspect_ratio="16:9",
                duration=4,
                reference_images=["https://example.com/img.png"],
                api_key_id="key_1",
            )

        tasks = await store.list(api_key_id="key_1", limit=10, offset=0)
        assert len(tasks) == 3

    async def test_list_tasks_with_status_filter(self, store):
        tid1 = await store.create(
            model="seedance-2.0",
            mode="universal",
            prompt="test 1",
            aspect_ratio="16:9",
            duration=4,
            reference_images=["https://example.com/img.png"],
            api_key_id="key_1",
        )
        await store.create(
            model="seedance-2.0",
            mode="universal",
            prompt="test 2",
            aspect_ratio="16:9",
            duration=4,
            reference_images=["https://example.com/img.png"],
            api_key_id="key_1",
        )
        await store.update(tid1, status="completed", video_url="https://example.com/v.mp4")

        tasks = await store.list(api_key_id="key_1", limit=10, offset=0, status="completed")
        assert len(tasks) == 1
        assert tasks[0]["status"] == "completed"

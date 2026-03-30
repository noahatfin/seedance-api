import pytest
from fakeredis import FakeAsyncRedis

from app.storage.account_store import AccountStore


@pytest.fixture
def store(fake_redis):
    return AccountStore(fake_redis)


class TestAccountStore:
    async def test_add_and_get(self, store):
        acc_id = await store.add(name="Account 1", cookies="session=abc")
        assert acc_id.startswith("acc_")

        acc = await store.get(acc_id)
        assert acc is not None
        assert acc["name"] == "Account 1"
        assert acc["status"] == "healthy"

    async def test_list_accounts(self, store):
        await store.add(name="Acc 1", cookies="c1")
        await store.add(name="Acc 2", cookies="c2")

        accounts = await store.list()
        assert len(accounts) == 2

    async def test_remove(self, store):
        acc_id = await store.add(name="Acc 1", cookies="c1")
        await store.remove(acc_id)

        acc = await store.get(acc_id)
        assert acc is None

    async def test_update_cookies(self, store):
        acc_id = await store.add(name="Acc 1", cookies="old_cookie")
        await store.update_cookies(acc_id, "new_cookie")

        acc = await store.get(acc_id)
        assert acc["cookies"] == "new_cookie"

    async def test_update_status(self, store):
        acc_id = await store.add(name="Acc 1", cookies="c1")
        await store.update_status(acc_id, "unhealthy")

        acc = await store.get(acc_id)
        assert acc["status"] == "unhealthy"

    async def test_get_healthy_account(self, store):
        acc1 = await store.add(name="Acc 1", cookies="c1")
        await store.update_status(acc1, "unhealthy")
        acc2 = await store.add(name="Acc 2", cookies="c2")

        healthy = await store.get_healthy()
        assert healthy is not None
        assert healthy["id"] == acc2

    async def test_get_healthy_none_available(self, store):
        acc1 = await store.add(name="Acc 1", cookies="c1")
        await store.update_status(acc1, "unhealthy")

        healthy = await store.get_healthy()
        assert healthy is None

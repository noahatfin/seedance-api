import pytest
from fakeredis import FakeAsyncRedis

from app.storage.api_key_store import ApiKeyStore


@pytest.fixture
def store(fake_redis):
    return ApiKeyStore(fake_redis)


class TestApiKeyStore:
    async def test_create_and_verify(self, store):
        key_data = await store.create(name="Test Key")
        assert key_data["key"].startswith("sk_")
        assert key_data["name"] == "Test Key"

        verified = await store.verify(key_data["key"])
        assert verified is not None
        assert verified["name"] == "Test Key"

    async def test_verify_invalid_key(self, store):
        verified = await store.verify("sk_invalid_key")
        assert verified is None

    async def test_list_keys(self, store):
        await store.create(name="Key 1")
        await store.create(name="Key 2")

        keys = await store.list()
        assert len(keys) == 2

    async def test_revoke(self, store):
        key_data = await store.create(name="Key 1")
        await store.revoke(key_data["id"])

        verified = await store.verify(key_data["key"])
        assert verified is None

import pytest
from fakeredis import FakeAsyncRedis


@pytest.fixture
def fake_redis():
    return FakeAsyncRedis(decode_responses=True)

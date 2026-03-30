import pytest
from fastapi import FastAPI, Depends
from fastapi.testclient import TestClient
from fakeredis import FakeAsyncRedis

from app.auth.api_key import create_api_key_dependency
from app.storage.api_key_store import ApiKeyStore
from app.config import settings


@pytest.fixture
def app_with_auth(fake_redis):
    app = FastAPI()
    store = ApiKeyStore(fake_redis)
    verify = create_api_key_dependency(store)

    @app.get("/protected")
    async def protected(key_data: dict = Depends(verify)):
        return {"key_id": key_data["id"]}

    return app, store


class TestApiKeyAuth:
    async def test_valid_key(self, app_with_auth):
        app, store = app_with_auth
        key_data = await store.create(name="Test")

        client = TestClient(app)
        resp = client.get("/protected", headers={"Authorization": f"Bearer {key_data['key']}"})
        assert resp.status_code == 200
        assert resp.json()["key_id"] == key_data["id"]

    def test_missing_header(self, app_with_auth):
        app, _ = app_with_auth
        client = TestClient(app)
        resp = client.get("/protected")
        assert resp.status_code == 401

    def test_invalid_key(self, app_with_auth):
        app, _ = app_with_auth
        client = TestClient(app)
        resp = client.get("/protected", headers={"Authorization": "Bearer sk_invalid"})
        assert resp.status_code == 401

    def test_admin_key(self, app_with_auth):
        app, _ = app_with_auth
        client = TestClient(app)
        resp = client.get("/protected", headers={"Authorization": f"Bearer {settings.admin_api_key}"})
        assert resp.status_code == 200
        assert resp.json()["key_id"] == "admin"

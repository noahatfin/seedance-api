import pytest
from fastapi.testclient import TestClient
from fakeredis import FakeAsyncRedis

from app.main import create_app
from app.storage.account_store import AccountStore
from app.storage.api_key_store import ApiKeyStore
from app.auth.api_key import create_api_key_dependency
from app.api import generations, admin
from app.config import settings


@pytest.fixture
def setup(fake_redis):
    app = create_app(redis=fake_redis)

    # Wire stores manually for test
    ts_mod = __import__("app.storage.task_store", fromlist=["TaskStore"])
    ts = ts_mod.TaskStore(fake_redis)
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

    return {
        "client": TestClient(app),
        "admin_key": settings.admin_api_key,
    }


class TestAccountAdmin:
    def test_add_account(self, setup):
        resp = setup["client"].post(
            "/v1/admin/accounts",
            json={"name": "Account 1", "cookies": "session=abc"},
            headers={"Authorization": f"Bearer {setup['admin_key']}"},
        )
        assert resp.status_code == 201
        assert resp.json()["id"].startswith("acc_")

    def test_list_accounts(self, setup):
        headers = {"Authorization": f"Bearer {setup['admin_key']}"}
        setup["client"].post("/v1/admin/accounts", json={"name": "A1", "cookies": "c1"}, headers=headers)
        setup["client"].post("/v1/admin/accounts", json={"name": "A2", "cookies": "c2"}, headers=headers)

        resp = setup["client"].get("/v1/admin/accounts", headers=headers)
        assert resp.status_code == 200
        assert len(resp.json()) == 2

    def test_delete_account(self, setup):
        headers = {"Authorization": f"Bearer {setup['admin_key']}"}
        create_resp = setup["client"].post(
            "/v1/admin/accounts", json={"name": "A1", "cookies": "c1"}, headers=headers
        )
        acc_id = create_resp.json()["id"]

        resp = setup["client"].delete(f"/v1/admin/accounts/{acc_id}", headers=headers)
        assert resp.status_code == 204

    def test_update_cookies(self, setup):
        headers = {"Authorization": f"Bearer {setup['admin_key']}"}
        create_resp = setup["client"].post(
            "/v1/admin/accounts", json={"name": "A1", "cookies": "old"}, headers=headers
        )
        acc_id = create_resp.json()["id"]

        resp = setup["client"].post(
            f"/v1/admin/accounts/{acc_id}/cookies",
            json={"cookies": "new_cookie"},
            headers=headers,
        )
        assert resp.status_code == 200


class TestApiKeyAdmin:
    def test_create_api_key(self, setup):
        resp = setup["client"].post(
            "/v1/admin/api-keys",
            json={"name": "User Key"},
            headers={"Authorization": f"Bearer {setup['admin_key']}"},
        )
        assert resp.status_code == 201
        assert resp.json()["key"].startswith("sk_")

    def test_list_api_keys(self, setup):
        headers = {"Authorization": f"Bearer {setup['admin_key']}"}
        setup["client"].post("/v1/admin/api-keys", json={"name": "K1"}, headers=headers)

        resp = setup["client"].get("/v1/admin/api-keys", headers=headers)
        assert resp.status_code == 200
        assert len(resp.json()) >= 1

    def test_revoke_api_key(self, setup):
        headers = {"Authorization": f"Bearer {setup['admin_key']}"}
        create_resp = setup["client"].post("/v1/admin/api-keys", json={"name": "K1"}, headers=headers)
        key_id = create_resp.json()["id"]

        resp = setup["client"].delete(f"/v1/admin/api-keys/{key_id}", headers=headers)
        assert resp.status_code == 204

    def test_non_admin_rejected(self, setup):
        resp = setup["client"].get(
            "/v1/admin/accounts",
            headers={"Authorization": "Bearer sk_not_admin"},
        )
        assert resp.status_code == 401

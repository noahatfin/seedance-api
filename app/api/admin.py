from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, Response

from app.models.account import AccountCreate, AccountCookieUpdate
from app.models.api_key import ApiKeyCreate

router = APIRouter(prefix="/v1/admin", tags=["admin"])

_account_store = None
_api_key_store = None
_verify_api_key = None


async def _auth_dep(request: Request):
    return await _verify_api_key(request)


async def _require_admin(key_data: dict):
    if key_data.get("id") != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")


@router.post("/accounts", status_code=201)
async def add_account(req: AccountCreate, key_data: dict = Depends(_auth_dep)):
    await _require_admin(key_data)
    acc_id = await _account_store.add(name=req.name, cookies=req.cookies)
    acc = await _account_store.get(acc_id)
    return acc


@router.get("/accounts")
async def list_accounts(key_data: dict = Depends(_auth_dep)):
    await _require_admin(key_data)
    return await _account_store.list()


@router.delete("/accounts/{acc_id}", status_code=204)
async def delete_account(acc_id: str, key_data: dict = Depends(_auth_dep)):
    await _require_admin(key_data)
    await _account_store.remove(acc_id)
    return Response(status_code=204)


@router.get("/accounts/{acc_id}/health")
async def get_account_health(acc_id: str, key_data: dict = Depends(_auth_dep)):
    await _require_admin(key_data)
    acc = await _account_store.get(acc_id)
    if acc is None:
        raise HTTPException(status_code=404, detail="Account not found")
    return {"id": acc["id"], "status": acc["status"], "last_health_check": acc["last_health_check"]}


@router.post("/accounts/{acc_id}/cookies")
async def update_account_cookies(acc_id: str, req: AccountCookieUpdate, key_data: dict = Depends(_auth_dep)):
    await _require_admin(key_data)
    acc = await _account_store.get(acc_id)
    if acc is None:
        raise HTTPException(status_code=404, detail="Account not found")
    await _account_store.update_cookies(acc_id, req.cookies)
    return {"id": acc_id, "status": "cookies_updated"}


@router.post("/api-keys", status_code=201)
async def create_api_key(req: ApiKeyCreate, key_data: dict = Depends(_auth_dep)):
    await _require_admin(key_data)
    return await _api_key_store.create(name=req.name)


@router.get("/api-keys")
async def list_api_keys(key_data: dict = Depends(_auth_dep)):
    await _require_admin(key_data)
    return await _api_key_store.list()


@router.delete("/api-keys/{key_id}", status_code=204)
async def revoke_api_key(key_id: str, key_data: dict = Depends(_auth_dep)):
    await _require_admin(key_data)
    await _api_key_store.revoke(key_id)
    return Response(status_code=204)

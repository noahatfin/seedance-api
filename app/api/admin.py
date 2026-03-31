from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, Response

from app.models.account import AccountCreate, AccountCookieUpdate
from app.models.api_key import ApiKeyCreate

router = APIRouter(prefix="/v1/admin", tags=["admin"])

_account_store = None
_api_key_store = None
_task_store = None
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


@router.get("/stats")
async def get_stats(key_data: dict = Depends(_auth_dep)):
    await _require_admin(key_data)

    accounts = await _account_store.list()
    acc_stats = {"total": 0, "healthy": 0, "unhealthy": 0, "low_credits": 0}
    total_credits = 0
    for acc in accounts:
        acc_stats["total"] += 1
        status = acc.get("status", "healthy")
        if status in acc_stats:
            acc_stats[status] += 1
        credits = acc.get("credits_remaining", "")
        if credits and credits.isdigit():
            total_credits += int(credits)

    all_tasks = await _task_store.list_all(limit=10000)
    task_stats = {"pending": 0, "processing": 0, "completed": 0, "failed": 0}
    for task in all_tasks:
        status = task.get("status", "pending")
        if status in task_stats:
            task_stats[status] += 1

    return {
        "accounts": acc_stats,
        "credits": {"total": total_credits},
        "tasks": task_stats,
    }


@router.get("/tasks")
async def list_all_tasks(
    limit: int = 50,
    offset: int = 0,
    status: str = None,
    key_data: dict = Depends(_auth_dep),
):
    await _require_admin(key_data)
    return await _task_store.list_all(limit=limit, offset=offset, status=status)

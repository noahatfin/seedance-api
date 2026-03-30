from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request

from app.models.generation import GenerationRequest

router = APIRouter(prefix="/v1/generations", tags=["generations"])

# These get wired by the app factory
_task_store = None
_account_store = None
_verify_api_key = None
_submit_task = None  # Celery task, set during app startup


async def _auth_dep(request: Request) -> dict:
    return await _verify_api_key(request)


@router.post("", status_code=202)
async def create_generation(req: GenerationRequest, key_data: dict = Depends(_auth_dep)):
    jimeng_cookie = req.jimeng_cookie
    if not jimeng_cookie:
        account = await _account_store.get_healthy()
        if account is None:
            raise HTTPException(status_code=503, detail="No healthy Jimeng account available")

    task_id = await _task_store.create(
        model=req.model,
        mode=req.mode,
        prompt=req.prompt,
        aspect_ratio=req.aspect_ratio,
        duration=req.duration,
        reference_images=req.reference_images,
        api_key_id=key_data["id"],
        jimeng_cookie=jimeng_cookie,
        webhook_url=req.webhook_url,
        webhook_secret=req.webhook_secret,
    )

    if _submit_task:
        _submit_task.delay(task_id)

    task = await _task_store.get(task_id)
    return {
        "id": task_id,
        "status": "pending",
        "created_at": task["created_at"],
        "estimated_wait_seconds": 120,
    }


@router.get("/{task_id}")
async def get_generation(task_id: str, key_data: dict = Depends(_auth_dep)):
    task = await _task_store.get(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Generation not found")

    result = {
        "id": task["id"],
        "status": task["status"],
        "model": task["model"],
        "mode": task["mode"],
        "prompt": task["prompt"],
        "created_at": task["created_at"],
    }
    if task.get("completed_at"):
        result["completed_at"] = task["completed_at"]
    if task.get("video_url"):
        result["video_url"] = task["video_url"]
    if task.get("error_code"):
        result["error"] = {"code": task["error_code"], "message": task["error_message"]}

    return result


@router.get("")
async def list_generations(
    limit: int = 20,
    offset: int = 0,
    status: str = None,
    key_data: dict = Depends(_auth_dep),
):
    tasks = await _task_store.list(
        api_key_id=key_data["id"],
        limit=limit,
        offset=offset,
        status=status,
    )
    return tasks

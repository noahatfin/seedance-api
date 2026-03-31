from __future__ import annotations

import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from redis.asyncio import Redis

from app.config import settings
from app.storage.redis_client import get_redis, close_redis
from app.storage.task_store import TaskStore
from app.storage.account_store import AccountStore
from app.storage.api_key_store import ApiKeyStore
from app.auth.api_key import create_api_key_dependency
from app.api import generations
from app.api.router import router


def create_app(redis: Redis = None) -> FastAPI:
    app = FastAPI(title="Seedance API", version="0.1.0")

    # State holders
    state = {"redis": redis, "task_store": None, "account_store": None, "api_key_store": None}

    async def ensure_stores():
        if state["task_store"] is not None:
            return
        if state["redis"] is None:
            state["redis"] = await get_redis()
        r = state["redis"]
        state["task_store"] = TaskStore(r)
        state["account_store"] = AccountStore(r)
        state["api_key_store"] = ApiKeyStore(r)

    @app.on_event("startup")
    async def startup():
        await ensure_stores()
        verify = create_api_key_dependency(state["api_key_store"])
        generations._task_store = state["task_store"]
        generations._account_store = state["account_store"]
        generations._verify_api_key = verify

        from app.api import admin
        admin._account_store = state["account_store"]
        admin._api_key_store = state["api_key_store"]
        admin._task_store = state["task_store"]
        admin._verify_api_key = verify

        # Try to import celery task (will fail in tests, that's OK)
        try:
            from app.worker.tasks import generate_video_task
            generations._submit_task = generate_video_task
        except Exception:
            pass

    @app.on_event("shutdown")
    async def shutdown():
        if redis is None:  # Only close if we created it
            await close_redis()

    app.include_router(router)

    # Serve frontend static files if built
    static_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "web", "dist")
    if os.path.isdir(static_dir):
        assets_dir = os.path.join(static_dir, "assets")
        if os.path.isdir(assets_dir):
            app.mount("/assets", StaticFiles(directory=assets_dir), name="static")

        @app.get("/{full_path:path}")
        async def serve_spa(full_path: str):
            file_path = os.path.join(static_dir, full_path)
            if os.path.isfile(file_path):
                return FileResponse(file_path)
            return FileResponse(os.path.join(static_dir, "index.html"))

    return app

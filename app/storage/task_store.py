from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone

from redis.asyncio import Redis


class TaskStore:
    def __init__(self, redis: Redis):
        self._r = redis

    def _gen_id(self) -> str:
        return f"gen_{uuid.uuid4().hex[:12]}"

    async def create(
        self,
        model: str,
        mode: str,
        prompt: str,
        aspect_ratio: str,
        duration: int,
        reference_images: list[str],
        api_key_id: str,
        jimeng_cookie: str | None = None,
        webhook_url: str | None = None,
        webhook_secret: str | None = None,
    ) -> str:
        task_id = self._gen_id()
        now = datetime.now(timezone.utc).isoformat()
        data = {
            "id": task_id,
            "status": "pending",
            "model": model,
            "mode": mode,
            "prompt": prompt,
            "aspect_ratio": aspect_ratio,
            "duration": duration,
            "reference_images": json.dumps(reference_images),
            "api_key_id": api_key_id,
            "jimeng_cookie": jimeng_cookie or "",
            "webhook_url": webhook_url or "",
            "webhook_secret": webhook_secret or "",
            "created_at": now,
            "completed_at": "",
            "video_url": "",
            "error_code": "",
            "error_message": "",
        }
        await self._r.hset(f"task:{task_id}", mapping=data)
        await self._r.lpush(f"tasks_by_key:{api_key_id}", task_id)
        return task_id

    async def get(self, task_id: str) -> dict | None:
        data = await self._r.hgetall(f"task:{task_id}")
        if not data:
            return None
        data["reference_images"] = json.loads(data["reference_images"])
        data["duration"] = int(data["duration"])
        return data

    async def update(self, task_id: str, **fields: str) -> None:
        if "status" in fields and fields["status"] in ("completed", "failed"):
            fields["completed_at"] = datetime.now(timezone.utc).isoformat()
        await self._r.hset(f"task:{task_id}", mapping=fields)

    async def list(
        self,
        api_key_id: str,
        limit: int = 20,
        offset: int = 0,
        status: str | None = None,
    ) -> list[dict]:
        task_ids = await self._r.lrange(f"tasks_by_key:{api_key_id}", 0, -1)
        tasks = []
        for tid in task_ids:
            task = await self.get(tid)
            if task is None:
                continue
            if status and task["status"] != status:
                continue
            tasks.append(task)
        return tasks[offset : offset + limit]

    async def list_all(
        self,
        limit: int = 50,
        offset: int = 0,
        status: str | None = None,
    ) -> list[dict]:
        """List all tasks across all API keys."""
        cursor = 0
        all_task_ids = []
        while True:
            cursor, keys = await self._r.scan(cursor, match="tasks_by_key:*", count=100)
            for key in keys:
                ids = await self._r.lrange(key, 0, -1)
                all_task_ids.extend(ids)
            if cursor == 0:
                break

        tasks = []
        for tid in all_task_ids:
            task = await self.get(tid)
            if task is None:
                continue
            if status and task["status"] != status:
                continue
            tasks.append(task)

        tasks.sort(key=lambda t: t.get("created_at", ""), reverse=True)
        return tasks[offset : offset + limit]

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Optional

from redis.asyncio import Redis


class AccountStore:
    def __init__(self, redis: Redis):
        self._r = redis

    async def add(self, name: str, cookies: str) -> str:
        acc_id = f"acc_{uuid.uuid4().hex[:12]}"
        now = datetime.now(timezone.utc).isoformat()
        data = {
            "id": acc_id,
            "name": name,
            "cookies": cookies,
            "status": "healthy",
            "credits_remaining": "",
            "last_health_check": now,
        }
        await self._r.hset(f"account:{acc_id}", mapping=data)
        await self._r.sadd("accounts", acc_id)
        return acc_id

    async def get(self, acc_id: str) -> Optional[dict]:
        data = await self._r.hgetall(f"account:{acc_id}")
        if not data:
            return None
        return data

    async def list(self) -> list:
        acc_ids = await self._r.smembers("accounts")
        accounts = []
        for aid in acc_ids:
            acc = await self.get(aid)
            if acc:
                accounts.append(acc)
        return accounts

    async def remove(self, acc_id: str) -> None:
        await self._r.delete(f"account:{acc_id}")
        await self._r.srem("accounts", acc_id)

    async def update_cookies(self, acc_id: str, cookies: str) -> None:
        await self._r.hset(f"account:{acc_id}", "cookies", cookies)

    async def update_status(self, acc_id: str, status: str) -> None:
        now = datetime.now(timezone.utc).isoformat()
        await self._r.hset(f"account:{acc_id}", mapping={"status": status, "last_health_check": now})

    async def get_healthy(self) -> Optional[dict]:
        acc_ids = await self._r.smembers("accounts")
        for aid in acc_ids:
            acc = await self.get(aid)
            if acc and acc["status"] == "healthy":
                return acc
        return None

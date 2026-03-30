from __future__ import annotations

import secrets
import uuid
from datetime import datetime, timezone
from typing import Optional

from redis.asyncio import Redis


class ApiKeyStore:
    def __init__(self, redis: Redis):
        self._r = redis

    async def create(self, name: str) -> dict:
        key_id = f"key_{uuid.uuid4().hex[:12]}"
        raw_key = f"sk_{secrets.token_hex(24)}"
        now = datetime.now(timezone.utc).isoformat()
        data = {
            "id": key_id,
            "name": name,
            "key": raw_key,
            "created_at": now,
        }
        await self._r.hset(f"apikey:{key_id}", mapping=data)
        await self._r.set(f"apikey_lookup:{raw_key}", key_id)
        await self._r.sadd("apikeys", key_id)
        return data

    async def verify(self, raw_key: str) -> Optional[dict]:
        key_id = await self._r.get(f"apikey_lookup:{raw_key}")
        if not key_id:
            return None
        data = await self._r.hgetall(f"apikey:{key_id}")
        if not data:
            return None
        return data

    async def list(self) -> list:
        key_ids = await self._r.smembers("apikeys")
        keys = []
        for kid in key_ids:
            data = await self._r.hgetall(f"apikey:{kid}")
            if data:
                keys.append(data)
        return keys

    async def revoke(self, key_id: str) -> None:
        data = await self._r.hgetall(f"apikey:{key_id}")
        if data and "key" in data:
            await self._r.delete(f"apikey_lookup:{data['key']}")
        await self._r.delete(f"apikey:{key_id}")
        await self._r.srem("apikeys", key_id)

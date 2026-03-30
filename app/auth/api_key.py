from __future__ import annotations

from fastapi import HTTPException, Request

from app.config import settings
from app.storage.api_key_store import ApiKeyStore


def create_api_key_dependency(store: ApiKeyStore):
    async def verify_api_key(request: Request) -> dict:
        auth_header = request.headers.get("Authorization")
        if not auth_header or not auth_header.startswith("Bearer "):
            raise HTTPException(status_code=401, detail="Missing or invalid Authorization header")

        token = auth_header.removeprefix("Bearer ").strip()

        if token == settings.admin_api_key:
            return {"id": "admin", "name": "admin", "key": token}

        key_data = await store.verify(token)
        if key_data is None:
            raise HTTPException(status_code=401, detail="Invalid API key")

        return key_data

    return verify_api_key

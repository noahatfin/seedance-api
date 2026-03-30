from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field


class ApiKeyCreate(BaseModel):
    name: str = Field(..., min_length=1)


class ApiKey(BaseModel):
    id: str
    name: str
    key: str
    created_at: Optional[str] = None

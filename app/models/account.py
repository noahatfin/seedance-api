from __future__ import annotations

import enum
from typing import Optional

from pydantic import BaseModel, Field


class AccountStatus(str, enum.Enum):
    HEALTHY = "healthy"
    UNHEALTHY = "unhealthy"
    LOW_CREDITS = "low_credits"


class JimengAccount(BaseModel):
    id: str
    name: str
    cookies: str
    status: AccountStatus = AccountStatus.HEALTHY
    credits_remaining: Optional[int] = None
    last_health_check: Optional[str] = None


class AccountCreate(BaseModel):
    name: str = Field(..., min_length=1)
    cookies: str = Field(..., min_length=1)


class AccountCookieUpdate(BaseModel):
    cookies: str = Field(..., min_length=1)

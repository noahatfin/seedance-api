from __future__ import annotations

import enum
from typing import Optional

from pydantic import BaseModel, Field


class GenerationStatus(str, enum.Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class GenerationError(BaseModel):
    code: str
    message: str


class GenerationRequest(BaseModel):
    model: str = Field(..., pattern=r"^seedance-2\.0(-fast)?$")
    mode: str = Field(..., pattern=r"^(universal|first_last_frame|smart_multi_frame)$")
    prompt: str = Field(..., min_length=1, max_length=2000)
    aspect_ratio: str = Field(default="16:9", pattern=r"^(16:9|9:16|1:1)$")
    duration: int = Field(default=4, ge=4, le=8)
    reference_images: list[str] = Field(..., min_length=1, max_length=12)
    jimeng_cookie: Optional[str] = None
    webhook_url: Optional[str] = None
    webhook_secret: Optional[str] = None


class GenerationResponse(BaseModel):
    id: str
    status: GenerationStatus
    model: str
    mode: str
    prompt: str
    created_at: str
    completed_at: Optional[str] = None
    video_url: Optional[str] = None
    error: Optional[GenerationError] = None
    estimated_wait_seconds: Optional[int] = None

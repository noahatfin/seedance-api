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


VALID_MODELS = [
    "seedance-2.0-fast",
    "seedance-2.0",
    "seedance-1.5-pro",
    "seedance-1.0",
    "seedance-1.0-fast",
]

VALID_MODES = ["universal", "first_last_frame", "smart_multi_frame"]

VALID_ASPECT_RATIOS = ["21:9", "16:9", "4:3", "1:1", "3:4", "9:16"]

VALID_DURATIONS = list(range(4, 16))  # 4s through 15s


class GenerationRequest(BaseModel):
    model: str = Field(
        default="seedance-2.0-fast",
        description="Video generation model",
    )
    mode: str = Field(
        default="universal",
        description="Reference mode: universal, first_last_frame, smart_multi_frame",
    )
    prompt: str = Field(..., min_length=1, max_length=2000)
    aspect_ratio: str = Field(
        default="16:9",
        description="Video aspect ratio",
    )
    duration: int = Field(
        default=5,
        ge=4,
        le=15,
        description="Video duration in seconds (4-15)",
    )
    reference_images: list[str] = Field(
        ...,
        min_length=1,
        max_length=12,
        description="Reference image URLs or base64 data URIs",
    )
    jimeng_cookie: Optional[str] = None
    webhook_url: Optional[str] = None
    webhook_secret: Optional[str] = None

    def model_post_init(self, __context) -> None:
        if self.model not in VALID_MODELS:
            raise ValueError(
                f"Invalid model '{self.model}'. Must be one of: {VALID_MODELS}"
            )
        if self.mode not in VALID_MODES:
            raise ValueError(
                f"Invalid mode '{self.mode}'. Must be one of: {VALID_MODES}"
            )
        if self.aspect_ratio not in VALID_ASPECT_RATIOS:
            raise ValueError(
                f"Invalid aspect_ratio '{self.aspect_ratio}'. Must be one of: {VALID_ASPECT_RATIOS}"
            )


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

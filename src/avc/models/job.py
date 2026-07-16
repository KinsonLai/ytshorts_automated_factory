"""Job models for the background queue."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum

from pydantic import BaseModel, Field


class JobStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class VideoJobCreate(BaseModel):
    """Request to create a new generation job."""

    custom_instructions: str = ""
    model_override: str | None = None
    auto_upload: bool = True
    enrichment_overrides: dict[str, object] = Field(default_factory=dict)


class Job(BaseModel):
    """A persisted job record."""

    id: str
    status: JobStatus = JobStatus.PENDING
    video_spec_id: str | None = None
    output_path: str | None = None
    youtube_url: str | None = None
    error: str | None = None
    created_at: datetime = Field(default_factory=_utcnow)
    started_at: datetime | None = None
    completed_at: datetime | None = None
    progress: float = 0.0

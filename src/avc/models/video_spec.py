"""The ``VideoSpec`` -- the contract produced by the AI agent and consumed by
the rendering pipeline.

A ``VideoSpecCreate`` is what the agent submits; after being persisted and
assigned an ID it becomes a ``VideoSpec``.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from pydantic import BaseModel, Field

from avc.models.enrichment import EnrichmentConfig


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class VideoSpecCreate(BaseModel):
    """Payload submitted by the agent after the LLM round-trip."""

    title: str = Field(..., max_length=100, description="Video title (must include #shorts)")
    script: str = Field(..., min_length=10, max_length=500, description="Spoken text only")
    description: str = Field(..., description="YouTube description with hashtags")
    hook_text: str = Field(..., max_length=40, description="2-4 word on-screen hook")
    image_query: str = Field(..., description="Pipe-separated image queries")
    enrichment: EnrichmentConfig = Field(default_factory=EnrichmentConfig)


class VideoSpec(VideoSpecCreate):
    """A persisted video specification with an ID and timestamps."""

    id: str
    created_at: datetime = Field(default_factory=_utcnow)


class VideoSpecResult(BaseModel):
    """Final output metadata after rendering and (optional) upload."""

    video_spec_id: str
    output_path: str
    duration_seconds: float
    resolution: str
    file_size_bytes: int
    youtube_video_id: str | None = None
    youtube_url: str | None = None
    uploaded_at: datetime | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)

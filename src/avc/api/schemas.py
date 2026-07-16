"""Pydantic schemas for API request/response validation."""

from __future__ import annotations

from typing import TYPE_CHECKING

from pydantic import BaseModel, Field

from avc.models.enrichment import EnrichmentConfig

if TYPE_CHECKING:
    from datetime import datetime


class GenerateRequest(BaseModel):
    custom_instructions: str = ""
    model_override: str | None = None
    auto_upload: bool = True
    enrichment: EnrichmentConfig = Field(default_factory=EnrichmentConfig)


class JobResponse(BaseModel):
    id: str
    status: str
    progress: float
    output_path: str | None = None
    youtube_url: str | None = None
    error: str | None = None
    created_at: datetime
    completed_at: datetime | None = None


class SpecResponse(BaseModel):
    id: str
    title: str
    script: str
    hook_text: str
    image_query: str
    description: str
    enrichment: EnrichmentConfig
    created_at: datetime


class HealthResponse(BaseModel):
    status: str = "ok"
    version: str
    database: str

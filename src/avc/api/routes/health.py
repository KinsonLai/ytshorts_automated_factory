"""Health check endpoint."""

from __future__ import annotations

from fastapi import APIRouter

from avc import __version__
from avc.api.schemas import HealthResponse
from avc.config import settings

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    return HealthResponse(
        status="ok",
        version=__version__,
        database=settings.database_url.split("///")[0],
    )

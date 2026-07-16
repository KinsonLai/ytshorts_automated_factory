"""FastAPI application factory."""

from __future__ import annotations

from fastapi import FastAPI

from avc import __version__
from avc.api.routes import accounts, health, jobs, specs
from avc.logging import get_logger, setup_logging

log = get_logger(__name__)


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    setup_logging()

    app = FastAPI(
        title="Auto Video Creator API",
        version=__version__,
        description=(
            "Autonomous AI-driven pipeline for generating and publishing "
            "short-form video content."
        ),
        docs_url="/docs",
        redoc_url="/redoc",
    )

    app.include_router(health.router, tags=["health"])
    app.include_router(jobs.router, prefix="/api/v1/jobs", tags=["jobs"])
    app.include_router(specs.router, prefix="/api/v1/specs", tags=["specs"])
    app.include_router(accounts.router, prefix="/api/v1/accounts", tags=["accounts"])

    log.info("api.created", version=__version__)
    return app


app = create_app()

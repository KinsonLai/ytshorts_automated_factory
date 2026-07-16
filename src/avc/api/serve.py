"""Uvicorn server entry point."""

from __future__ import annotations

import uvicorn

from avc.api.app import app
from avc.config import settings
from avc.logging import setup_logging


def main() -> None:
    setup_logging()
    uvicorn.run(
        app,
        host=settings.api_host,
        port=settings.api_port,
        log_level=settings.log_level.lower(),
    )


if __name__ == "__main__":
    main()

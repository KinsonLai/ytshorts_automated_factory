"""Structured logging setup using ``structlog``.

Call ``setup_logging()`` once at process start.  Every module then obtains a
logger via ``get_logger(__name__)``.  Output goes to stderr so it can be
captured by container runtimes and log aggregators.
"""

from __future__ import annotations

import logging
import sys
from typing import Any, cast

import structlog

from avc.config import settings


def setup_logging() -> None:
    """Initialise structlog and stdlib logging with the configured level."""
    level = getattr(logging, settings.log_level.upper(), logging.INFO)

    logging.basicConfig(
        stream=sys.stderr,
        level=level,
        format="%(message)s",
    )

    processors: list[Any] = [
        structlog.contextvars.merge_contextvars,
        structlog.stdlib.add_log_level,
        structlog.stdlib.add_logger_name,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
    ]

    if settings.log_format == "json":
        processors.append(structlog.processors.JSONRenderer())
    else:
        processors.append(structlog.dev.ConsoleRenderer(colors=True))

    structlog.configure(
        processors=processors,
        wrapper_class=structlog.stdlib.BoundLogger,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )


def get_logger(name: str | None = None) -> structlog.stdlib.BoundLogger:
    """Return a bound logger; call with ``__name__`` from the calling module."""
    return cast("structlog.stdlib.BoundLogger", structlog.get_logger(name))

"""Trend research via DuckDuckGo text search."""

from __future__ import annotations

from duckduckgo_search import DDGS

from avc.config import settings
from avc.logging import get_logger

log = get_logger(__name__)


def search_trends(query: str) -> str:
    """Run a DuckDuckGo text search and return formatted results.

    The time window and max result count are pulled from settings so they can
    be tuned without code changes.
    """
    log.info("search_trends.start", query=query)
    try:
        results = DDGS().text(
            query,
            max_results=settings.max_search_results,
            timelimit=settings.search_time_limit,
        )
        if not results:
            return "No results found. Try a different or broader query."
        formatted = "\n".join(
            f"- {r['title']}: {r['body']}" for r in results
        )
        log.info("search_trends.done", result_count=len(results))
        return formatted
    except Exception as exc:
        log.error("search_trends.error", error=str(exc))
        return f"Search failed: {exc}"

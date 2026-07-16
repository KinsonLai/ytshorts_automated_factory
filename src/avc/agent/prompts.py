"""System prompt loading and management."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from avc.config import settings
from avc.logging import get_logger

log = get_logger(__name__)

_DEFAULT_PROMPT = (
    "You are a viral video content creator specializing in YouTube Shorts."
)
_PROMPT_PATH = settings.project_root / "prompts" / "skills.md"


def load_system_prompt(custom_instructions: str = "") -> str:
    """Build the system prompt: skills.md + optional custom instructions + date."""
    if _PROMPT_PATH.exists():
        base = _PROMPT_PATH.read_text(encoding="utf-8")
    else:
        log.warning("prompt.not_found", path=str(_PROMPT_PATH))
        base = _DEFAULT_PROMPT

    if custom_instructions:
        base += f"\n\nCUSTOM INSTRUCTIONS:\n{custom_instructions}"

    today = datetime.now().strftime("%A, %B %d, %Y")
    base += (
        f"\n\nCRITICAL CONTEXT:\n- Today's exact date is {today}.\n"
        "- You MUST include the current month/year in your search queries."
    )
    return base

"""Enrichment overlay configuration (countdown, quiz, progress bar, etc.)."""

from __future__ import annotations

from pydantic import BaseModel


class EnrichmentConfig(BaseModel):
    """Optional engagement overlays the agent can request."""

    countdown_enabled: bool = False
    quiz_question: str = ""
    quiz_answer: str = ""
    progress_bar: bool = False
    lower_third: str = ""

    @property
    def has_quiz(self) -> bool:
        return bool(self.quiz_question and self.quiz_answer)

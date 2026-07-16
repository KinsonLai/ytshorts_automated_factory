"""Enrichment overlays: countdown timer, quiz, progress bar, watermark."""

from __future__ import annotations

from moviepy.editor import (
    ColorClip,
    CompositeVideoClip,
    TextClip,
)

from avc.config import settings
from avc.logging import get_logger

log = get_logger(__name__)


def create_countdown_timer(
    duration: float, target_w: int,
    position: tuple[str, float] = ("center", 0.85),
    start_offset: float = 0,
) -> CompositeVideoClip | None:
    try:
        fw = int(target_w * 0.18)
        fh = int(fw * 0.55)
        bg = ColorClip(size=(fw, fh), color=(0, 0, 0, 160))
        clips = []
        for t in range(int(duration) + 1):
            remaining = max(0, int(duration) - t)
            mins, secs = divmod(remaining, 60)
            label = f"{mins}:{secs:02d}" if mins > 0 else str(secs)
            txt = TextClip(
                label, font="Arial-Bold", fontsize=int(fh * 0.6),
                color="white", stroke_color="black", stroke_width=2,
            )
            clips.append(txt.set_position("center").set_duration(1).set_start(t))
        timer = CompositeVideoClip([bg, *clips], size=(fw, fh))
        timer = timer.set_position(position, relative=True)
        if start_offset > 0:
            timer = timer.set_start(start_offset)
        log.info("enrich.countdown", seconds=int(duration))
        return timer
    except Exception as exc:
        log.error("enrich.countdown_failed", error=str(exc))
        return None


def create_progress_bar(
    duration: float, target_w: int,
    color_hex: str = "#8b5cf6",
    position: tuple[str, float] = ("center", 0.97),
) -> CompositeVideoClip | None:
    try:
        bh = int(target_w * 0.012)
        bw = int(target_w * 0.88)
        bg = ColorClip(size=(bw, bh), color=(0, 0, 0, 100)).set_duration(duration)
        clips = [bg]
        for pct in range(0, 101, 2):
            t = (pct / 100.0) * duration
            cw = int(bw * pct / 100)
            if cw > 0:
                seg = ColorClip(size=(cw, bh), color=(139, 92, 246))
                clips.append(seg.set_start(t).set_duration(duration - t + 0.1))
        bar = CompositeVideoClip(clips, size=(bw, bh))
        bar = bar.set_position(position, relative=True)
        log.info("enrich.progress_bar")
        return bar
    except Exception as exc:
        log.error("enrich.progress_bar_failed", error=str(exc))
        return None


def create_lower_third(
    text: str, duration: float, target_w: int,
    position: tuple[str, float] = ("center", 0.88),
) -> TextClip | None:
    try:
        fs = int(target_w * 0.04)
        txt = TextClip(
            text, font="Arial", fontsize=fs,
            color="white", stroke_color="black", stroke_width=2,
            method="caption", size=(target_w * 0.8, None),
        )
        txt = txt.set_position(position, relative=True).set_duration(duration)
        log.info("enrich.lower_third", text=text)
        return txt
    except Exception as exc:
        log.error("enrich.lower_third_failed", error=str(exc))
        return None


def create_quiz_overlay(
    question: str, answer: str,
    duration: float, target_w: int,
    reveal_at: float | None = None,
) -> CompositeVideoClip | None:
    if reveal_at is None:
        reveal_at = duration * 0.35
    try:
        q = TextClip(
            f"Q: {question}", font="Arial-Bold", fontsize=int(target_w * 0.042),
            color="#fbbf24", stroke_color="black", stroke_width=2,
            method="caption", size=(target_w * 0.85, None),
        )
        q = q.set_position(("center", 0.55), relative=True).set_start(0.5).set_duration(reveal_at)

        prefix = getattr(settings, "quiz_prefix", "Answer: ")
        a = TextClip(
            f"{prefix}{answer}", font="Arial-Bold", fontsize=int(target_w * 0.038),
            color="#4ade80", stroke_color="black", stroke_width=2,
            method="caption", size=(target_w * 0.85, None),
        )
        a = a.set_position(("center", 0.55), relative=True)
        a = a.set_start(reveal_at).set_duration(duration - reveal_at).crossfadein(0.4)

        log.info("enrich.quiz", question=question)
        return CompositeVideoClip([q, a])
    except Exception as exc:
        log.error("enrich.quiz_failed", error=str(exc))
        return None


def create_watermark(
    text: str, duration: float, target_w: int, opacity: float = 0.45,
) -> TextClip | None:
    try:
        txt = TextClip(
            text, font="Arial", fontsize=int(target_w * 0.028),
            color="white", stroke_color="black", stroke_width=1,
        )
        txt = txt.set_opacity(opacity)
        txt = txt.set_position(("center", 0.03), relative=True).set_duration(duration)
        log.info("enrich.watermark", text=text)
        return txt
    except Exception as exc:
        log.error("enrich.watermark_failed", error=str(exc))
        return None

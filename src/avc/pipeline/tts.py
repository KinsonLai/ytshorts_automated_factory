"""Text-to-speech generation via Microsoft Edge TTS."""

from __future__ import annotations

from pathlib import Path

import edge_tts

from avc.config import settings
from avc.logging import get_logger

log = get_logger(__name__)


async def generate_audio(
    text: str, audio_path: str | Path, srt_path: str | Path
) -> None:
    """Generate TTS audio and word-level SRT subtitles.

    Edge TTS streams audio chunks and WordBoundary events; we collect both so
    the downstream subtitle layer gets precise timing data.
    """
    audio_path = Path(audio_path)
    srt_path = Path(srt_path)
    audio_path.parent.mkdir(parents=True, exist_ok=True)
    srt_path.parent.mkdir(parents=True, exist_ok=True)

    log.info("tts.start", voice=settings.tts_voice, chars=len(text))
    communicate = edge_tts.Communicate(text, settings.tts_voice)
    submaker = edge_tts.SubMaker()
    had_word_boundary = False

    with open(audio_path, "wb") as f:
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                had_word_boundary = True
                submaker.feed(chunk)
            elif chunk["type"] == "SentenceBoundary" and not had_word_boundary:
                submaker.feed(chunk)

    srt = submaker.get_srt()
    if not srt.strip():
        log.warning("tts.empty_srt")
        srt = "1\n00:00:00,000 --> 00:00:03,000\n \n"

    srt_path.write_text(srt, encoding="utf-8")
    log.info("tts.done", audio_path=str(audio_path), srt_path=str(srt_path))

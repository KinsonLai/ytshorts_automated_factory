"""FFmpeg-based video editing: trim, extract, apply effects."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

from avc.logging import get_logger

log = get_logger(__name__)

_FILTERS = {
    "blur": "boxblur=10:2",
    "grayscale": "colorchannelmixer=.3:.4:.3:0:.3:.4:.3:0:.3:.4:.3",
    "vignette": "vignette=PI/4",
}


def get_duration(file_path: str | Path) -> float:
    """Return video duration in seconds."""
    result = subprocess.run(
        [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1", str(file_path),
        ],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
    )
    return float(result.stdout.strip())


def trim(input_path: str | Path, output_path: str | Path,
         start: float, end: float) -> bool:
    """Lossless trim via ffmpeg stream copy."""
    duration = end - start
    subprocess.run(
        ["ffmpeg", "-y", "-ss", str(start), "-i", str(input_path),
         "-t", str(duration), "-c", "copy", str(output_path)],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    return Path(output_path).exists()


def extract_clip(input_path: str | Path, output_path: str | Path,
                start: float, duration: float) -> bool:
    """Extract a clip by start time and duration."""
    subprocess.run(
        ["ffmpeg", "-y", "-ss", str(start), "-i", str(input_path),
         "-t", str(duration), "-c", "copy", str(output_path)],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    return Path(output_path).exists()


def apply_effect(input_path: str | Path, output_path: str | Path,
                 effect: str, start: float = 0, duration: float | None = None) -> bool:
    """Apply a video filter (blur, grayscale, vignette) to a segment."""
    if effect not in _FILTERS:
        log.error("editor.unknown_effect", effect=effect)
        return False
    if duration is None:
        duration = get_duration(input_path)
    subprocess.run(
        ["ffmpeg", "-y", "-ss", str(start), "-i", str(input_path),
         "-t", str(duration), "-vf", _FILTERS[effect],
         "-c:a", "copy", str(output_path)],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    return Path(output_path).exists()

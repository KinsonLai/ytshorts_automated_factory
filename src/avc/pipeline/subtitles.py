"""Subtitle rendering and text utilities."""

from __future__ import annotations

import re
import unicodedata

from moviepy.editor import TextClip

from avc.logging import get_logger

log = get_logger(__name__)


def sanitize_text(text: str) -> str:
    """Normalise Unicode for subtitle display.

    Strips control characters, zero-width spaces, BOM, and replaces curly
    quotes and em-dashes with ASCII equivalents.
    """
    if not isinstance(text, str):
        text = str(text)
    text = unicodedata.normalize("NFC", text)
    text = text.translate({
        0x200B: None, 0x200C: None, 0x200D: None,
        0x200E: None, 0x200F: None, 0xFEFF: None,
    })
    text = "".join(c for c in text if c == "\n" or c == " " or ord(c) >= 32)
    text = text.replace("\u2018", "'").replace("\u2019", "'")
    text = text.replace("\u201c", '"').replace("\u201d", '"')
    text = text.replace("\u2013", "-").replace("\u2014", "--")
    text = text.replace("\u2026", "...")
    return " ".join(text.split())


def calc_font_size(text: str, target_w: int) -> int:
    """Pick a font size that keeps the subtitle readable without overflow."""
    words = len(text.split())
    chars = len(text)
    longest_word = max((len(w) for w in text.split()), default=1)

    if words <= 2:
        size = int(target_w * 0.10)
    elif words <= 3:
        size = int(target_w * 0.08)
    elif words <= 5:
        size = int(target_w * 0.065)
    elif words <= 8:
        size = int(target_w * 0.052)
    elif words <= 12:
        size = int(target_w * 0.042)
    else:
        size = int(target_w * 0.035)

    if longest_word > 10:
        size = min(size, int(target_w * 0.045))
    if chars > 80:
        size = min(size, int(target_w * 0.038))

    return max(18, min(size, 72))


def wrap_text(text: str, fontsize: int, max_width: int, max_lines: int = 2) -> list[str]:
    """Break text into visually balanced subtitle lines."""
    words = text.split()
    char_w = fontsize * 0.55
    lines: list[str] = []
    current = ""

    for word in words:
        test = f"{current} {word}".strip() if current else word
        if len(test) * char_w <= max_width:
            current = test
        else:
            if current:
                lines.append(current)
                current = word
            else:
                for i in range(len(word), 0, -1):
                    if i * char_w <= max_width:
                        lines.append(word[:i])
                        current = word[i:]
                        break
                else:
                    lines.append(word)
                    current = ""
    if current:
        lines.append(current)

    if len(lines) == 1 and len(lines[0].split()) >= 4:
        words = lines[0].split()
        mid = len(words) // 2
        c1, c2 = " ".join(words[:mid]), " ".join(words[mid:])
        if len(c1) * char_w <= max_width and len(c2) * char_w <= max_width:
            lines = [c1, c2]

    if len(lines) > max_lines:
        all_words = text.split()
        total = len(all_words)
        per_line = max(1, (total + max_lines - 1) // max_lines)
        lines = [
            " ".join(all_words[i : i + per_line])
            for i in range(0, total, per_line)
        ][:max_lines]

    return lines[:max_lines]


def make_subtitle_clip(txt: str, target_w: int, color: str = "yellow") -> TextClip:
    """Build a MoviePy TextClip with auto-scaling font size and line wrapping."""
    txt = sanitize_text(txt)
    max_w = target_w * 0.90
    fs = calc_font_size(txt, target_w)
    lines = wrap_text(txt, fs, int(max_w))
    if len(lines) > 4:
        fs = max(int(target_w * 0.03), 18)
        lines = wrap_text(txt, fs, int(max_w))
    return TextClip(
        "\n".join(lines),
        font="Arial-Bold",
        fontsize=fs,
        color=color,
        stroke_width=0,
        method="caption",
        size=(target_w * 0.92, None),
        align="center",
    )


def parse_srt_time(ts: str) -> float:
    h, m, s = ts.split(":")
    s, ms = s.split(",")
    return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000


def parse_srt_segments(srt_path: str) -> list[tuple[float, float, str]]:
    """Parse an SRT file into ``(start, end, text)`` tuples."""
    with open(srt_path, encoding="utf-8") as f:
        content = f.read()
    pattern = (
        r"(\d+)\n"
        r"(\d{2}:\d{2}:\d{2},\d{3}) --> (\d{2}:\d{2}:\d{2},\d{3})\n"
        r"(.*?)(?=\n\n|\Z)"
    )
    segments: list[tuple[float, float, str]] = []
    for m in re.findall(pattern, content, re.DOTALL):
        text = m[3].strip().replace("\n", " ")
        segments.append((parse_srt_time(m[1]), parse_srt_time(m[2]), text))
    return segments

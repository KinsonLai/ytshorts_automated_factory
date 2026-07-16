"""Unit tests for the subtitle utilities."""

from avc.pipeline.subtitles import calc_font_size, sanitize_text, wrap_text


def test_sanitize_strips_zero_width():
    text = "Hello\u200b world\u200c"
    assert sanitize_text(text) == "Hello world"


def test_sanitize_curly_quotes():
    assert sanitize_text("\u2018test\u2019") == "'test'"


def test_sanitize_em_dash():
    assert sanitize_text("a\u2014b") == "a--b"


def test_calc_font_size_short():
    fs = calc_font_size("Hi", 1080)
    assert 18 <= fs <= 72


def test_calc_font_size_long():
    fs = calc_font_size("This is a very long subtitle with many words to test", 1080)
    assert fs >= 18


def test_wrap_text_basic():
    lines = wrap_text("hello world foo bar", 24, 200, max_lines=2)
    assert len(lines) <= 2


def test_wrap_text_single_word():
    lines = wrap_text("supercalifragilistic", 24, 200)
    assert len(lines) >= 1

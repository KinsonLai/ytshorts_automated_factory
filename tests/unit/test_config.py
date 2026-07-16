"""Unit tests for configuration."""

import os


def test_settings_defaults():
    from avc.config import Settings

    s = Settings()
    assert s.ai_model == "deepseek/deepseek-v4-flash"
    assert s.tts_voice == "en-US-ChristopherNeural"
    assert s.api_port == 8000
    assert s.search_time_limit == "w"


def test_settings_env_override(monkeypatch):
    monkeypatch.setenv("AVC_AI_MODEL", "openai/gpt-4o")
    monkeypatch.setenv("AVC_API_PORT", "9999")

    from avc.config import Settings

    s = Settings()
    assert s.ai_model == "openai/gpt-4o"
    assert s.api_port == 9999

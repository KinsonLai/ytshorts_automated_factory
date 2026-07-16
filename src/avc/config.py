"""Centralised configuration via pydantic-settings.

All settings are read from environment variables (or a ``.env`` file) with the
``AVC_`` prefix.  A single ``Settings`` instance is created at import time and
re-exported as ``settings`` so every module can access it without plumbing.
"""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    """Application-wide configuration.

    Values are resolved in this order (highest priority first):
    1. Environment variables (``AVC_*``)
    2. A ``.env`` file in the project root
    3. The defaults declared below
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="AVC_",
        extra="ignore",
    )

    # -- AI / LLM --
    openrouter_api_key: str = ""
    ai_model: str = "deepseek/deepseek-v4-flash"

    # -- Image sources --
    pixabay_api_key: str = ""
    pexels_api_key: str = ""

    # -- TTS --
    tts_voice: str = "en-US-ChristopherNeural"

    # -- Background video --
    bg_video: str = "assets/background_video.mp4"

    # -- Output --
    output_dir: str = "outputs"

    # -- YouTube --
    auto_upload: bool = True
    default_account: str = "Default"

    # -- Search --
    max_search_results: int = 4
    search_time_limit: Literal["d", "w", "m"] = "w"

    # -- Database --
    database_url: str = "sqlite:///avc.db"

    # -- API server --
    api_host: str = "0.0.0.0"
    api_port: int = 8000

    # -- Worker --
    worker_concurrency: int = 2

    # -- Logging --
    log_level: str = "INFO"
    log_format: Literal["console", "json"] = "console"

    # -- Runtime helpers (not configurable via env) --
    @property
    def project_root(self) -> Path:
        return _PROJECT_ROOT

    @property
    def output_path(self) -> Path:
        p = self.project_root / self.output_dir
        p.mkdir(parents=True, exist_ok=True)
        return p


settings = Settings()

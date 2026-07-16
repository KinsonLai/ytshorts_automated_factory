"""Shared pytest fixtures."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

# Ensure src/ is on the path
_SRC = Path(__file__).resolve().parent.parent / "src"
sys.path.insert(0, str(_SRC))

# Set test env vars before importing anything
os.environ.setdefault("AVC_OPENROUTER_API_KEY", "test-key")
os.environ.setdefault("AVC_DATABASE_URL", "sqlite:///test_avc.db")
os.environ.setdefault("AVC_AUTO_UPLOAD", "false")


@pytest.fixture
def tmp_output_dir(tmp_path: Path) -> Path:
    """Provide a temporary output directory."""
    d = tmp_path / "outputs"
    d.mkdir()
    return d

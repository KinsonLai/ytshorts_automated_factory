"""Background music download from Pixabay."""

from __future__ import annotations

from pathlib import Path

import requests

from avc.config import settings
from avc.logging import get_logger

log = get_logger(__name__)


def download_background_music(
    query: str = "upbeat background", output_path: str | Path = "bg_music.mp3"
) -> Path | None:
    """Fetch a royalty-free music track from Pixabay's music library."""
    if not settings.pixabay_api_key:
        log.info("music.skipped_no_key")
        return None
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        params: dict[str, str | int] = {
            "key": settings.pixabay_api_key, "q": query,
            "video_type": "music", "per_page": 3,
        }
        resp = requests.get(
            "https://pixabay.com/api/videos/",
            params=params,
            timeout=15,
        ).json()
        for hit in resp.get("hits", []):
            for size_key in ("large", "medium", "small"):
                url = hit.get("videos", {}).get(size_key, {}).get("url")
                if not url:
                    continue
                music_res = requests.get(url, timeout=30)
                if music_res.status_code == 200 and len(music_res.content) > 10000:
                    output_path.write_bytes(music_res.content)
                    log.info("music.downloaded", path=str(output_path))
                    return output_path
        log.warning("music.no_tracks")
    except Exception as exc:
        log.error("music.failed", error=str(exc))
    return None

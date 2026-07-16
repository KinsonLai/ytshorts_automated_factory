"""Image acquisition with a 3-tier fallback chain and content-hash dedup."""

from __future__ import annotations

import hashlib
from pathlib import Path

import requests
from duckduckgo_search import DDGS

from avc.config import settings
from avc.logging import get_logger

log = get_logger(__name__)

_PEXELS_BASE = "https://api.pexels.com/v1"
_MIN_IMAGE_BYTES = 2048


def _validate_bytes(data: bytes) -> bool:
    if len(data) < _MIN_IMAGE_BYTES:
        return False
    header = data[:4]
    return (
        header.startswith(b"\xff\xd8")
        or header.startswith(b"\x89PNG")
        or (header.startswith(b"RIFF") and len(data) >= 12 and data[8:12] == b"WEBP")
    )


def _validate_response(resp: requests.Response) -> bool:
    if resp.status_code != 200:
        return False
    ct = resp.headers.get("Content-Type", "").lower()
    if any(tag in ct for tag in ("text", "html", "json")):
        return False
    return _validate_bytes(resp.content)


def _download_with_retry(
    url: str, timeout: int = 20, max_retries: int = 3
) -> requests.Response | None:
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    }
    for attempt in range(max_retries):
        try:
            r = requests.get(url, timeout=timeout, headers=headers)
            if r.status_code == 200:
                return r
            if r.status_code in (429, 502, 503):
                import time
                time.sleep((attempt + 1) * 3)
                continue
        except requests.exceptions.Timeout:
            if attempt < max_retries - 1:
                import time
                time.sleep(2)
        except Exception:
            pass
        break
    return None


def _try_pixabay(query: str) -> bytes | None:
    if not settings.pixabay_api_key:
        return None
    try:
        params: dict[str, str | int] = {
            "key": settings.pixabay_api_key, "q": query,
            "image_type": "photo", "per_page": 5,
            "orientation": "vertical", "safesearch": "true",
        }
        resp = requests.get(
            "https://pixabay.com/api/",
            params=params,
            timeout=15,
        )
        data = resp.json()
        for hit in data.get("hits", []):
            url = hit.get("largeImageURL") or hit.get("webformatURL")
            if not url:
                continue
            img = _download_with_retry(url)
            if img and _validate_response(img):
                log.info("image.pixabay_hit", url=url[:80])
                return img.content
    except Exception as exc:
        log.warning("image.pixabay_error", error=str(exc)[:120])
    return None


def _try_pexels(query: str) -> bytes | None:
    if not settings.pexels_api_key:
        return None
    try:
        params: dict[str, str | int] = {
            "query": query, "per_page": 5, "orientation": "portrait"
        }
        resp = requests.get(
            f"{_PEXELS_BASE}/search",
            headers={"Authorization": settings.pexels_api_key},
            params=params,
            timeout=15,
        )
        if resp.status_code != 200:
            return None
        for photo in resp.json().get("photos", []):
            url = photo.get("src", {}).get("original") or photo.get("src", {}).get("large")
            if not url:
                continue
            img = _download_with_retry(url)
            if img and _validate_response(img):
                log.info("image.pexels_hit", url=url[:80])
                return img.content
    except Exception as exc:
        log.warning("image.pexels_error", error=str(exc)[:120])
    return None


def _try_ddg(query: str) -> bytes | None:
    try:
        for result in DDGS().images(query, max_results=8):
            url = result.get("image")
            if not url:
                continue
            img = _download_with_retry(url, timeout=15)
            if img and _validate_response(img):
                log.info("image.ddg_hit")
                return img.content
    except Exception as exc:
        log.warning("image.ddg_error", error=str(exc)[:120])
    return None


def download_images(
    query: str,
    output_dir: str | Path,
    max_results: int = 4,
    prefix: str = "img",
) -> list[Path]:
    """Download one unique image per pipe-separated sub-query.

    Returns a list of file paths to the downloaded images.  Duplicates are
    detected via MD5 content hashing so visually identical images from
    different sources don't end up in the same video.
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    queries = [q.strip() for q in query.split("|") if q.strip()] or [query.strip()]
    downloaded: list[Path] = []
    seen_hashes: set[str] = set()

    sources = [_try_pixabay, _try_pexels, _try_ddg]

    for qi, q in enumerate(queries):
        log.info("image.processing", query=q, index=qi + 1, total=len(queries))
        for source_fn in sources:
            img_data = source_fn(q)
            if img_data is None:
                continue
            h = hashlib.md5(img_data).hexdigest()
            if h in seen_hashes:
                log.info("image.duplicate_skipped", query=q)
                continue
            seen_hashes.add(h)
            path = output_dir / f"{prefix}_{len(downloaded)}.jpg"
            path.write_bytes(img_data)
            downloaded.append(path)
            break
        else:
            log.warning("image.exhausted", query=q)

    log.info("image.done", downloaded=len(downloaded), requested=len(queries))
    return downloaded

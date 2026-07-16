"""YouTube Data API v3 upload with multi-account OAuth support."""

from __future__ import annotations

import contextlib
import glob
import json
import os
import shutil
import threading
from datetime import datetime
from pathlib import Path
from typing import Any

import google_auth_oauthlib.flow
from google.auth.exceptions import RefreshError, TransportError
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

from avc.config import settings
from avc.logging import get_logger

log = get_logger(__name__)

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
_PROJECT_ROOT = settings.project_root

_refresh_lock = threading.Lock()


def _token_path(account: str) -> Path:
    if account and account != "Default":
        return _PROJECT_ROOT / f"youtube_token_{account}.json"
    return _PROJECT_ROOT / "youtube_token.json"


def _secret_path(account: str) -> Path:
    if account and account != "Default":
        return _PROJECT_ROOT / f"client_secret_{account}.json"
    return _PROJECT_ROOT / "client_secret.json"


def list_accounts() -> list[str]:
    """Discover all accounts from client_secret_*.json files."""
    accounts: list[str] = []
    for path in glob.glob(str(_PROJECT_ROOT / "client_secret*.json")):
        name = Path(path).name
        if name == "client_secret.json":
            accounts.append("Default")
        else:
            accounts.append(name[len("client_secret_"):-len(".json")])
    return accounts


def add_account(source: str, name: str) -> bool:
    dest = _PROJECT_ROOT / f"client_secret_{name}.json"
    try:
        shutil.copy2(source, dest)
        return True
    except OSError:
        return False


def remove_account(name: str) -> bool:
    if name == "Default":
        return False
    try:
        (_PROJECT_ROOT / f"client_secret_{name}.json").unlink(missing_ok=True)
        _token_path(name).unlink(missing_ok=True)
        return True
    except OSError:
        return False


def get_auth_status(account: str = "Default") -> dict[str, Any]:
    """Return a snapshot of the OAuth state for one account."""
    token = _token_path(account)
    status: dict[str, Any] = {
        "account": account,
        "is_authenticated": False,
        "token_exists": token.exists(),
        "expires_in_minutes": None,
    }
    if token.exists():
        with contextlib.suppress(Exception):
            data = json.loads(token.read_text())
            if data.get("refresh_token"):
                status["is_authenticated"] = True
            if data.get("expiry"):
                expiry = datetime.fromisoformat(data["expiry"].replace("Z", "+00:00"))
                now = datetime.now(expiry.tzinfo)
                status["expires_in_minutes"] = int((expiry - now).total_seconds() / 60)
                status["is_authenticated"] = (expiry - now).total_seconds() > 0
    return status


def _get_credentials(account: str) -> Credentials:
    """Obtain valid credentials: cached -> refresh -> browser flow."""
    token = _token_path(account)
    creds: Credentials | None = None

    if token.exists():
        with contextlib.suppress(Exception):
            creds = Credentials.from_authorized_user_info(  # type: ignore[no-untyped-call]
                json.loads(token.read_text()), SCOPES
            )

    if creds and creds.valid:
        return creds

    if creds and creds.expired and creds.refresh_token:
        try:
            with _refresh_lock:
                creds.refresh(Request())  # type: ignore[no-untyped-call]
            token.write_text(creds.to_json())  # type: ignore[no-untyped-call]
            log.info("youtube.token_refreshed", account=account)
            return creds
        except (RefreshError, TransportError) as exc:
            log.error("youtube.refresh_failed", account=account, error=str(exc))

    secret = _secret_path(account)
    if not secret.exists():
        raise FileNotFoundError(f"Missing client_secret: {secret}")

    os.environ["OAUTHLIB_INSECURE_TRANSPORT"] = "1"
    flow = google_auth_oauthlib.flow.InstalledAppFlow.from_client_secrets_file(
        str(secret), SCOPES
    )
    creds = flow.run_local_server(port=0)
    token.write_text(creds.to_json())
    log.info("youtube.new_credentials", account=account)
    return creds


def force_reauthenticate(account: str = "Default") -> bool:
    try:
        _token_path(account).unlink(missing_ok=True)
        _get_credentials(account)
        return True
    except Exception:
        return False


def upload_to_youtube(
    video_file: str, title: str, description: str,
    account: str | None = None,
) -> tuple[str, str]:
    """Upload video_file as a public YouTube Short.

    Returns ``(video_id, url)``.
    """
    account = account or settings.default_account
    log.info("youtube.upload_start", account=account, title=title)

    creds = _get_credentials(account)
    yt = build("youtube", "v3", credentials=creds)

    body = {
        "snippet": {
            "title": title,
            "description": description,
            "tags": ["shorts", "trending", "viral"],
            "categoryId": "24",
        },
        "status": {
            "privacyStatus": "public",
            "selfDeclaredMadeForKids": False,
        },
    }
    media = MediaFileUpload(video_file, chunksize=-1, resumable=True)
    resp = yt.videos().insert(
        part="snippet,status", body=body, media_body=media
    ).execute()
    video_id = resp["id"]
    url = f"https://youtube.com/shorts/{video_id}"
    log.info("youtube.upload_done", url=url)
    return video_id, url

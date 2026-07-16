"""YouTube account management endpoints."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from avc.upload.youtube import add_account, get_auth_status, list_accounts, remove_account

router = APIRouter()


class AccountInfo(BaseModel):
    name: str
    is_authenticated: bool
    token_exists: bool
    expires_in_minutes: int | None = None


class AddAccountRequest(BaseModel):
    source_path: str
    name: str


@router.get("", response_model=list[AccountInfo])
def list_all() -> list[AccountInfo]:
    accounts = list_accounts()
    return [AccountInfo(**get_auth_status(a)) for a in accounts]


@router.post("", response_model=bool)
def add(req: AddAccountRequest) -> bool:
    if not add_account(req.source_path, req.name):
        raise HTTPException(status_code=400, detail="Failed to add account")
    return True


@router.delete("/{name}", response_model=bool)
def remove(name: str) -> bool:
    if not remove_account(name):
        raise HTTPException(status_code=400, detail="Cannot remove account")
    return True

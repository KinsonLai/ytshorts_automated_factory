"""Video spec endpoints -- list and retrieve generated specifications."""

from __future__ import annotations

from typing import TYPE_CHECKING

from fastapi import APIRouter, HTTPException

from avc.api.schemas import SpecResponse
from avc.storage.repository import init_db, spec_repo

if TYPE_CHECKING:
    from avc.models.video_spec import VideoSpec

router = APIRouter()


def _to_response(spec: VideoSpec) -> SpecResponse:
    return SpecResponse(
        id=spec.id, title=spec.title, script=spec.script,
        hook_text=spec.hook_text, image_query=spec.image_query,
        description=spec.description, enrichment=spec.enrichment,
        created_at=spec.created_at,
    )


@router.get("", response_model=list[SpecResponse])
def list_specs(limit: int = 50) -> list[SpecResponse]:
    init_db()
    return [_to_response(s) for s in spec_repo.list_all(limit)]


@router.get("/{spec_id}", response_model=SpecResponse)
def get_spec(spec_id: str) -> SpecResponse:
    init_db()
    spec = spec_repo.get(spec_id)
    if not spec:
        raise HTTPException(status_code=404, detail="Spec not found")
    return _to_response(spec)

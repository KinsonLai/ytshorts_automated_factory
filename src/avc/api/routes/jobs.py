"""Job management endpoints -- create, list, get, cancel."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException

from avc.api.schemas import GenerateRequest, JobResponse
from avc.models.job import Job, JobStatus
from avc.storage.repository import job_repo, init_db

router = APIRouter()


def _to_response(job: Job) -> JobResponse:
    return JobResponse(
        id=job.id, status=job.status.value, progress=job.progress,
        output_path=job.output_path, youtube_url=job.youtube_url,
        error=job.error, created_at=job.created_at, completed_at=job.completed_at,
    )


@router.post("", response_model=JobResponse, status_code=201)
def create_job(req: GenerateRequest) -> JobResponse:
    """Create a new video generation job.

    The job is queued and processed by a background worker.  Poll the
    returned job ID via GET /api/v1/jobs/{id} for status updates.
    """
    init_db()
    job = Job(id=f"job_{uuid.uuid4().hex[:12]}")
    job_repo.create(job)

    # enqueue the job for the worker
    from avc.queue.worker import enqueue
    enqueue(job.id, req)
    return _to_response(job)


@router.get("", response_model=list[JobResponse])
def list_jobs(limit: int = 50) -> list[JobResponse]:
    init_db()
    return [_to_response(j) for j in job_repo.list_all(limit)]


@router.get("/{job_id}", response_model=JobResponse)
def get_job(job_id: str) -> JobResponse:
    init_db()
    job = job_repo.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return _to_response(job)


@router.post("/{job_id}/cancel", response_model=JobResponse)
def cancel_job(job_id: str) -> JobResponse:
    init_db()
    job = job_repo.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    if job.status in (JobStatus.COMPLETED, JobStatus.FAILED):
        raise HTTPException(status_code=409, detail="Job already finished")
    job_repo.update_status(job_id, JobStatus.CANCELLED)
    job.status = JobStatus.CANCELLED
    return _to_response(job)

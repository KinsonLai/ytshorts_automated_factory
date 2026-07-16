"""In-process background worker for video generation jobs.

For production deployments this should be replaced with Celery or RQ backed by
Redis.  This implementation uses a ThreadPoolExecutor which is sufficient for
single-machine usage.
"""

from __future__ import annotations

import threading
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from avc.config import settings
from avc.logging import get_logger, setup_logging
from avc.models.job import JobStatus
from avc.storage.repository import init_db, job_repo

if TYPE_CHECKING:
    from avc.api.schemas import GenerateRequest

log = get_logger(__name__)

_executor: ThreadPoolExecutor | None = None
_pending: dict[str, Future[Any]] = {}
_cancelled: set[str] = set()
_lock = threading.Lock()


@dataclass
class _JobItem:
    job_id: str
    request: GenerateRequest


def _get_executor() -> ThreadPoolExecutor:
    global _executor
    if _executor is None:
        _executor = ThreadPoolExecutor(
            max_workers=settings.worker_concurrency,
            thread_name_prefix="avc-worker",
        )
    return _executor


def enqueue(job_id: str, request: GenerateRequest) -> None:
    """Submit a job to the background worker pool."""
    setup_logging()
    init_db()
    executor = _get_executor()
    future = executor.submit(_run_job, job_id, request)
    with _lock:
        _pending[job_id] = future


def cancel(job_id: str) -> None:
    """Signal cancellation of a pending/running job."""
    with _lock:
        _cancelled.add(job_id)


def _run_job(job_id: str, request: GenerateRequest) -> None:
    """Execute a single generation job end-to-end."""
    log.info("worker.job_start", job_id=job_id)
    job_repo.update_status(job_id, JobStatus.RUNNING, progress=0.05)

    if job_id in _cancelled:
        job_repo.update_status(job_id, JobStatus.CANCELLED)
        return

    try:
        from avc.agent.orchestrator import AgentOrchestrator

        agent = AgentOrchestrator(
            model=request.model_override,
        )
        job_repo.update_status(job_id, JobStatus.RUNNING, progress=0.15)

        spec = agent.generate_spec(custom_instructions=request.custom_instructions)
        if not spec:
            job_repo.update_status(
                job_id, JobStatus.FAILED, error="Agent failed to produce a spec"
            )
            return

        from avc.storage.repository import spec_repo
        spec_repo.create(spec)
        job_repo.update_status(
            job_id, JobStatus.RUNNING, progress=0.30, video_spec_id=spec.id
        )

        if job_id in _cancelled:
            job_repo.update_status(job_id, JobStatus.CANCELLED)
            return

        output_path = agent.render(spec)
        job_repo.update_status(
            job_id, JobStatus.RUNNING, progress=0.80, output_path=output_path
        )

        youtube_url = None
        if request.auto_upload:
            result = agent.upload(spec, output_path)
            if result:
                youtube_url = result[1]

        job_repo.update_status(
            job_id, JobStatus.COMPLETED, progress=1.0, youtube_url=youtube_url
        )
        log.info("worker.job_done", job_id=job_id, url=youtube_url)

    except Exception as exc:
        log.error("worker.job_error", job_id=job_id, error=str(exc))
        job_repo.update_status(job_id, JobStatus.FAILED, error=str(exc))


def main() -> None:
    """Standalone worker entry point (``avc-worker``)."""
    setup_logging()
    init_db()
    log.info("worker.started", concurrency=settings.worker_concurrency)
    # In this in-process model the worker just keeps the executor alive
    # waiting for enqueued jobs from the API process.
    _get_executor()
    try:
        threading.Event().wait()  # block forever
    except KeyboardInterrupt:
        log.info("worker.shutdown")
        if _executor:
            _executor.shutdown(wait=True)

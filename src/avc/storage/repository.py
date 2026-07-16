"""Repository pattern over SQLAlchemy for jobs and specs."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from avc.config import settings
from avc.logging import get_logger
from avc.models.enrichment import EnrichmentConfig
from avc.models.job import Job, JobStatus
from avc.models.video_spec import VideoSpec
from avc.storage.models import Base, JobRecord, SpecRecord

log = get_logger(__name__)

_engine = create_engine(settings.database_url, echo=False)
_SessionLocal = sessionmaker(bind=_engine, expire_on_commit=False)


def init_db() -> None:
    """Create all tables (idempotent)."""
    Base.metadata.create_all(_engine)
    log.info("db.initialized")


def _utcnow() -> datetime:
    return datetime.now(UTC)


class JobRepository:
    """CRUD for Job records."""

    def create(self, job: Job) -> Job:
        with _SessionLocal() as session:
            rec = JobRecord(
                id=job.id, status=job.status.value, progress=job.progress,
                created_at=job.created_at,
            )
            session.add(rec)
            session.commit()
            return job

    def get(self, job_id: str) -> Job | None:
        with _SessionLocal() as session:
            rec = session.get(JobRecord, job_id)
            if not rec:
                return None
            return self._to_model(rec)

    def list_all(self, limit: int = 50) -> list[Job]:
        with _SessionLocal() as session:
            recs = session.scalars(
                select(JobRecord).order_by(JobRecord.created_at.desc()).limit(limit)
            ).all()
            return [self._to_model(r) for r in recs]

    def update_status(
        self, job_id: str, status: JobStatus,
        progress: float | None = None,
        output_path: str | None = None,
        youtube_url: str | None = None,
        error: str | None = None,
        video_spec_id: str | None = None,
    ) -> None:
        with _SessionLocal() as session:
            rec = session.get(JobRecord, job_id)
            if not rec:
                return
            rec.status = status.value
            if progress is not None:
                rec.progress = progress
            if output_path:
                rec.output_path = output_path
            if youtube_url:
                rec.youtube_url = youtube_url
            if video_spec_id:
                rec.video_spec_id = video_spec_id
            if error:
                rec.error = error
            if status == JobStatus.RUNNING and not rec.started_at:
                rec.started_at = _utcnow()
            if status in (JobStatus.COMPLETED, JobStatus.FAILED, JobStatus.CANCELLED):
                rec.completed_at = _utcnow()
            session.commit()

    def _to_model(self, rec: JobRecord) -> Job:
        return Job(
            id=rec.id, status=JobStatus(rec.status), video_spec_id=rec.video_spec_id,
            output_path=rec.output_path, youtube_url=rec.youtube_url,
            error=rec.error, progress=rec.progress,
            created_at=rec.created_at, started_at=rec.started_at,
            completed_at=rec.completed_at,
        )


class SpecRepository:
    """CRUD for VideoSpec records."""

    def create(self, spec: VideoSpec) -> VideoSpec:
        with _SessionLocal() as session:
            rec = SpecRecord(
                id=spec.id, title=spec.title, script=spec.script,
                description=spec.description, hook_text=spec.hook_text,
                image_query=spec.image_query,
                enrichment_json=spec.enrichment.model_dump_json(),
                created_at=spec.created_at,
            )
            session.add(rec)
            session.commit()
            return spec

    def get(self, spec_id: str) -> VideoSpec | None:
        with _SessionLocal() as session:
            rec = session.get(SpecRecord, spec_id)
            if not rec:
                return None
            return self._to_model(rec)

    def list_all(self, limit: int = 50) -> list[VideoSpec]:
        with _SessionLocal() as session:
            recs = session.scalars(
                select(SpecRecord).order_by(SpecRecord.created_at.desc()).limit(limit)
            ).all()
            return [self._to_model(r) for r in recs]

    def _to_model(self, rec: SpecRecord) -> VideoSpec:
        return VideoSpec(
            id=rec.id, title=rec.title, script=rec.script,
            description=rec.description, hook_text=rec.hook_text,
            image_query=rec.image_query,
            enrichment=EnrichmentConfig.model_validate_json(rec.enrichment_json),
            created_at=rec.created_at,
        )


job_repo = JobRepository()
spec_repo = SpecRepository()

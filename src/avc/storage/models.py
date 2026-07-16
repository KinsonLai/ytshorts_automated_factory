"""SQLAlchemy ORM models for persistence."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import DateTime, Float, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class JobRecord(Base):
    __tablename__ = "jobs"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    status: Mapped[str] = mapped_column(String(20), default="pending", index=True)
    video_spec_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    output_path: Mapped[str | None] = mapped_column(Text, nullable=True)
    youtube_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    progress: Mapped[float] = mapped_column(Float, default=0.0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow)
    started_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class SpecRecord(Base):
    __tablename__ = "video_specs"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    script: Mapped[str] = mapped_column(Text)
    description: Mapped[str] = mapped_column(Text)
    hook_text: Mapped[str] = mapped_column(String(100))
    image_query: Mapped[str] = mapped_column(Text)
    enrichment_json: Mapped[str] = mapped_column(Text, default="{}")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow)


class AccountRecord(Base):
    __tablename__ = "accounts"

    name: Mapped[str] = mapped_column(String(100), primary_key=True)
    is_authenticated: Mapped[bool] = mapped_column(Integer, default=0)
    last_auth: Mapped[str | None] = mapped_column(String(50), nullable=True)
    last_refresh: Mapped[str | None] = mapped_column(String(50), nullable=True)

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Optional

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    JSON,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class CollectionJob(Base):
    __tablename__ = "collection_jobs"
    __table_args__ = (
        CheckConstraint("mode IN ('DEMO', 'REAL')", name="ck_collection_jobs_mode"),
        CheckConstraint(
            "status IN ('QUEUED', 'RUNNING', 'SUCCEEDED', 'PARTIAL', 'FAILED', 'CANCELLED', 'QUOTA_EXCEEDED', 'SOURCE_UNAVAILABLE')",
            name="ck_collection_jobs_status",
        ),
        Index("ix_collection_jobs_status_created", "status", "created_at"),
        Index("ix_collection_jobs_platform_created", "platform", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    incident_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), ForeignKey("incidents.id"), nullable=True)
    mode: Mapped[str] = mapped_column(String(16), nullable=False, default="REAL")
    platform: Mapped[str] = mapped_column(String(64), nullable=False)
    target_type: Mapped[str] = mapped_column(String(64), nullable=False)
    target_url: Mapped[str] = mapped_column(Text, nullable=False)
    scope_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="QUEUED", nullable=False)
    requested_by: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id"), nullable=False)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    finished_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    attempt_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    error_code: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    error_detail_redacted: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    quota_units: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class PublicAccount(Base):
    __tablename__ = "public_accounts"
    __table_args__ = (
        UniqueConstraint("platform", "platform_account_id", name="uq_public_accounts_platform_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    platform: Mapped[str] = mapped_column(String(64), nullable=False)
    platform_account_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    username: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, index=True)
    profile_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    public_metadata_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    metadata_source: Mapped[str] = mapped_column(String(64), nullable=False)
    first_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class ContentItem(Base):
    __tablename__ = "content_items"
    __table_args__ = (
        CheckConstraint("mode IN ('DEMO', 'REAL')", name="ck_content_items_mode"),
        UniqueConstraint("platform", "platform_content_id", name="uq_content_items_platform_id"),
        Index("ix_content_items_account_collected", "public_account_id", "collected_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    collection_job_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), ForeignKey("collection_jobs.id"), nullable=True)
    public_account_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), ForeignKey("public_accounts.id"), nullable=True)
    platform: Mapped[str] = mapped_column(String(64), nullable=False)
    platform_content_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    content_type: Mapped[str] = mapped_column(String(64), nullable=False)
    canonical_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    published_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    collected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    language_code: Mapped[Optional[str]] = mapped_column(String(16), nullable=True)
    text_content: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    text_purged_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    missing_fields: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    source_unavailable: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    source_mode: Mapped[str] = mapped_column(String(32), default="API_LIVE", nullable=False)
    mode: Mapped[str] = mapped_column(String(16), default="REAL", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    account: Mapped[Optional["PublicAccount"]] = relationship()
    snapshots: Mapped[list["ContentSnapshot"]] = relationship(back_populates="content_item", cascade="all, delete-orphan")
    classifications: Mapped[list["Classification"]] = relationship(back_populates="content_item", cascade="all, delete-orphan")


class ContentSnapshot(Base):
    __tablename__ = "content_snapshots"
    __table_args__ = (
        CheckConstraint("mode IN ('DEMO', 'REAL')", name="ck_content_snapshots_mode"),
        UniqueConstraint("content_item_id", "snapshot_version", name="uq_content_snapshots_item_ver"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    content_item_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("content_items.id", ondelete="CASCADE"), nullable=False, index=True)
    snapshot_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    canonical_payload: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    canonical_sha256: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    previous_snapshot_hash: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    snapshot_chain_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    captured_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    captured_by: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True)
    source_response_ref: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    mode: Mapped[str] = mapped_column(String(16), default="REAL", nullable=False)

    content_item: Mapped["ContentItem"] = relationship(back_populates="snapshots")


class ClassificationRun(Base):
    __tablename__ = "classification_runs"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    model_version: Mapped[str] = mapped_column(String(120), nullable=False)
    taxonomy_version: Mapped[str] = mapped_column(String(32), nullable=False)
    fusion_version: Mapped[str] = mapped_column(String(32), nullable=False)
    prompt_version: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    triggered_by: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True)
    item_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class Classification(Base):
    __tablename__ = "classifications"
    __table_args__ = (
        CheckConstraint("model_score >= 0 AND model_score <= 1", name="ck_classifications_score"),
        CheckConstraint("mode IN ('DEMO', 'REAL')", name="ck_classifications_mode"),
        Index("ix_classifications_item_created", "content_item_id", "created_at"),
        Index("ix_classifications_cat_created", "category", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    run_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), ForeignKey("classification_runs.id"), nullable=True)
    content_item_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("content_items.id", ondelete="CASCADE"), nullable=False)
    model_version: Mapped[str] = mapped_column(String(120), nullable=False)
    taxonomy_version: Mapped[str] = mapped_column(String(32), nullable=False)
    fusion_version: Mapped[str] = mapped_column(String(32), nullable=False)
    category: Mapped[str] = mapped_column(String(64), nullable=False)
    context_flags: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    model_score: Mapped[float] = mapped_column(Numeric(6, 5), nullable=False)
    encoder_score: Mapped[Optional[float]] = mapped_column(Numeric(6, 5), nullable=True)
    llm_label: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    models_agree: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    is_partial: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    indicators: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    limitations: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    language_code: Mapped[Optional[str]] = mapped_column(String(16), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    mode: Mapped[str] = mapped_column(String(16), default="REAL", nullable=False)

    content_item: Mapped["ContentItem"] = relationship(back_populates="classifications")

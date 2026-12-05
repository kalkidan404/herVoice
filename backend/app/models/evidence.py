from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    LargeBinary,
    Numeric,
    String,
    Text,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class EvidenceRecord(Base):
    __tablename__ = "evidence_records"
    __table_args__ = (
        CheckConstraint("mode IN ('DEMO', 'REAL')", name="ck_evidence_mode"),
        CheckConstraint(
            "status IN ('NEWLY_DETECTED', 'PENDING_REVIEW', 'UNDER_REVIEW', 'RELEVANT_EVIDENCE', 'NOT_RELEVANT', 'INSUFFICIENT_CONTEXT', 'INCOMPLETE', 'SOURCE_UNAVAILABLE', 'REJECTED')",
            name="ck_evidence_status",
        ),
        Index("ix_evidence_incident_status", "incident_id", "status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    incident_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), ForeignKey("incidents.id"), nullable=True)
    content_item_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), ForeignKey("content_items.id"), nullable=True)
    snapshot_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), ForeignKey("content_snapshots.id"), nullable=True)
    evidence_ref: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="PENDING_REVIEW")
    manifest_sha256: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    claimed_by: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True)
    claimed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_by: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)
    mode: Mapped[str] = mapped_column(String(16), nullable=False, default="REAL")

    files: Mapped[list["EvidenceFile"]] = relationship(back_populates="evidence_record", cascade="all, delete-orphan")
    reviews: Mapped[list["Review"]] = relationship(back_populates="evidence_record", cascade="all, delete-orphan")


class EvidenceFile(Base):
    __tablename__ = "evidence_files"
    __table_args__ = (
        CheckConstraint("size_bytes >= 0", name="ck_evidence_files_size"),
        CheckConstraint("file_role IN ('ORIGINAL', 'DERIVATIVE', 'SCREENSHOT', 'REPORT_ATTACHMENT')", name="ck_evidence_files_role"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    evidence_record_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("evidence_records.id", ondelete="CASCADE"), nullable=False, index=True)
    object_key: Mapped[str] = mapped_column(Text, nullable=False)
    file_role: Mapped[str] = mapped_column(String(32), nullable=False, default="SCREENSHOT")
    media_type: Mapped[str] = mapped_column(String(120), nullable=False)
    size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    uploaded_by: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    purged_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    evidence_record: Mapped["EvidenceRecord"] = relationship(back_populates="files")


class EvidenceStatusHistory(Base):
    __tablename__ = "evidence_status_history"
    __table_args__ = (Index("ix_evidence_history_rec_created", "evidence_record_id", "created_at"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    evidence_record_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("evidence_records.id", ondelete="CASCADE"), nullable=False)
    from_status: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    to_status: Mapped[str] = mapped_column(String(32), nullable=False)
    review_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), nullable=True)
    changed_by: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True)
    reason_code: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class Review(Base):
    __tablename__ = "reviews"
    __table_args__ = (Index("ix_reviews_rec_reviewed", "evidence_record_id", "reviewed_at"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    evidence_record_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("evidence_records.id", ondelete="CASCADE"), nullable=False)
    reviewer_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id"), nullable=False)
    decision: Mapped[str] = mapped_column(String(32), nullable=False)
    rationale: Mapped[str] = mapped_column(Text, nullable=False)
    attestation_text: Mapped[str] = mapped_column(Text, nullable=False)
    agrees_with_ai: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    reviewer_category: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    reviewed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    mode: Mapped[str] = mapped_column(String(16), nullable=False, default="REAL")

    evidence_record: Mapped["EvidenceRecord"] = relationship(back_populates="reviews")
    notes: Mapped[list["ReviewerNote"]] = relationship(back_populates="review", cascade="all, delete-orphan")


class ReviewerNote(Base):
    __tablename__ = "reviewer_notes"
    __table_args__ = (
        CheckConstraint(
            "assertion_type IN ('OBSERVATION', 'INFERENCE', 'ESTABLISHED_FACT', 'UNVERIFIED_CLAIM')",
            name="ck_reviewer_notes_assertion",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    review_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("reviews.id", ondelete="CASCADE"), nullable=False, index=True)
    author_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id"), nullable=False)
    assertion_type: Mapped[str] = mapped_column(String(32), nullable=False)
    body_enc: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    basis: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    review: Mapped["Review"] = relationship(back_populates="notes")


class EvidenceReport(Base):
    __tablename__ = "evidence_reports"
    __table_args__ = (CheckConstraint("mode IN ('DEMO', 'REAL')", name="ck_evidence_reports_mode"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    report_ref: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    incident_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), ForeignKey("incidents.id"), nullable=True)
    generated_by: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id"), nullable=False)
    mode: Mapped[str] = mapped_column(String(16), nullable=False, default="REAL")
    template_version: Mapped[str] = mapped_column(String(32), default="rpt-v1", nullable=False)
    pdf_object_key: Mapped[str] = mapped_column(Text, nullable=False)
    pdf_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    manifest_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    verified_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class ReportEvidence(Base):
    __tablename__ = "report_evidence"

    report_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("evidence_reports.id", ondelete="CASCADE"), primary_key=True)
    evidence_record_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("evidence_records.id"), primary_key=True)
    snapshot_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), ForeignKey("content_snapshots.id"), nullable=True)
    position: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class EvidenceShareLink(Base):
    __tablename__ = "evidence_share_links"
    __table_args__ = (
        CheckConstraint("scope IN ('READ_METADATA', 'READ_WITH_FILES')", name="ck_share_link_scope"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    evidence_record_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("evidence_records.id", ondelete="CASCADE"), nullable=False, index=True
    )
    created_by: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id"), nullable=False)
    token_hash: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    scope: Mapped[str] = mapped_column(String(32), nullable=False, default="READ_METADATA")
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    access_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    last_accessed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class IncidentTimelineEvent(Base):
    __tablename__ = "incident_timeline_events"
    __table_args__ = (
        CheckConstraint("origin IN ('AI_SUGGESTED', 'HUMAN_ADDED')", name="ck_timeline_origin"),
        CheckConstraint(
            "review_status IN ('PENDING_REVIEW', 'APPROVED', 'EDITED', 'REJECTED')",
            name="ck_timeline_review_status",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    evidence_record_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("evidence_records.id", ondelete="CASCADE"), nullable=False, index=True
    )
    incident_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("incidents.id", ondelete="SET NULL"), nullable=True, index=True
    )
    sequence_no: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    event_date_or_time: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    is_time_uncertain: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    origin: Mapped[str] = mapped_column(String(32), nullable=False, default="AI_SUGGESTED")
    ai_original_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    ai_pattern_flags_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    ai_confidence: Mapped[Optional[float]] = mapped_column(Numeric(4, 3), nullable=True)
    ai_uncertainty_note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    human_approved_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    human_approved_time: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    review_status: Mapped[str] = mapped_column(String(32), nullable=False, default="PENDING_REVIEW")
    reviewed_by: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True)
    reviewed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

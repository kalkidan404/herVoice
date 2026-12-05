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
    LargeBinary,
    String,
    Text,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Incident(Base):
    __tablename__ = "incidents"
    __table_args__ = (
        CheckConstraint("mode IN ('DEMO', 'REAL')", name="ck_incidents_mode"),
        CheckConstraint(
            "status IN ('RECEIVED', 'TRIAGE', 'IN_REVIEW', 'INFO_REQUESTED', 'CLOSED', 'DELETION_PENDING', 'DELETED')",
            name="ck_incidents_status",
        ),
        Index("ix_incidents_status_created", "status", "created_at"),
        Index("ix_incidents_assigned_status", "assigned_to", "status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    public_ref: Mapped[str] = mapped_column(String(24), unique=True, nullable=False, index=True)
    mode: Mapped[str] = mapped_column(String(16), nullable=False, default="REAL")
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="RECEIVED")
    incident_type: Mapped[str] = mapped_column(String(80), nullable=False)
    description_enc: Mapped[Optional[bytes]] = mapped_column(LargeBinary, nullable=True)
    reporter_is_target: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    consent_contact: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    consent_evidence_review: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    consent_disclosure: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    contact_name_enc: Mapped[Optional[bytes]] = mapped_column(LargeBinary, nullable=True)
    contact_value_enc: Mapped[Optional[bytes]] = mapped_column(LargeBinary, nullable=True)
    tracking_secret_hash: Mapped[str] = mapped_column(Text, nullable=False)
    assigned_to: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)
    retention_due_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    deleted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    files: Mapped[list["IncidentFile"]] = relationship(back_populates="incident", cascade="all, delete-orphan")
    links: Mapped[list["IncidentLink"]] = relationship(back_populates="incident", cascade="all, delete-orphan")


class IncidentLink(Base):
    __tablename__ = "incident_links"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    incident_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("incidents.id", ondelete="CASCADE"), nullable=False, index=True)
    url: Mapped[str] = mapped_column(Text, nullable=False)
    platform: Mapped[str] = mapped_column(String(64), nullable=False)
    link_role: Mapped[str] = mapped_column(String(32), default="content", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    incident: Mapped["Incident"] = relationship(back_populates="links")


class IncidentFile(Base):
    __tablename__ = "incident_files"
    __table_args__ = (
        CheckConstraint("size_bytes >= 0", name="ck_incident_files_size"),
        CheckConstraint("scan_status IN ('QUARANTINED', 'CLEAN', 'INFECTED', 'SCAN_ERROR')", name="ck_incident_files_scan"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    incident_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), ForeignKey("incidents.id", ondelete="CASCADE"), nullable=True, index=True)
    public_ref_pending: Mapped[Optional[str]] = mapped_column(String(24), nullable=True, index=True)
    object_key: Mapped[str] = mapped_column(Text, nullable=False)
    derivative_object_key: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    original_name_enc: Mapped[Optional[bytes]] = mapped_column(LargeBinary, nullable=True)
    media_type_detected: Mapped[str] = mapped_column(String(120), nullable=False)
    size_bytes: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    scan_status: Mapped[str] = mapped_column(String(32), default="QUARANTINED", nullable=False)
    processing_status: Mapped[str] = mapped_column(String(32), default="PENDING", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    purged_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    incident: Mapped[Optional["Incident"]] = relationship(back_populates="files")


class IncidentStatusHistory(Base):
    __tablename__ = "incident_status_history"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    incident_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("incidents.id", ondelete="CASCADE"), nullable=False, index=True)
    from_status: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    to_status: Mapped[str] = mapped_column(String(32), nullable=False)
    changed_by: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True)
    reason_code: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class DeletionRequest(Base):
    __tablename__ = "deletion_requests"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    incident_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("incidents.id", ondelete="CASCADE"), nullable=False, index=True)
    request_token_hash: Mapped[str] = mapped_column(String(128), nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="PENDING", nullable=False)
    requested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    reviewed_by: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    decision_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

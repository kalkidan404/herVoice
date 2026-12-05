from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class EvidenceExtractionJob(Base):
    __tablename__ = "evidence_extraction_jobs"
    __table_args__ = (
        CheckConstraint(
            "source_kind IN ('INSTANT_SCREENSHOT', 'RECORDING_FRAME')",
            name="ck_extraction_job_source_kind",
        ),
        CheckConstraint(
            "status IN ('PENDING', 'PROCESSING', 'COMPLETED', 'PARTIALLY_COMPLETED', 'FAILED')",
            name="ck_extraction_job_status",
        ),
        Index("ix_extraction_jobs_evidence_status", "evidence_record_id", "status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    evidence_record_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("evidence_records.id", ondelete="CASCADE"), nullable=False, index=True
    )
    evidence_file_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("evidence_files.id", ondelete="SET NULL"), nullable=True
    )
    frame_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("extracted_frames.id", ondelete="SET NULL"), nullable=True
    )
    recording_session_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("recording_sessions.id", ondelete="SET NULL"), nullable=True
    )
    incident_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("incidents.id", ondelete="SET NULL"), nullable=True, index=True
    )
    source_kind: Mapped[str] = mapped_column(String(32), nullable=False, default="INSTANT_SCREENSHOT")
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="PENDING")
    ocr_engine: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    extraction_method: Mapped[str] = mapped_column(String(64), nullable=False, default="ocr_structured_v1")
    raw_ocr_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    ocr_blocks_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    overall_confidence: Mapped[Optional[float]] = mapped_column(Numeric(4, 3), nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    attempt_count: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    source_metadata: Mapped[list["ExtractedSourceMetadata"]] = relationship(
        back_populates="extraction_job", cascade="all, delete-orphan"
    )
    accounts: Mapped[list["ExtractedAccount"]] = relationship(
        back_populates="extraction_job", cascade="all, delete-orphan"
    )
    participants: Mapped[list["ExtractedParticipant"]] = relationship(
        back_populates="extraction_job", cascade="all, delete-orphan"
    )
    messages: Mapped[list["ExtractedMessage"]] = relationship(
        back_populates="extraction_job", cascade="all, delete-orphan"
    )


class ExtractedSourceMetadata(Base):
    __tablename__ = "extracted_source_metadata"
    __table_args__ = (
        CheckConstraint(
            "verification_status IN ('UNVERIFIED', 'VERIFIED', 'CORRECTED', 'DISPUTED')",
            name="ck_extracted_source_verification",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    extraction_job_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("evidence_extraction_jobs.id", ondelete="CASCADE"), nullable=False, index=True
    )
    evidence_record_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("evidence_records.id", ondelete="CASCADE"), nullable=False, index=True
    )
    evidence_file_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("evidence_files.id", ondelete="SET NULL"), nullable=True
    )
    frame_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("extracted_frames.id", ondelete="SET NULL"), nullable=True
    )
    incident_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("incidents.id", ondelete="SET NULL"), nullable=True
    )
    platform_name: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    visible_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    conversation_or_post_ref: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    capture_timestamp_raw: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    exact_visible_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    bbox_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    extraction_method: Mapped[str] = mapped_column(String(64), nullable=False, default="ocr_structured_v1")
    confidence: Mapped[Optional[float]] = mapped_column(Numeric(4, 3), nullable=True)
    verification_status: Mapped[str] = mapped_column(String(32), nullable=False, default="UNVERIFIED")
    corrected_platform_name: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    corrected_visible_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    corrected_by: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True)
    corrected_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    verified_by: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True)
    verified_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    extracted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    extraction_job: Mapped["EvidenceExtractionJob"] = relationship(back_populates="source_metadata")


class ExtractedAccount(Base):
    __tablename__ = "extracted_accounts"
    __table_args__ = (
        CheckConstraint(
            "participant_role IN ('SENDER', 'RECIPIENT', 'PARTICIPANT', 'MENTIONED', 'UNKNOWN')",
            name="ck_extracted_account_role",
        ),
        CheckConstraint(
            "verification_status IN ('UNVERIFIED', 'VERIFIED', 'CORRECTED', 'DISPUTED')",
            name="ck_extracted_account_verification",
        ),
        Index("ix_extracted_accounts_ev_dedup", "evidence_record_id", "dedup_key"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    extraction_job_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("evidence_extraction_jobs.id", ondelete="CASCADE"), nullable=False, index=True
    )
    evidence_record_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("evidence_records.id", ondelete="CASCADE"), nullable=False, index=True
    )
    evidence_file_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("evidence_files.id", ondelete="SET NULL"), nullable=True
    )
    frame_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("extracted_frames.id", ondelete="SET NULL"), nullable=True
    )
    incident_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("incidents.id", ondelete="SET NULL"), nullable=True
    )
    dedup_key: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    possible_duplicate_of_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("extracted_accounts.id", ondelete="SET NULL"), nullable=True
    )
    display_name: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    username_or_handle: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    profile_name: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    visible_account_id: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    profile_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    bio_or_description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    profile_image_ref: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    participant_role: Mapped[str] = mapped_column(String(32), nullable=False, default="PARTICIPANT")
    exact_visible_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    bbox_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    extraction_method: Mapped[str] = mapped_column(String(64), nullable=False, default="ocr_structured_v1")
    confidence: Mapped[Optional[float]] = mapped_column(Numeric(4, 3), nullable=True)
    verification_status: Mapped[str] = mapped_column(String(32), nullable=False, default="UNVERIFIED")
    corrected_display_name: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    corrected_username_or_handle: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    corrected_participant_role: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    corrected_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    corrected_by: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True)
    corrected_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    verified_by: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True)
    verified_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    extracted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    extraction_job: Mapped["EvidenceExtractionJob"] = relationship(back_populates="accounts")


class ExtractedParticipant(Base):
    __tablename__ = "extracted_participants"
    __table_args__ = (
        CheckConstraint(
            "role IN ('SENDER', 'RECIPIENT', 'PARTICIPANT')",
            name="ck_extracted_participant_role",
        ),
        CheckConstraint(
            "verification_status IN ('UNVERIFIED', 'VERIFIED', 'CORRECTED', 'DISPUTED')",
            name="ck_extracted_participant_verification",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    extraction_job_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("evidence_extraction_jobs.id", ondelete="CASCADE"), nullable=False, index=True
    )
    evidence_record_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("evidence_records.id", ondelete="CASCADE"), nullable=False, index=True
    )
    evidence_file_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("evidence_files.id", ondelete="SET NULL"), nullable=True
    )
    frame_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("extracted_frames.id", ondelete="SET NULL"), nullable=True
    )
    incident_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("incidents.id", ondelete="SET NULL"), nullable=True
    )
    account_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("extracted_accounts.id", ondelete="SET NULL"), nullable=True
    )
    participant_label: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    role: Mapped[str] = mapped_column(String(32), nullable=False, default="PARTICIPANT")
    exact_visible_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    bbox_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    extraction_method: Mapped[str] = mapped_column(String(64), nullable=False, default="ocr_structured_v1")
    confidence: Mapped[Optional[float]] = mapped_column(Numeric(4, 3), nullable=True)
    verification_status: Mapped[str] = mapped_column(String(32), nullable=False, default="UNVERIFIED")
    corrected_role: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    corrected_label: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    corrected_by: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True)
    corrected_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    verified_by: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True)
    verified_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    extracted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    extraction_job: Mapped["EvidenceExtractionJob"] = relationship(back_populates="participants")


class ExtractedMessage(Base):
    __tablename__ = "extracted_messages"
    __table_args__ = (
        CheckConstraint(
            "verification_status IN ('UNVERIFIED', 'VERIFIED', 'CORRECTED', 'DISPUTED')",
            name="ck_extracted_message_verification",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    extraction_job_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("evidence_extraction_jobs.id", ondelete="CASCADE"), nullable=False, index=True
    )
    evidence_record_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("evidence_records.id", ondelete="CASCADE"), nullable=False, index=True
    )
    evidence_file_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("evidence_files.id", ondelete="SET NULL"), nullable=True
    )
    frame_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("extracted_frames.id", ondelete="SET NULL"), nullable=True
    )
    incident_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("incidents.id", ondelete="SET NULL"), nullable=True
    )
    sender_account_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("extracted_accounts.id", ondelete="SET NULL"), nullable=True
    )
    recipient_account_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("extracted_accounts.id", ondelete="SET NULL"), nullable=True
    )
    sender_label: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    recipient_label: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    sequence_no: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    message_content: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    visible_timestamp: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    platform_indicator: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    exact_visible_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    bbox_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    extraction_method: Mapped[str] = mapped_column(String(64), nullable=False, default="ocr_structured_v1")
    confidence: Mapped[Optional[float]] = mapped_column(Numeric(4, 3), nullable=True)
    verification_status: Mapped[str] = mapped_column(String(32), nullable=False, default="UNVERIFIED")
    corrected_sender_label: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    corrected_recipient_label: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    corrected_message_content: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    corrected_visible_timestamp: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    corrected_by: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True)
    corrected_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    verified_by: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True)
    verified_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    extracted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    extraction_job: Mapped["EvidenceExtractionJob"] = relationship(back_populates="messages")


class ExtractionCorrection(Base):
    __tablename__ = "extraction_corrections"
    __table_args__ = (
        CheckConstraint(
            "entity_type IN ('ACCOUNT', 'PARTICIPANT', 'MESSAGE', 'SOURCE_METADATA')",
            name="ck_extraction_correction_entity_type",
        ),
        CheckConstraint(
            "verification_status IN ('VERIFIED', 'CORRECTED', 'DISPUTED')",
            name="ck_extraction_correction_status",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    evidence_record_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("evidence_records.id", ondelete="CASCADE"), nullable=False, index=True
    )
    entity_type: Mapped[str] = mapped_column(String(32), nullable=False)
    entity_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False, index=True)
    field_name: Mapped[str] = mapped_column(String(64), nullable=False)
    original_value: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    corrected_value: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    verification_status: Mapped[str] = mapped_column(String(32), nullable=False, default="CORRECTED")
    rationale: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    corrected_by: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True)
    corrected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

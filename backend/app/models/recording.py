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
    Integer,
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


class RecordingSession(Base):
    __tablename__ = "recording_sessions"
    __table_args__ = (
        CheckConstraint("mode IN ('DEMO', 'REAL')", name="ck_rec_sessions_mode"),
        CheckConstraint("duration_ms >= 0", name="ck_rec_sessions_duration"),
        CheckConstraint("total_bytes >= 0", name="ck_rec_sessions_bytes"),
        CheckConstraint(
            "status IN ('READY', 'REQUESTING_PERMISSION', 'RECORDING', 'PAUSED', 'UPLOADING', 'PROCESSING', 'COMPLETED', 'FAILED', 'CANCELLED')",
            name="ck_rec_sessions_status",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_ref: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    incident_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), ForeignKey("incidents.id"), nullable=True, index=True)
    evidence_record_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), ForeignKey("evidence_records.id"), nullable=True)
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    mode: Mapped[str] = mapped_column(String(16), default="REAL", nullable=False)
    capture_source_type: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="READY", nullable=False)
    upload_status: Mapped[str] = mapped_column(String(32), default="PENDING", nullable=False)
    processing_status: Mapped[str] = mapped_column(String(32), default="PENDING", nullable=False)
    authorization_confirmed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    duration_ms: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    mime_type: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    original_object_key: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    original_sha256: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    total_bytes: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    ended_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    chunks: Mapped[list["RecordingChunk"]] = relationship(back_populates="session", cascade="all, delete-orphan")
    bookmarks: Mapped[list["RecordingBookmark"]] = relationship(back_populates="session", cascade="all, delete-orphan")
    frames: Mapped[list["ExtractedFrame"]] = relationship(back_populates="session", cascade="all, delete-orphan")
    transcript: Mapped[Optional["OcrTranscript"]] = relationship(back_populates="session", uselist=False, cascade="all, delete-orphan")


class RecordingChunk(Base):
    __tablename__ = "recording_chunks"
    __table_args__ = (
        UniqueConstraint("session_id", "sequence_no", name="uq_rec_chunk_seq"),
        CheckConstraint("sequence_no >= 0", name="ck_rec_chunk_seq"),
        CheckConstraint("size_bytes >= 0", name="ck_rec_chunk_size"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("recording_sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    sequence_no: Mapped[int] = mapped_column(Integer, nullable=False)
    object_key: Mapped[str] = mapped_column(Text, nullable=False)
    size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    idempotency_key: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    session: Mapped["RecordingSession"] = relationship(back_populates="chunks")


class RecordingBookmark(Base):
    __tablename__ = "recording_bookmarks"
    __table_args__ = (CheckConstraint("timestamp_ms >= 0", name="ck_rec_bookmark_ts"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("recording_sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    timestamp_ms: Mapped[int] = mapped_column(Integer, nullable=False)
    label: Mapped[str] = mapped_column(String(200), nullable=False)
    created_by: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    session: Mapped["RecordingSession"] = relationship(back_populates="bookmarks")


class ExtractedFrame(Base):
    __tablename__ = "extracted_frames"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("recording_sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    frame_seq: Mapped[int] = mapped_column(Integer, nullable=False)
    timestamp_ms: Mapped[int] = mapped_column(Integer, nullable=False)
    object_key: Mapped[str] = mapped_column(Text, nullable=False)
    sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    extraction_reason: Mapped[str] = mapped_column(String(32), default="INTERVAL", nullable=False)
    processing_status: Mapped[str] = mapped_column(String(32), default="EXTRACTED", nullable=False)
    extracted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    session: Mapped["RecordingSession"] = relationship(back_populates="frames")


class OcrTranscript(Base):
    __tablename__ = "ocr_transcripts"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("recording_sessions.id", ondelete="CASCADE"), unique=True, nullable=False)
    language_hint: Mapped[Optional[str]] = mapped_column(String(16), nullable=True)
    ocr_engine: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="COMPLETED", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    session: Mapped["RecordingSession"] = relationship(back_populates="transcript")
    entries: Mapped[list["TranscriptEntry"]] = relationship(back_populates="transcript", cascade="all, delete-orphan")


class TranscriptEntry(Base):
    __tablename__ = "transcript_entries"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    transcript_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("ocr_transcripts.id", ondelete="CASCADE"), nullable=False, index=True)
    frame_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), ForeignKey("extracted_frames.id"), nullable=True)
    sequence_no: Mapped[int] = mapped_column(Integer, nullable=False)
    timestamp_ms: Mapped[int] = mapped_column(Integer, nullable=False)
    sender_name: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    visible_timestamp: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    platform_indicator: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    raw_ocr_text: Mapped[str] = mapped_column(Text, nullable=False)
    reviewed_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    confidence: Mapped[Optional[float]] = mapped_column(Numeric(4, 3), nullable=True)
    is_uncertain: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    reviewed_by: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True)
    reviewed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    transcript: Mapped["OcrTranscript"] = relationship(back_populates="entries")

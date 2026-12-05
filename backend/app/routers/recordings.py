from __future__ import annotations

import hashlib
import secrets
import uuid
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, Response, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.pipeline import ClassificationPipeline, detect_language
from app.ai.taxonomy import AI_DISCLAIMER
from app.ai.types import ClassifyInput
from app.config import get_settings
from app.db import get_db
from app.evidence.integrity import compute_evidence_manifest
from app.jobs.queue import enqueue
from app.models.evidence import EvidenceFile, EvidenceRecord, EvidenceStatusHistory
from app.models.recording import (
    ExtractedFrame,
    OcrTranscript,
    RecordingBookmark,
    RecordingChunk,
    RecordingSession,
    TranscriptEntry,
)
from app.recording.pipeline import process_recording_session
from app.services import audit_service, auth_service
from app.services.storage_service import storage_service
from app.services.upload_service import validate_and_quarantine_bytes

router = APIRouter(prefix="/recordings", tags=["recordings"])


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class CreateRecordingSessionRequest(StrictModel):
    incident_id: Optional[uuid.UUID] = None
    authorization_confirmed: bool
    capture_source_type: Optional[str] = Field(default="unknown", max_length=32)
    mime_type: Optional[str] = Field(default="video/webm", max_length=120)
    mode: str = Field(default="REAL", pattern="^(DEMO|REAL)$")


class UpdateRecordingStateRequest(StrictModel):
    status: str = Field(
        pattern="^(READY|REQUESTING_PERMISSION|RECORDING|PAUSED|UPLOADING|PROCESSING|COMPLETED|FAILED|CANCELLED)$"
    )
    duration_ms: Optional[int] = Field(default=None, ge=0)
    capture_source_type: Optional[str] = Field(default=None, max_length=32)


class CreateBookmarkRequest(StrictModel):
    timestamp_ms: int = Field(ge=0)
    label: str = Field(min_length=1, max_length=200)


class EditTranscriptEntryRequest(StrictModel):
    reviewed_text: str = Field(min_length=0, max_length=2000)


class AnalyzeTranscriptRequest(StrictModel):
    entry_ids: list[uuid.UUID] = Field(min_length=1, max_length=32)


def _session_dict(s: RecordingSession) -> dict:
    return {
        "id": str(s.id),
        "session_ref": s.session_ref,
        "incident_id": str(s.incident_id) if s.incident_id else None,
        "evidence_record_id": str(s.evidence_record_id) if s.evidence_record_id else None,
        "user_id": str(s.user_id),
        "mode": s.mode,
        "capture_source_type": s.capture_source_type,
        "status": s.status,
        "upload_status": s.upload_status,
        "processing_status": s.processing_status,
        "authorization_confirmed": s.authorization_confirmed,
        "duration_ms": s.duration_ms,
        "mime_type": s.mime_type,
        "original_sha256": s.original_sha256,
        "total_bytes": s.total_bytes,
        "started_at": s.started_at.isoformat() if s.started_at else None,
        "ended_at": s.ended_at.isoformat() if s.ended_at else None,
        "created_at": s.created_at.isoformat(),
    }


@router.post("/sessions", status_code=status.HTTP_201_CREATED)
def create_recording_session(
    body: CreateRecordingSessionRequest,
    request: Request,
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("evidence.read")),
    db: Session = Depends(get_db),
):
    if not body.authorization_confirmed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Explicit user authorization confirmation is required before recording.",
        )
    sess = RecordingSession(
        session_ref=f"REC-{secrets.token_hex(4).upper()}",
        incident_id=body.incident_id,
        user_id=ctx.user.id,
        mode=body.mode,
        capture_source_type=body.capture_source_type,
        status="READY",
        authorization_confirmed=True,
        mime_type=body.mime_type,
    )
    db.add(sess)
    db.flush()
    audit_service.record(
        db,
        action="recording.session_created",
        object_type="recording_session",
        object_ref=sess.session_ref,
        actor_user_id=ctx.user.id,
        request_id=getattr(request.state, "request_id", "unknown"),
        metadata={"mode": sess.mode},
    )
    db.commit()
    return _session_dict(sess)


@router.get("/sessions")
def list_recording_sessions(
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("evidence.read")),
    db: Session = Depends(get_db),
):
    rows = db.scalars(select(RecordingSession).order_by(RecordingSession.created_at.desc())).all()
    return {"items": [_session_dict(s) for s in rows], "next_cursor": None}


@router.get("/sessions/{session_id}")
def get_recording_session(
    session_id: uuid.UUID,
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("evidence.read")),
    db: Session = Depends(get_db),
):
    sess = db.get(RecordingSession, session_id)
    if sess is None:
        raise HTTPException(status_code=404, detail="Recording session not found")
    data = _session_dict(sess)
    data["chunk_count"] = len(sess.chunks)
    data["frame_count"] = len(sess.frames)
    data["bookmarks"] = [
        {"id": str(b.id), "timestamp_ms": b.timestamp_ms, "label": b.label, "created_at": b.created_at.isoformat()}
        for b in sorted(sess.bookmarks, key=lambda x: x.timestamp_ms)
    ]
    return data


@router.patch("/sessions/{session_id}/state")
def update_recording_state(
    session_id: uuid.UUID,
    body: UpdateRecordingStateRequest,
    request: Request,
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("evidence.read")),
    db: Session = Depends(get_db),
):
    sess = db.get(RecordingSession, session_id)
    if sess is None:
        raise HTTPException(status_code=404, detail="Recording session not found")
    now = datetime.now(timezone.utc)
    if body.status == "RECORDING" and sess.started_at is None:
        sess.started_at = now
    if body.status in ("COMPLETED", "CANCELLED", "FAILED") and sess.ended_at is None:
        sess.ended_at = now
    sess.status = body.status
    if body.duration_ms is not None:
        sess.duration_ms = body.duration_ms
    if body.capture_source_type is not None:
        sess.capture_source_type = body.capture_source_type

    audit_service.record(
        db,
        action=f"recording.state_{body.status.lower()}",
        object_type="recording_session",
        object_ref=sess.session_ref,
        actor_user_id=ctx.user.id,
        request_id=getattr(request.state, "request_id", "unknown"),
        metadata={"status": body.status},
    )
    db.commit()
    return _session_dict(sess)


@router.post("/sessions/{session_id}/chunks", status_code=status.HTTP_201_CREATED)
async def upload_recording_chunk(
    session_id: uuid.UUID,
    request: Request,
    sequence_no: int = Query(ge=0),
    idempotency_key: Optional[str] = Header(default=None, alias="Idempotency-Key"),
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("evidence.read")),
    db: Session = Depends(get_db),
):
    sess = db.get(RecordingSession, session_id)
    if sess is None:
        raise HTTPException(status_code=404, detail="Recording session not found")

    existing = db.scalar(
        select(RecordingChunk).where(
            RecordingChunk.session_id == sess.id,
            RecordingChunk.sequence_no == sequence_no,
        )
    )
    if existing is not None:
        # Idempotent duplicate prevention
        return {
            "chunk_id": str(existing.id),
            "sequence_no": existing.sequence_no,
            "sha256": existing.sha256,
            "duplicate": True,
        }

    data = await request.body()
    if len(data) == 0:
        raise HTTPException(status_code=400, detail="Empty recording chunk")

    settings = get_settings()
    key = storage_service.generate_random_key(prefix=f"chunks/{sess.session_ref}", ext="bin")
    sha256 = storage_service.put_bytes(settings.s3_bucket_recordings, key, data)

    chunk = RecordingChunk(
        session_id=sess.id,
        sequence_no=sequence_no,
        object_key=key,
        size_bytes=len(data),
        sha256=sha256,
        idempotency_key=idempotency_key,
    )
    db.add(chunk)
    sess.upload_status = "UPLOADING"
    sess.total_bytes += len(data)
    db.commit()
    return {
        "chunk_id": str(chunk.id),
        "sequence_no": chunk.sequence_no,
        "sha256": sha256,
        "duplicate": False,
    }


@router.post("/sessions/{session_id}/finalize")
def finalize_recording(
    session_id: uuid.UUID,
    request: Request,
    process_sync: bool = Query(default=True),
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("evidence.read")),
    db: Session = Depends(get_db),
):
    sess = db.get(RecordingSession, session_id)
    if sess is None:
        raise HTTPException(status_code=404, detail="Recording session not found")

    chunks = db.scalars(
        select(RecordingChunk).where(RecordingChunk.session_id == sess.id).order_by(RecordingChunk.sequence_no.asc())
    ).all()
    if not chunks:
        raise HTTPException(status_code=400, detail="No recording chunks uploaded")

    settings = get_settings()
    assembled = bytearray()
    for c in chunks:
        part = storage_service.get_bytes(settings.s3_bucket_recordings, c.object_key)
        if part is None:
            raise HTTPException(status_code=500, detail="Missing chunk in storage")
        assembled.extend(part)

    raw_bytes = bytes(assembled)
    orig_sha = hashlib.sha256(raw_bytes).hexdigest()
    orig_key = f"recordings/{sess.session_ref}/original.webm"
    storage_service.put_bytes(settings.s3_bucket_recordings, orig_key, raw_bytes)

    sess.original_object_key = orig_key
    sess.original_sha256 = orig_sha
    sess.total_bytes = len(raw_bytes)
    sess.upload_status = "FINALIZED"
    sess.status = "PROCESSING"
    sess.ended_at = sess.ended_at or datetime.now(timezone.utc)

    # Link to EvidenceRecord if not already linked
    if sess.evidence_record_id is None:
        ev = EvidenceRecord(
            incident_id=sess.incident_id,
            evidence_ref=f"EV-{secrets.token_hex(4).upper()}",
            status="PENDING_REVIEW",
            created_by=ctx.user.id,
            mode=sess.mode,
        )
        db.add(ev)
        db.flush()
        db.add(
            EvidenceFile(
                evidence_record_id=ev.id,
                object_key=orig_key,
                file_role="ORIGINAL",
                media_type=sess.mime_type or "video/webm",
                size_bytes=len(raw_bytes),
                sha256=orig_sha,
                uploaded_by=ctx.user.id,
            )
        )
        existing_frames = db.scalars(
            select(ExtractedFrame).where(ExtractedFrame.session_id == sess.id).order_by(ExtractedFrame.frame_seq.asc())
        ).all()
        for ef in existing_frames:
            frame_bytes = storage_service.get_bytes(settings.s3_bucket_recordings, ef.object_key)
            db.add(
                EvidenceFile(
                    evidence_record_id=ev.id,
                    object_key=ef.object_key,
                    file_role="SCREENSHOT",
                    media_type="image/png",
                    size_bytes=len(frame_bytes) if frame_bytes is not None else 0,
                    sha256=ef.sha256,
                    uploaded_by=ctx.user.id,
                )
            )
        db.flush()
        _, manifest_hash = compute_evidence_manifest(db, ev)
        ev.manifest_sha256 = manifest_hash
        db.add(
            EvidenceStatusHistory(
                evidence_record_id=ev.id,
                from_status=None,
                to_status="PENDING_REVIEW",
                changed_by=ctx.user.id,
                reason_code="LIVE_RECORDING_FINALIZED",
            )
        )
        sess.evidence_record_id = ev.id

    audit_service.record(
        db,
        action="recording.finalized",
        object_type="recording_session",
        object_ref=sess.session_ref,
        actor_user_id=ctx.user.id,
        request_id=getattr(request.state, "request_id", "unknown"),
        metadata={"original_sha256": orig_sha, "total_bytes": len(raw_bytes)},
    )
    db.commit()

    if process_sync:
        process_recording_session(db, sess.id)
        db.refresh(sess)
    else:
        enqueue(db, job_type="process_recording", payload={"session_id": str(sess.id)})
        db.commit()

    return _session_dict(sess)


@router.get("/sessions/{session_id}/media")
def get_recording_media(
    session_id: uuid.UUID,
    request: Request,
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("evidence.read")),
    db: Session = Depends(get_db),
):
    sess = db.get(RecordingSession, session_id)
    if sess is None or not sess.original_object_key:
        raise HTTPException(status_code=404, detail="Recording media not found")
    settings = get_settings()
    data = storage_service.get_bytes(settings.s3_bucket_recordings, sess.original_object_key)
    if data is None:
        raise HTTPException(status_code=404, detail="Recording file missing from storage")
    audit_service.record(
        db,
        action="recording.media_accessed",
        object_type="recording_session",
        object_ref=sess.session_ref,
        actor_user_id=ctx.user.id,
        request_id=getattr(request.state, "request_id", "unknown"),
    )
    db.commit()
    return Response(content=data, media_type=sess.mime_type or "video/webm")


@router.post("/sessions/{session_id}/bookmarks", status_code=status.HTTP_201_CREATED)
def create_bookmark(
    session_id: uuid.UUID,
    body: CreateBookmarkRequest,
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("evidence.read")),
    db: Session = Depends(get_db),
):
    sess = db.get(RecordingSession, session_id)
    if sess is None:
        raise HTTPException(status_code=404, detail="Recording session not found")
    bm = RecordingBookmark(
        session_id=sess.id,
        timestamp_ms=body.timestamp_ms,
        label=body.label,
        created_by=ctx.user.id,
    )
    db.add(bm)
    db.commit()
    return {"id": str(bm.id), "timestamp_ms": bm.timestamp_ms, "label": bm.label}


@router.post("/sessions/{session_id}/frames", status_code=status.HTTP_201_CREATED)
async def upload_extracted_frame(
    session_id: uuid.UUID,
    request: Request,
    frame_seq: int = Query(ge=1),
    timestamp_ms: int = Query(ge=0),
    extraction_reason: str = Query(default="INTERVAL", pattern="^(INTERVAL|SCENE_CHANGE|BOOKMARK)$"),
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("evidence.read")),
    db: Session = Depends(get_db),
):
    sess = db.get(RecordingSession, session_id)
    if sess is None:
        raise HTTPException(status_code=404, detail="Recording session not found")

    existing = db.scalar(
        select(ExtractedFrame).where(
            ExtractedFrame.session_id == sess.id,
            ExtractedFrame.frame_seq == frame_seq,
        )
    )
    if existing is not None:
        return {
            "id": str(existing.id),
            "frame_seq": existing.frame_seq,
            "timestamp_ms": existing.timestamp_ms,
            "sha256": existing.sha256,
            "extraction_reason": existing.extraction_reason,
            "processing_status": existing.processing_status,
            "extracted_at": existing.extracted_at.isoformat(),
            "duplicate": True,
        }

    data = await request.body()
    try:
        mime, sha256 = validate_and_quarantine_bytes(data)
    except ValueError as exc:
        raise HTTPException(status_code=415, detail=str(exc))

    if mime not in ("image/png", "image/jpeg", "image/webp"):
        raise HTTPException(status_code=415, detail="Extracted frame must be an image (PNG, JPEG, or WebP)")

    settings = get_settings()
    ext = "png" if mime == "image/png" else ("webp" if mime == "image/webp" else "jpg")
    fkey = storage_service.generate_random_key(prefix=f"frames/{sess.session_ref}", ext=ext)
    storage_service.put_bytes(settings.s3_bucket_recordings, fkey, data)

    ef = ExtractedFrame(
        session_id=sess.id,
        frame_seq=frame_seq,
        timestamp_ms=timestamp_ms,
        object_key=fkey,
        sha256=sha256,
        extraction_reason=extraction_reason,
        processing_status="EXTRACTED",
    )
    db.add(ef)
    db.flush()

    if sess.evidence_record_id is not None:
        ev = db.get(EvidenceRecord, sess.evidence_record_id)
        if ev is not None:
            db.add(
                EvidenceFile(
                    evidence_record_id=ev.id,
                    object_key=fkey,
                    file_role="SCREENSHOT",
                    media_type=mime,
                    size_bytes=len(data),
                    sha256=sha256,
                    uploaded_by=ctx.user.id,
                )
            )
            db.flush()
            _, manifest_hash = compute_evidence_manifest(db, ev)
            ev.manifest_sha256 = manifest_hash

    audit_service.record(
        db,
        action="recording.frame_uploaded",
        object_type="recording_session",
        object_ref=sess.session_ref,
        actor_user_id=ctx.user.id,
        request_id=getattr(request.state, "request_id", "unknown"),
        metadata={"frame_seq": frame_seq, "timestamp_ms": timestamp_ms, "reason": extraction_reason},
    )
    db.commit()
    return {
        "id": str(ef.id),
        "frame_seq": ef.frame_seq,
        "timestamp_ms": ef.timestamp_ms,
        "sha256": ef.sha256,
        "extraction_reason": ef.extraction_reason,
        "processing_status": ef.processing_status,
        "extracted_at": ef.extracted_at.isoformat(),
        "duplicate": False,
    }


@router.get("/sessions/{session_id}/frames")
def list_frames(
    session_id: uuid.UUID,
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("evidence.read")),
    db: Session = Depends(get_db),
):
    rows = db.scalars(
        select(ExtractedFrame).where(ExtractedFrame.session_id == session_id).order_by(ExtractedFrame.frame_seq.asc())
    ).all()
    return {
        "items": [
            {
                "id": str(f.id),
                "frame_seq": f.frame_seq,
                "timestamp_ms": f.timestamp_ms,
                "sha256": f.sha256,
                "extraction_reason": f.extraction_reason,
                "processing_status": f.processing_status,
                "extracted_at": f.extracted_at.isoformat(),
            }
            for f in rows
        ],
        "next_cursor": None,
    }


@router.get("/sessions/{session_id}/frames/{frame_id}/image")
def get_frame_image(
    session_id: uuid.UUID,
    frame_id: uuid.UUID,
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("evidence.read")),
    db: Session = Depends(get_db),
):
    f = db.get(ExtractedFrame, frame_id)
    if f is None or f.session_id != session_id:
        raise HTTPException(status_code=404, detail="Frame not found")
    settings = get_settings()
    data = storage_service.get_bytes(settings.s3_bucket_recordings, f.object_key)
    if data is None:
        raise HTTPException(status_code=404, detail="Frame image missing")
    return Response(content=data, media_type="image/png")


@router.get("/sessions/{session_id}/transcript")
def get_transcript(
    session_id: uuid.UUID,
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("evidence.read")),
    db: Session = Depends(get_db),
):
    tr = db.scalar(select(OcrTranscript).where(OcrTranscript.session_id == session_id))
    if tr is None:
        return {"status": "PENDING", "ocr_engine": None, "entries": []}
    entries = db.scalars(
        select(TranscriptEntry).where(TranscriptEntry.transcript_id == tr.id).order_by(TranscriptEntry.sequence_no.asc())
    ).all()
    return {
        "id": str(tr.id),
        "status": tr.status,
        "ocr_engine": tr.ocr_engine,
        "label": "OCR-extracted content — derivative of original recording",
        "entries": [
            {
                "id": str(e.id),
                "frame_id": str(e.frame_id) if e.frame_id else None,
                "sequence_no": e.sequence_no,
                "timestamp_ms": e.timestamp_ms,
                "sender_name": e.sender_name,
                "visible_timestamp": e.visible_timestamp,
                "platform_indicator": e.platform_indicator,
                "raw_ocr_text": e.raw_ocr_text,
                "reviewed_text": e.reviewed_text,
                "confidence": float(e.confidence) if e.confidence is not None else None,
                "is_uncertain": e.is_uncertain,
            }
            for e in entries
        ],
    }


@router.patch("/sessions/{session_id}/transcript/entries/{entry_id}")
def update_transcript_entry(
    session_id: uuid.UUID,
    entry_id: uuid.UUID,
    body: EditTranscriptEntryRequest,
    request: Request,
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("review.manage")),
    db: Session = Depends(get_db),
):
    entry = db.get(TranscriptEntry, entry_id)
    if entry is None:
        raise HTTPException(status_code=404, detail="Transcript entry not found")
    entry.reviewed_text = body.reviewed_text
    entry.reviewed_by = ctx.user.id
    entry.reviewed_at = datetime.now(timezone.utc)
    audit_service.record(
        db,
        action="recording.transcript_reviewed",
        object_type="transcript_entry",
        object_ref=str(entry.id),
        actor_user_id=ctx.user.id,
        request_id=getattr(request.state, "request_id", "unknown"),
    )
    db.commit()
    return {"id": str(entry.id), "reviewed_text": entry.reviewed_text}


@router.post("/sessions/{session_id}/analyze")
def analyze_transcript(
    session_id: uuid.UUID,
    body: AnalyzeTranscriptRequest,
    request: Request,
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("classification.read")),
    db: Session = Depends(get_db),
):
    sess = db.get(RecordingSession, session_id)
    if sess is None:
        raise HTTPException(status_code=404, detail="Recording session not found")
    entries = db.scalars(select(TranscriptEntry).where(TranscriptEntry.id.in_(body.entry_ids))).all()
    if not entries:
        raise HTTPException(status_code=404, detail="No matching transcript entries")

    pipeline = ClassificationPipeline(llm_allowed_restricted=(sess.mode == "DEMO"))
    inputs = []
    for e in entries:
        txt = e.reviewed_text if e.reviewed_text is not None else e.raw_ocr_text
        inputs.append(
            ClassifyInput(
                content_item_id=e.id,
                snapshot_id=sess.id,
                text=txt,
                language_hint=detect_language(txt),
                platform=e.platform_indicator or "manual",
                is_demo=(sess.mode == "DEMO"),
            )
        )
    outputs = pipeline.classify(inputs)
    audit_service.record(
        db,
        action="recording.ai_analyzed",
        object_type="recording_session",
        object_ref=sess.session_ref,
        actor_user_id=ctx.user.id,
        request_id=getattr(request.state, "request_id", "unknown"),
        metadata={"entry_count": len(outputs)},
    )
    db.commit()
    entry_map = {e.id: e for e in entries}
    return {
        "disclaimer": AI_DISCLAIMER,
        "session_id": str(sess.id),
        "results": [
            {
                "entry_id": str(o.content_item_id),
                "frame_id": str(entry_map[o.content_item_id].frame_id) if entry_map[o.content_item_id].frame_id else None,
                "timestamp_ms": entry_map[o.content_item_id].timestamp_ms,
                "predicted_category": o.predicted_category,
                "confidence": o.confidence,
                "context_flags": o.context_flags,
                "indicators": [i.model_dump() for i in o.indicators],
                "explanation": o.explanation,
                "limitations": o.limitations,
                "disclaimer": AI_DISCLAIMER,
            }
            for o in outputs
        ],
    }

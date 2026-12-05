from __future__ import annotations

import uuid
from typing import Any, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.evidence import EvidenceFile, EvidenceRecord
from app.models.recording import (
    ExtractedFrame,
    OcrTranscript,
    RecordingBookmark,
    RecordingSession,
    TranscriptEntry,
)
from app.recording.extractor import extract_frames_from_video
from app.recording.ocr import (
    OcrEngine,
    TesseractOcrEngine,
    deduplicate_transcript_entries,
    get_default_ocr_engine,
    parse_ocr_lines,
)
from app.services import audit_service
from app.services.extraction_service import run_extraction_for_evidence
from app.services.storage_service import storage_service


def process_recording_session(
    db: Session,
    session_id: uuid.UUID,
    *,
    ocr_engine: Optional[OcrEngine] = None,
) -> dict[str, Any]:
    settings = get_settings()
    sess = db.get(RecordingSession, session_id)
    if sess is None:
        return {"status": "NOT_FOUND"}

    if not sess.original_object_key:
        sess.processing_status = "FAILED"
        sess.status = "FAILED"
        db.commit()
        return {"status": "FAILED", "reason": "NO_ORIGINAL_RECORDING"}

    video_bytes = storage_service.get_bytes(settings.s3_bucket_recordings, sess.original_object_key)
    if video_bytes is None:
        sess.processing_status = "FAILED"
        sess.status = "FAILED"
        db.commit()
        return {"status": "FAILED", "reason": "RECORDING_OBJECT_MISSING"}

    sess.processing_status = "EXTRACTING_FRAMES"
    db.commit()

    bookmarks = db.scalars(
        select(RecordingBookmark).where(RecordingBookmark.session_id == sess.id)
    ).all()
    bm_ts = [b.timestamp_ms for b in bookmarks]

    frame_records = db.scalars(
        select(ExtractedFrame).where(ExtractedFrame.session_id == sess.id).order_by(ExtractedFrame.frame_seq.asc())
    ).all()
    notes: list[str] = []

    if not frame_records:
        extracted, notes = extract_frames_from_video(video_bytes, interval_seconds=3, bookmark_timestamps_ms=bm_ts)
        for f in extracted:
            fkey = storage_service.generate_random_key(prefix=f"frames/{sess.session_ref}", ext="png")
            storage_service.put_bytes(settings.s3_bucket_recordings, fkey, f.image_bytes)
            ef = ExtractedFrame(
                session_id=sess.id,
                frame_seq=f.frame_seq,
                timestamp_ms=f.timestamp_ms,
                object_key=fkey,
                sha256=f.sha256,
                extraction_reason=f.extraction_reason,
                processing_status="EXTRACTED",
            )
            db.add(ef)
            db.flush()
            frame_records.append(ef)
    else:
        notes.append(f"CLIENT_FRAMES_PRESERVED: {len(frame_records)} browser-captured screenshot(s) retained.")

    audit_service.record(
        db,
        action="recording.frames_extracted",
        object_type="recording_session",
        object_ref=sess.session_ref,
        actor_type="SYSTEM",
        metadata={"frame_count": len(frame_records), "notes": notes},
    )

    sess.processing_status = "RUNNING_OCR"
    db.commit()

    engine = ocr_engine or get_default_ocr_engine()
    engine_available = True
    if hasattr(engine, "is_available") and not engine.is_available():  # type: ignore[attr-defined]
        engine_available = False

    ev = db.get(EvidenceRecord, sess.evidence_record_id) if sess.evidence_record_id else None

    raw_entries = []
    for ef in frame_records:
        if not engine_available:
            continue
        img_bytes = storage_service.get_bytes(settings.s3_bucket_recordings, ef.object_key)
        if not img_bytes:
            continue
        raw_text, conf = engine.extract_text(img_bytes)
        lines = parse_ocr_lines(raw_text, conf)
        for line in lines:
            raw_entries.append((ef.timestamp_ms, str(ef.id), line))
        ef.processing_status = "OCR_COMPLETED"
        if ev is not None:
            ev_file = db.scalar(
                select(EvidenceFile).where(
                    EvidenceFile.evidence_record_id == ev.id,
                    EvidenceFile.object_key == ef.object_key,
                )
            )
            run_extraction_for_evidence(
                db,
                evidence_record=ev,
                evidence_file=ev_file,
                frame_id=ef.id,
                recording_session_id=sess.id,
                source_kind="RECORDING_FRAME",
                image_bytes=img_bytes,
                ocr_engine=engine,
                actor_user_id=sess.user_id,
            )

    deduped = deduplicate_transcript_entries(raw_entries)

    transcript = db.scalar(select(OcrTranscript).where(OcrTranscript.session_id == sess.id))
    if transcript is None:
        transcript = OcrTranscript(
            session_id=sess.id,
            ocr_engine=engine.name if engine_available else "unavailable",
            status="COMPLETED" if engine_available else "OCR_ENGINE_UNAVAILABLE",
        )
        db.add(transcript)
        db.flush()

    for seq_idx, (ts_ms, frame_id_str, line) in enumerate(deduped, start=1):
        db.add(
            TranscriptEntry(
                transcript_id=transcript.id,
                frame_id=uuid.UUID(frame_id_str) if frame_id_str else None,
                sequence_no=seq_idx,
                timestamp_ms=ts_ms,
                sender_name=line.sender_name,
                visible_timestamp=line.visible_timestamp,
                platform_indicator=line.platform_indicator,
                raw_ocr_text=line.raw_text,
                confidence=line.confidence,
                is_uncertain=line.is_uncertain,
            )
        )

    sess.processing_status = "COMPLETED"
    sess.status = "COMPLETED"
    audit_service.record(
        db,
        action="recording.ocr_completed",
        object_type="recording_session",
        object_ref=sess.session_ref,
        actor_type="SYSTEM",
        metadata={"entry_count": len(deduped), "engine_available": engine_available},
    )
    db.commit()
    return {
        "status": "COMPLETED",
        "frame_count": len(frame_records),
        "transcript_entries": len(deduped),
        "notes": notes,
    }


def handle_process_recording(db: Session, payload: dict[str, Any]) -> None:
    session_id = uuid.UUID(str(payload["session_id"]))
    process_recording_session(db, session_id)

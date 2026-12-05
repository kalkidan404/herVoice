from __future__ import annotations

import hashlib
import json
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, Response, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.pipeline import ClassificationPipeline
from app.ai.taxonomy import AI_DISCLAIMER, AI_LIMITATIONS_EXPLANATION
from app.ai.types import ClassifyInput
from app.config import get_settings
from app.db import get_db
from app.evidence.integrity import compute_evidence_manifest, verify_evidence_integrity
from app.models.evidence import (
    EvidenceFile,
    EvidenceRecord,
    EvidenceReport,
    EvidenceShareLink,
    EvidenceStatusHistory,
    IncidentTimelineEvent,
    ReportEvidence,
    Review,
    ReviewerNote,
)
from app.models.extraction import (
    EvidenceExtractionJob,
    ExtractedAccount,
    ExtractedMessage,
    ExtractedSourceMetadata,
    ExtractionCorrection,
)
from app.models.incidents import Incident
from app.models.osint import Classification, ContentItem, ContentSnapshot
from app.models.recording import ExtractedFrame, OcrTranscript, RecordingSession, TranscriptEntry
from app.security.crypto import encrypt_field, generate_token, hmac_digest
from app.services import audit_service, auth_service
from app.services.extraction_service import run_extraction_for_evidence, serialize_extraction_summary
from app.services.report_service import generate_report_pdf
from app.services.storage_service import storage_service
from app.services.upload_service import validate_and_quarantine_bytes

router = APIRouter(tags=["evidence"])


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ReviewDecisionRequest(StrictModel):
    decision: str = Field(pattern="^(RELEVANT_EVIDENCE|REJECTED|INCOMPLETE|SOURCE_UNAVAILABLE)$")
    rationale: str = Field(min_length=20, max_length=2000)
    attestation: bool = True
    attestation_text: str = Field(
        default="I have independently reviewed the original source material and take responsibility for this determination.",
        min_length=10,
    )
    reviewer_category: Optional[str] = None
    agrees_with_ai: Optional[bool] = None


class AddNoteRequest(StrictModel):
    assertion_type: str = Field(pattern="^(OBSERVATION|INFERENCE|ESTABLISHED_FACT|UNVERIFIED_CLAIM)$")
    body: str = Field(min_length=3, max_length=2000)
    basis: str = Field(default="", max_length=500)


class CreateReportRequest(StrictModel):
    evidence_refs: list[str] = Field(min_length=1, max_length=50)
    incident_id: Optional[uuid.UUID] = None


class CorrectAccountRequest(StrictModel):
    verification_status: str = Field(default="CORRECTED", pattern="^(VERIFIED|CORRECTED|DISPUTED)$")
    corrected_display_name: Optional[str] = Field(default=None, max_length=200)
    corrected_username_or_handle: Optional[str] = Field(default=None, max_length=200)
    corrected_participant_role: Optional[str] = Field(default=None, pattern="^(SENDER|RECIPIENT|PARTICIPANT|MENTIONED|UNKNOWN)$")
    corrected_notes: Optional[str] = Field(default=None, max_length=1000)
    rationale: Optional[str] = Field(default=None, max_length=500)


class CorrectMessageRequest(StrictModel):
    verification_status: str = Field(default="CORRECTED", pattern="^(VERIFIED|CORRECTED|DISPUTED)$")
    corrected_sender_label: Optional[str] = Field(default=None, max_length=200)
    corrected_recipient_label: Optional[str] = Field(default=None, max_length=200)
    corrected_message_content: Optional[str] = Field(default=None, max_length=4000)
    corrected_visible_timestamp: Optional[str] = Field(default=None, max_length=120)
    rationale: Optional[str] = Field(default=None, max_length=500)


class CorrectSourceRequest(StrictModel):
    verification_status: str = Field(default="CORRECTED", pattern="^(VERIFIED|CORRECTED|DISPUTED)$")
    corrected_platform_name: Optional[str] = Field(default=None, max_length=64)
    corrected_visible_url: Optional[str] = Field(default=None, max_length=1000)
    rationale: Optional[str] = Field(default=None, max_length=500)


class CreateShareLinkRequest(StrictModel):
    scope: str = Field(default="READ_METADATA", pattern="^(READ_METADATA|READ_WITH_FILES)$")
    expires_in_minutes: int = Field(default=60, ge=5, le=10080)


class AddTimelineEventRequest(StrictModel):
    event_date_or_time: Optional[str] = Field(default=None, max_length=120)
    summary: str = Field(min_length=3, max_length=2000)


class ReviewTimelineEventRequest(StrictModel):
    action: str = Field(pattern="^(APPROVE|EDIT|REJECT)$")
    human_approved_summary: Optional[str] = Field(default=None, max_length=2000)
    human_approved_time: Optional[str] = Field(default=None, max_length=120)


def _check_evidence_access(db: Session, ctx: auth_service.AuthContext, ev: EvidenceRecord) -> None:
    if ev.incident_id is None:
        return
    if "incident.read" not in ctx.permissions:
        raise HTTPException(status_code=403, detail="Case-level incident.read permission required")
    inc = db.get(Incident, ev.incident_id)
    if inc is not None and inc.assigned_to is not None:
        if "admin" not in ctx.roles and inc.assigned_to != ctx.user.id:
            raise HTTPException(status_code=403, detail="Access restricted to assigned case investigator or admin")


@router.get("/review/queue")
def review_queue(
    status_filter: Optional[str] = None,
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("review.manage")),
    db: Session = Depends(get_db),
):
    stmt = select(EvidenceRecord).order_by(EvidenceRecord.created_at.desc())
    if status_filter:
        stmt = stmt.where(EvidenceRecord.status == status_filter)
    rows = db.scalars(stmt).all()
    return {
        "items": [
            {
                "id": str(ev.id),
                "evidence_ref": ev.evidence_ref,
                "status": ev.status,
                "mode": ev.mode,
                "claimed_by": str(ev.claimed_by) if ev.claimed_by else None,
                "created_at": ev.created_at.isoformat(),
            }
            for ev in rows
        ],
        "next_cursor": None,
    }


@router.post("/review/{evidence_ref}/claim")
def claim_evidence(
    evidence_ref: str,
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("review.manage")),
    db: Session = Depends(get_db),
):
    ev = db.scalar(select(EvidenceRecord).where(EvidenceRecord.evidence_ref == evidence_ref))
    if ev is None:
        raise HTTPException(status_code=404, detail="Evidence not found")
    if ev.status in ("RELEVANT_EVIDENCE", "REJECTED"):
        raise HTTPException(status_code=400, detail="Terminal evidence record cannot be claimed")
    old = ev.status
    ev.status = "UNDER_REVIEW"
    ev.claimed_by = ctx.user.id
    ev.claimed_at = datetime.now(timezone.utc)
    db.add(
        EvidenceStatusHistory(
            evidence_record_id=ev.id,
            from_status=old,
            to_status="UNDER_REVIEW",
            changed_by=ctx.user.id,
            reason_code="REVIEW_CLAIMED",
        )
    )
    db.commit()
    return {"evidence_ref": ev.evidence_ref, "status": ev.status}


@router.post("/review/{evidence_ref}/release")
def release_evidence(
    evidence_ref: str,
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("review.manage")),
    db: Session = Depends(get_db),
):
    ev = db.scalar(select(EvidenceRecord).where(EvidenceRecord.evidence_ref == evidence_ref))
    if ev is None:
        raise HTTPException(status_code=404, detail="Evidence not found")
    old = ev.status
    ev.status = "PENDING_REVIEW"
    ev.claimed_by = None
    ev.claimed_at = None
    db.add(
        EvidenceStatusHistory(
            evidence_record_id=ev.id,
            from_status=old,
            to_status="PENDING_REVIEW",
            changed_by=ctx.user.id,
            reason_code="REVIEW_RELEASED",
        )
    )
    db.commit()
    return {"evidence_ref": ev.evidence_ref, "status": ev.status}


@router.post("/review/{evidence_ref}/decision")
def submit_decision(
    evidence_ref: str,
    body: ReviewDecisionRequest,
    request: Request,
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("review.manage")),
    db: Session = Depends(get_db),
):
    if not body.attestation:
        raise HTTPException(status_code=400, detail="Human attestation is required")
    ev = db.scalar(select(EvidenceRecord).where(EvidenceRecord.evidence_ref == evidence_ref))
    if ev is None:
        raise HTTPException(status_code=404, detail="Evidence not found")
    if ev.status in ("RELEVANT_EVIDENCE", "REJECTED"):
        raise HTTPException(status_code=400, detail="Evidence already in terminal state")

    old = ev.status
    ev.status = body.decision
    rev = Review(
        evidence_record_id=ev.id,
        reviewer_id=ctx.user.id,
        decision=body.decision,
        rationale=body.rationale,
        attestation_text=body.attestation_text,
        agrees_with_ai=body.agrees_with_ai,
        reviewer_category=body.reviewer_category,
        mode=ev.mode,
    )
    db.add(rev)
    db.flush()
    db.add(
        EvidenceStatusHistory(
            evidence_record_id=ev.id,
            from_status=old,
            to_status=body.decision,
            review_id=rev.id,
            changed_by=ctx.user.id,
            reason_code="HUMAN_REVIEW_DECISION",
        )
    )
    audit_service.record(
        db,
        action="evidence.review_decision",
        object_type="evidence_record",
        object_ref=ev.evidence_ref,
        actor_user_id=ctx.user.id,
        request_id=getattr(request.state, "request_id", "unknown"),
        metadata={"decision": body.decision},
    )
    db.commit()
    return {"evidence_ref": ev.evidence_ref, "status": ev.status, "review_id": str(rev.id)}


@router.post("/review/{evidence_ref}/notes", status_code=status.HTTP_201_CREATED)
def add_note(
    evidence_ref: str,
    body: AddNoteRequest,
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("review.manage")),
    db: Session = Depends(get_db),
):
    ev = db.scalar(select(EvidenceRecord).where(EvidenceRecord.evidence_ref == evidence_ref))
    if ev is None:
        raise HTTPException(status_code=404, detail="Evidence not found")
    rev = db.scalar(
        select(Review).where(Review.evidence_record_id == ev.id).order_by(Review.reviewed_at.desc())
    )
    if rev is None:
        rev = Review(
            evidence_record_id=ev.id,
            reviewer_id=ctx.user.id,
            decision=ev.status,
            rationale="Initial investigation note",
            attestation_text="Investigator note attached during review.",
            mode=ev.mode,
        )
        db.add(rev)
        db.flush()
    note = ReviewerNote(
        review_id=rev.id,
        author_id=ctx.user.id,
        assertion_type=body.assertion_type,
        body_enc=encrypt_field(body.body) or b"",
        basis=body.basis,
    )
    db.add(note)
    db.commit()
    return {"id": str(note.id), "assertion_type": note.assertion_type}


@router.post("/evidence/screenshots", status_code=status.HTTP_201_CREATED)
async def create_instant_screenshot_evidence(
    request: Request,
    incident_id: Optional[uuid.UUID] = Query(default=None),
    captured_at: Optional[str] = Query(default=None),
    source_type: Optional[str] = Query(default="screen_capture"),
    language_hint: Optional[str] = Query(default=None),
    idempotency_key: Optional[str] = Header(default=None, alias="Idempotency-Key"),
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("evidence.read")),
    db: Session = Depends(get_db),
):
    data = await request.body()
    try:
        mime, sha256 = validate_and_quarantine_bytes(data)
    except ValueError as exc:
        raise HTTPException(status_code=415, detail=str(exc))

    if mime not in ("image/png", "image/jpeg", "image/webp"):
        raise HTTPException(status_code=415, detail="Screenshot must be a PNG, JPEG, or WebP image")

    # Prevent duplicate creation if same sha256 + idempotency key or same user+sha256 already exists
    if idempotency_key:
        existing_file = db.scalar(
            select(EvidenceFile)
            .where(EvidenceFile.sha256 == sha256, EvidenceFile.uploaded_by == ctx.user.id)
            .order_by(EvidenceFile.created_at.desc())
        )
        if existing_file is not None:
            existing_ev = db.get(EvidenceRecord, existing_file.evidence_record_id)
            if existing_ev is not None:
                return {
                    "id": str(existing_ev.id),
                    "evidence_ref": existing_ev.evidence_ref,
                    "file_id": str(existing_file.id),
                    "sha256": existing_file.sha256,
                    "manifest_sha256": existing_ev.manifest_sha256,
                    "status": existing_ev.status,
                    "duplicate": True,
                }

    if incident_id is not None and db.get(Incident, incident_id) is None:
        raise HTTPException(status_code=404, detail="Associated incident not found")

    settings = get_settings()
    ev_ref = f"EV-{secrets.token_hex(4).upper()}"
    ev = EvidenceRecord(
        incident_id=incident_id,
        evidence_ref=ev_ref,
        status="PENDING_REVIEW",
        created_by=ctx.user.id,
        mode="REAL",
    )
    db.add(ev)
    db.flush()

    ext = "png" if mime == "image/png" else ("webp" if mime == "image/webp" else "jpg")
    key = storage_service.generate_random_key(prefix=f"screenshots/{ev_ref}", ext=ext)
    storage_service.put_bytes(settings.s3_bucket_evidence, key, data)

    ef = EvidenceFile(
        evidence_record_id=ev.id,
        object_key=key,
        file_role="ORIGINAL",
        media_type=mime,
        size_bytes=len(data),
        sha256=sha256,
        uploaded_by=ctx.user.id,
    )
    db.add(ef)
    db.flush()

    _, manifest_hash = compute_evidence_manifest(db, ev)
    ev.manifest_sha256 = manifest_hash
    db.add(
        EvidenceStatusHistory(
            evidence_record_id=ev.id,
            from_status=None,
            to_status="PENDING_REVIEW",
            changed_by=ctx.user.id,
            reason_code="INSTANT_SCREENSHOT_CAPTURED",
        )
    )
    audit_service.record(
        db,
        action="evidence.screenshot_captured",
        object_type="evidence_record",
        object_ref=ev_ref,
        actor_user_id=ctx.user.id,
        request_id=getattr(request.state, "request_id", "unknown"),
        metadata={
            "sha256": sha256,
            "source_type": source_type or "screen_capture",
            "captured_at": captured_at,
        },
    )

    extraction_summary: dict = {"status": "PENDING", "job_id": None}
    try:
        job = run_extraction_for_evidence(
            db,
            evidence_record=ev,
            evidence_file=ef,
            source_kind="INSTANT_SCREENSHOT",
            image_bytes=data,
            actor_user_id=ctx.user.id,
            language_hint=language_hint,
        )
        extraction_summary = {
            "job_id": str(job.id),
            "status": job.status,
            "ocr_engine": job.ocr_engine,
            "overall_confidence": float(job.overall_confidence) if job.overall_confidence is not None else None,
            "error_message": job.error_message,
        }
    except Exception as exc:
        extraction_summary = {"job_id": None, "status": "FAILED", "error_message": str(exc)[:300]}

    db.commit()
    return {
        "id": str(ev.id),
        "evidence_ref": ev.evidence_ref,
        "file_id": str(ef.id),
        "sha256": sha256,
        "manifest_sha256": manifest_hash,
        "status": ev.status,
        "created_at": ev.created_at.isoformat(),
        "duplicate": False,
        "extraction": extraction_summary,
    }


@router.get("/evidence/vault")
def list_evidence_vault(
    q: Optional[str] = None,
    kind: Optional[str] = Query(default="ALL", pattern="^(ALL|SCREENSHOT|RECORDING)$"),
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("evidence.read")),
    db: Session = Depends(get_db),
):
    rows = db.scalars(select(EvidenceRecord).order_by(EvidenceRecord.created_at.desc())).all()
    items = []
    q_lower = q.strip().lower() if q else ""

    for ev in rows:
        inc = db.get(Incident, ev.incident_id) if ev.incident_id else None
        if inc is not None and inc.assigned_to is not None:
            if "admin" not in ctx.roles and inc.assigned_to != ctx.user.id:
                continue
        rec_sess = db.scalar(select(RecordingSession).where(RecordingSession.evidence_record_id == ev.id))
        is_recording = rec_sess is not None
        if kind == "RECORDING" and not is_recording:
            continue
        if kind == "SCREENSHOT" and is_recording:
            continue

        inc_ref = inc.public_ref if inc else None
        sess_ref = rec_sess.session_ref if rec_sess else None
        latest_job = db.scalar(
            select(EvidenceExtractionJob)
            .where(EvidenceExtractionJob.evidence_record_id == ev.id)
            .order_by(EvidenceExtractionJob.created_at.desc())
        )
        ev_accounts = db.scalars(
            select(ExtractedAccount).where(ExtractedAccount.evidence_record_id == ev.id)
        ).all()
        ev_messages = db.scalars(
            select(ExtractedMessage).where(ExtractedMessage.evidence_record_id == ev.id)
        ).all()
        ev_source = db.scalar(
            select(ExtractedSourceMetadata).where(ExtractedSourceMetadata.evidence_record_id == ev.id)
        )
        if q_lower:
            acc_text = " ".join(
                f"{a.corrected_display_name or a.display_name or ''} {a.corrected_username_or_handle or a.username_or_handle or ''}"
                for a in ev_accounts
            )
            plat_text = (ev_source.corrected_platform_name or ev_source.platform_name or "") if ev_source else ""
            hay = f"{ev.evidence_ref} {inc_ref or ''} {sess_ref or ''} {ev.status} {acc_text} {plat_text}".lower()
            if q_lower not in hay:
                continue

        items.append(
            {
                "id": str(ev.id),
                "evidence_ref": ev.evidence_ref,
                "kind": "RECORDING" if is_recording else "SCREENSHOT",
                "status": ev.status,
                "mode": ev.mode,
                "incident_id": str(ev.incident_id) if ev.incident_id else None,
                "incident_public_ref": inc_ref,
                "manifest_sha256": ev.manifest_sha256,
                "created_at": ev.created_at.isoformat(),
                "extraction_summary": {
                    "status": latest_job.status if latest_job else "PENDING",
                    "account_count": len(ev_accounts),
                    "message_count": len(ev_messages),
                    "platform_name": (
                        (ev_source.corrected_platform_name or ev_source.platform_name) if ev_source else None
                    ),
                    "accounts_preview": [
                        {
                            "display_name": a.corrected_display_name or a.display_name,
                            "username_or_handle": a.corrected_username_or_handle or a.username_or_handle,
                            "participant_role": a.corrected_participant_role or a.participant_role,
                            "verification_status": a.verification_status,
                        }
                        for a in ev_accounts[:4]
                    ],
                },
                "files": [
                    {
                        "id": str(f.id),
                        "file_role": f.file_role,
                        "media_type": f.media_type,
                        "size_bytes": f.size_bytes,
                        "sha256": f.sha256,
                        "created_at": f.created_at.isoformat(),
                    }
                    for f in ev.files
                ],
                "recording_session": (
                    {
                        "id": str(rec_sess.id),
                        "session_ref": rec_sess.session_ref,
                        "original_sha256": rec_sess.original_sha256,
                        "duration_ms": rec_sess.duration_ms,
                        "processing_status": rec_sess.processing_status,
                    }
                    if rec_sess
                    else None
                ),
            }
        )
    return {"items": items, "next_cursor": None}


@router.get("/evidence/{evidence_ref}")
def get_evidence_detail(
    evidence_ref: str,
    request: Request,
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("evidence.read")),
    db: Session = Depends(get_db),
):
    ev = db.scalar(select(EvidenceRecord).where(EvidenceRecord.evidence_ref == evidence_ref))
    if ev is None:
        raise HTTPException(status_code=404, detail="Evidence not found")
    _check_evidence_access(db, ctx, ev)
    audit_service.record(
        db,
        action="evidence.detail_retrieved",
        object_type="evidence_record",
        object_ref=ev.evidence_ref,
        actor_user_id=ctx.user.id,
        request_id=getattr(request.state, "request_id", "unknown"),
    )
    db.commit()
    ci = db.get(ContentItem, ev.content_item_id) if ev.content_item_id else None
    snap = db.get(ContentSnapshot, ev.snapshot_id) if ev.snapshot_id else None
    clf = (
        db.scalar(
            select(Classification).where(Classification.content_item_id == ci.id).order_by(Classification.created_at.desc())
        )
        if ci
        else None
    )
    rec_sess = db.scalar(select(RecordingSession).where(RecordingSession.evidence_record_id == ev.id))
    rec_frames = (
        db.scalars(
            select(ExtractedFrame)
            .where(ExtractedFrame.session_id == rec_sess.id)
            .order_by(ExtractedFrame.frame_seq.asc())
        ).all()
        if rec_sess
        else []
    )
    rec_tr = (
        db.scalar(select(OcrTranscript).where(OcrTranscript.session_id == rec_sess.id))
        if rec_sess
        else None
    )
    return {
        "id": str(ev.id),
        "evidence_ref": ev.evidence_ref,
        "incident_id": str(ev.incident_id) if ev.incident_id else None,
        "status": ev.status,
        "mode": ev.mode,
        "manifest_sha256": ev.manifest_sha256,
        "created_at": ev.created_at.isoformat(),
        "extraction": serialize_extraction_summary(db, ev),
        "recording_session": (
            {
                "id": str(rec_sess.id),
                "session_ref": rec_sess.session_ref,
                "status": rec_sess.status,
                "processing_status": rec_sess.processing_status,
                "original_sha256": rec_sess.original_sha256,
                "duration_ms": rec_sess.duration_ms,
                "capture_source_type": rec_sess.capture_source_type,
                "ocr_status": rec_tr.status if rec_tr else rec_sess.processing_status,
                "created_at": rec_sess.created_at.isoformat(),
            }
            if rec_sess
            else None
        ),
        "extracted_frames": [
            {
                "id": str(fr.id),
                "frame_seq": fr.frame_seq,
                "timestamp_ms": fr.timestamp_ms,
                "sha256": fr.sha256,
                "extraction_reason": fr.extraction_reason,
                "processing_status": fr.processing_status,
                "extracted_at": fr.extracted_at.isoformat(),
            }
            for fr in rec_frames
        ],
        "content_item": (
            {
                "id": str(ci.id),
                "platform": ci.platform,
                "canonical_url": ci.canonical_url,
                "text_content": ci.text_content,
                "source_mode": ci.source_mode,
                "public_account_id": str(ci.public_account_id) if ci.public_account_id else None,
            }
            if ci
            else None
        ),
        "snapshot": (
            {
                "id": str(snap.id),
                "canonical_sha256": snap.canonical_sha256,
                "snapshot_chain_hash": snap.snapshot_chain_hash,
                "captured_at": snap.captured_at.isoformat(),
            }
            if snap
            else None
        ),
        "classification": (
            {
                "id": str(clf.id),
                "category": clf.category,
                "model_score": float(clf.model_score),
                "context_flags": clf.context_flags,
                "indicators": clf.indicators,
                "explanation": clf.explanation,
                "limitations": clf.limitations,
                "models_agree": clf.models_agree,
                "disclaimer": AI_DISCLAIMER,
            }
            if clf
            else None
        ),
        "files": [
            {
                "id": str(f.id),
                "file_role": f.file_role,
                "media_type": f.media_type,
                "size_bytes": f.size_bytes,
                "sha256": f.sha256,
            }
            for f in ev.files
        ],
        "reviews": [
            {
                "id": str(r.id),
                "decision": r.decision,
                "rationale": r.rationale,
                "reviewed_at": r.reviewed_at.isoformat(),
            }
            for r in ev.reviews
        ],
    }


@router.get("/evidence/{evidence_ref}/integrity")
def get_integrity(
    evidence_ref: str,
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("evidence.read")),
    db: Session = Depends(get_db),
):
    ev = db.scalar(select(EvidenceRecord).where(EvidenceRecord.evidence_ref == evidence_ref))
    if ev is None:
        raise HTTPException(status_code=404, detail="Evidence not found")
    return verify_evidence_integrity(db, ev)


@router.post("/evidence/{evidence_ref}/integrity/verify")
def verify_integrity(
    evidence_ref: str,
    request: Request,
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("evidence.read")),
    db: Session = Depends(get_db),
):
    ev = db.scalar(select(EvidenceRecord).where(EvidenceRecord.evidence_ref == evidence_ref))
    if ev is None:
        raise HTTPException(status_code=404, detail="Evidence not found")
    res = verify_evidence_integrity(db, ev)
    audit_service.record(
        db,
        action="evidence.integrity_verified",
        object_type="evidence_record",
        object_ref=ev.evidence_ref,
        actor_user_id=ctx.user.id,
        request_id=getattr(request.state, "request_id", "unknown"),
        metadata={"status": res["status"]},
    )
    db.commit()
    return res


@router.post("/evidence/{evidence_ref}/files", status_code=status.HTTP_201_CREATED)
async def attach_evidence_file(
    evidence_ref: str,
    request: Request,
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("evidence.read")),
    db: Session = Depends(get_db),
):
    ev = db.scalar(select(EvidenceRecord).where(EvidenceRecord.evidence_ref == evidence_ref))
    if ev is None:
        raise HTTPException(status_code=404, detail="Evidence not found")
    data = await request.body()
    try:
        mime, sha256 = validate_and_quarantine_bytes(data)
    except ValueError as exc:
        raise HTTPException(status_code=415, detail=str(exc))

    settings = get_settings()
    key = storage_service.generate_random_key(prefix=f"evidence/{ev.evidence_ref}")
    storage_service.put_bytes(settings.s3_bucket_evidence, key, data)
    ef = EvidenceFile(
        evidence_record_id=ev.id,
        object_key=key,
        file_role="SCREENSHOT",
        media_type=mime,
        size_bytes=len(data),
        sha256=sha256,
        uploaded_by=ctx.user.id,
    )
    db.add(ef)
    db.flush()
    _, manifest_hash = compute_evidence_manifest(db, ev)
    ev.manifest_sha256 = manifest_hash
    db.commit()
    return {"id": str(ef.id), "sha256": sha256, "manifest_sha256": manifest_hash}


@router.get("/evidence/{evidence_ref}/files/{file_id}")
def get_evidence_file(
    evidence_ref: str,
    file_id: uuid.UUID,
    request: Request,
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("evidence.read")),
    db: Session = Depends(get_db),
):
    ev = db.scalar(select(EvidenceRecord).where(EvidenceRecord.evidence_ref == evidence_ref))
    if ev is None:
        raise HTTPException(status_code=404, detail="Evidence not found")
    ef = db.get(EvidenceFile, file_id)
    if ef is None or ef.evidence_record_id != ev.id or ef.purged_at is not None:
        raise HTTPException(status_code=404, detail="Evidence file not found")
    settings = get_settings()
    bucket = (
        settings.s3_bucket_recordings
        if (ef.object_key.startswith("recordings/") or ef.object_key.startswith("frames/"))
        else settings.s3_bucket_evidence
    )
    data = storage_service.get_bytes(bucket, ef.object_key)
    if data is None:
        raise HTTPException(status_code=404, detail="Evidence file missing from storage")
    audit_service.record(
        db,
        action="evidence.file_retrieved",
        object_type="evidence_record",
        object_ref=ev.evidence_ref,
        actor_user_id=ctx.user.id,
        request_id=getattr(request.state, "request_id", "unknown"),
        metadata={"file_id": str(ef.id)},
    )
    db.commit()
    return Response(content=data, media_type=ef.media_type)


@router.post("/reports/evidence", status_code=status.HTTP_201_CREATED)
def create_evidence_report(
    body: CreateReportRequest,
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("report.manage")),
    db: Session = Depends(get_db),
):
    records = db.scalars(select(EvidenceRecord).where(EvidenceRecord.evidence_ref.in_(body.evidence_refs))).all()
    if len(records) != len(body.evidence_refs):
        raise HTTPException(status_code=404, detail="One or more evidence references not found")
    modes = {r.mode for r in records}
    if len(modes) > 1:
        raise HTTPException(status_code=400, detail="Cannot mix DEMO and REAL evidence records in one report")

    mode = records[0].mode
    report_ref = f"RPT-{secrets.token_hex(4).upper()}"
    combined_manifest = hashlib.sha256(
        "|".join(sorted(r.manifest_sha256 or r.evidence_ref for r in records)).encode("utf-8")
    ).hexdigest()
    pdf_key = storage_service.generate_random_key(prefix="reports", ext="pdf")

    rpt = EvidenceReport(
        report_ref=report_ref,
        incident_id=body.incident_id,
        generated_by=ctx.user.id,
        mode=mode,
        pdf_object_key=pdf_key,
        pdf_sha256="0" * 64,
        manifest_sha256=combined_manifest,
    )
    db.add(rpt)
    db.flush()
    for pos, r in enumerate(records):
        db.add(ReportEvidence(report_id=rpt.id, evidence_record_id=r.id, snapshot_id=r.snapshot_id, position=pos))
    db.commit()

    generate_report_pdf(db, rpt.id)
    db.refresh(rpt)
    return {
        "report_ref": rpt.report_ref,
        "mode": rpt.mode,
        "pdf_sha256": rpt.pdf_sha256,
        "manifest_sha256": rpt.manifest_sha256,
        "created_at": rpt.created_at.isoformat(),
    }


@router.get("/reports/evidence")
def list_evidence_reports(
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("evidence.export")),
    db: Session = Depends(get_db),
):
    rows = db.scalars(select(EvidenceReport).order_by(EvidenceReport.created_at.desc())).all()
    return {
        "items": [
            {
                "report_ref": r.report_ref,
                "mode": r.mode,
                "pdf_sha256": r.pdf_sha256,
                "manifest_sha256": r.manifest_sha256,
                "created_at": r.created_at.isoformat(),
            }
            for r in rows
        ],
        "next_cursor": None,
    }


@router.get("/reports/evidence/{report_ref}/download")
def download_evidence_report(
    report_ref: str,
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("evidence.export")),
    db: Session = Depends(get_db),
):
    rpt = db.scalar(select(EvidenceReport).where(EvidenceReport.report_ref == report_ref))
    if rpt is None:
        raise HTTPException(status_code=404, detail="Report not found")
    settings = get_settings()
    pdf_bytes = storage_service.get_bytes(settings.s3_bucket_reports, rpt.pdf_object_key)
    if pdf_bytes is None:
        raise HTTPException(status_code=404, detail="Report PDF missing")
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{rpt.report_ref}.pdf"'},
    )


@router.post("/reports/evidence/{report_ref}/verify")
def verify_evidence_report(
    report_ref: str,
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("evidence.export")),
    db: Session = Depends(get_db),
):
    rpt = db.scalar(select(EvidenceReport).where(EvidenceReport.report_ref == report_ref))
    if rpt is None:
        raise HTTPException(status_code=404, detail="Report not found")
    settings = get_settings()
    pdf_bytes = storage_service.get_bytes(settings.s3_bucket_reports, rpt.pdf_object_key)
    if pdf_bytes is None:
        return {"report_ref": report_ref, "status": "FAIL", "reason": "PDF_MISSING"}
    actual = hashlib.sha256(pdf_bytes).hexdigest()
    return {
        "report_ref": report_ref,
        "status": "PASS" if actual == rpt.pdf_sha256 else "FAIL",
        "expected_sha256": rpt.pdf_sha256,
        "actual_sha256": actual,
    }


@router.get("/evidence/{evidence_ref}/extraction")
def get_evidence_extraction(
    evidence_ref: str,
    request: Request,
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("evidence.read")),
    db: Session = Depends(get_db),
):
    ev = db.scalar(select(EvidenceRecord).where(EvidenceRecord.evidence_ref == evidence_ref))
    if ev is None:
        raise HTTPException(status_code=404, detail="Evidence not found")
    _check_evidence_access(db, ctx, ev)
    audit_service.record(
        db,
        action="evidence.extraction_retrieved",
        object_type="evidence_record",
        object_ref=ev.evidence_ref,
        actor_user_id=ctx.user.id,
        request_id=getattr(request.state, "request_id", "unknown"),
    )
    db.commit()
    return serialize_extraction_summary(db, ev)


@router.post("/evidence/{evidence_ref}/extraction/retry")
def retry_evidence_extraction(
    evidence_ref: str,
    request: Request,
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("evidence.read")),
    db: Session = Depends(get_db),
):
    ev = db.scalar(select(EvidenceRecord).where(EvidenceRecord.evidence_ref == evidence_ref))
    if ev is None:
        raise HTTPException(status_code=404, detail="Evidence not found")
    _check_evidence_access(db, ctx, ev)

    rec_sess = db.scalar(select(RecordingSession).where(RecordingSession.evidence_record_id == ev.id))
    if rec_sess is not None:
        frames = db.scalars(
            select(ExtractedFrame).where(ExtractedFrame.session_id == rec_sess.id).order_by(ExtractedFrame.frame_seq.asc())
        ).all()
        for fr in frames:
            ev_file = db.scalar(
                select(EvidenceFile).where(EvidenceFile.evidence_record_id == ev.id, EvidenceFile.object_key == fr.object_key)
            )
            run_extraction_for_evidence(
                db,
                evidence_record=ev,
                evidence_file=ev_file,
                frame_id=fr.id,
                recording_session_id=rec_sess.id,
                source_kind="RECORDING_FRAME",
                actor_user_id=ctx.user.id,
                is_retry=True,
            )
    else:
        orig_file = db.scalar(
            select(EvidenceFile)
            .where(EvidenceFile.evidence_record_id == ev.id, EvidenceFile.file_role.in_(["ORIGINAL", "SCREENSHOT"]))
            .order_by(EvidenceFile.created_at.asc())
        )
        if orig_file is None:
            raise HTTPException(status_code=400, detail="No original screenshot file attached to this evidence record")
        run_extraction_for_evidence(
            db,
            evidence_record=ev,
            evidence_file=orig_file,
            source_kind="INSTANT_SCREENSHOT",
            actor_user_id=ctx.user.id,
            is_retry=True,
        )

    db.commit()
    return serialize_extraction_summary(db, ev)


def _record_field_correction(
    db: Session,
    *,
    ev: EvidenceRecord,
    entity_type: str,
    entity_id: uuid.UUID,
    field_name: str,
    original_value: Optional[str],
    corrected_value: Optional[str],
    verification_status: str,
    rationale: Optional[str],
    user_id: uuid.UUID,
) -> None:
    db.add(
        ExtractionCorrection(
            evidence_record_id=ev.id,
            entity_type=entity_type,
            entity_id=entity_id,
            field_name=field_name,
            original_value=original_value,
            corrected_value=corrected_value,
            verification_status=verification_status,
            rationale=rationale,
            corrected_by=user_id,
        )
    )


@router.patch("/evidence/{evidence_ref}/extraction/accounts/{account_id}")
def review_extracted_account(
    evidence_ref: str,
    account_id: uuid.UUID,
    body: CorrectAccountRequest,
    request: Request,
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("review.manage")),
    db: Session = Depends(get_db),
):
    ev = db.scalar(select(EvidenceRecord).where(EvidenceRecord.evidence_ref == evidence_ref))
    if ev is None:
        raise HTTPException(status_code=404, detail="Evidence not found")
    _check_evidence_access(db, ctx, ev)
    acc = db.get(ExtractedAccount, account_id)
    if acc is None or acc.evidence_record_id != ev.id:
        raise HTTPException(status_code=404, detail="Extracted account not found")

    now = datetime.now(timezone.utc)
    if body.corrected_display_name is not None:
        _record_field_correction(
            db,
            ev=ev,
            entity_type="ACCOUNT",
            entity_id=acc.id,
            field_name="display_name",
            original_value=acc.display_name,
            corrected_value=body.corrected_display_name,
            verification_status=body.verification_status,
            rationale=body.rationale,
            user_id=ctx.user.id,
        )
        acc.corrected_display_name = body.corrected_display_name
    if body.corrected_username_or_handle is not None:
        _record_field_correction(
            db,
            ev=ev,
            entity_type="ACCOUNT",
            entity_id=acc.id,
            field_name="username_or_handle",
            original_value=acc.username_or_handle,
            corrected_value=body.corrected_username_or_handle,
            verification_status=body.verification_status,
            rationale=body.rationale,
            user_id=ctx.user.id,
        )
        acc.corrected_username_or_handle = body.corrected_username_or_handle
    if body.corrected_participant_role is not None:
        _record_field_correction(
            db,
            ev=ev,
            entity_type="ACCOUNT",
            entity_id=acc.id,
            field_name="participant_role",
            original_value=acc.participant_role,
            corrected_value=body.corrected_participant_role,
            verification_status=body.verification_status,
            rationale=body.rationale,
            user_id=ctx.user.id,
        )
        acc.corrected_participant_role = body.corrected_participant_role
    if body.corrected_notes is not None:
        acc.corrected_notes = body.corrected_notes

    if body.verification_status == "VERIFIED" and not any(
        [body.corrected_display_name, body.corrected_username_or_handle, body.corrected_participant_role]
    ):
        _record_field_correction(
            db,
            ev=ev,
            entity_type="ACCOUNT",
            entity_id=acc.id,
            field_name="verification",
            original_value=acc.verification_status,
            corrected_value="VERIFIED",
            verification_status="VERIFIED",
            rationale=body.rationale,
            user_id=ctx.user.id,
        )
        acc.verified_by = ctx.user.id
        acc.verified_at = now
    else:
        acc.corrected_by = ctx.user.id
        acc.corrected_at = now
        if body.verification_status == "VERIFIED":
            acc.verified_by = ctx.user.id
            acc.verified_at = now

    acc.verification_status = body.verification_status
    audit_service.record(
        db,
        action="evidence.extraction_account_reviewed",
        object_type="evidence_record",
        object_ref=ev.evidence_ref,
        actor_user_id=ctx.user.id,
        request_id=getattr(request.state, "request_id", "unknown"),
        metadata={"account_id": str(acc.id), "verification_status": body.verification_status},
    )
    db.commit()
    return serialize_extraction_summary(db, ev)


@router.patch("/evidence/{evidence_ref}/extraction/messages/{message_id}")
def review_extracted_message(
    evidence_ref: str,
    message_id: uuid.UUID,
    body: CorrectMessageRequest,
    request: Request,
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("review.manage")),
    db: Session = Depends(get_db),
):
    ev = db.scalar(select(EvidenceRecord).where(EvidenceRecord.evidence_ref == evidence_ref))
    if ev is None:
        raise HTTPException(status_code=404, detail="Evidence not found")
    _check_evidence_access(db, ctx, ev)
    msg = db.get(ExtractedMessage, message_id)
    if msg is None or msg.evidence_record_id != ev.id:
        raise HTTPException(status_code=404, detail="Extracted message not found")

    now = datetime.now(timezone.utc)
    for field_name, orig_val, corr_val, attr in [
        ("sender_label", msg.sender_label, body.corrected_sender_label, "corrected_sender_label"),
        ("recipient_label", msg.recipient_label, body.corrected_recipient_label, "corrected_recipient_label"),
        ("message_content", msg.message_content, body.corrected_message_content, "corrected_message_content"),
        ("visible_timestamp", msg.visible_timestamp, body.corrected_visible_timestamp, "corrected_visible_timestamp"),
    ]:
        if corr_val is not None:
            _record_field_correction(
                db,
                ev=ev,
                entity_type="MESSAGE",
                entity_id=msg.id,
                field_name=field_name,
                original_value=orig_val,
                corrected_value=corr_val,
                verification_status=body.verification_status,
                rationale=body.rationale,
                user_id=ctx.user.id,
            )
            setattr(msg, attr, corr_val)

    if body.verification_status == "VERIFIED":
        msg.verified_by = ctx.user.id
        msg.verified_at = now
    else:
        msg.corrected_by = ctx.user.id
        msg.corrected_at = now
    msg.verification_status = body.verification_status

    audit_service.record(
        db,
        action="evidence.extraction_message_reviewed",
        object_type="evidence_record",
        object_ref=ev.evidence_ref,
        actor_user_id=ctx.user.id,
        request_id=getattr(request.state, "request_id", "unknown"),
        metadata={"message_id": str(msg.id), "verification_status": body.verification_status},
    )
    db.commit()
    return serialize_extraction_summary(db, ev)


@router.patch("/evidence/{evidence_ref}/extraction/source/{source_id}")
def review_extracted_source(
    evidence_ref: str,
    source_id: uuid.UUID,
    body: CorrectSourceRequest,
    request: Request,
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("review.manage")),
    db: Session = Depends(get_db),
):
    ev = db.scalar(select(EvidenceRecord).where(EvidenceRecord.evidence_ref == evidence_ref))
    if ev is None:
        raise HTTPException(status_code=404, detail="Evidence not found")
    _check_evidence_access(db, ctx, ev)
    src = db.get(ExtractedSourceMetadata, source_id)
    if src is None or src.evidence_record_id != ev.id:
        raise HTTPException(status_code=404, detail="Extracted source metadata not found")

    now = datetime.now(timezone.utc)
    if body.corrected_platform_name is not None:
        _record_field_correction(
            db,
            ev=ev,
            entity_type="SOURCE_METADATA",
            entity_id=src.id,
            field_name="platform_name",
            original_value=src.platform_name,
            corrected_value=body.corrected_platform_name,
            verification_status=body.verification_status,
            rationale=body.rationale,
            user_id=ctx.user.id,
        )
        src.corrected_platform_name = body.corrected_platform_name
    if body.corrected_visible_url is not None:
        _record_field_correction(
            db,
            ev=ev,
            entity_type="SOURCE_METADATA",
            entity_id=src.id,
            field_name="visible_url",
            original_value=src.visible_url,
            corrected_value=body.corrected_visible_url,
            verification_status=body.verification_status,
            rationale=body.rationale,
            user_id=ctx.user.id,
        )
        src.corrected_visible_url = body.corrected_visible_url

    if body.verification_status == "VERIFIED":
        src.verified_by = ctx.user.id
        src.verified_at = now
    else:
        src.corrected_by = ctx.user.id
        src.corrected_at = now
    src.verification_status = body.verification_status

    audit_service.record(
        db,
        action="evidence.extraction_source_reviewed",
        object_type="evidence_record",
        object_ref=ev.evidence_ref,
        actor_user_id=ctx.user.id,
        request_id=getattr(request.state, "request_id", "unknown"),
        metadata={"source_id": str(src.id), "verification_status": body.verification_status},
    )
    db.commit()
    return serialize_extraction_summary(db, ev)


@router.post("/evidence/{evidence_ref}/shares", status_code=status.HTTP_201_CREATED)
def create_evidence_share_link(
    evidence_ref: str,
    body: CreateShareLinkRequest,
    request: Request,
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("evidence.read")),
    db: Session = Depends(get_db),
):
    ev = db.scalar(select(EvidenceRecord).where(EvidenceRecord.evidence_ref == evidence_ref))
    if ev is None:
        raise HTTPException(status_code=404, detail="Evidence not found")
    _check_evidence_access(db, ctx, ev)

    now = datetime.now(timezone.utc)
    raw_token = generate_token(32)
    link = EvidenceShareLink(
        evidence_record_id=ev.id,
        created_by=ctx.user.id,
        token_hash=hmac_digest(raw_token),
        scope=body.scope,
        expires_at=now + timedelta(minutes=body.expires_in_minutes),
    )
    db.add(link)
    db.flush()
    audit_service.record(
        db,
        action="evidence.share_created",
        object_type="evidence_record",
        object_ref=ev.evidence_ref,
        actor_user_id=ctx.user.id,
        request_id=getattr(request.state, "request_id", "unknown"),
        metadata={"share_id": str(link.id), "scope": body.scope, "expires_in_minutes": body.expires_in_minutes},
    )
    db.commit()
    return {
        "id": str(link.id),
        "evidence_ref": ev.evidence_ref,
        "scope": link.scope,
        "expires_at": link.expires_at.isoformat(),
        "share_token": raw_token,
    }


@router.get("/evidence/{evidence_ref}/shares")
def list_evidence_share_links(
    evidence_ref: str,
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("evidence.read")),
    db: Session = Depends(get_db),
):
    ev = db.scalar(select(EvidenceRecord).where(EvidenceRecord.evidence_ref == evidence_ref))
    if ev is None:
        raise HTTPException(status_code=404, detail="Evidence not found")
    _check_evidence_access(db, ctx, ev)
    rows = db.scalars(
        select(EvidenceShareLink)
        .where(EvidenceShareLink.evidence_record_id == ev.id)
        .order_by(EvidenceShareLink.created_at.desc())
    ).all()
    now = datetime.now(timezone.utc)
    return {
        "items": [
            {
                "id": str(r.id),
                "scope": r.scope,
                "expires_at": r.expires_at.isoformat(),
                "revoked_at": r.revoked_at.isoformat() if r.revoked_at else None,
                "is_active": r.revoked_at is None and (r.expires_at if r.expires_at.tzinfo else r.expires_at.replace(tzinfo=timezone.utc)) > now,
                "access_count": r.access_count,
                "created_at": r.created_at.isoformat(),
            }
            for r in rows
        ]
    }


@router.post("/evidence/{evidence_ref}/shares/{share_id}/revoke")
def revoke_evidence_share_link(
    evidence_ref: str,
    share_id: uuid.UUID,
    request: Request,
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("evidence.read")),
    db: Session = Depends(get_db),
):
    ev = db.scalar(select(EvidenceRecord).where(EvidenceRecord.evidence_ref == evidence_ref))
    if ev is None:
        raise HTTPException(status_code=404, detail="Evidence not found")
    _check_evidence_access(db, ctx, ev)
    link = db.get(EvidenceShareLink, share_id)
    if link is None or link.evidence_record_id != ev.id:
        raise HTTPException(status_code=404, detail="Share link not found")
    if link.revoked_at is None:
        link.revoked_at = datetime.now(timezone.utc)
    audit_service.record(
        db,
        action="evidence.share_revoked",
        object_type="evidence_record",
        object_ref=ev.evidence_ref,
        actor_user_id=ctx.user.id,
        request_id=getattr(request.state, "request_id", "unknown"),
        metadata={"share_id": str(link.id)},
    )
    db.commit()
    return {"id": str(link.id), "revoked": True}


@router.get("/evidence/shared/view")
def access_shared_evidence(
    request: Request,
    x_share_token: Optional[str] = Header(default=None, alias="X-Share-Token"),
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("evidence.read")),
    db: Session = Depends(get_db),
):
    if not x_share_token:
        raise HTTPException(status_code=401, detail="X-Share-Token header required")
    now = datetime.now(timezone.utc)
    link = db.scalar(
        select(EvidenceShareLink).where(
            EvidenceShareLink.token_hash == hmac_digest(x_share_token.strip()),
        )
    )
    if link is None or link.revoked_at is not None:
        raise HTTPException(status_code=403, detail="Share link is invalid or revoked")
    exp = link.expires_at if link.expires_at.tzinfo else link.expires_at.replace(tzinfo=timezone.utc)
    if exp <= now:
        raise HTTPException(status_code=403, detail="Share link has expired")

    ev = db.get(EvidenceRecord, link.evidence_record_id)
    if ev is None:
        raise HTTPException(status_code=404, detail="Evidence not found")

    link.access_count += 1
    link.last_accessed_at = now
    audit_service.record(
        db,
        action="evidence.share_accessed",
        object_type="evidence_record",
        object_ref=ev.evidence_ref,
        actor_user_id=ctx.user.id,
        request_id=getattr(request.state, "request_id", "unknown"),
        metadata={"share_id": str(link.id), "scope": link.scope},
    )
    db.commit()
    return {
        "evidence_ref": ev.evidence_ref,
        "status": ev.status,
        "scope": link.scope,
        "manifest_sha256": ev.manifest_sha256,
        "created_at": ev.created_at.isoformat(),
        "files": (
            [{"id": str(f.id), "file_role": f.file_role, "media_type": f.media_type, "sha256": f.sha256} for f in ev.files]
            if link.scope == "READ_WITH_FILES"
            else []
        ),
    }


def _serialize_timeline_event(row: IncidentTimelineEvent) -> dict:
    return {
        "id": str(row.id),
        "evidence_record_id": str(row.evidence_record_id),
        "incident_id": str(row.incident_id) if row.incident_id else None,
        "sequence_no": row.sequence_no,
        "event_date_or_time": row.event_date_or_time,
        "is_time_uncertain": row.is_time_uncertain,
        "origin": row.origin,
        "ai_original_summary": row.ai_original_summary,
        "ai_pattern_flags": json.loads(row.ai_pattern_flags_json) if row.ai_pattern_flags_json else [],
        "ai_confidence": float(row.ai_confidence) if row.ai_confidence is not None else None,
        "ai_uncertainty_note": row.ai_uncertainty_note,
        "human_approved_summary": row.human_approved_summary,
        "human_approved_time": row.human_approved_time,
        "review_status": row.review_status,
        "reviewed_by": str(row.reviewed_by) if row.reviewed_by else None,
        "reviewed_at": row.reviewed_at.isoformat() if row.reviewed_at else None,
        "created_at": row.created_at.isoformat(),
    }


@router.get("/evidence/{evidence_ref}/timeline")
def get_evidence_timeline(
    evidence_ref: str,
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("evidence.read")),
    db: Session = Depends(get_db),
):
    ev = db.scalar(select(EvidenceRecord).where(EvidenceRecord.evidence_ref == evidence_ref))
    if ev is None:
        raise HTTPException(status_code=404, detail="Evidence not found")
    _check_evidence_access(db, ctx, ev)
    rows = db.scalars(
        select(IncidentTimelineEvent)
        .where(IncidentTimelineEvent.evidence_record_id == ev.id)
        .order_by(IncidentTimelineEvent.sequence_no.asc(), IncidentTimelineEvent.created_at.asc())
    ).all()
    return {
        "evidence_ref": ev.evidence_ref,
        "ai_disclaimer": AI_DISCLAIMER,
        "ai_limitations": AI_LIMITATIONS_EXPLANATION,
        "events": [_serialize_timeline_event(r) for r in rows],
    }


@router.post("/evidence/{evidence_ref}/timeline/generate")
def generate_evidence_timeline(
    evidence_ref: str,
    request: Request,
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("evidence.read")),
    db: Session = Depends(get_db),
):
    ev = db.scalar(select(EvidenceRecord).where(EvidenceRecord.evidence_ref == evidence_ref))
    if ev is None:
        raise HTTPException(status_code=404, detail="Evidence not found")
    _check_evidence_access(db, ctx, ev)

    # Remove only unreviewed AI suggestions so human-approved/edited/rejected events are never overwritten
    for old in db.scalars(
        select(IncidentTimelineEvent).where(
            IncidentTimelineEvent.evidence_record_id == ev.id,
            IncidentTimelineEvent.origin == "AI_SUGGESTED",
            IncidentTimelineEvent.review_status == "PENDING_REVIEW",
        )
    ).all():
        db.delete(old)
    db.flush()

    pipeline = ClassificationPipeline()
    messages = db.scalars(
        select(ExtractedMessage)
        .where(ExtractedMessage.evidence_record_id == ev.id)
        .order_by(ExtractedMessage.sequence_no.asc())
    ).all()

    created_events: list[IncidentTimelineEvent] = []
    if messages:
        for idx, msg in enumerate(messages, start=1):
            text = (msg.corrected_message_content or msg.message_content or "").strip()
            res = pipeline.classify(
                [
                    ClassifyInput(
                        content_item_id=ev.content_item_id or ev.id,
                        snapshot_id=ev.snapshot_id or ev.id,
                        platform=(msg.platform_indicator or "unknown").lower(),
                        text=text or "No readable text",
                    )
                ]
            )[0]
            vis_time = msg.corrected_visible_timestamp or msg.visible_timestamp
            sender = msg.corrected_sender_label or msg.sender_label or "Unknown participant"
            summary = f"Possible concerning pattern ({res.predicted_category}) in message from {sender}: \"{text[:180]}\""
            uncertainty = (
                "Timestamp not visible in source screenshot; marked unknown."
                if not vis_time
                else "Observed timestamp from screenshot OCR; requires human verification."
            )
            ev_row = IncidentTimelineEvent(
                evidence_record_id=ev.id,
                incident_id=ev.incident_id,
                sequence_no=idx,
                event_date_or_time=vis_time,
                is_time_uncertain=(vis_time is None),
                origin="AI_SUGGESTED",
                ai_original_summary=summary,
                ai_pattern_flags_json=json.dumps([res.predicted_category, *res.context_flags]),
                ai_confidence=res.confidence,
                ai_uncertainty_note=uncertainty,
                review_status="PENDING_REVIEW",
            )
            db.add(ev_row)
            created_events.append(ev_row)
    else:
        # Fallback to content item or generic observation without inventing dates/messages
        ci = db.get(ContentItem, ev.content_item_id) if ev.content_item_id else None
        text = ci.text_content if ci and ci.text_content else ""
        if text:
            res = pipeline.classify(
                [
                    ClassifyInput(
                        content_item_id=ev.content_item_id or ev.id,
                        snapshot_id=ev.snapshot_id or ev.id,
                        platform=(ci.platform if ci else "unknown"),
                        text=text,
                    )
                ]
            )[0]
            summary = f"Possible concerning pattern ({res.predicted_category}) in preserved text; requires human review."
            conf = res.confidence
            flags = [res.predicted_category, *res.context_flags]
        else:
            summary = "Insufficient extracted text to suggest timeline events; manual human review recommended."
            conf = 0.0
            flags = ["INSUFFICIENT_CONTEXT"]
        ev_row = IncidentTimelineEvent(
            evidence_record_id=ev.id,
            incident_id=ev.incident_id,
            sequence_no=1,
            event_date_or_time=None,
            is_time_uncertain=True,
            origin="AI_SUGGESTED",
            ai_original_summary=summary,
            ai_pattern_flags_json=json.dumps(flags),
            ai_confidence=conf,
            ai_uncertainty_note="Exact event timestamp unavailable; marked unknown rather than inferred.",
            review_status="PENDING_REVIEW",
        )
        db.add(ev_row)
        created_events.append(ev_row)

    audit_service.record(
        db,
        action="evidence.timeline_generated",
        object_type="evidence_record",
        object_ref=ev.evidence_ref,
        actor_user_id=ctx.user.id,
        request_id=getattr(request.state, "request_id", "unknown"),
        metadata={"event_count": len(created_events)},
    )
    db.commit()
    return get_evidence_timeline(evidence_ref, ctx=ctx, db=db)


@router.post("/evidence/{evidence_ref}/timeline", status_code=status.HTTP_201_CREATED)
def add_human_timeline_event(
    evidence_ref: str,
    body: AddTimelineEventRequest,
    request: Request,
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("evidence.read")),
    db: Session = Depends(get_db),
):
    ev = db.scalar(select(EvidenceRecord).where(EvidenceRecord.evidence_ref == evidence_ref))
    if ev is None:
        raise HTTPException(status_code=404, detail="Evidence not found")
    _check_evidence_access(db, ctx, ev)
    existing_count = len(
        db.scalars(select(IncidentTimelineEvent).where(IncidentTimelineEvent.evidence_record_id == ev.id)).all()
    )
    now = datetime.now(timezone.utc)
    row = IncidentTimelineEvent(
        evidence_record_id=ev.id,
        incident_id=ev.incident_id,
        sequence_no=existing_count + 1,
        event_date_or_time=body.event_date_or_time,
        is_time_uncertain=(body.event_date_or_time is None),
        origin="HUMAN_ADDED",
        human_approved_summary=body.summary,
        human_approved_time=body.event_date_or_time,
        review_status="APPROVED",
        reviewed_by=ctx.user.id,
        reviewed_at=now,
    )
    db.add(row)
    audit_service.record(
        db,
        action="evidence.timeline_event_added",
        object_type="evidence_record",
        object_ref=ev.evidence_ref,
        actor_user_id=ctx.user.id,
        request_id=getattr(request.state, "request_id", "unknown"),
    )
    db.commit()
    return _serialize_timeline_event(row)


@router.patch("/evidence/{evidence_ref}/timeline/{event_id}")
def review_timeline_event(
    evidence_ref: str,
    event_id: uuid.UUID,
    body: ReviewTimelineEventRequest,
    request: Request,
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("review.manage")),
    db: Session = Depends(get_db),
):
    ev = db.scalar(select(EvidenceRecord).where(EvidenceRecord.evidence_ref == evidence_ref))
    if ev is None:
        raise HTTPException(status_code=404, detail="Evidence not found")
    _check_evidence_access(db, ctx, ev)
    row = db.get(IncidentTimelineEvent, event_id)
    if row is None or row.evidence_record_id != ev.id:
        raise HTTPException(status_code=404, detail="Timeline event not found")

    now = datetime.now(timezone.utc)
    if body.action == "APPROVE":
        row.review_status = "APPROVED"
        row.human_approved_summary = row.human_approved_summary or row.ai_original_summary
        row.human_approved_time = row.human_approved_time or row.event_date_or_time
    elif body.action == "EDIT":
        row.review_status = "EDITED"
        if body.human_approved_summary is not None:
            row.human_approved_summary = body.human_approved_summary
        if body.human_approved_time is not None:
            row.human_approved_time = body.human_approved_time
            row.is_time_uncertain = False
    elif body.action == "REJECT":
        row.review_status = "REJECTED"

    row.reviewed_by = ctx.user.id
    row.reviewed_at = now
    audit_service.record(
        db,
        action="evidence.timeline_event_reviewed",
        object_type="evidence_record",
        object_ref=ev.evidence_ref,
        actor_user_id=ctx.user.id,
        request_id=getattr(request.state, "request_id", "unknown"),
        metadata={"event_id": str(row.id), "action": body.action},
    )
    db.commit()
    return _serialize_timeline_event(row)

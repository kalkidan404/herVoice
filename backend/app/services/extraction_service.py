from __future__ import annotations

import json
import re
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.evidence import EvidenceFile, EvidenceRecord
from app.models.extraction import (
    EvidenceExtractionJob,
    ExtractedAccount,
    ExtractedMessage,
    ExtractedParticipant,
    ExtractedSourceMetadata,
    ExtractionCorrection,
)
from app.recording.ocr import OcrBlock, OcrEngine, extract_ocr_blocks, get_default_ocr_engine
from app.services import audit_service
from app.services.storage_service import storage_service

EXTRACTION_METHOD = "ocr_structured_v1"

_PLATFORM_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("Telegram", re.compile(r"\b(?:telegram|t\.me)\b", re.IGNORECASE)),
    ("WhatsApp", re.compile(r"\b(?:whatsapp|wa\.me)\b", re.IGNORECASE)),
    ("Instagram", re.compile(r"\b(?:instagram|instagram\.com)\b", re.IGNORECASE)),
    ("Facebook", re.compile(r"\b(?:facebook|fb\.com|messenger)\b", re.IGNORECASE)),
    ("X", re.compile(r"\b(?:x\.com|twitter\.com|twitter)\b", re.IGNORECASE)),
    ("YouTube", re.compile(r"\b(?:youtube|youtu\.be)\b", re.IGNORECASE)),
    ("TikTok", re.compile(r"\b(?:tiktok|tiktok\.com)\b", re.IGNORECASE)),
    ("Signal", re.compile(r"\bsignal\b", re.IGNORECASE)),
    ("Discord", re.compile(r"\bdiscord\b", re.IGNORECASE)),
]

_URL_RE = re.compile(
    r"(https?://[^\s<>\"']+|(?:t\.me|wa\.me|x\.com|twitter\.com|instagram\.com|facebook\.com|youtube\.com|tiktok\.com)/[^\s<>\"']+)",
    re.IGNORECASE,
)
_HANDLE_RE = re.compile(r"(?<![A-Za-z0-9._%+-])@([A-Za-z0-9_.-]{2,40})")
_TIME_RE = re.compile(
    r"(\d{4}-\d{2}-\d{2}[ T]\d{1,2}:\d{2}(?::\d{2})?(?:\s?[APap][Mm])?|\b\d{1,2}:\d{2}\s?(?:[APap][Mm])?\b)"
)
_NAME_HANDLE_RE = re.compile(r"^([A-Za-z][A-Za-z0-9 .'\-]{1,60}?)\s*\(\s*(@[A-Za-z0-9_.-]{2,40})\s*\)$")
_MSG_WITH_HANDLE_TIME_RE = re.compile(
    r"^([A-Za-z][A-Za-z0-9 .'\-]{1,60}?)\s*\(\s*(@[A-Za-z0-9_.-]{2,40})\s*\)\s*(?:\[([^\]]+)\])?\s*:\s+(.+)$"
)
_MSG_WITH_TIME_RE = re.compile(
    r"^(@?[A-Za-z0-9_.\- ]{2,50}?)\s*\[(\d{1,2}:\d{2}(?:\s?[APap][Mm])?|\d{4}-\d{2}-\d{2}\s+\d{1,2}:\d{2}(?:\s?[APap][Mm])?)\]\s*:\s+(.+)$"
)
_MSG_PLAIN_RE = re.compile(r"^(@?[A-Za-z0-9_.\- ]{2,45}):\s+(.+)$")
_FIELD_KV_RE = re.compile(
    r"^(From|Sender|To|Recipient|Username|Handle|Display Name|Profile Name|Account ID|ID|Bio|About|Profile|URL|Chat|Conversation|Thread)\s*:\s+(.+)$",
    re.IGNORECASE,
)


@dataclass
class ParsedAccountCandidate:
    display_name: Optional[str] = None
    username_or_handle: Optional[str] = None
    profile_name: Optional[str] = None
    visible_account_id: Optional[str] = None
    profile_url: Optional[str] = None
    bio_or_description: Optional[str] = None
    participant_role: str = "PARTICIPANT"
    exact_visible_text: Optional[str] = None
    bbox: Optional[dict[str, int]] = None
    confidence: Optional[float] = None


@dataclass
class ParsedMessageCandidate:
    sender_label: Optional[str]
    sender_handle: Optional[str]
    recipient_label: Optional[str]
    message_content: str
    visible_timestamp: Optional[str]
    platform_indicator: Optional[str]
    exact_visible_text: str
    bbox: Optional[dict[str, int]]
    confidence: Optional[float]


@dataclass
class ParsedExtractionResult:
    platform_name: Optional[str] = None
    visible_url: Optional[str] = None
    conversation_or_post_ref: Optional[str] = None
    capture_timestamp_raw: Optional[str] = None
    source_exact_text: Optional[str] = None
    source_bbox: Optional[dict[str, int]] = None
    source_confidence: Optional[float] = None
    accounts: list[ParsedAccountCandidate] = field(default_factory=list)
    messages: list[ParsedMessageCandidate] = field(default_factory=list)


def _normalize_handle(handle: Optional[str]) -> Optional[str]:
    if not handle:
        return None
    cleaned = handle.strip().lstrip("@").lower()
    return f"@{cleaned}" if cleaned else None


def _normalize_name(name: Optional[str]) -> Optional[str]:
    if not name:
        return None
    cleaned = re.sub(r"\s+", " ", name.strip()).lower()
    return cleaned or None


def _account_dedup_key(display_name: Optional[str], handle: Optional[str]) -> Optional[str]:
    norm_h = _normalize_handle(handle)
    if norm_h:
        return f"handle:{norm_h}"
    norm_n = _normalize_name(display_name)
    if norm_n:
        return f"name:{norm_n}"
    return None


def parse_structured_ocr(
    blocks: list[OcrBlock],
    raw_text: str,
    overall_confidence: Optional[float],
) -> ParsedExtractionResult:
    result = ParsedExtractionResult()
    if not raw_text or not raw_text.strip():
        return result

    # 1. Detect platform & visible URLs
    for platform_name, pat in _PLATFORM_PATTERNS:
        if pat.search(raw_text):
            result.platform_name = platform_name
            result.source_confidence = overall_confidence
            break

    url_match = _URL_RE.search(raw_text)
    if url_match:
        result.visible_url = url_match.group(1).strip()
        if not result.source_exact_text:
            result.source_exact_text = result.visible_url

    # 2. Parse lines for headers, metadata, accounts, and messages
    accounts_by_key: dict[str, ParsedAccountCandidate] = {}
    explicit_recipient_label: Optional[str] = None
    pending_header_sender: Optional[tuple[str, Optional[str], Optional[str], OcrBlock]] = None

    def upsert_candidate(cand: ParsedAccountCandidate) -> None:
        key = _account_dedup_key(cand.display_name, cand.username_or_handle)
        if not key:
            return
        existing = accounts_by_key.get(key)
        if existing is None:
            accounts_by_key[key] = cand
            return
        if not existing.display_name and cand.display_name:
            existing.display_name = cand.display_name
        if not existing.username_or_handle and cand.username_or_handle:
            existing.username_or_handle = cand.username_or_handle
        if not existing.profile_name and cand.profile_name:
            existing.profile_name = cand.profile_name
        if not existing.visible_account_id and cand.visible_account_id:
            existing.visible_account_id = cand.visible_account_id
        if not existing.profile_url and cand.profile_url:
            existing.profile_url = cand.profile_url
        if not existing.bio_or_description and cand.bio_or_description:
            existing.bio_or_description = cand.bio_or_description
        if existing.participant_role in ("PARTICIPANT", "UNKNOWN") and cand.participant_role in ("SENDER", "RECIPIENT"):
            existing.participant_role = cand.participant_role

    for blk in blocks:
        line = blk.text.strip()
        if not line:
            continue

        # Capture source exact text from first platform/URL line
        if result.platform_name and result.source_exact_text is None:
            for _, pat in _PLATFORM_PATTERNS:
                if pat.search(line):
                    result.source_exact_text = line
                    result.source_bbox = blk.bbox
                    result.source_confidence = blk.confidence or overall_confidence
                    break

        # Key-Value metadata lines (From:, To:, Username:, Handle:, Bio:, ID:, Chat:)
        m_kv = _FIELD_KV_RE.match(line)
        if m_kv:
            key_lbl = m_kv.group(1).strip().lower()
            val = m_kv.group(2).strip()
            if key_lbl in ("chat", "conversation", "thread"):
                result.conversation_or_post_ref = val
                continue
            if key_lbl == "url":
                result.visible_url = val
                continue
            if key_lbl in ("from", "sender", "to", "recipient"):
                role = "SENDER" if key_lbl in ("from", "sender") else "RECIPIENT"
                m_nh = _NAME_HANDLE_RE.match(val)
                if m_nh:
                    dname, hdl = m_nh.group(1).strip(), m_nh.group(2).strip()
                else:
                    hm = _HANDLE_RE.search(val)
                    hdl = f"@{hm.group(1)}" if hm else None
                    dname = val.replace(hdl, "").strip(" ()-") if hdl else val
                if role == "RECIPIENT":
                    explicit_recipient_label = dname or hdl
                upsert_candidate(
                    ParsedAccountCandidate(
                        display_name=dname or None,
                        username_or_handle=hdl,
                        participant_role=role,
                        exact_visible_text=line,
                        bbox=blk.bbox,
                        confidence=blk.confidence or overall_confidence,
                    )
                )
                continue
            if key_lbl in ("username", "handle"):
                hm = _HANDLE_RE.search(val)
                hdl = f"@{hm.group(1)}" if hm else f"@{val.lstrip('@')}"
                upsert_candidate(
                    ParsedAccountCandidate(
                        username_or_handle=hdl,
                        participant_role="PARTICIPANT",
                        exact_visible_text=line,
                        bbox=blk.bbox,
                        confidence=blk.confidence or overall_confidence,
                    )
                )
                continue
            if key_lbl in ("display name", "profile name"):
                upsert_candidate(
                    ParsedAccountCandidate(
                        display_name=val,
                        profile_name=val if key_lbl == "profile name" else None,
                        participant_role="PARTICIPANT",
                        exact_visible_text=line,
                        bbox=blk.bbox,
                        confidence=blk.confidence or overall_confidence,
                    )
                )
                continue
            if key_lbl in ("account id", "id") and accounts_by_key:
                last_acc = list(accounts_by_key.values())[-1]
                last_acc.visible_account_id = val
                continue
            if key_lbl in ("bio", "about") and accounts_by_key:
                last_acc = list(accounts_by_key.values())[-1]
                last_acc.bio_or_description = val
                continue
            if key_lbl == "profile" and accounts_by_key:
                last_acc = list(accounts_by_key.values())[-1]
                last_acc.profile_url = val
                continue

        # Message pattern 1: Display Name (@handle) [10:42 AM]: Message
        m1 = _MSG_WITH_HANDLE_TIME_RE.match(line)
        if m1:
            dname, hdl, ts_part, msg_body = (
                m1.group(1).strip(),
                m1.group(2).strip(),
                m1.group(3).strip() if m1.group(3) else None,
                m1.group(4).strip(),
            )
            if not ts_part:
                tm = _TIME_RE.search(line)
                ts_part = tm.group(1) if tm else None
            upsert_candidate(
                ParsedAccountCandidate(
                    display_name=dname,
                    username_or_handle=hdl,
                    participant_role="SENDER",
                    exact_visible_text=f"{dname} ({hdl})",
                    bbox=blk.bbox,
                    confidence=blk.confidence or overall_confidence,
                )
            )
            result.messages.append(
                ParsedMessageCandidate(
                    sender_label=dname,
                    sender_handle=hdl,
                    recipient_label=explicit_recipient_label,
                    message_content=msg_body,
                    visible_timestamp=ts_part,
                    platform_indicator=result.platform_name,
                    exact_visible_text=line,
                    bbox=blk.bbox,
                    confidence=blk.confidence or overall_confidence,
                )
            )
            pending_header_sender = None
            continue

        # Message pattern 2: Sender [10:42 AM]: Message
        m2 = _MSG_WITH_TIME_RE.match(line)
        if m2:
            raw_sender, ts_part, msg_body = m2.group(1).strip(), m2.group(2).strip(), m2.group(3).strip()
            hdl = raw_sender if raw_sender.startswith("@") else None
            dname = None if hdl else raw_sender
            upsert_candidate(
                ParsedAccountCandidate(
                    display_name=dname,
                    username_or_handle=hdl,
                    participant_role="SENDER",
                    exact_visible_text=raw_sender,
                    bbox=blk.bbox,
                    confidence=blk.confidence or overall_confidence,
                )
            )
            result.messages.append(
                ParsedMessageCandidate(
                    sender_label=dname or hdl,
                    sender_handle=hdl,
                    recipient_label=explicit_recipient_label,
                    message_content=msg_body,
                    visible_timestamp=ts_part,
                    platform_indicator=result.platform_name,
                    exact_visible_text=line,
                    bbox=blk.bbox,
                    confidence=blk.confidence or overall_confidence,
                )
            )
            pending_header_sender = None
            continue

        # Message pattern 3: Sender: Message (avoid matching URLs like https://)
        if not line.lower().startswith(("http://", "https://")):
            m3 = _MSG_PLAIN_RE.match(line)
            if m3:
                raw_sender, msg_body = m3.group(1).strip(), m3.group(2).strip()
                tm = _TIME_RE.search(msg_body)
                ts_part = tm.group(1) if tm else None
                hdl = raw_sender if raw_sender.startswith("@") else None
                dname = None if hdl else raw_sender
                upsert_candidate(
                    ParsedAccountCandidate(
                        display_name=dname,
                        username_or_handle=hdl,
                        participant_role="SENDER",
                        exact_visible_text=raw_sender,
                        bbox=blk.bbox,
                        confidence=blk.confidence or overall_confidence,
                    )
                )
                result.messages.append(
                    ParsedMessageCandidate(
                        sender_label=dname or hdl,
                        sender_handle=hdl,
                        recipient_label=explicit_recipient_label,
                        message_content=msg_body,
                        visible_timestamp=ts_part,
                        platform_indicator=result.platform_name,
                        exact_visible_text=line,
                        bbox=blk.bbox,
                        confidence=blk.confidence or overall_confidence,
                    )
                )
                pending_header_sender = None
                continue

        # Standalone "Display Name (@handle)" header line (may precede a message bubble line)
        m_nh = _NAME_HANDLE_RE.match(line)
        if m_nh:
            dname, hdl = m_nh.group(1).strip(), m_nh.group(2).strip()
            upsert_candidate(
                ParsedAccountCandidate(
                    display_name=dname,
                    username_or_handle=hdl,
                    participant_role="PARTICIPANT",
                    exact_visible_text=line,
                    bbox=blk.bbox,
                    confidence=blk.confidence or overall_confidence,
                )
            )
            pending_header_sender = (dname, hdl, None, blk)
            continue

        # Two-line bubble continuation if previous line was a sender header
        if pending_header_sender is not None and len(line) >= 2:
            s_name, s_hdl, s_ts, s_blk = pending_header_sender
            tm = _TIME_RE.search(line)
            vis_ts = tm.group(1) if tm else s_ts
            upsert_candidate(
                ParsedAccountCandidate(
                    display_name=s_name,
                    username_or_handle=s_hdl,
                    participant_role="SENDER",
                    exact_visible_text=s_blk.text,
                    bbox=s_blk.bbox,
                    confidence=s_blk.confidence or overall_confidence,
                )
            )
            result.messages.append(
                ParsedMessageCandidate(
                    sender_label=s_name,
                    sender_handle=s_hdl,
                    recipient_label=explicit_recipient_label,
                    message_content=line,
                    visible_timestamp=vis_ts,
                    platform_indicator=result.platform_name,
                    exact_visible_text=f"{s_blk.text}\n{line}",
                    bbox=blk.bbox or s_blk.bbox,
                    confidence=blk.confidence or overall_confidence,
                )
            )
            pending_header_sender = None
            continue

        # Any @handles mentioned in free text
        for hm in _HANDLE_RE.finditer(line):
            hdl = f"@{hm.group(1)}"
            upsert_candidate(
                ParsedAccountCandidate(
                    username_or_handle=hdl,
                    participant_role="MENTIONED",
                    exact_visible_text=line,
                    bbox=blk.bbox,
                    confidence=blk.confidence or overall_confidence,
                )
            )

        # Standalone timestamp banner
        if result.capture_timestamp_raw is None:
            tm = _TIME_RE.search(line)
            if tm and len(line) <= 40:
                result.capture_timestamp_raw = tm.group(1)

    result.accounts = list(accounts_by_key.values())

    # If 2 participants exist and one is recipient, backfill recipient_label on messages that lack one
    if not explicit_recipient_label and len(result.accounts) == 2:
        # Only infer recipient between the two visible participants if a message clearly has one of them as sender
        acc_list = result.accounts
        for msg in result.messages:
            if msg.recipient_label is None and msg.sender_label:
                for other in acc_list:
                    other_lbl = other.display_name or other.username_or_handle
                    if other_lbl and other_lbl != msg.sender_label and other.username_or_handle != msg.sender_handle:
                        msg.recipient_label = other_lbl
                        if other.participant_role == "PARTICIPANT":
                            other.participant_role = "RECIPIENT"
                        break

    return result


def _upsert_extracted_account(
    db: Session,
    *,
    job: EvidenceExtractionJob,
    ev: EvidenceRecord,
    evidence_file_id: Optional[uuid.UUID],
    frame_id: Optional[uuid.UUID],
    cand: ParsedAccountCandidate,
) -> ExtractedAccount:
    dedup_key = _account_dedup_key(cand.display_name, cand.username_or_handle)
    existing: Optional[ExtractedAccount] = None
    if dedup_key:
        existing = db.scalar(
            select(ExtractedAccount).where(
                ExtractedAccount.evidence_record_id == ev.id,
                ExtractedAccount.dedup_key == dedup_key,
            )
        )
    if existing is not None:
        if not existing.display_name and cand.display_name:
            existing.display_name = cand.display_name
        if not existing.username_or_handle and cand.username_or_handle:
            existing.username_or_handle = cand.username_or_handle
        if not existing.profile_url and cand.profile_url:
            existing.profile_url = cand.profile_url
        if not existing.visible_account_id and cand.visible_account_id:
            existing.visible_account_id = cand.visible_account_id
        if not existing.bio_or_description and cand.bio_or_description:
            existing.bio_or_description = cand.bio_or_description
        if existing.participant_role in ("PARTICIPANT", "UNKNOWN", "MENTIONED") and cand.participant_role in (
            "SENDER",
            "RECIPIENT",
        ):
            existing.participant_role = cand.participant_role
        return existing

    # Check if another account in the same evidence shares the same display name (possible duplicate, different handle)
    possible_dup_id: Optional[uuid.UUID] = None
    if cand.display_name:
        norm_dn = _normalize_name(cand.display_name)
        other_accounts = db.scalars(
            select(ExtractedAccount).where(ExtractedAccount.evidence_record_id == ev.id)
        ).all()
        for other in other_accounts:
            if _normalize_name(other.display_name) == norm_dn:
                possible_dup_id = other.id
                break

    acc = ExtractedAccount(
        extraction_job_id=job.id,
        evidence_record_id=ev.id,
        evidence_file_id=evidence_file_id,
        frame_id=frame_id,
        incident_id=ev.incident_id,
        dedup_key=dedup_key,
        possible_duplicate_of_id=possible_dup_id,
        display_name=cand.display_name,
        username_or_handle=cand.username_or_handle,
        profile_name=cand.profile_name,
        visible_account_id=cand.visible_account_id,
        profile_url=cand.profile_url,
        bio_or_description=cand.bio_or_description,
        participant_role=cand.participant_role,
        exact_visible_text=cand.exact_visible_text,
        bbox_json=json.dumps(cand.bbox) if cand.bbox else None,
        extraction_method=EXTRACTION_METHOD,
        confidence=cand.confidence,
        verification_status="UNVERIFIED",
    )
    db.add(acc)
    db.flush()
    return acc


def run_extraction_for_evidence(
    db: Session,
    *,
    evidence_record: EvidenceRecord,
    evidence_file: Optional[EvidenceFile] = None,
    frame_id: Optional[uuid.UUID] = None,
    recording_session_id: Optional[uuid.UUID] = None,
    source_kind: str = "INSTANT_SCREENSHOT",
    image_bytes: Optional[bytes] = None,
    ocr_engine: Optional[OcrEngine] = None,
    actor_user_id: Optional[uuid.UUID] = None,
    is_retry: bool = False,
    language_hint: Optional[str] = None,
) -> EvidenceExtractionJob:
    settings = get_settings()
    now = datetime.now(timezone.utc)

    # Reuse existing job for same (evidence_record_id, evidence_file_id, frame_id) on retry
    existing_job = db.scalar(
        select(EvidenceExtractionJob).where(
            EvidenceExtractionJob.evidence_record_id == evidence_record.id,
            EvidenceExtractionJob.evidence_file_id == (evidence_file.id if evidence_file else None),
            EvidenceExtractionJob.frame_id == frame_id,
        )
    )

    if existing_job is not None:
        job = existing_job
        job.attempt_count += 1
        job.status = "PROCESSING"
        job.error_message = None
        job.started_at = now
    else:
        job = EvidenceExtractionJob(
            evidence_record_id=evidence_record.id,
            evidence_file_id=evidence_file.id if evidence_file else None,
            frame_id=frame_id,
            recording_session_id=recording_session_id,
            incident_id=evidence_record.incident_id,
            source_kind=source_kind,
            status="PROCESSING",
            extraction_method=EXTRACTION_METHOD,
            started_at=now,
        )
        db.add(job)
        db.flush()

    audit_service.record(
        db,
        action="evidence.extraction_retried" if is_retry else "evidence.extraction_started",
        object_type="evidence_record",
        object_ref=evidence_record.evidence_ref,
        actor_user_id=actor_user_id,
        actor_type="USER" if actor_user_id else "SYSTEM",
        metadata={"job_id": str(job.id), "source_kind": source_kind, "attempt": job.attempt_count},
    )

    # On retry, clear only UNVERIFIED auto-extracted rows for this job so retries never duplicate
    if is_retry or existing_job is not None:
        for row in db.scalars(
            select(ExtractedMessage).where(
                ExtractedMessage.extraction_job_id == job.id,
                ExtractedMessage.verification_status == "UNVERIFIED",
            )
        ).all():
            db.delete(row)
        for row in db.scalars(
            select(ExtractedParticipant).where(
                ExtractedParticipant.extraction_job_id == job.id,
                ExtractedParticipant.verification_status == "UNVERIFIED",
            )
        ).all():
            db.delete(row)
        for row in db.scalars(
            select(ExtractedSourceMetadata).where(
                ExtractedSourceMetadata.extraction_job_id == job.id,
                ExtractedSourceMetadata.verification_status == "UNVERIFIED",
            )
        ).all():
            db.delete(row)
        db.flush()

    try:
        raw_img = image_bytes
        if raw_img is None and evidence_file is not None:
            bucket = settings.s3_bucket_recordings if source_kind == "RECORDING_FRAME" else settings.s3_bucket_evidence
            raw_img = storage_service.get_bytes(bucket, evidence_file.object_key)
            if raw_img is None and bucket != settings.s3_bucket_evidence:
                raw_img = storage_service.get_bytes(settings.s3_bucket_evidence, evidence_file.object_key)
        if not raw_img:
            raise RuntimeError("Original screenshot bytes unavailable for extraction")

        engine = ocr_engine or get_default_ocr_engine()
        if hasattr(engine, "is_available") and not engine.is_available():  # type: ignore[attr-defined]
            raise RuntimeError(f"OCR engine '{engine.name}' is not available on this host")

        raw_text, blocks, overall_conf = extract_ocr_blocks(engine, raw_img, language_hint=language_hint)
        job.ocr_engine = engine.name
        job.raw_ocr_text = raw_text
        job.ocr_blocks_json = json.dumps(
            [
                {"text": b.text, "confidence": b.confidence, "bbox": b.bbox, "line_index": b.line_index}
                for b in blocks
            ]
        )
        job.overall_confidence = overall_conf

        parsed = parse_structured_ocr(blocks, raw_text, overall_conf)

        # Persist source metadata if any source details or text were extracted
        if parsed.platform_name or parsed.visible_url or parsed.conversation_or_post_ref or parsed.capture_timestamp_raw:
            db.add(
                ExtractedSourceMetadata(
                    extraction_job_id=job.id,
                    evidence_record_id=evidence_record.id,
                    evidence_file_id=evidence_file.id if evidence_file else None,
                    frame_id=frame_id,
                    incident_id=evidence_record.incident_id,
                    platform_name=parsed.platform_name,
                    visible_url=parsed.visible_url,
                    conversation_or_post_ref=parsed.conversation_or_post_ref,
                    capture_timestamp_raw=parsed.capture_timestamp_raw,
                    exact_visible_text=parsed.source_exact_text,
                    bbox_json=json.dumps(parsed.source_bbox) if parsed.source_bbox else None,
                    extraction_method=EXTRACTION_METHOD,
                    confidence=parsed.source_confidence or overall_conf,
                    verification_status="UNVERIFIED",
                )
            )

        # Persist accounts and map them for participant/message linking
        account_map: dict[str, ExtractedAccount] = {}
        for cand in parsed.accounts:
            acc = _upsert_extracted_account(
                db,
                job=job,
                ev=evidence_record,
                evidence_file_id=evidence_file.id if evidence_file else None,
                frame_id=frame_id,
                cand=cand,
            )
            key = _account_dedup_key(cand.display_name, cand.username_or_handle)
            if key:
                account_map[key] = acc
            if acc.dedup_key:
                account_map[acc.dedup_key] = acc

            # Participant record (avoid duplicate participant for same job + account + role)
            p_role = cand.participant_role if cand.participant_role in ("SENDER", "RECIPIENT", "PARTICIPANT") else "PARTICIPANT"
            existing_p = db.scalar(
                select(ExtractedParticipant).where(
                    ExtractedParticipant.evidence_record_id == evidence_record.id,
                    ExtractedParticipant.account_id == acc.id,
                    ExtractedParticipant.role == p_role,
                )
            )
            if existing_p is None:
                db.add(
                    ExtractedParticipant(
                        extraction_job_id=job.id,
                        evidence_record_id=evidence_record.id,
                        evidence_file_id=evidence_file.id if evidence_file else None,
                        frame_id=frame_id,
                        incident_id=evidence_record.incident_id,
                        account_id=acc.id,
                        participant_label=acc.display_name or acc.username_or_handle,
                        role=p_role,
                        exact_visible_text=cand.exact_visible_text,
                        bbox_json=json.dumps(cand.bbox) if cand.bbox else None,
                        extraction_method=EXTRACTION_METHOD,
                        confidence=cand.confidence or overall_conf,
                        verification_status="UNVERIFIED",
                    )
                )

        # Persist messages
        for idx, msg in enumerate(parsed.messages, start=1):
            s_key = _account_dedup_key(msg.sender_label, msg.sender_handle)
            s_acc = account_map.get(s_key) if s_key else None
            r_key = _account_dedup_key(msg.recipient_label, None)
            r_acc = account_map.get(r_key) if r_key else None
            if r_acc is None and msg.recipient_label:
                for k, a in account_map.items():
                    if a.display_name == msg.recipient_label or a.username_or_handle == msg.recipient_label:
                        r_acc = a
                        break
            db.add(
                ExtractedMessage(
                    extraction_job_id=job.id,
                    evidence_record_id=evidence_record.id,
                    evidence_file_id=evidence_file.id if evidence_file else None,
                    frame_id=frame_id,
                    incident_id=evidence_record.incident_id,
                    sender_account_id=s_acc.id if s_acc else None,
                    recipient_account_id=r_acc.id if r_acc else None,
                    sender_label=msg.sender_label,
                    recipient_label=msg.recipient_label,
                    sequence_no=idx,
                    message_content=msg.message_content,
                    visible_timestamp=msg.visible_timestamp,
                    platform_indicator=msg.platform_indicator or parsed.platform_name,
                    exact_visible_text=msg.exact_visible_text,
                    bbox_json=json.dumps(msg.bbox) if msg.bbox else None,
                    extraction_method=EXTRACTION_METHOD,
                    confidence=msg.confidence or overall_conf,
                    verification_status="UNVERIFIED",
                )
            )

        has_entities = bool(parsed.accounts or parsed.messages or parsed.platform_name or parsed.visible_url)
        ethiopic_unsupported = language_hint in ("am", "ti") and engine.name == "windows_ocr"
        if ethiopic_unsupported and not re.search(r"[\u1200-\u137F]", raw_text or ""):
            job.status = "PARTIALLY_COMPLETED"
            job.error_message = (
                f"Ethiopic OCR language pack ({language_hint}) is not installed on this host; "
                "original screenshot preserved safely without fabricating Ethiopic text."
            )
        elif not raw_text.strip():
            job.status = "PARTIALLY_COMPLETED"
            job.error_message = "No readable text detected in screenshot"
        elif not has_entities or (overall_conf is not None and overall_conf < 0.65):
            job.status = "PARTIALLY_COMPLETED"
        else:
            job.status = "COMPLETED"
        job.completed_at = datetime.now(timezone.utc)

        audit_service.record(
            db,
            action="evidence.extraction_completed",
            object_type="evidence_record",
            object_ref=evidence_record.evidence_ref,
            actor_user_id=actor_user_id,
            actor_type="USER" if actor_user_id else "SYSTEM",
            metadata={
                "job_id": str(job.id),
                "status": job.status,
                "account_count": len(parsed.accounts),
                "message_count": len(parsed.messages),
            },
        )
        db.flush()
        return job

    except Exception as exc:
        job.status = "FAILED"
        job.error_message = str(exc)[:500]
        job.completed_at = datetime.now(timezone.utc)
        audit_service.record(
            db,
            action="evidence.extraction_failed",
            object_type="evidence_record",
            object_ref=evidence_record.evidence_ref,
            actor_user_id=actor_user_id,
            actor_type="USER" if actor_user_id else "SYSTEM",
            metadata={"job_id": str(job.id), "error": job.error_message},
        )
        db.flush()
        return job


def serialize_extraction_summary(db: Session, evidence_record: EvidenceRecord) -> dict[str, Any]:
    jobs = db.scalars(
        select(EvidenceExtractionJob)
        .where(EvidenceExtractionJob.evidence_record_id == evidence_record.id)
        .order_by(EvidenceExtractionJob.created_at.desc())
    ).all()
    accounts = db.scalars(
        select(ExtractedAccount)
        .where(ExtractedAccount.evidence_record_id == evidence_record.id)
        .order_by(ExtractedAccount.extracted_at.asc())
    ).all()
    participants = db.scalars(
        select(ExtractedParticipant)
        .where(ExtractedParticipant.evidence_record_id == evidence_record.id)
        .order_by(ExtractedParticipant.extracted_at.asc())
    ).all()
    messages = db.scalars(
        select(ExtractedMessage)
        .where(ExtractedMessage.evidence_record_id == evidence_record.id)
        .order_by(ExtractedMessage.sequence_no.asc(), ExtractedMessage.extracted_at.asc())
    ).all()
    sources = db.scalars(
        select(ExtractedSourceMetadata)
        .where(ExtractedSourceMetadata.evidence_record_id == evidence_record.id)
        .order_by(ExtractedSourceMetadata.extracted_at.asc())
    ).all()
    corrections = db.scalars(
        select(ExtractionCorrection)
        .where(ExtractionCorrection.evidence_record_id == evidence_record.id)
        .order_by(ExtractionCorrection.corrected_at.desc())
    ).all()

    latest_job = jobs[0] if jobs else None
    return {
        "status": latest_job.status if latest_job else "PENDING",
        "latest_job": (
            {
                "id": str(latest_job.id),
                "source_kind": latest_job.source_kind,
                "status": latest_job.status,
                "ocr_engine": latest_job.ocr_engine,
                "extraction_method": latest_job.extraction_method,
                "overall_confidence": float(latest_job.overall_confidence) if latest_job.overall_confidence is not None else None,
                "error_message": latest_job.error_message,
                "attempt_count": latest_job.attempt_count,
                "raw_ocr_text": latest_job.raw_ocr_text,
                "evidence_file_id": str(latest_job.evidence_file_id) if latest_job.evidence_file_id else None,
                "frame_id": str(latest_job.frame_id) if latest_job.frame_id else None,
                "completed_at": latest_job.completed_at.isoformat() if latest_job.completed_at else None,
            }
            if latest_job
            else None
        ),
        "jobs": [
            {
                "id": str(j.id),
                "source_kind": j.source_kind,
                "status": j.status,
                "ocr_engine": j.ocr_engine,
                "extraction_method": j.extraction_method,
                "overall_confidence": float(j.overall_confidence) if j.overall_confidence is not None else None,
                "error_message": j.error_message,
                "attempt_count": j.attempt_count,
                "evidence_file_id": str(j.evidence_file_id) if j.evidence_file_id else None,
                "frame_id": str(j.frame_id) if j.frame_id else None,
                "completed_at": j.completed_at.isoformat() if j.completed_at else None,
            }
            for j in jobs
        ],
        "source_metadata": [
            {
                "id": str(s.id),
                "evidence_record_id": str(s.evidence_record_id),
                "evidence_file_id": str(s.evidence_file_id) if s.evidence_file_id else None,
                "frame_id": str(s.frame_id) if s.frame_id else None,
                "incident_id": str(s.incident_id) if s.incident_id else None,
                "platform_name": s.platform_name,
                "visible_url": s.visible_url,
                "conversation_or_post_ref": s.conversation_or_post_ref,
                "capture_timestamp_raw": s.capture_timestamp_raw,
                "exact_visible_text": s.exact_visible_text,
                "bbox": json.loads(s.bbox_json) if s.bbox_json else None,
                "extraction_method": s.extraction_method,
                "confidence": float(s.confidence) if s.confidence is not None else None,
                "verification_status": s.verification_status,
                "corrected_platform_name": s.corrected_platform_name,
                "corrected_visible_url": s.corrected_visible_url,
                "corrected_by": str(s.corrected_by) if s.corrected_by else None,
                "corrected_at": s.corrected_at.isoformat() if s.corrected_at else None,
                "verified_by": str(s.verified_by) if s.verified_by else None,
                "verified_at": s.verified_at.isoformat() if s.verified_at else None,
                "extracted_at": s.extracted_at.isoformat(),
            }
            for s in sources
        ],
        "accounts": [
            {
                "id": str(a.id),
                "evidence_record_id": str(a.evidence_record_id),
                "evidence_file_id": str(a.evidence_file_id) if a.evidence_file_id else None,
                "frame_id": str(a.frame_id) if a.frame_id else None,
                "incident_id": str(a.incident_id) if a.incident_id else None,
                "possible_duplicate_of_id": str(a.possible_duplicate_of_id) if a.possible_duplicate_of_id else None,
                "display_name": a.display_name,
                "username_or_handle": a.username_or_handle,
                "profile_name": a.profile_name,
                "visible_account_id": a.visible_account_id,
                "profile_url": a.profile_url,
                "bio_or_description": a.bio_or_description,
                "profile_image_ref": a.profile_image_ref,
                "participant_role": a.participant_role,
                "exact_visible_text": a.exact_visible_text,
                "bbox": json.loads(a.bbox_json) if a.bbox_json else None,
                "extraction_method": a.extraction_method,
                "confidence": float(a.confidence) if a.confidence is not None else None,
                "verification_status": a.verification_status,
                "corrected_display_name": a.corrected_display_name,
                "corrected_username_or_handle": a.corrected_username_or_handle,
                "corrected_participant_role": a.corrected_participant_role,
                "corrected_notes": a.corrected_notes,
                "corrected_by": str(a.corrected_by) if a.corrected_by else None,
                "corrected_at": a.corrected_at.isoformat() if a.corrected_at else None,
                "verified_by": str(a.verified_by) if a.verified_by else None,
                "verified_at": a.verified_at.isoformat() if a.verified_at else None,
                "extracted_at": a.extracted_at.isoformat(),
            }
            for a in accounts
        ],
        "participants": [
            {
                "id": str(p.id),
                "evidence_record_id": str(p.evidence_record_id),
                "account_id": str(p.account_id) if p.account_id else None,
                "participant_label": p.participant_label,
                "role": p.role,
                "exact_visible_text": p.exact_visible_text,
                "bbox": json.loads(p.bbox_json) if p.bbox_json else None,
                "extraction_method": p.extraction_method,
                "confidence": float(p.confidence) if p.confidence is not None else None,
                "verification_status": p.verification_status,
                "corrected_role": p.corrected_role,
                "corrected_label": p.corrected_label,
                "corrected_by": str(p.corrected_by) if p.corrected_by else None,
                "corrected_at": p.corrected_at.isoformat() if p.corrected_at else None,
                "extracted_at": p.extracted_at.isoformat(),
            }
            for p in participants
        ],
        "messages": [
            {
                "id": str(m.id),
                "evidence_record_id": str(m.evidence_record_id),
                "evidence_file_id": str(m.evidence_file_id) if m.evidence_file_id else None,
                "frame_id": str(m.frame_id) if m.frame_id else None,
                "sender_account_id": str(m.sender_account_id) if m.sender_account_id else None,
                "recipient_account_id": str(m.recipient_account_id) if m.recipient_account_id else None,
                "sender_label": m.sender_label,
                "recipient_label": m.recipient_label,
                "sequence_no": m.sequence_no,
                "message_content": m.message_content,
                "visible_timestamp": m.visible_timestamp,
                "platform_indicator": m.platform_indicator,
                "exact_visible_text": m.exact_visible_text,
                "bbox": json.loads(m.bbox_json) if m.bbox_json else None,
                "extraction_method": m.extraction_method,
                "confidence": float(m.confidence) if m.confidence is not None else None,
                "verification_status": m.verification_status,
                "corrected_sender_label": m.corrected_sender_label,
                "corrected_recipient_label": m.corrected_recipient_label,
                "corrected_message_content": m.corrected_message_content,
                "corrected_visible_timestamp": m.corrected_visible_timestamp,
                "corrected_by": str(m.corrected_by) if m.corrected_by else None,
                "corrected_at": m.corrected_at.isoformat() if m.corrected_at else None,
                "verified_by": str(m.verified_by) if m.verified_by else None,
                "verified_at": m.verified_at.isoformat() if m.verified_at else None,
                "extracted_at": m.extracted_at.isoformat(),
            }
            for m in messages
        ],
        "corrections": [
            {
                "id": str(c.id),
                "entity_type": c.entity_type,
                "entity_id": str(c.entity_id),
                "field_name": c.field_name,
                "original_value": c.original_value,
                "corrected_value": c.corrected_value,
                "verification_status": c.verification_status,
                "rationale": c.rationale,
                "corrected_by": str(c.corrected_by) if c.corrected_by else None,
                "corrected_at": c.corrected_at.isoformat(),
            }
            for c in corrections
        ],
    }

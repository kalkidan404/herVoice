from __future__ import annotations

import hashlib
import uuid
from datetime import datetime, timezone
from typing import Any, Optional

import rfc8785
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.system import AuditLog
from app.security.crypto import hmac_digest

GENESIS_HASH = "0" * 64

FORBIDDEN_LOG_KEYS = {
    "description",
    "contact_name",
    "contact_value",
    "tracking_code",
    "password",
    "token",
    "raw_ocr_text",
    "reviewed_text",
    "text_content",
    "mfa_secret",
    "filename",
    "original_name",
}


def _sanitize_metadata(metadata: Optional[dict[str, Any]]) -> dict[str, Any]:
    if not metadata:
        return {}
    clean: dict[str, Any] = {}
    for k, v in metadata.items():
        if k.lower() in FORBIDDEN_LOG_KEYS:
            continue
        clean[k] = v
    return clean


def compute_event_hash(
    previous_hash: str,
    sequence_no: int,
    actor_user_id: Optional[uuid.UUID],
    actor_type: str,
    action: str,
    object_type: str,
    object_ref: str,
    request_id: str,
    metadata_redacted: dict[str, Any],
    created_at_iso: str,
) -> str:
    payload = {
        "sequence_no": sequence_no,
        "actor_user_id": str(actor_user_id) if actor_user_id else None,
        "actor_type": actor_type,
        "action": action,
        "object_type": object_type,
        "object_ref": object_ref,
        "request_id": request_id,
        "metadata_redacted": metadata_redacted,
        "created_at": created_at_iso,
    }
    canonical_bytes = rfc8785.dumps(payload)
    h = hashlib.sha256()
    h.update(previous_hash.encode("ascii"))
    h.update(canonical_bytes)
    return h.hexdigest()


def record(
    db: Session,
    *,
    action: str,
    object_type: str,
    object_ref: str,
    actor_user_id: Optional[uuid.UUID] = None,
    actor_type: str = "USER",
    request_id: str = "system",
    client_ip: Optional[str] = None,
    metadata: Optional[dict[str, Any]] = None,
) -> AuditLog:
    max_seq = db.scalar(select(func.max(AuditLog.sequence_no))) or 0
    next_seq = max_seq + 1
    prev_hash = GENESIS_HASH
    if max_seq > 0:
        prev_row = db.scalar(select(AuditLog).where(AuditLog.sequence_no == max_seq))
        if prev_row:
            prev_hash = prev_row.event_hash

    now = datetime.now(timezone.utc).replace(microsecond=0)
    created_at_iso = now.isoformat().replace("+00:00", "Z")
    clean_meta = _sanitize_metadata(metadata)
    event_hash = compute_event_hash(
        previous_hash=prev_hash,
        sequence_no=next_seq,
        actor_user_id=actor_user_id,
        actor_type=actor_type,
        action=action,
        object_type=object_type,
        object_ref=object_ref,
        request_id=request_id,
        metadata_redacted=clean_meta,
        created_at_iso=created_at_iso,
    )
    entry = AuditLog(
        sequence_no=next_seq,
        actor_user_id=actor_user_id,
        actor_type=actor_type,
        action=action,
        object_type=object_type,
        object_ref=object_ref,
        request_id=request_id,
        ip_hmac=hmac_digest(client_ip) if client_ip else None,
        metadata_redacted=clean_meta,
        previous_hash=prev_hash,
        event_hash=event_hash,
        created_at=now,
    )
    db.add(entry)
    db.flush()
    return entry


def verify_audit_chain(db: Session) -> dict[str, Any]:
    rows = db.scalars(select(AuditLog).order_by(AuditLog.sequence_no.asc())).all()
    prev_hash = GENESIS_HASH
    for idx, row in enumerate(rows, start=1):
        if row.sequence_no != idx:
            return {"valid": False, "checked_count": idx - 1, "broken_sequence": row.sequence_no, "reason": "SEQUENCE_GAP"}
        if row.previous_hash != prev_hash:
            return {"valid": False, "checked_count": idx - 1, "broken_sequence": row.sequence_no, "reason": "PREV_HASH_MISMATCH"}
        dt = row.created_at
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        created_at_iso = dt.replace(microsecond=0).isoformat().replace("+00:00", "Z")
        expected = compute_event_hash(
            previous_hash=prev_hash,
            sequence_no=row.sequence_no,
            actor_user_id=row.actor_user_id,
            actor_type=row.actor_type,
            action=row.action,
            object_type=row.object_type,
            object_ref=row.object_ref,
            request_id=row.request_id,
            metadata_redacted=row.metadata_redacted,
            created_at_iso=created_at_iso,
        )
        if row.event_hash != expected:
            return {"valid": False, "checked_count": idx - 1, "broken_sequence": row.sequence_no, "reason": "EVENT_HASH_MISMATCH"}
        prev_hash = row.event_hash
    return {"valid": True, "checked_count": len(rows), "broken_sequence": None, "reason": None}

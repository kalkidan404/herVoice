from __future__ import annotations

import hashlib
import uuid
from datetime import datetime, timezone
from typing import Any, Optional

import rfc8785
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.evidence import EvidenceFile, EvidenceRecord
from app.models.osint import ContentItem, ContentSnapshot
from app.services.storage_service import storage_service

GENESIS_CHAIN = "0" * 64


def canonical_json_bytes(payload: dict[str, Any]) -> bytes:
    return rfc8785.dumps(payload)


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def create_snapshot(
    db: Session,
    *,
    content_item: ContentItem,
    captured_by: Optional[uuid.UUID] = None,
    source_response_ref: Optional[str] = None,
) -> ContentSnapshot:
    existing = db.scalars(
        select(ContentSnapshot)
        .where(ContentSnapshot.content_item_id == content_item.id)
        .order_by(ContentSnapshot.snapshot_version.desc())
    ).all()
    next_ver = (existing[0].snapshot_version + 1) if existing else 1
    prev_chain = existing[0].snapshot_chain_hash if existing else GENESIS_CHAIN

    now = datetime.now(timezone.utc).replace(microsecond=0)
    captured_iso = now.isoformat().replace("+00:00", "Z")
    pub_iso = None
    if content_item.published_at:
        dt = content_item.published_at
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        pub_iso = dt.replace(microsecond=0).isoformat().replace("+00:00", "Z")

    canonical_payload = {
        "schema": "sv.capture.v1",
        "content_item_id": str(content_item.id),
        "snapshot_version": next_ver,
        "platform": content_item.platform,
        "platform_content_id": content_item.platform_content_id,
        "canonical_url": content_item.canonical_url,
        "published_at": pub_iso,
        "captured_at": captured_iso,
        "text_content": content_item.text_content,
        "missing_fields": content_item.missing_fields,
        "source_mode": content_item.source_mode,
    }
    canonical_sha = sha256_hex(canonical_json_bytes(canonical_payload))
    chain_sha = sha256_hex((prev_chain + canonical_sha).encode("ascii"))

    snap = ContentSnapshot(
        content_item_id=content_item.id,
        snapshot_version=next_ver,
        canonical_payload=canonical_payload,
        canonical_sha256=canonical_sha,
        previous_snapshot_hash=prev_chain,
        snapshot_chain_hash=chain_sha,
        captured_at=now,
        captured_by=captured_by,
        source_response_ref=source_response_ref,
        mode=content_item.mode,
    )
    db.add(snap)
    db.flush()
    return snap


def compute_evidence_manifest(db: Session, record: EvidenceRecord) -> tuple[dict[str, Any], str]:
    files = db.scalars(
        select(EvidenceFile)
        .where(EvidenceFile.evidence_record_id == record.id)
        .order_by(EvidenceFile.created_at.asc())
    ).all()
    snap = db.get(ContentSnapshot, record.snapshot_id) if record.snapshot_id else None
    manifest = {
        "schema": "sv.manifest.v1",
        "evidence_ref": record.evidence_ref,
        "mode": record.mode,
        "snapshot_id": str(snap.id) if snap else None,
        "snapshot_chain_hash": snap.snapshot_chain_hash if snap else None,
        "files": [
            {
                "id": str(f.id),
                "role": f.file_role,
                "sha256": f.sha256,
                "size_bytes": f.size_bytes,
                "purged": f.purged_at is not None,
            }
            for f in files
        ],
    }
    manifest_hash = sha256_hex(canonical_json_bytes(manifest))
    return manifest, manifest_hash


def verify_evidence_integrity(db: Session, record: EvidenceRecord) -> dict[str, Any]:
    issues: list[str] = []
    limitations: list[str] = [
        "SHA-256 verification proves stored file/record bytes have not changed since hashing; it does not independently prove original source authenticity or legal admissibility."
    ]
    settings = get_settings()

    if record.snapshot_id:
        snap = db.get(ContentSnapshot, record.snapshot_id)
        if snap is None:
            issues.append("SNAPSHOT_MISSING")
        else:
            recomputed = sha256_hex(canonical_json_bytes(snap.canonical_payload))
            if recomputed != snap.canonical_sha256:
                issues.append("SNAPSHOT_CANONICAL_HASH_MISMATCH")
            prev = snap.previous_snapshot_hash or GENESIS_CHAIN
            expected_chain = sha256_hex((prev + recomputed).encode("ascii"))
            if expected_chain != snap.snapshot_chain_hash:
                issues.append("SNAPSHOT_CHAIN_HASH_MISMATCH")

    files = db.scalars(select(EvidenceFile).where(EvidenceFile.evidence_record_id == record.id)).all()
    for f in files:
        if f.purged_at is not None:
            limitations.append(f"FILE_PURGED:{f.id}")
            continue
        bucket = (
            settings.s3_bucket_recordings
            if (f.object_key.startswith("recordings/") or f.object_key.startswith("frames/"))
            else settings.s3_bucket_evidence
        )
        raw = storage_service.get_bytes(bucket, f.object_key)
        if raw is None:
            issues.append(f"FILE_MISSING:{f.id}")
        elif sha256_hex(raw) != f.sha256:
            issues.append(f"FILE_HASH_MISMATCH:{f.id}")

    _, current_manifest_hash = compute_evidence_manifest(db, record)
    if record.manifest_sha256 and current_manifest_hash != record.manifest_sha256:
        issues.append("MANIFEST_HASH_MISMATCH")

    return {
        "evidence_ref": record.evidence_ref,
        "status": "PASS" if not issues else "FAIL",
        "issues": issues,
        "limitations": limitations,
        "manifest_sha256": current_manifest_hash,
    }

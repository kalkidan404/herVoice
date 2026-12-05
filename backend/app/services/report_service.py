from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.evidence import EvidenceRecord, EvidenceReport, ReportEvidence, Review
from app.models.identity import User
from app.models.osint import Classification, ContentItem, ContentSnapshot
from app.models.system import AuditLog
from app.reports.pdf_generator import render_evidence_report_pdf
from app.services import audit_service
from app.services.storage_service import storage_service


def generate_report_pdf(db: Session, report_id: uuid.UUID) -> EvidenceReport | None:
    report = db.get(EvidenceReport, report_id)
    if report is None:
        return None
    settings = get_settings()
    user = db.get(User, report.generated_by)
    links = db.scalars(
        select(ReportEvidence).where(ReportEvidence.report_id == report.id).order_by(ReportEvidence.position.asc())
    ).all()

    items_data: list[dict[str, Any]] = []
    for link in links:
        ev = db.get(EvidenceRecord, link.evidence_record_id)
        if ev is None:
            continue
        ci = db.get(ContentItem, ev.content_item_id) if ev.content_item_id else None
        snap = db.get(ContentSnapshot, ev.snapshot_id) if ev.snapshot_id else None
        clf = (
            db.scalar(
                select(Classification)
                .where(Classification.content_item_id == ci.id)
                .order_by(Classification.created_at.desc())
            )
            if ci
            else None
        )
        rev = db.scalar(
            select(Review).where(Review.evidence_record_id == ev.id).order_by(Review.reviewed_at.desc())
        )
        items_data.append(
            {
                "evidence_ref": ev.evidence_ref,
                "status": ev.status,
                "source_url": ci.canonical_url if ci else None,
                "snapshot_sha256": snap.canonical_sha256 if snap else None,
                "text_excerpt": ci.text_content if ci else None,
                "ai_category": clf.category if clf else None,
                "ai_score": float(clf.model_score) if clf else None,
                "review_decision": rev.decision if rev else None,
                "review_rationale": rev.rationale if rev else None,
            }
        )

    audit_rows = db.scalars(select(AuditLog).order_by(AuditLog.sequence_no.desc()).limit(25)).all()
    audit_events = [
        {
            "sequence_no": a.sequence_no,
            "created_at": a.created_at.isoformat(),
            "action": a.action,
            "object_type": a.object_type,
            "object_ref": a.object_ref,
            "event_hash": a.event_hash,
        }
        for a in audit_rows
    ]

    pdf_bytes, pdf_sha256 = render_evidence_report_pdf(
        report_ref=report.report_ref,
        mode=report.mode,
        generated_by_email=user.email_norm if user else "system",
        manifest_sha256=report.manifest_sha256,
        items=items_data,
        audit_events=audit_events,
    )
    storage_service.put_bytes(settings.s3_bucket_reports, report.pdf_object_key, pdf_bytes)
    report.pdf_sha256 = pdf_sha256
    audit_service.record(
        db,
        action="report.generated",
        object_type="evidence_report",
        object_ref=report.report_ref,
        actor_user_id=report.generated_by,
        metadata={"mode": report.mode, "pdf_sha256": pdf_sha256},
    )
    db.commit()
    return report


def handle_render_report_pdf(db: Session, payload: dict[str, Any]) -> None:
    generate_report_pdf(db, uuid.UUID(str(payload["report_id"])))

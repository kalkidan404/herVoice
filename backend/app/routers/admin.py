from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import get_db
from app.models.evidence import EvidenceRecord, EvidenceReport
from app.models.incidents import DeletionRequest, Incident
from app.models.osint import CollectionJob
from app.models.recording import RecordingSession
from app.models.system import AuditLog, SystemSetting
from app.services import audit_service, auth_service

router = APIRouter(tags=["admin"])


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class PatchSettingsRequest(StrictModel):
    updates: dict[str, Any]


class DeletionDecisionRequest(StrictModel):
    decision: str  # APPROVED | REJECTED
    reason: str


@router.get("/dashboard/summary")
def dashboard_summary(
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("incident.read")),
    db: Session = Depends(get_db),
):
    return {
        "incidents_total": db.scalar(select(func.count(Incident.id))) or 0,
        "evidence_pending": db.scalar(
            select(func.count(EvidenceRecord.id)).where(
                EvidenceRecord.status.in_(["NEWLY_DETECTED", "PENDING_REVIEW", "UNDER_REVIEW"])
            )
        )
        or 0,
        "collection_jobs": db.scalar(select(func.count(CollectionJob.id))) or 0,
        "recording_sessions": db.scalar(select(func.count(RecordingSession.id))) or 0,
        "reports_total": db.scalar(select(func.count(EvidenceReport.id))) or 0,
    }


@router.get("/admin/settings")
def get_settings_endpoint(
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("settings.manage")),
    db: Session = Depends(get_db),
):
    rows = db.scalars(select(SystemSetting)).all()
    return {"settings": {r.key: r.value_json for r in rows}}


@router.patch("/admin/settings")
def patch_settings_endpoint(
    body: PatchSettingsRequest,
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("settings.manage")),
    db: Session = Depends(get_db),
):
    for k, v in body.updates.items():
        row = db.get(SystemSetting, k)
        if row is None:
            row = SystemSetting(key=k, value_json=v if isinstance(v, dict) else {"value": v}, updated_by=ctx.user.id)
            db.add(row)
        else:
            row.value_json = v if isinstance(v, dict) else {"value": v}
            row.updated_by = ctx.user.id
    audit_service.record(
        db,
        action="admin.settings_updated",
        object_type="system_settings",
        object_ref="global",
        actor_user_id=ctx.user.id,
        metadata={"keys": list(body.updates.keys())},
    )
    db.commit()
    return {"status": "updated"}


@router.get("/admin/audit")
def list_audit_logs(
    limit: int = 50,
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("audit.read")),
    db: Session = Depends(get_db),
):
    rows = db.scalars(select(AuditLog).order_by(AuditLog.sequence_no.desc()).limit(min(limit, 100))).all()
    return {
        "items": [
            {
                "sequence_no": a.sequence_no,
                "actor_user_id": str(a.actor_user_id) if a.actor_user_id else None,
                "actor_type": a.actor_type,
                "action": a.action,
                "object_type": a.object_type,
                "object_ref": a.object_ref,
                "metadata_redacted": a.metadata_redacted,
                "event_hash": a.event_hash,
                "created_at": a.created_at.isoformat(),
            }
            for a in rows
        ],
        "next_cursor": None,
    }


@router.post("/admin/audit/verify")
def verify_audit(
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("audit.read")),
    db: Session = Depends(get_db),
):
    return audit_service.verify_audit_chain(db)


@router.get("/admin/deletion-requests")
def list_deletion_requests(
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("retention.manage")),
    db: Session = Depends(get_db),
):
    rows = db.scalars(select(DeletionRequest).order_by(DeletionRequest.requested_at.desc())).all()
    return {
        "items": [
            {
                "id": str(d.id),
                "incident_id": str(d.incident_id),
                "status": d.status,
                "requested_at": d.requested_at.isoformat(),
            }
            for d in rows
        ],
        "next_cursor": None,
    }


@router.post("/admin/deletion-requests/{req_id}/decision")
def decide_deletion_request(
    req_id: uuid.UUID,
    body: DeletionDecisionRequest,
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("retention.manage")),
    db: Session = Depends(get_db),
):
    dr = db.get(DeletionRequest, req_id)
    if dr is None:
        raise HTTPException(status_code=404, detail="Deletion request not found")
    dr.status = body.decision
    dr.reviewed_by = ctx.user.id
    dr.completed_at = datetime.now(timezone.utc)
    dr.decision_reason = body.reason
    if body.decision == "APPROVED":
        inc = db.get(Incident, dr.incident_id)
        if inc:
            inc.status = "DELETED"
            inc.description_enc = None
            inc.contact_name_enc = None
            inc.contact_value_enc = None
            inc.deleted_at = datetime.now(timezone.utc)
    db.commit()
    return {"id": str(dr.id), "status": dr.status}


@router.post("/admin/jobs/retention-sweep")
def run_retention_sweep(
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("retention.manage")),
    db: Session = Depends(get_db),
):
    now = datetime.now(timezone.utc)
    expired = db.scalars(
        select(Incident).where(Incident.retention_due_at <= now, Incident.deleted_at.is_(None))
    ).all()
    purged_count = 0
    for inc in expired:
        inc.status = "DELETED"
        inc.description_enc = None
        inc.contact_name_enc = None
        inc.contact_value_enc = None
        inc.deleted_at = now
        purged_count += 1
    audit_service.record(
        db,
        action="retention.sweep_completed",
        object_type="system",
        object_ref="retention_sweep",
        actor_user_id=ctx.user.id,
        metadata={"purged_incidents": purged_count},
    )
    db.commit()
    return {"purged_incidents": purged_count}

from __future__ import annotations

import secrets
import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.connectors.base import resolve_url
from app.db import get_db
from app.jobs.queue import enqueue
from app.models.incidents import (
    DeletionRequest,
    Incident,
    IncidentFile,
    IncidentLink,
    IncidentStatusHistory,
)
from app.models.osint import CollectionJob
from app.security.crypto import (
    decrypt_field,
    dummy_verify,
    encrypt_field,
    hash_password,
    hmac_digest,
    verify_password,
)
from app.services import audit_service, auth_service
from app.services.storage_service import storage_service
from app.services.upload_service import validate_and_quarantine_bytes

router = APIRouter(tags=["reporting"])


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class LinkInput(StrictModel):
    url: str = Field(min_length=8, max_length=1000)
    link_role: str = Field(default="content", pattern="^(content|profile)$")


class SubmitReportRequest(StrictModel):
    incident_type: str = Field(min_length=2, max_length=80)
    description: Optional[str] = Field(default=None, max_length=5000)
    reporter_is_target: Optional[bool] = None
    consent_contact: bool = False
    consent_evidence_review: bool = True
    consent_disclosure: bool = False
    contact_name: Optional[str] = Field(default=None, max_length=120)
    contact_value: Optional[str] = Field(default=None, max_length=200)
    links: list[LinkInput] = Field(default_factory=list, max_length=10)
    upload_ids: list[uuid.UUID] = Field(default_factory=list, max_length=5)


class TrackReportRequest(StrictModel):
    public_ref: str = Field(min_length=4, max_length=32)
    tracking_code: str = Field(min_length=4, max_length=64)


class DeletionRequestInput(StrictModel):
    public_ref: str = Field(min_length=4, max_length=32)
    tracking_code: str = Field(min_length=4, max_length=64)
    confirm: bool = True


class UpdateIncidentRequest(StrictModel):
    status: str = Field(pattern="^(RECEIVED|TRIAGE|IN_REVIEW|INFO_REQUESTED|CLOSED)$")


class RevealContactRequest(StrictModel):
    reason: str = Field(min_length=5, max_length=300)


@router.post("/reports", status_code=status.HTTP_201_CREATED)
def submit_report(
    body: SubmitReportRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    if not body.consent_evidence_review:
        raise HTTPException(status_code=400, detail="Evidence review consent is required")

    public_ref = f"TFG-{secrets.token_hex(4).upper()}"
    tracking_code = secrets.token_urlsafe(12)
    now = datetime.now(timezone.utc)

    contact_name_enc = encrypt_field(body.contact_name) if (body.consent_contact and body.contact_name) else None
    contact_val_enc = encrypt_field(body.contact_value) if (body.consent_contact and body.contact_value) else None

    inc = Incident(
        public_ref=public_ref,
        mode="REAL",
        status="RECEIVED",
        incident_type=body.incident_type,
        description_enc=encrypt_field(body.description) if body.description else None,
        reporter_is_target=body.reporter_is_target,
        consent_contact=body.consent_contact,
        consent_evidence_review=body.consent_evidence_review,
        consent_disclosure=False,  # privacy-protective default
        contact_name_enc=contact_name_enc,
        contact_value_enc=contact_val_enc,
        tracking_secret_hash=hash_password(tracking_code),
        retention_due_at=now + timedelta(days=90),
    )
    db.add(inc)
    db.flush()

    db.add(
        IncidentStatusHistory(
            incident_id=inc.id,
            from_status=None,
            to_status="RECEIVED",
            reason_code="REPORT_SUBMITTED",
        )
    )

    for lnk in body.links:
        try:
            resolved = resolve_url(lnk.url)
            platform = resolved.platform
            canonical = resolved.canonical_url
        except ValueError:
            platform = "other"
            canonical = lnk.url.strip()
        db.add(IncidentLink(incident_id=inc.id, url=canonical, platform=platform, link_role=lnk.link_role))

    for uid in body.upload_ids:
        f = db.get(IncidentFile, uid)
        if f and f.incident_id is None:
            f.incident_id = inc.id

    audit_service.record(
        db,
        action="incident.create",
        object_type="incident",
        object_ref=public_ref,
        actor_type="PUBLIC",
        request_id=getattr(request.state, "request_id", "unknown"),
        client_ip=request.client.host if request.client else None,
    )
    db.commit()
    response.headers["Cache-Control"] = "no-store"
    return {
        "public_ref": public_ref,
        "tracking_code": tracking_code,
        "status": "RECEIVED",
        "message": "Save the tracking code securely. It cannot be displayed again.",
    }


@router.post("/reports/{public_ref}/uploads", status_code=status.HTTP_201_CREATED)
def create_upload_slot(public_ref: str, db: Session = Depends(get_db)):
    slot = IncidentFile(
        public_ref_pending=public_ref,
        object_key=storage_service.generate_random_key(prefix="quarantine"),
        media_type_detected="application/octet-stream",
        size_bytes=0,
        sha256="0" * 64,
        scan_status="QUARANTINED",
        processing_status="AWAITING_BINARY",
    )
    db.add(slot)
    db.commit()
    return {"upload_id": str(slot.id), "scan_status": slot.scan_status}


@router.put("/reports/{public_ref}/uploads/{upload_id}")
async def upload_binary(
    public_ref: str,
    upload_id: uuid.UUID,
    request: Request,
    db: Session = Depends(get_db),
):
    slot = db.get(IncidentFile, upload_id)
    if slot is None:
        raise HTTPException(status_code=404, detail="Upload slot not found")
    data = await request.body()
    try:
        mime, sha256 = validate_and_quarantine_bytes(data)
    except ValueError as exc:
        raise HTTPException(status_code=415, detail=str(exc))

    settings = get_settings()
    storage_service.put_bytes(settings.s3_bucket_quarantine, slot.object_key, data)
    slot.media_type_detected = mime
    slot.size_bytes = len(data)
    slot.sha256 = sha256
    slot.scan_status = "QUARANTINED"
    slot.processing_status = "SCANNING"
    inc = db.scalar(select(Incident).where(Incident.public_ref == public_ref))
    if inc:
        slot.incident_id = inc.id
    enqueue(db, job_type="malware_scan", payload={"file_id": str(slot.id)})
    db.commit()
    return {"upload_id": str(slot.id), "scan_status": slot.scan_status, "sha256": sha256}


@router.get("/reports/{public_ref}/uploads/{upload_id}/status")
def upload_status(public_ref: str, upload_id: uuid.UUID, db: Session = Depends(get_db)):
    slot = db.get(IncidentFile, upload_id)
    if slot is None:
        raise HTTPException(status_code=404, detail="Upload not found")
    return {
        "upload_id": str(slot.id),
        "scan_status": slot.scan_status,
        "processing_status": slot.processing_status,
    }


@router.post("/reports/track")
def track_report(body: TrackReportRequest, db: Session = Depends(get_db)):
    inc = db.scalar(select(Incident).where(Incident.public_ref == body.public_ref.strip()))
    if inc is None:
        dummy_verify()
        raise HTTPException(status_code=401, detail="Invalid reference or tracking code")
    if not verify_password(body.tracking_code, inc.tracking_secret_hash):
        raise HTTPException(status_code=401, detail="Invalid reference or tracking code")
    return {
        "status": inc.status,
        "last_updated_at": inc.updated_at.isoformat(),
        "message": "Your report is in our workflow. Contact details and evidence remain protected.",
    }


@router.post("/reports/deletion-requests", status_code=status.HTTP_202_ACCEPTED)
def request_deletion(body: DeletionRequestInput, db: Session = Depends(get_db)):
    if not body.confirm:
        raise HTTPException(status_code=400, detail="Confirmation required")
    inc = db.scalar(select(Incident).where(Incident.public_ref == body.public_ref.strip()))
    if inc is not None and verify_password(body.tracking_code, inc.tracking_secret_hash):
        inc.status = "DELETION_PENDING"
        db.add(
            DeletionRequest(
                incident_id=inc.id,
                request_token_hash=hmac_digest(body.tracking_code),
                status="PENDING",
            )
        )
        db.commit()
    else:
        dummy_verify()
    return {"message": "If the reference and tracking code are valid, a deletion request has been recorded."}


@router.get("/incidents")
def list_incidents(
    status_filter: Optional[str] = None,
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("incident.read")),
    db: Session = Depends(get_db),
):
    stmt = select(Incident).order_by(Incident.created_at.desc())
    if status_filter:
        stmt = stmt.where(Incident.status == status_filter)
    rows = db.scalars(stmt).all()
    return {
        "items": [
            {
                "id": str(i.id),
                "public_ref": i.public_ref,
                "mode": i.mode,
                "status": i.status,
                "incident_type": i.incident_type,
                "assigned_to": str(i.assigned_to) if i.assigned_to else None,
                "created_at": i.created_at.isoformat(),
            }
            for i in rows
        ],
        "next_cursor": None,
    }


@router.get("/incidents/{incident_id}")
def get_incident(
    incident_id: uuid.UUID,
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("incident.read")),
    db: Session = Depends(get_db),
):
    inc = db.get(Incident, incident_id)
    if inc is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    return {
        "id": str(inc.id),
        "public_ref": inc.public_ref,
        "mode": inc.mode,
        "status": inc.status,
        "incident_type": inc.incident_type,
        "description": decrypt_field(inc.description_enc),
        "reporter_is_target": inc.reporter_is_target,
        "consent_contact": inc.consent_contact,
        "has_contact": inc.contact_value_enc is not None,
        "links": [{"id": str(l.id), "url": l.url, "platform": l.platform, "link_role": l.link_role} for l in inc.links],
        "files": [
            {
                "id": str(f.id),
                "media_type": f.media_type_detected,
                "size_bytes": f.size_bytes,
                "sha256": f.sha256,
                "scan_status": f.scan_status,
            }
            for f in inc.files
        ],
        "created_at": inc.created_at.isoformat(),
    }


@router.patch("/incidents/{incident_id}")
def update_incident(
    incident_id: uuid.UUID,
    body: UpdateIncidentRequest,
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("incident.manage")),
    db: Session = Depends(get_db),
):
    inc = db.get(Incident, incident_id)
    if inc is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    old = inc.status
    inc.status = body.status
    db.add(
        IncidentStatusHistory(
            incident_id=inc.id,
            from_status=old,
            to_status=body.status,
            changed_by=ctx.user.id,
            reason_code="STAFF_UPDATE",
        )
    )
    db.commit()
    return {"id": str(inc.id), "status": inc.status}


@router.post("/incidents/{incident_id}/contact/reveal")
def reveal_contact(
    incident_id: uuid.UUID,
    body: RevealContactRequest,
    request: Request,
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("incident.contact.reveal")),
    db: Session = Depends(get_db),
):
    inc = db.get(Incident, incident_id)
    if inc is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    audit_service.record(
        db,
        action="incident.contact_revealed",
        object_type="incident",
        object_ref=inc.public_ref,
        actor_user_id=ctx.user.id,
        request_id=getattr(request.state, "request_id", "unknown"),
        metadata={"reason_length": len(body.reason)},
    )
    db.commit()
    return {
        "contact_name": decrypt_field(inc.contact_name_enc),
        "contact_value": decrypt_field(inc.contact_value_enc),
    }


@router.get("/incidents/{incident_id}/files/{file_id}")
def get_incident_file(
    incident_id: uuid.UUID,
    file_id: uuid.UUID,
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("evidence.read")),
    db: Session = Depends(get_db),
):
    f = db.get(IncidentFile, file_id)
    if f is None or f.incident_id != incident_id:
        raise HTTPException(status_code=404, detail="File not found")
    if f.scan_status != "CLEAN" or f.purged_at is not None:
        raise HTTPException(status_code=403, detail="File is quarantined, infected, or purged")
    settings = get_settings()
    key = f.derivative_object_key or f.object_key
    bucket = settings.s3_bucket_evidence if f.derivative_object_key else settings.s3_bucket_quarantine
    data = storage_service.get_bytes(bucket, key)
    if data is None:
        raise HTTPException(status_code=404, detail="File missing from storage")
    return Response(content=data, media_type=f.media_type_detected)

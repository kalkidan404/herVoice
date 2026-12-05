from __future__ import annotations

import uuid
from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.pipeline import ClassificationPipeline, detect_language
from app.ai.taxonomy import AI_DISCLAIMER
from app.ai.types import ClassifyInput
from app.connectors.base import resolve_url
from app.db import get_db
from app.jobs.queue import enqueue
from app.models.osint import Classification, CollectionJob, ContentItem, ContentSnapshot, PublicAccount
from app.services import audit_service, auth_service
from app.services.classification_service import classify_content_items

router = APIRouter(tags=["collection"])


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class CreateCollectionJobRequest(StrictModel):
    platform: str = Field(pattern="^(youtube|demo|manual)$")
    target_type: str = Field(pattern="^(VIDEO|CHANNEL|POST|COMMENT_THREAD|MANUAL_CAPTURE)$")
    target_url: str = Field(min_length=8, max_length=1000)
    scope: dict[str, Any] = Field(default_factory=dict)
    incident_id: Optional[uuid.UUID] = None
    mode: str = Field(default="REAL", pattern="^(DEMO|REAL)$")


class RunClassificationRequest(StrictModel):
    content_item_ids: list[uuid.UUID] = Field(min_length=1, max_length=32)


class PreviewClassificationRequest(StrictModel):
    text: str = Field(min_length=1, max_length=2000)
    platform: str = Field(default="youtube", max_length=64)


@router.post("/collection/jobs", status_code=status.HTTP_201_CREATED)
def create_collection_job(
    body: CreateCollectionJobRequest,
    request: Request,
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("collection.manage")),
    db: Session = Depends(get_db),
):
    if body.platform != "demo":
        try:
            resolved = resolve_url(body.target_url)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))
        if resolved.platform != body.platform:
            raise HTTPException(status_code=400, detail="URL host does not match platform")
        canonical = resolved.canonical_url
    else:
        canonical = body.target_url

    max_comments = min(int(body.scope.get("max_comments", 100)), 2000)
    scope = {"max_comments": max_comments}

    job = CollectionJob(
        incident_id=body.incident_id,
        mode="DEMO" if body.platform == "demo" else body.mode,
        platform=body.platform,
        target_type=body.target_type,
        target_url=canonical,
        scope_json=scope,
        status="QUEUED",
        requested_by=ctx.user.id,
    )
    db.add(job)
    db.flush()

    job_type = "demo_load" if body.platform == "demo" else ("scan_video_comments" if body.target_type == "VIDEO" else "collect_url")
    enqueue(db, job_type=job_type, payload={"collection_job_id": str(job.id)})
    audit_service.record(
        db,
        action="collection.job_created",
        object_type="collection_job",
        object_ref=str(job.id),
        actor_user_id=ctx.user.id,
        request_id=getattr(request.state, "request_id", "unknown"),
        metadata={"platform": body.platform, "mode": job.mode},
    )
    db.commit()
    return {
        "id": str(job.id),
        "status": job.status,
        "platform": job.platform,
        "target_url": job.target_url,
        "mode": job.mode,
    }


@router.get("/collection/jobs")
def list_collection_jobs(
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("collection.manage")),
    db: Session = Depends(get_db),
):
    rows = db.scalars(select(CollectionJob).order_by(CollectionJob.created_at.desc())).all()
    return {
        "items": [
            {
                "id": str(j.id),
                "platform": j.platform,
                "target_type": j.target_type,
                "target_url": j.target_url,
                "status": j.status,
                "mode": j.mode,
                "quota_units": j.quota_units,
                "error_code": j.error_code,
                "created_at": j.created_at.isoformat(),
            }
            for j in rows
        ],
        "next_cursor": None,
    }


@router.get("/collection/jobs/{job_id}")
def get_collection_job(
    job_id: uuid.UUID,
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("collection.manage")),
    db: Session = Depends(get_db),
):
    j = db.get(CollectionJob, job_id)
    if j is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return {
        "id": str(j.id),
        "platform": j.platform,
        "target_type": j.target_type,
        "target_url": j.target_url,
        "status": j.status,
        "mode": j.mode,
        "quota_units": j.quota_units,
        "error_code": j.error_code,
        "created_at": j.created_at.isoformat(),
    }


@router.post("/collection/jobs/{job_id}/cancel")
def cancel_collection_job(
    job_id: uuid.UUID,
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("collection.manage")),
    db: Session = Depends(get_db),
):
    j = db.get(CollectionJob, job_id)
    if j is None:
        raise HTTPException(status_code=404, detail="Job not found")
    if j.status in ("QUEUED", "RUNNING"):
        j.status = "CANCELLED"
        db.commit()
    return {"id": str(j.id), "status": j.status}


@router.get("/content-items")
def list_content_items(
    platform: Optional[str] = None,
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("content.read_restricted")),
    db: Session = Depends(get_db),
):
    stmt = select(ContentItem).order_by(ContentItem.collected_at.desc())
    if platform:
        stmt = stmt.where(ContentItem.platform == platform)
    rows = db.scalars(stmt).all()
    return {
        "items": [
            {
                "id": str(c.id),
                "platform": c.platform,
                "content_type": c.content_type,
                "canonical_url": c.canonical_url,
                "text_content": c.text_content,
                "missing_fields": c.missing_fields,
                "source_mode": c.source_mode,
                "mode": c.mode,
                "collected_at": c.collected_at.isoformat(),
            }
            for c in rows
        ],
        "next_cursor": None,
    }


@router.get("/content-items/{content_id}")
def get_content_item(
    content_id: uuid.UUID,
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("content.read_restricted")),
    db: Session = Depends(get_db),
):
    c = db.get(ContentItem, content_id)
    if c is None:
        raise HTTPException(status_code=404, detail="Content item not found")
    return {
        "id": str(c.id),
        "platform": c.platform,
        "platform_content_id": c.platform_content_id,
        "content_type": c.content_type,
        "canonical_url": c.canonical_url,
        "published_at": c.published_at.isoformat() if c.published_at else None,
        "collected_at": c.collected_at.isoformat(),
        "language_code": c.language_code,
        "text_content": c.text_content,
        "missing_fields": c.missing_fields,
        "source_mode": c.source_mode,
        "mode": c.mode,
        "public_account_id": str(c.public_account_id) if c.public_account_id else None,
    }


@router.get("/content-items/{content_id}/snapshots")
def list_snapshots(
    content_id: uuid.UUID,
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("evidence.read")),
    db: Session = Depends(get_db),
):
    snaps = db.scalars(
        select(ContentSnapshot).where(ContentSnapshot.content_item_id == content_id).order_by(ContentSnapshot.snapshot_version.asc())
    ).all()
    return {
        "items": [
            {
                "id": str(s.id),
                "snapshot_version": s.snapshot_version,
                "canonical_sha256": s.canonical_sha256,
                "snapshot_chain_hash": s.snapshot_chain_hash,
                "captured_at": s.captured_at.isoformat(),
            }
            for s in snaps
        ],
        "next_cursor": None,
    }


@router.get("/accounts")
def lookup_accounts(
    username: Optional[str] = None,
    platform: Optional[str] = None,
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("account.read")),
    db: Session = Depends(get_db),
):
    stmt = select(PublicAccount)
    if username:
        stmt = stmt.where(PublicAccount.username == username)
    if platform:
        stmt = stmt.where(PublicAccount.platform == platform)
    rows = db.scalars(stmt).all()
    return {
        "items": [
            {
                "id": str(a.id),
                "platform": a.platform,
                "platform_account_id": a.platform_account_id,
                "username": a.username,
                "profile_url": a.profile_url,
                "disclaimer": "This identifies a platform account, not a person.",
            }
            for a in rows
        ],
        "next_cursor": None,
    }


@router.get("/accounts/{account_id}")
def get_account(
    account_id: uuid.UUID,
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("account.read")),
    db: Session = Depends(get_db),
):
    a = db.get(PublicAccount, account_id)
    if a is None:
        raise HTTPException(status_code=404, detail="Account not found")
    return {
        "id": str(a.id),
        "platform": a.platform,
        "platform_account_id": a.platform_account_id,
        "username": a.username,
        "profile_url": a.profile_url,
        "public_metadata_json": a.public_metadata_json,
        "metadata_source": a.metadata_source,
        "first_seen_at": a.first_seen_at.isoformat(),
        "last_seen_at": a.last_seen_at.isoformat(),
        "disclaimer": "This identifies a platform account, not a person.",
    }


@router.get("/accounts/{account_id}/content")
def get_account_content(
    account_id: uuid.UUID,
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("content.read_restricted")),
    db: Session = Depends(get_db),
):
    rows = db.scalars(select(ContentItem).where(ContentItem.public_account_id == account_id)).all()
    return {
        "items": [
            {
                "id": str(c.id),
                "platform": c.platform,
                "canonical_url": c.canonical_url,
                "text_content": c.text_content,
                "collected_at": c.collected_at.isoformat(),
            }
            for c in rows
        ],
        "next_cursor": None,
    }


@router.post("/classifications/run", status_code=status.HTTP_201_CREATED)
def run_classifications(
    body: RunClassificationRequest,
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("classification.read")),
    db: Session = Depends(get_db),
):
    results = classify_content_items(db, body.content_item_ids, triggered_by=ctx.user.id)
    return {
        "disclaimer": AI_DISCLAIMER,
        "items": [
            {
                "id": str(c.id),
                "content_item_id": str(c.content_item_id),
                "category": c.category,
                "model_score": float(c.model_score),
                "context_flags": c.context_flags,
                "limitations": c.limitations,
                "disclaimer": AI_DISCLAIMER,
            }
            for c in results
        ],
    }


@router.get("/classifications/{classification_id}")
def get_classification(
    classification_id: uuid.UUID,
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("classification.read")),
    db: Session = Depends(get_db),
):
    c = db.get(Classification, classification_id)
    if c is None:
        raise HTTPException(status_code=404, detail="Classification not found")
    return {
        "id": str(c.id),
        "content_item_id": str(c.content_item_id),
        "category": c.category,
        "context_flags": c.context_flags,
        "model_score": float(c.model_score),
        "indicators": c.indicators,
        "explanation": c.explanation,
        "limitations": c.limitations,
        "model_version": c.model_version,
        "taxonomy_version": c.taxonomy_version,
        "fusion_version": c.fusion_version,
        "disclaimer": AI_DISCLAIMER,
    }


@router.post("/classifications/preview")
def preview_classification(
    body: PreviewClassificationRequest,
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("classification.read")),
):
    pipeline = ClassificationPipeline(llm_allowed_restricted=False)
    out = pipeline.classify(
        [
            ClassifyInput(
                content_item_id=uuid.uuid4(),
                snapshot_id=uuid.uuid4(),
                text=body.text,
                language_hint=detect_language(body.text),
                platform=body.platform,
                is_demo=False,
            )
        ]
    )[0]
    return {
        "category": out.predicted_category,
        "context_flags": out.context_flags,
        "model_score": out.confidence,
        "indicators": [i.model_dump() for i in out.indicators],
        "explanation": out.explanation,
        "limitations": out.limitations,
        "disclaimer": AI_DISCLAIMER,
    }

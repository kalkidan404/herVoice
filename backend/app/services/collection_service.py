from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.connectors.base import ResolvedTarget, resolve_url
from app.connectors.demo import DemoConnector
from app.connectors.youtube import YouTubeConnector
from app.evidence.integrity import create_snapshot
from app.jobs.queue import enqueue
from app.models.osint import CollectionJob, ContentItem, PublicAccount
from app.services import audit_service


def _persist_collected_items(
    db: Session,
    *,
    job: CollectionJob,
    items: list[dict[str, Any]],
    source_mode: str,
) -> list[uuid.UUID]:
    created_ids: list[uuid.UUID] = []
    for item in items:
        acc_data = item.get("account") or {}
        account: PublicAccount | None = None
        if acc_data.get("platform_account_id"):
            account = db.scalar(
                select(PublicAccount).where(
                    PublicAccount.platform == acc_data["platform"],
                    PublicAccount.platform_account_id == acc_data["platform_account_id"],
                )
            )
            if account is None:
                account = PublicAccount(
                    platform=acc_data["platform"],
                    platform_account_id=acc_data["platform_account_id"],
                    username=acc_data.get("username"),
                    profile_url=acc_data.get("profile_url"),
                    public_metadata_json=acc_data.get("public_metadata_json") or {},
                    metadata_source=acc_data.get("metadata_source") or "api",
                )
                db.add(account)
                db.flush()

        existing_ci = None
        if item.get("platform_content_id"):
            existing_ci = db.scalar(
                select(ContentItem).where(
                    ContentItem.platform == item["platform"],
                    ContentItem.platform_content_id == item["platform_content_id"],
                )
            )
        if existing_ci is not None:
            created_ids.append(existing_ci.id)
            continue

        pub_dt = None
        if item.get("published_at"):
            try:
                pub_dt = datetime.fromisoformat(str(item["published_at"]).replace("Z", "+00:00"))
            except ValueError:
                pub_dt = None

        ci = ContentItem(
            collection_job_id=job.id,
            public_account_id=account.id if account else None,
            platform=item["platform"],
            platform_content_id=item.get("platform_content_id"),
            content_type=item.get("content_type", "comment"),
            canonical_url=item.get("canonical_url"),
            published_at=pub_dt,
            text_content=item.get("text_content"),
            missing_fields=item.get("missing_fields") or [],
            source_mode=source_mode,
            mode=job.mode,
        )
        db.add(ci)
        db.flush()
        create_snapshot(db, content_item=ci, captured_by=job.requested_by)
        created_ids.append(ci.id)
    return created_ids


def _run_collection_job(db: Session, job_id: uuid.UUID, connector_type: str) -> None:
    job = db.get(CollectionJob, job_id)
    if job is None or job.status == "CANCELLED":
        return
    job.status = "RUNNING"
    job.started_at = datetime.now(timezone.utc)
    job.attempt_count += 1
    db.commit()

    if connector_type == "demo":
        res = DemoConnector().collect(
            ResolvedTarget(platform="youtube", target_type="VIDEO", canonical_url=job.target_url),
            job.scope_json,
        )
        source_mode = "DEMO"
    else:
        target = resolve_url(job.target_url)
        res = YouTubeConnector().collect(target, job.scope_json)
        source_mode = "API_LIVE"

    job.quota_units += int(res.get("quota_units", 0))
    status = res.get("status", "FAILED")
    if status != "SUCCEEDED":
        job.status = status
        job.error_code = res.get("error_code")
        job.finished_at = datetime.now(timezone.utc)
        db.commit()
        return

    ci_ids = _persist_collected_items(db, job=job, items=res.get("items", []), source_mode=source_mode)
    job.status = "SUCCEEDED"
    job.finished_at = datetime.now(timezone.utc)
    audit_service.record(
        db,
        action="collection.job_succeeded",
        object_type="collection_job",
        object_ref=str(job.id),
        actor_type="SYSTEM",
        metadata={"item_count": len(ci_ids), "mode": job.mode},
    )
    if ci_ids:
        enqueue(db, job_type="classify_content", payload={"content_item_ids": [str(x) for x in ci_ids]})
    db.commit()


def handle_collect_url(db: Session, payload: dict[str, Any]) -> None:
    _run_collection_job(db, uuid.UUID(str(payload["collection_job_id"])), "youtube")


def handle_scan_video_comments(db: Session, payload: dict[str, Any]) -> None:
    _run_collection_job(db, uuid.UUID(str(payload["collection_job_id"])), "youtube")


def handle_demo_load(db: Session, payload: dict[str, Any]) -> None:
    _run_collection_job(db, uuid.UUID(str(payload["collection_job_id"])), "demo")

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Callable, Optional

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models.system import Job

ALLOWED_JOB_TYPES = {
    "malware_scan",
    "collect_url",
    "scan_video_comments",
    "classify_content",
    "render_report_pdf",
    "refresh_platform_data",
    "retention_sweep",
    "process_recording",
    "demo_load",
}

JobHandler = Callable[[Session, dict[str, Any]], None]
_HANDLERS: dict[str, JobHandler] = {}


def register_handler(job_type: str, handler: JobHandler) -> None:
    if job_type not in ALLOWED_JOB_TYPES:
        raise ValueError(f"Unapproved job type: {job_type}")
    _HANDLERS[job_type] = handler


def enqueue(
    db: Session,
    *,
    job_type: str,
    payload: dict[str, Any],
    max_attempts: int = 3,
    run_after: Optional[datetime] = None,
) -> Job:
    if job_type not in ALLOWED_JOB_TYPES:
        raise ValueError(f"Unapproved job type: {job_type}")
    job = Job(
        job_type=job_type,
        payload_json=payload,
        status="QUEUED",
        max_attempts=max_attempts,
        run_after=run_after or datetime.now(timezone.utc),
    )
    db.add(job)
    db.flush()
    return job


def claim_next_job(db: Session, worker_id: str, lease_minutes: int = 5) -> Optional[Job]:
    now = datetime.now(timezone.utc)
    lease_cutoff = now - timedelta(minutes=lease_minutes)
    stmt = (
        select(Job)
        .where(
            Job.run_after <= now,
            Job.attempt_count < Job.max_attempts,
            or_(
                Job.status == "QUEUED",
                (Job.status == "RUNNING") & (Job.locked_at < lease_cutoff),
            ),
        )
        .order_by(Job.created_at.asc())
        .limit(1)
    )
    if db.bind and db.bind.dialect.name == "postgresql":
        stmt = stmt.with_for_update(skip_locked=True)

    job = db.scalar(stmt)
    if job is None:
        return None
    job.status = "RUNNING"
    job.locked_at = now
    job.locked_by = worker_id
    job.attempt_count += 1
    db.commit()
    return job


def run_one_job(db: Session, worker_id: str) -> Optional[uuid.UUID]:
    job = claim_next_job(db, worker_id)
    if job is None:
        return None
    handler = _HANDLERS.get(job.job_type)
    if handler is None:
        job.status = "FAILED"
        job.last_error_code = "NO_HANDLER"
        db.commit()
        return job.id
    try:
        handler(db, job.payload_json)
        job.status = "SUCCEEDED"
        job.locked_at = None
        job.locked_by = None
        db.commit()
    except Exception as exc:
        db.rollback()
        j = db.get(Job, job.id)
        if j is not None:
            j.last_error_code = type(exc).__name__[:120]
            j.locked_at = None
            j.locked_by = None
            j.status = "FAILED" if j.attempt_count >= j.max_attempts else "QUEUED"
            db.commit()
    return job.id

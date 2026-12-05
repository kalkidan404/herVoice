from __future__ import annotations

import secrets
import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.pipeline import ClassificationPipeline, detect_language
from app.ai.taxonomy import FUSION_VERSION, TAXONOMY_VERSION
from app.ai.types import ClassifyInput
from app.evidence.integrity import compute_evidence_manifest
from app.models.evidence import EvidenceRecord, EvidenceStatusHistory
from app.models.osint import Classification, ClassificationRun, ContentItem, ContentSnapshot
from app.models.system import SystemSetting
from app.services import audit_service


def classify_content_items(
    db: Session,
    content_item_ids: list[uuid.UUID],
    *,
    triggered_by: uuid.UUID | None = None,
) -> list[Classification]:
    llm_setting = db.get(SystemSetting, "llm_enabled_restricted")
    llm_allowed_restricted = bool((llm_setting.value_json or {}).get("enabled", False)) if llm_setting else False
    thresh_setting = db.get(SystemSetting, "abuse_threshold")
    abuse_threshold = float((thresh_setting.value_json or {}).get("value", 0.5)) if thresh_setting else 0.5

    pipeline = ClassificationPipeline(llm_allowed_restricted=llm_allowed_restricted)
    items = db.scalars(select(ContentItem).where(ContentItem.id.in_(content_item_ids))).all()
    if not items:
        return []

    run = ClassificationRun(
        model_version="safevoice-baseline-encoder@v1",
        taxonomy_version=TAXONOMY_VERSION,
        fusion_version=FUSION_VERSION,
        prompt_version="clf-v1",
        triggered_by=triggered_by,
        item_count=len(items),
    )
    db.add(run)
    db.flush()

    inputs: list[ClassifyInput] = []
    snap_by_item: dict[uuid.UUID, ContentSnapshot] = {}
    for ci in items:
        snap = db.scalar(
            select(ContentSnapshot)
            .where(ContentSnapshot.content_item_id == ci.id)
            .order_by(ContentSnapshot.snapshot_version.desc())
        )
        if snap is None:
            continue
        snap_by_item[ci.id] = snap
        text = ci.text_content or ""
        lang = ci.language_code or detect_language(text)
        inputs.append(
            ClassifyInput(
                content_item_id=ci.id,
                snapshot_id=snap.id,
                text=text,
                language_hint=lang,
                platform=ci.platform,
                is_demo=(ci.mode == "DEMO"),
            )
        )

    if not inputs:
        return []

    outputs = pipeline.classify(inputs)
    created: list[Classification] = []
    for out in outputs:
        ci = next(i for i in items if i.id == out.content_item_id)
        clf = Classification(
            run_id=run.id,
            content_item_id=ci.id,
            model_version=out.encoder.name if out.encoder else "unknown",
            taxonomy_version=TAXONOMY_VERSION,
            fusion_version=FUSION_VERSION,
            category=out.predicted_category,
            context_flags=out.context_flags,
            model_score=out.confidence,
            encoder_score=out.encoder.score if out.encoder else None,
            llm_label=out.llm.label if out.llm else None,
            models_agree=out.models_agree,
            is_partial=out.is_partial,
            indicators=[ind.model_dump() for ind in out.indicators],
            explanation=out.explanation,
            limitations=out.limitations,
            language_code=ci.language_code or detect_language(ci.text_content or ""),
            mode=ci.mode,
        )
        db.add(clf)
        db.flush()
        created.append(clf)

        # EV-03 auto-creation rule: NEWLY_DETECTED only, never RELEVANT_EVIDENCE or REJECTED
        should_flag = (
            out.predicted_category != "NON_ABUSIVE"
            and (out.confidence >= abuse_threshold or out.models_agree is False)
        )
        if should_flag:
            existing_ev = db.scalar(select(EvidenceRecord).where(EvidenceRecord.content_item_id == ci.id))
            if existing_ev is None:
                snap = snap_by_item[ci.id]
                ev = EvidenceRecord(
                    content_item_id=ci.id,
                    snapshot_id=snap.id,
                    evidence_ref=f"EV-{secrets.token_hex(4).upper()}",
                    status="NEWLY_DETECTED",
                    created_by=triggered_by,
                    mode=ci.mode,
                )
                db.add(ev)
                db.flush()
                _, manifest_hash = compute_evidence_manifest(db, ev)
                ev.manifest_sha256 = manifest_hash
                db.add(
                    EvidenceStatusHistory(
                        evidence_record_id=ev.id,
                        from_status=None,
                        to_status="NEWLY_DETECTED",
                        changed_by=triggered_by,
                        reason_code="AI_TRIAGE_AUTO_CREATE",
                    )
                )

    audit_service.record(
        db,
        action="classification.run_completed",
        object_type="classification_run",
        object_ref=str(run.id),
        actor_user_id=triggered_by,
        actor_type="USER" if triggered_by else "SYSTEM",
        metadata={"item_count": len(created)},
    )
    db.commit()
    return created


def handle_classify_content(db: Session, payload: dict[str, Any]) -> None:
    ids = [uuid.UUID(str(x)) for x in payload.get("content_item_ids", [])]
    if ids:
        classify_content_items(db, ids)

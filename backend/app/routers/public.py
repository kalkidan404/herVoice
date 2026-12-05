from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.models.public_content import CaseStudy, EducationTopic, HomeStat, Resource, SafetyGuide
from app.rag.assistant import answer_public_query

router = APIRouter(prefix="/public", tags=["public"])


class AssistantQueryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    query: str = Field(min_length=1, max_length=2000)
    locale: str = Field(default="en", pattern="^(en|am)$")


@router.get("/home")
def get_home(db: Session = Depends(get_db)):
    stats = db.scalars(select(HomeStat).where(HomeStat.is_active.is_(True))).all()
    cases = db.scalars(
        select(CaseStudy)
        .where(CaseStudy.status == "PUBLISHED", CaseStudy.fact_check_status == "VERIFIED")
        .limit(3)
    ).all()
    topics = db.scalars(select(EducationTopic).where(EducationTopic.status == "PUBLISHED")).all()
    resources = db.scalars(select(Resource).where(Resource.status == "PUBLISHED").limit(3)).all()
    return {
        "stats": [
            {
                "stat_key": s.stat_key,
                "label": s.label,
                "value": s.value,
                "unit": s.unit,
                "source_url": s.source_url,
                "source_publisher": s.source_publisher,
                "source_date": s.source_date,
            }
            for s in stats
        ],
        "featured_cases": [
            {
                "slug": c.slug,
                "title": c.title,
                "country": c.country,
                "case_kind": c.case_kind,
                "tfgbv_types": c.tfgbv_types,
            }
            for c in cases
        ],
        "topics": [{"slug": t.slug, "title": t.title, "summary": t.summary} for t in topics],
        "resources": [
            {
                "resource_key": r.resource_key,
                "name": r.name,
                "resource_type": r.resource_type,
                "area": r.area,
                "phone_public": r.phone_public,
                "emergency_priority": r.emergency_priority,
            }
            for r in resources
        ],
    }


@router.get("/topics")
def list_topics(locale: str = "en", db: Session = Depends(get_db)):
    rows = db.scalars(
        select(EducationTopic).where(EducationTopic.status == "PUBLISHED", EducationTopic.locale == locale)
    ).all()
    return {
        "items": [
            {
                "topic_key": t.topic_key,
                "slug": t.slug,
                "title": t.title,
                "summary": t.summary,
                "content_warning": t.content_warning,
                "last_reviewed_at": t.last_reviewed_at.isoformat() if t.last_reviewed_at else None,
            }
            for t in rows
        ],
        "next_cursor": None,
    }


@router.get("/topics/{slug}")
def get_topic(slug: str, db: Session = Depends(get_db)):
    t = db.scalar(select(EducationTopic).where(EducationTopic.slug == slug, EducationTopic.status == "PUBLISHED"))
    if t is None:
        raise HTTPException(status_code=404, detail="Topic not found")
    return {
        "topic_key": t.topic_key,
        "slug": t.slug,
        "title": t.title,
        "summary": t.summary,
        "body_sections": t.body_sections,
        "content_warning": t.content_warning,
        "sources": t.sources,
        "locale": t.locale,
        "last_reviewed_at": t.last_reviewed_at.isoformat() if t.last_reviewed_at else None,
    }


@router.get("/stories")
def list_stories(country: Optional[str] = None, db: Session = Depends(get_db)):
    stmt = select(CaseStudy).where(CaseStudy.status == "PUBLISHED", CaseStudy.fact_check_status == "VERIFIED")
    if country:
        stmt = stmt.where(CaseStudy.country == country)
    rows = db.scalars(stmt).all()
    return {
        "items": [
            {
                "slug": c.slug,
                "title": c.title,
                "country": c.country,
                "case_kind": c.case_kind,
                "tfgbv_types": c.tfgbv_types,
                "platforms": c.platforms,
                "last_reviewed_at": c.last_reviewed_at.isoformat() if c.last_reviewed_at else None,
            }
            for c in rows
        ],
        "next_cursor": None,
    }


@router.get("/stories/{slug}")
def get_story(slug: str, db: Session = Depends(get_db)):
    c = db.scalar(
        select(CaseStudy).where(
            CaseStudy.slug == slug, CaseStudy.status == "PUBLISHED", CaseStudy.fact_check_status == "VERIFIED"
        )
    )
    if c is None:
        raise HTTPException(status_code=404, detail="Story not found")
    return {
        "slug": c.slug,
        "title": c.title,
        "country": c.country,
        "case_kind": c.case_kind,
        "background_md": c.background_md,
        "what_happened_md": c.what_happened_md,
        "tfgbv_types": c.tfgbv_types,
        "platforms": c.platforms,
        "impact_md": c.impact_md,
        "response_outcome_md": c.response_outcome_md,
        "lessons_md": c.lessons_md,
        "prevention_md": c.prevention_md,
        "sources": c.sources,
        "last_reviewed_at": c.last_reviewed_at.isoformat() if c.last_reviewed_at else None,
    }


@router.get("/guides")
def list_guides(platform: Optional[str] = None, db: Session = Depends(get_db)):
    stmt = select(SafetyGuide).where(SafetyGuide.status == "PUBLISHED")
    if platform:
        stmt = stmt.where(SafetyGuide.platform == platform)
    rows = db.scalars(stmt).all()
    return {
        "items": [
            {
                "guide_key": g.guide_key,
                "slug": g.slug,
                "title": g.title,
                "platform": g.platform,
                "last_reviewed_at": g.last_reviewed_at.isoformat() if g.last_reviewed_at else None,
            }
            for g in rows
        ],
        "next_cursor": None,
    }


@router.get("/guides/{slug}")
def get_guide(slug: str, db: Session = Depends(get_db)):
    g = db.scalar(select(SafetyGuide).where(SafetyGuide.slug == slug, SafetyGuide.status == "PUBLISHED"))
    if g is None:
        raise HTTPException(status_code=404, detail="Guide not found")
    return {
        "guide_key": g.guide_key,
        "slug": g.slug,
        "title": g.title,
        "platform": g.platform,
        "steps": g.steps,
        "sources": g.sources,
        "last_reviewed_at": g.last_reviewed_at.isoformat() if g.last_reviewed_at else None,
    }


@router.get("/resources")
def list_resources(
    resource_type: Optional[str] = None,
    area: Optional[str] = None,
    emergency_only: bool = False,
    db: Session = Depends(get_db),
):
    stmt = select(Resource).where(Resource.status == "PUBLISHED")
    if resource_type:
        stmt = stmt.where(Resource.resource_type == resource_type)
    if area:
        stmt = stmt.where(Resource.area.ilike(f"%{area}%"))
    if emergency_only:
        stmt = stmt.where(Resource.emergency_priority.is_(True))
    rows = db.scalars(stmt).all()
    return {
        "items": [
            {
                "resource_key": r.resource_key,
                "name": r.name,
                "description": r.description,
                "resource_type": r.resource_type,
                "area": r.area,
                "phone_public": r.phone_public,
                "website_url": r.website_url,
                "availability_notes": r.availability_notes,
                "verified_at": r.verified_at.isoformat() if r.verified_at else None,
                "verification_source": r.verification_source,
                "emergency_priority": r.emergency_priority,
            }
            for r in rows
        ],
        "next_cursor": None,
    }


@router.get("/resources/{resource_key}")
def get_resource(resource_key: str, db: Session = Depends(get_db)):
    r = db.scalar(select(Resource).where(Resource.resource_key == resource_key, Resource.status == "PUBLISHED"))
    if r is None:
        raise HTTPException(status_code=404, detail="Resource not found")
    return {
        "resource_key": r.resource_key,
        "name": r.name,
        "description": r.description,
        "resource_type": r.resource_type,
        "area": r.area,
        "phone_public": r.phone_public,
        "website_url": r.website_url,
        "verified_at": r.verified_at.isoformat() if r.verified_at else None,
    }


@router.get("/assistant/status")
def assistant_status():
    return {"available": True, "supported_locales": ["en", "am"]}


@router.post("/assistant/query")
def assistant_query(body: AssistantQueryRequest, db: Session = Depends(get_db)):
    return answer_public_query(db, body.query)

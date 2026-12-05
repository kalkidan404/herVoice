from __future__ import annotations

import time
from collections import defaultdict
from threading import Lock

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import get_db
from app.rag.assistant import answer_public_query

router = APIRouter(prefix="/assistant", tags=["assistant"])

_RATE_LIMIT_WINDOW_SEC = 60
_RATE_LIMIT_MAX_REQ = 30
_rate_buckets: dict[str, list[float]] = defaultdict(list)
_rate_lock = Lock()


def _check_rate_limit(client_key: str) -> None:
    now = time.monotonic()
    with _rate_lock:
        recent = [ts for ts in _rate_buckets[client_key] if now - ts < _RATE_LIMIT_WINDOW_SEC]
        if len(recent) >= _RATE_LIMIT_MAX_REQ:
            _rate_buckets[client_key] = recent
            raise HTTPException(status_code=429, detail="Too many assistant requests. Please wait a moment and try again.")
        recent.append(now)
        _rate_buckets[client_key] = recent


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class HistoryTurn(StrictModel):
    role: str = Field(pattern="^(user|assistant)$")
    content: str = Field(min_length=1, max_length=2000)


class AssistantChatRequest(StrictModel):
    query: str = Field(min_length=1, max_length=2000)
    locale: str = Field(default="en", pattern="^(en|am|om|ti|so|aa)$")
    history: list[HistoryTurn] = Field(default_factory=list, max_length=12)


@router.get("/health")
def assistant_health():
    settings = get_settings()
    llm_configured = settings.llm_provider == "gemini" and bool(settings.gemini_api_key)
    return {
        "status": "ok",
        "provider_mode": "gemini_grounded" if llm_configured else "retrieval_knowledge_assistant",
        "llm_configured": llm_configured,
        "supported_locales": ["en", "am", "om", "ti", "so", "aa"],
        "persistence": False,
    }


@router.post("/chat")
def assistant_chat(body: AssistantChatRequest, request: Request, db: Session = Depends(get_db)):
    client_ip = request.client.host if request.client else "unknown"
    _check_rate_limit(client_ip)
    history_dicts = [{"role": h.role, "content": h.content} for h in body.history]
    return answer_public_query(db, body.query, history=history_dicts, locale=body.locale)

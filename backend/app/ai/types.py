from __future__ import annotations

from typing import Literal, Optional
from uuid import UUID

from pydantic import BaseModel, Field

AbuseCategory = Literal[
    "SEXUAL_HARASSMENT",
    "GENDER_HATE",
    "THREAT_INTIMIDATION",
    "MISOGYNISTIC_ABUSE",
    "TARGETED_HARASSMENT",
    "CYBERSTALKING_INDICATOR",
    "NON_ABUSIVE",
]

ContextFlag = Literal[
    "DIRECT_ADDRESS",
    "QUOTED_ABUSE",
    "VICTIM_TESTIMONY",
    "EDUCATIONAL_DISCUSSION",
    "SATIRE_POSSIBLE",
    "LEGITIMATE_CRITICISM",
    "NON_ABUSIVE_DISAGREEMENT",
]


class ClassifyInput(BaseModel):
    content_item_id: UUID
    snapshot_id: UUID
    text: str
    language_hint: Optional[str] = None
    parent_text: Optional[str] = Field(default=None, max_length=500)
    platform: str
    is_demo: bool = False


class Indicator(BaseModel):
    start: int = Field(ge=0)
    end: int
    text: str
    reason: str = Field(max_length=200)


class ModelVote(BaseModel):
    name: str
    label: str
    score: Optional[float] = None


class ClassifyOutput(BaseModel):
    content_item_id: UUID
    snapshot_id: UUID
    predicted_category: AbuseCategory
    confidence: float = Field(ge=0.0, le=1.0)
    category_scores: dict[AbuseCategory, float]
    context_flags: list[ContextFlag]
    indicators: list[Indicator]
    explanation: str = Field(max_length=600)
    limitations: list[str]
    encoder: Optional[ModelVote] = None
    llm: Optional[ModelVote] = None
    models_agree: Optional[bool] = None
    is_partial: bool = False

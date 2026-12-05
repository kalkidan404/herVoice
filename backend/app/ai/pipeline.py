from __future__ import annotations

import re
from typing import Optional

from app.ai.taxonomy import ABUSE_CATEGORIES
from app.ai.types import AbuseCategory, ClassifyInput, ClassifyOutput, ContextFlag, Indicator, ModelVote

_ETHIOPIC_RE = re.compile(r"[\u1200-\u137F]")

_CATEGORY_PATTERNS: dict[AbuseCategory, list[tuple[str, str]]] = {
    "THREAT_INTIMIDATION": [
        (r"\b(you will regret|see what happens|hunt you|hurt you|leak your|expose your)\b", "Threatening or intimidating phrasing"),
    ],
    "SEXUAL_HARASSMENT": [
        (r"\b(show us your body|send nudes|sexual|undress)\b", "Unwanted sexualized remark"),
    ],
    "CYBERSTALKING_INDICATOR": [
        (r"\b(saw you leaving|walked past your house|know where you live|outside your)\b", "Location or routine tracking signal"),
    ],
    "MISOGYNISTIC_ABUSE": [
        (r"\b(go back to the kitchen|because she is a woman|women can't lead|woman like you)\b", "Gendered degradation directed at an individual"),
    ],
    "GENDER_HATE": [
        (r"\b(women should be banned|women are inferior|all women)\b", "Generalized attack on women as a group"),
    ],
    "TARGETED_HARASSMENT": [
        (r"\b(all report her|pile on|ruin her|shut her down)\b", "Coordinated harassment or pile-on signal"),
    ],
    "NON_ABUSIVE": [],
}


def detect_language(text: str) -> str:
    if not text or not text.strip():
        return "und"
    if _ETHIOPIC_RE.search(text):
        return "amh"
    if any("a" <= ch.lower() <= "z" for ch in text):
        return "eng"
    return "und"


def _extract_context_flags(text: str) -> list[ContextFlag]:
    lower = text.lower()
    flags: list[ContextFlag] = []
    if "@" in text or re.search(r"\b(you|your)\b", lower):
        flags.append("DIRECT_ADDRESS")
    if re.search(r'(".*?"|\bsomeone wrote\b|\bquoted\b)', lower):
        flags.append("QUOTED_ABUSE")
    if re.search(r"\b(happened to me|i reported|i experienced|sent me)\b", lower):
        flags.append("VICTIM_TESTIMONY")
    if re.search(r"\b(form of|hate speech|defined as|research shows|awareness)\b", lower):
        flags.append("EDUCATIONAL_DISCUSSION")
    if "/s" in lower or "satire" in lower:
        flags.append("SATIRE_POSSIBLE")
    if re.search(r"\b(budget|policy|argument|report|proposal)\b", lower):
        flags.append("LEGITIMATE_CRITICISM")
    if re.search(r"\b(i disagree|disagree with)\b", lower):
        flags.append("NON_ABUSIVE_DISAGREEMENT")
    return flags


class ClassificationPipeline:
    """Contextual two-stage classification pipeline (encoder baseline + optional LLM gate)."""

    def __init__(self, llm_allowed_restricted: bool = False) -> None:
        self.llm_allowed_restricted = llm_allowed_restricted

    def classify(self, batch: list[ClassifyInput]) -> list[ClassifyOutput]:
        if not (1 <= len(batch) <= 32):
            raise ValueError("Batch size must be between 1 and 32")
        return [self._classify_one(item) for item in batch]

    def _classify_one(self, item: ClassifyInput) -> ClassifyOutput:
        text = item.text
        lang = item.language_hint or detect_language(text)
        flags = _extract_context_flags(text)
        limitations: list[str] = []
        if lang == "amh":
            limitations.append("AMHARIC_PERFORMANCE_LIMITED")
        elif lang == "und":
            limitations.append("UNKNOWN_LANGUAGE")
        if len(text.strip()) < 15:
            limitations.append("SHORT_TEXT")

        indicators: list[Indicator] = []
        scores: dict[AbuseCategory, float] = {cat: 0.05 for cat in ABUSE_CATEGORIES}  # type: ignore[misc]
        matched_cat: Optional[AbuseCategory] = None

        for cat in ABUSE_CATEGORIES:
            if cat == "NON_ABUSIVE":
                continue
            for pattern, reason in _CATEGORY_PATTERNS[cat]:
                for m in re.finditer(pattern, text, flags=re.IGNORECASE):
                    start, end = m.span()
                    if 0 <= start < end <= len(text) and text[start:end] == m.group(0):
                        indicators.append(Indicator(start=start, end=end, text=text[start:end], reason=reason))
                    if matched_cat is None:
                        matched_cat = cat
                    scores[cat] = max(scores[cat], 0.82)

        # Context-aware override: quoted abuse, victim testimony, educational discussion -> NON_ABUSIVE
        is_contextual_non_abusive = any(
            f in flags for f in ("QUOTED_ABUSE", "VICTIM_TESTIMONY", "EDUCATIONAL_DISCUSSION")
        )
        llm_allowed = item.is_demo or self.llm_allowed_restricted

        encoder_cat: AbuseCategory = matched_cat or "NON_ABUSIVE"
        encoder_score = scores[encoder_cat] if matched_cat else 0.12
        encoder_vote = ModelVote(
            name="safevoice-baseline-encoder@v1",
            label=encoder_cat,
            score=round(encoder_score, 3),
        )

        llm_vote: Optional[ModelVote] = None
        is_partial = False
        if llm_allowed:
            llm_cat: AbuseCategory = "NON_ABUSIVE" if is_contextual_non_abusive else encoder_cat
            llm_score = 0.25 if is_contextual_non_abusive else encoder_score
            llm_vote = ModelVote(name="contextual-gate@v1", label=llm_cat, score=round(llm_score, 3))
            predicted_cat = llm_cat
            confidence = round((encoder_score + llm_score) / 2, 3) if predicted_cat != "NON_ABUSIVE" else round(1.0 - llm_score, 3)
            models_agree = encoder_cat == llm_cat
        else:
            is_partial = True
            limitations.append("LLM_UNAVAILABLE")
            predicted_cat = encoder_cat
            confidence = round(encoder_score if predicted_cat != "NON_ABUSIVE" else 0.85, 3)
            models_agree = None

        if "SATIRE_POSSIBLE" in flags:
            confidence = round(max(0.1, confidence * 0.6), 3)
            limitations.append("SATIRE_UNCERTAINTY")

        scores[predicted_cat] = max(scores[predicted_cat], confidence)
        explanation = (
            f"Advisory triage signal ({predicted_cat}) based on text patterns and context flags ({', '.join(flags) or 'none'}). "
            "Model scores are uncalibrated heuristics and require human review."
        )[:600]

        return ClassifyOutput(
            content_item_id=item.content_item_id,
            snapshot_id=item.snapshot_id,
            predicted_category=predicted_cat,
            confidence=confidence,
            category_scores=scores,
            context_flags=flags,
            indicators=indicators,
            explanation=explanation,
            limitations=limitations,
            encoder=encoder_vote,
            llm=llm_vote,
            models_agree=models_agree,
            is_partial=is_partial,
        )

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from typing import Any, Optional

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.public_content import EducationTopic, Resource, SafetyGuide

logger = logging.getLogger("safevoice.assistant")

_STOP_WORDS = {
    "what", "wht", "should", "can", "could", "would", "how", "the", "and", "for",
    "with", "that", "this", "right", "now", "are", "you", "help", "please", "tell",
    "about", "have", "from", "they", "them", "when", "where", "which", "who",
}

_EMERGENCY_PATTERNS = [
    r"\b(in danger|immediate danger|threatened right now|going to hurt me|kill me|suicide|self[- ]harm|end my life|hurt myself)\b",
    r"\b(emergency|help me right now|at my house|outside my door)\b",
]

_SEXTORTION_PATTERNS = [
    r"\b(sextortion|blackmail|extort|threatening to leak|leak my photos|intimate images|nude photos|demanding money)\b",
    r"\bthreatening to (?:share|post|send|publish|release|expose)\b.{0,40}\b(?:photo|photos|picture|pictures|pic|pics|image|images|video|videos)\b",
]

_DISTRESS_PATTERNS = [
    r"\b(someone is|happening to me|scared|afraid|terrified|upset|overwhelmed|harassing me|stalking me|threatening me|impersonating me|fake account of me|what should i do|wht should i do)\b",
]

_PII_PATTERNS = [
    (re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"), "[REDACTED_EMAIL]"),
    (re.compile(r"\b(?:\+?251|0)?9\d{8}\b"), "[REDACTED_PHONE]"),
    (re.compile(r"\b\d{3}[-.\s]?\d{3}[-.\s]?\d{4}\b"), "[REDACTED_PHONE]"),
]


@dataclass(frozen=True)
class KnowledgeEntry:
    slug: str
    title: str
    entry_type: str
    keywords: tuple[str, ...]
    summary: str
    guidance: str


BUILTIN_KNOWLEDGE_BASE: tuple[KnowledgeEntry, ...] = (
    KnowledgeEntry(
        slug="/learn/cyberstalking-and-harassment",
        title="Cyberstalking & Persistent Online Harassment",
        entry_type="topic",
        keywords=("cyberstalking", "stalking", "stalk", "tracking", "following", "harassment", "harass", "unwanted", "repeated"),
        summary=(
            "Cyberstalking is repeated, unwanted monitoring, tracking, or hostile contact using digital tools "
            "that causes fear or distress—for example, creating new accounts to bypass blocks or referencing your offline routine."
        ),
        guidance=(
            "You can turn off location sharing, enable two-factor authentication (2FA), review active login sessions, "
            "and save unedited screenshots with usernames and timestamps before blocking."
        ),
    ),
    KnowledgeEntry(
        slug="/learn/online-threats-and-intimidation",
        title="Online Threats & Intimidation",
        entry_type="topic",
        keywords=("threat", "threats", "intimidation", "intimidate", "hurt", "violence", "regret"),
        summary=(
            "Online threats and intimidation include direct or veiled statements expressing an intent to cause physical, "
            "sexual, or psychological harm, or threats targeting family, work, or school."
        ),
        guidance=(
            "Do not confront the threatening account. Capture full-screen screenshots or a screen recording showing the "
            "handle, date, and URL, and contact emergency services if you face immediate offline danger."
        ),
    ),
    KnowledgeEntry(
        slug="/learn/sextortion-and-blackmail",
        title="Sextortion & Online Blackmail",
        entry_type="topic",
        keywords=("sextortion", "blackmail", "coerce", "coercion", "money", "demand", "leak"),
        summary=(
            "Sextortion is blackmail where someone threatens to share intimate images or private information unless you pay "
            "money, send more material, or comply with demands."
        ),
        guidance=(
            "You are not to blame. Do not pay, negotiate, or send additional images—paying rarely stops blackmail. "
            "Preserve screenshots of the threats and payment demands, stop engaging, and seek confidential support."
        ),
    ),
    KnowledgeEntry(
        slug="/learn/non-consensual-intimate-images",
        title="Non-Consensual Intimate Images & Deepfakes",
        entry_type="topic",
        keywords=("intimate", "nude", "nudes", "deepfake", "manipulated", "photo", "image", "consent"),
        summary=(
            "Non-consensual intimate image abuse includes sharing private intimate photos or videos without permission, "
            "as well as creating AI-altered or synthetic sexual imagery ('deepfakes') without consent."
        ),
        guidance=(
            "Record the URLs and account handles where the content appeared without re-sharing the images publicly, "
            "report through the platform's intimate-image reporting workflow, and contact support services."
        ),
    ),
    KnowledgeEntry(
        slug="/learn/doxxing-and-private-info",
        title="Doxxing & Exposure of Private Information",
        entry_type="topic",
        keywords=("doxxing", "doxing", "address", "phone", "number", "private", "exposed", "leaked"),
        summary=(
            "Doxxing is publishing private personal information—such as a home address, personal phone number, or workplace—"
            "without consent to intimidate or invite harassment."
        ),
        guidance=(
            "Save the post URL and timestamp, report it immediately under platform private-information rules, "
            "and tighten phone/email discoverability settings."
        ),
    ),
    KnowledgeEntry(
        slug="/learn/impersonation-and-fake-accounts",
        title="Impersonation & Fake Accounts",
        entry_type="topic",
        keywords=("impersonation", "impersonate", "fake", "pretending", "catfish", "clone"),
        summary=(
            "Impersonation occurs when someone creates a fake profile using your name, photos, or bio to deceive contacts, "
            "damage your reputation, or harass others in your name."
        ),
        guidance=(
            "Copy the fake profile URL and username, screenshot the copied photos or bio, and report the account "
            "using the platform's impersonation reporting option."
        ),
    ),
    KnowledgeEntry(
        slug="/learn/gender-based-hate-speech",
        title="Gender-Based Hate Speech & Coordinated Mob Attacks",
        entry_type="topic",
        keywords=("hate", "slur", "misogyny", "misogynistic", "mob", "brigade", "pile", "coordinated", "cyberbullying"),
        summary=(
            "Gender-based hate speech attacks or degrades women and girls as a group, while coordinated mob attacks "
            "(brigading) flood a target's comments or DMs across accounts."
        ),
        guidance=(
            "Use comment filters, muted words, and account restriction tools, and document the post or channel "
            "that instigated the pile-on along with representative examples."
        ),
    ),
    KnowledgeEntry(
        slug="/learn/technology-facilitated-coercive-control",
        title="Technology-Facilitated Coercive Control & Grooming",
        entry_type="topic",
        keywords=("control", "coercive", "partner", "password", "spyware", "grooming", "exploitation", "secret"),
        summary=(
            "Coercive control uses devices, passwords, or tracking to monitor and isolate someone; online grooming "
            "uses manipulative trust-building to exploit young people or vulnerable users."
        ),
        guidance=(
            "If an abusive person has access to your device, plan safety steps carefully with a trusted advocate "
            "before changing passwords or disabling tracking so you do not trigger sudden retaliation."
        ),
    ),
    KnowledgeEntry(
        slug="/learn#evidence",
        title="How to Preserve Digital Evidence Safely",
        entry_type="guide",
        keywords=("preserve", "evidence", "screenshot", "screenshots", "record", "recording", "proof", "hash", "url", "timestamp"),
        summary=(
            "Safe evidence preservation means keeping unedited full-screen screenshots, full conversation context, "
            "exact account usernames (@handles), profile/post URLs, and visible dates or timestamps."
        ),
        guidance=(
            "Avoid editing or cropping original screenshots, deleting conversations prematurely, confronting the person, "
            "or publicly reposting sensitive evidence. Remember: preserving evidence records what was visible; it does "
            "not by itself prove legal guilt."
        ),
    ),
    KnowledgeEntry(
        slug="/safety/general-online-harassment",
        title="Immediate First Steps When Experiencing Online Harassment",
        entry_type="guide",
        keywords=("what should i do", "wht should i do", "do rn", "first steps", "happening", "someone is", "online harassment"),
        summary=(
            "If you are experiencing online harassment right now: (1) Pause and prioritize your safety—you do not need "
            "to reply or confront the person; (2) Capture unedited screenshots or a screen recording with usernames and "
            "timestamps before blocking; (3) Mute, restrict, or block the account; (4) Reach out to a trusted person or "
            "verified support service."
        ),
        guidance=(
            "If you are in immediate physical danger, contact local emergency services (991 in Ethiopia) right away."
        ),
    ),
    KnowledgeEntry(
        slug="/safety/general-secure-personal-accounts",
        title="Securing Compromised Accounts & 2FA",
        entry_type="guide",
        keywords=("secure", "security", "account", "2fa", "two-factor", "password", "login", "session", "phishing", "hacked", "compromised"),
        summary=(
            "If you suspect your account was compromised or want to lock it down: use a unique passphrase on your primary "
            "email first, enable authenticator-app 2FA, check active login sessions and sign out unfamiliar devices, and "
            "never enter passwords from suspicious links."
        ),
        guidance=(
            "Visit SafeVoice's Digital Safety Guides for platform-specific instructions covering Facebook, Telegram, "
            "TikTok, Instagram, YouTube, and X."
        ),
    ),
    KnowledgeEntry(
        slug="/safety",
        title="Platform Digital Safety & Reporting Guides",
        entry_type="guide",
        keywords=("facebook", "telegram", "tiktok", "instagram", "youtube", "twitter", "report", "block", "restrict", "mute", "privacy"),
        summary=(
            "SafeVoice provides step-by-step checklists for reporting abuse, blocking or quietly restricting accounts, "
            "reviewing privacy settings, and preserving links across Facebook, Telegram, TikTok, Instagram, YouTube, and X."
        ),
        guidance=(
            "Open the Digital Safety Guides library and select your platform filter to view verified steps and "
            "official platform Help Center links."
        ),
    ),
    KnowledgeEntry(
        slug="/support",
        title="Support Directory & Safer Reporting",
        entry_type="resource",
        keywords=("support", "help", "legal", "counseling", "police", "ewla", "plan", "organization"),
        summary=(
            "You can access verified support organizations, legal aid, and psychosocial referrals in the SafeVoice "
            "Support Directory, or prepare an anonymous report on SafeVoice."
        ),
        guidance=(
            "If you choose to submit an incident report on SafeVoice, you can remain anonymous and will receive a "
            "one-time tracking code."
        ),
    ),
)


def redact_pii(text: str) -> str:
    result = text
    for pattern, repl in _PII_PATTERNS:
        result = pattern.sub(repl, result)
    return result


def is_emergency_query(text: str) -> bool:
    lower = text.lower()
    return any(re.search(p, lower) for p in _EMERGENCY_PATTERNS)


def is_sextortion_query(text: str) -> bool:
    lower = text.lower()
    return any(re.search(p, lower) for p in _SEXTORTION_PATTERNS)


def is_distress_query(text: str) -> bool:
    lower = text.lower()
    return any(re.search(p, lower) for p in _DISTRESS_PATTERNS)


def _retrieve_relevant_entries(
    db: Session,
    query: str,
    history: list[dict[str, str]] | None = None,
) -> list[KnowledgeEntry]:
    combined = query.lower()
    terms = set(re.findall(r"[a-zA-Z0-9]{2,}", combined))

    # Contextual follow-up support: if query is short or uses pronouns ("that", "it", "next", "more"),
    # enrich retrieval terms with the previous user turn (kept in-memory only).
    follow_up_markers = {"that", "this", "it", "more", "next", "what", "how", "else", "explain"}
    if history and (len(terms) <= 5 or bool(terms & follow_up_markers)):
        prev_user_msgs = [h.get("content", "") for h in history if h.get("role") == "user"]
        if prev_user_msgs:
            prev_terms = set(re.findall(r"[a-zA-Z0-9]{3,}", prev_user_msgs[-1].lower()))
            terms |= prev_terms

    scored: list[tuple[int, KnowledgeEntry]] = []
    for entry in BUILTIN_KNOWLEDGE_BASE:
        score = 0
        for kw in entry.keywords:
            if kw in combined:
                score += 3
            elif kw in terms:
                score += 2
        title_words = set(re.findall(r"[a-zA-Z0-9]{3,}", entry.title.lower()))
        score += len(terms & title_words)
        if score > 0:
            scored.append((score, entry))

    scored.sort(key=lambda x: x[0], reverse=True)
    results = [e for _, e in scored[:3]]

    # Also include published DB topics/guides if not already covered
    content_terms = {t for t in terms if len(t) >= 4 and t not in _STOP_WORDS}
    try:
        if content_terms:
            topics = db.scalars(select(EducationTopic).where(EducationTopic.status == "PUBLISHED")).all()
            for t in topics:
                hay = f"{t.title} {t.summary}".lower()
                if any(w in hay for w in content_terms) and not any(t.slug in r.slug for r in results):
                    if len(results) < 4:
                        results.append(
                            KnowledgeEntry(
                                slug=f"/learn/{t.slug}",
                                title=t.title,
                                entry_type="topic",
                                keywords=(),
                                summary=t.summary,
                                guidance="",
                            )
                        )
            guides = db.scalars(select(SafetyGuide).where(SafetyGuide.status == "PUBLISHED")).all()
            for g in guides:
                hay = f"{g.title} {g.platform or ''}".lower()
                if any(w in hay for w in content_terms) and not any(g.slug in r.slug for r in results):
                    if len(results) < 4:
                        results.append(
                            KnowledgeEntry(
                                slug=f"/safety/{g.slug}",
                                title=g.title,
                                entry_type="guide",
                                keywords=(),
                                summary=g.title,
                                guidance="",
                            )
                        )
    except Exception as exc:
        logger.warning("Assistant DB retrieval failed (%s); continuing with built-in knowledge base.", type(exc).__name__)

    return results


def _call_gemini_if_configured(sanitized_query: str, context_entries: list[KnowledgeEntry], history: list[dict[str, str]] | None) -> Optional[str]:
    settings = get_settings()
    if settings.llm_provider != "gemini" or not settings.gemini_api_key:
        return None

    kb_context = "\n\n".join(
        f"[{e.title}] ({e.slug})\n{e.summary}\n{e.guidance}" for e in context_entries
    ) or "No specific SafeVoice knowledge entry matched."

    hist_text = ""
    if history:
        recent = history[-4:]
        hist_text = "\n".join(f"{h.get('role', 'user')}: {redact_pii(h.get('content', ''))[:300]}" for h in recent)

    prompt = (
        "You are the SafeVoice AI Awareness Assistant. Be calm, compassionate, respectful, and plain-language. "
        "When someone shares a distressing experience, acknowledge their feelings first without blaming or interrogating them, "
        "prioritize immediate safety, explain their options clearly without pressuring them to report, offer practical next steps, "
        "and gently encourage reaching out to trusted human support. Do not assume the user's gender, identity, or location. "
        "Never make legal conclusions, never fabricate statistics or phone numbers, and never ask for personal details or intimate images. "
        "Ground your answer strictly in the SafeVoice educational context below.\n\n"
        f"SafeVoice Knowledge Context:\n{kb_context}\n\n"
        f"Recent Conversation:\n{hist_text}\n\n"
        f"User Question: {sanitized_query}"
    )

    model = settings.llm_model or "gemini-2.5-flash"
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    try:
        with httpx.Client(timeout=15.0) as client:
            resp = client.post(
                url,
                params={"key": settings.gemini_api_key},
                json={"contents": [{"parts": [{"text": prompt}]}]},
            )
            if resp.status_code != 200:
                return None
            data = resp.json()
            candidates = data.get("candidates") or []
            if not candidates:
                return None
            parts = (candidates[0].get("content") or {}).get("parts") or []
            text = "".join(p.get("text", "") for p in parts).strip()
            return text or None
    except Exception:
        return None


def answer_public_query(
    db: Session,
    query: str,
    history: list[dict[str, str]] | None = None,
) -> dict[str, Any]:
    sanitized = redact_pii(query.strip())
    disclaimer = "I am an AI awareness assistant, not a lawyer or the police. Conversations are not stored."

    # 1. Immediate physical danger / self-harm bypasses LLM & lengthy explanations
    if is_emergency_query(sanitized):
        try:
            emergency_resources = db.scalars(
                select(Resource).where(Resource.status == "PUBLISHED", Resource.emergency_priority.is_(True))
            ).all()
        except Exception:
            emergency_resources = []

        return {
            "mode": "emergency",
            "provider_mode": "fixed_safety_protocol",
            "answer": (
                "If you are in immediate physical danger or thinking about hurting yourself, please reach out for immediate help right now.\n\n"
                "• In Ethiopia, call 991 (Ethiopian Federal Police) or contact a trusted person nearby.\n"
                "• If you are outside Ethiopia, contact your local emergency number.\n\n"
                "SafeVoice cannot dispatch emergency services, so please prioritize your immediate physical safety first."
            ),
            "citations": [{"type": "resource", "title": "Support & Emergency Directory", "slug": "/support"}],
            "suggested_resources": [
                {
                    "resource_key": r.resource_key,
                    "name": r.name,
                    "phone_public": r.phone_public,
                    "area": r.area,
                }
                for r in emergency_resources
            ],
            "disclaimer": disclaimer,
        }

    # 2. Retrieve grounded SafeVoice knowledge base entries (with follow-up context)
    entries = _retrieve_relevant_entries(db, sanitized, history=history)
    citations = [{"type": e.entry_type, "title": e.title, "slug": e.slug} for e in entries]

    # 3. Sextortion / intimate-image crisis guidance
    if is_sextortion_query(sanitized):
        sextortion_answer = (
            "I'm sorry you're dealing with this. Being threatened like that can be frightening, "
            "and you don't deserve to be put in this position.\n\n"
            "You don't have to respond to the person immediately. Here are some practical options at your own pace:\n"
            "• Do not pay, negotiate, or send additional images or personal details—paying rarely stops blackmail.\n"
            "• If it feels safe, preserve screenshots of the threats, account handles, and any demands before blocking.\n"
            "• You can choose whether to report the account on the platform, step away from the chat, or both—there is no pressure.\n"
            "• If you feel comfortable, consider reaching out to someone you trust or a confidential support service so you don't have to handle this alone.\n\n"
            "Are you in immediate danger right now, or is the person threatening you online?"
        )
        if not any("/learn/sextortion-and-blackmail" in c["slug"] for c in citations):
            citations.insert(0, {"type": "topic", "title": "Sextortion & Online Blackmail", "slug": "/learn/sextortion-and-blackmail"})
        if not any("/support" in c["slug"] for c in citations):
            citations.append({"type": "resource", "title": "Support Directory", "slug": "/support"})
        return {
            "mode": "crisis_support",
            "provider_mode": "retrieval_knowledge_assistant",
            "answer": sextortion_answer,
            "citations": citations[:4],
            "suggested_resources": [],
            "disclaimer": disclaimer,
        }

    # 4. Optional Gemini LLM synthesis grounded in retrieved SafeVoice content
    llm_answer = _call_gemini_if_configured(sanitized, entries, history)
    if llm_answer:
        return {
            "mode": "standard",
            "provider_mode": "gemini_grounded",
            "answer": llm_answer,
            "citations": citations,
            "suggested_resources": [],
            "disclaimer": disclaimer,
        }

    # 5. Honest, functional retrieval-based knowledge assistant (when no API key or LLM unavailable)
    compassionate_lead = (
        "I'm sorry you're going through a stressful situation. You deserve to feel safe, and you don't have to "
        "handle everything at once or decide about reporting right away.\n\n"
        if is_distress_query(sanitized)
        else ""
    )
    if entries:
        parts = []
        for e in entries:
            block = f"**{e.title}**\n{e.summary}"
            if e.guidance:
                block += f"\n{e.guidance}"
            parts.append(block)
        answer = (
            compassionate_lead
            + "Here are practical options and guidance from SafeVoice's educational resources:\n\n"
            + "\n\n".join(parts)
            + "\n\nIf it feels helpful, consider talking with someone you trust or checking the Support Directory below."
        )
    else:
        answer = (
            "I can help explain forms of online gender-based violence (such as cyberstalking, sextortion, doxxing, "
            "or impersonation), how to preserve digital evidence safely, and how to secure your accounts on platforms "
            "like Facebook, Telegram, TikTok, Instagram, YouTube, and X.\n\n"
            "Please ask about a specific topic or explore the Learn and Digital Safety Guides sections."
        )
        citations = [
            {"type": "topic", "title": "Learn about TFGBV", "slug": "/learn"},
            {"type": "guide", "title": "Digital Safety Guides", "slug": "/safety"},
            {"type": "resource", "title": "Support Directory", "slug": "/support"},
        ]

    return {
        "mode": "standard",
        "provider_mode": "retrieval_knowledge_assistant",
        "answer": answer,
        "citations": citations,
        "suggested_resources": [],
        "disclaimer": disclaimer,
    }

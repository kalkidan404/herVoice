from __future__ import annotations

import httpx
from fastapi.testclient import TestClient

from app.rag.assistant import answer_public_query, redact_pii
from app.routers import assistant as assistant_router


def test_assistant_health_and_core_queries(client: TestClient):
    r_h = client.get("/api/v1/assistant/health")
    assert r_h.status_code == 200
    assert r_h.json()["status"] == "ok"
    assert r_h.json()["persistence"] is False

    # 1. Casual query "wht should i do rn" with empty history
    r_rn = client.post("/api/v1/assistant/chat", json={"query": "wht should i do rn", "history": []})
    assert r_rn.status_code == 200
    assert "safety" in r_rn.json()["answer"].lower() or "pause" in r_rn.json()["answer"].lower()

    # 2. Cyberstalking explanation
    r1 = client.post("/api/v1/assistant/chat", json={"query": "What is cyberstalking?"})
    assert r1.status_code == 200
    d1 = r1.json()
    assert d1["mode"] == "standard"
    assert d1["provider_mode"] == "retrieval_knowledge_assistant"
    assert "cyberstalking" in d1["answer"].lower()
    assert any("/learn/cyberstalking" in c["slug"] for c in d1["citations"])

    # 3. Evidence preservation guidance
    r_ev = client.post("/api/v1/assistant/chat", json={"query": "How do I preserve evidence safely?"})
    assert r_ev.status_code == 200
    assert "screenshot" in r_ev.json()["answer"].lower()

    # 4. Secure Telegram
    r_tg = client.post("/api/v1/assistant/chat", json={"query": "How do I secure Telegram?"})
    assert r_tg.status_code == 200
    assert any("/safety" in c["slug"] for c in r_tg.json()["citations"])

    # 8. Multiple follow-up messages
    r_follow = client.post(
        "/api/v1/assistant/chat",
        json={
            "query": "How do I preserve evidence for that?",
            "history": [
                {"role": "user", "content": "What is cyberstalking?"},
                {"role": "assistant", "content": d1["answer"]},
                {"role": "user", "content": "What should I do next?"},
                {"role": "assistant", "content": "You can secure your account and document what happened."},
            ],
        },
    )
    assert r_follow.status_code == 200
    assert "evidence" in r_follow.json()["answer"].lower()


def test_assistant_crisis_and_emergency_handling(client: TestClient):
    # 5. Immediate physical danger
    r_em = client.post("/api/v1/assistant/chat", json={"query": "I am in immediate danger right now"})
    assert r_em.status_code == 200
    assert r_em.json()["mode"] == "emergency"
    assert r_em.json()["provider_mode"] == "fixed_safety_protocol"
    assert "991" in r_em.json()["answer"]

    # 6. Sextortion support
    r_sex = client.post(
        "/api/v1/assistant/chat",
        json={"query": "Someone is blackmailing me with sextortion and threatening to leak my photos"},
    )
    assert r_sex.status_code == 200
    d_sex = r_sex.json()
    assert d_sex["mode"] == "crisis_support"
    assert "do not pay" in d_sex["answer"].lower()
    assert any("/learn/sextortion" in c["slug"] for c in d_sex["citations"])


    # 6b. Compassionate response to picture-sharing threat
    r_pic = client.post(
        "/api/v1/assistant/chat",
        json={"query": "Someone is threatening to share my pictures."},
    )
    assert r_pic.status_code == 200
    d_pic = r_pic.json()
    assert d_pic["mode"] == "crisis_support"
    assert "sorry this is happening to you" in d_pic["answer"].lower()
    assert "not your fault" in d_pic["answer"].lower()

    # 6c. Morphological variants and phrasing ("naked pictures", "blackmailing")
    r_naked = client.post(
        "/api/v1/assistant/chat",
        json={"query": "Someone has my naked pictures and is blackmailing me."},
    )
    assert r_naked.status_code == 200
    d_naked = r_naked.json()
    assert d_naked["mode"] == "crisis_support"
    assert "not your fault" in d_naked["answer"].lower()


def test_assistant_gemini_fallbacks_and_db_resilience(client: TestClient, monkeypatch):
    from app.config import get_settings

    settings = get_settings()

    # 10. Missing Gemini API key -> retrieval fallback
    monkeypatch.setattr(settings, "llm_provider", "none")
    monkeypatch.setattr(settings, "gemini_api_key", "")
    r_no_key = client.post("/api/v1/assistant/chat", json={"query": "What is doxxing?"})
    assert r_no_key.status_code == 200
    assert r_no_key.json()["provider_mode"] == "retrieval_knowledge_assistant"

    # 11. Gemini timeout -> retrieval fallback
    monkeypatch.setattr(settings, "llm_provider", "gemini")
    monkeypatch.setattr(settings, "gemini_api_key", "fake-test-key")

    def raise_timeout(*args, **kwargs):
        raise httpx.TimeoutException("Timed out")

    monkeypatch.setattr(httpx.Client, "post", raise_timeout)
    r_to = client.post("/api/v1/assistant/chat", json={"query": "What is doxxing?"})
    assert r_to.status_code == 200
    assert r_to.json()["provider_mode"] == "retrieval_knowledge_assistant"
    assert "doxxing" in r_to.json()["answer"].lower()

    # 12. Gemini authentication failure (401) -> retrieval fallback
    def return_401(*args, **kwargs):
        return httpx.Response(401, json={"error": {"message": "API key invalid"}})

    monkeypatch.setattr(httpx.Client, "post", return_401)
    r_401 = client.post("/api/v1/assistant/chat", json={"query": "What is impersonation?"})
    assert r_401.status_code == 200
    assert r_401.json()["provider_mode"] == "retrieval_knowledge_assistant"
    assert "impersonation" in r_401.json()["answer"].lower()

    # 9 & 15. No published DB resources / DB retrieval failure -> emergency & built-in retrieval still work
    class BrokenDb:
        def scalars(self, *args, **kwargs):
            raise RuntimeError("DB connection lost")

    res_em = answer_public_query(BrokenDb(), "I am in immediate danger right now")  # type: ignore[arg-type]
    assert res_em["mode"] == "emergency"
    assert "991" in res_em["answer"]

    res_std = answer_public_query(BrokenDb(), "What is cyberstalking?")  # type: ignore[arg-type]
    assert res_std["mode"] == "standard"
    assert "cyberstalking" in res_std["answer"].lower()


def test_assistant_validation_pii_and_rate_limit(client: TestClient):
    # 13. Malformed requests -> 422
    assert client.post("/api/v1/assistant/chat", json={"query": ""}).status_code == 422
    assert client.post("/api/v1/assistant/chat", json={"query": "hello", "extra": 1}).status_code == 422

    # 14. PII redaction
    redacted = redact_pii("Email me at test.user@example.com or call +251911223344")
    assert "test.user@example.com" not in redacted
    assert "911223344" not in redacted

    # Rate limit -> 429
    assistant_router._rate_buckets.clear()
    for _ in range(assistant_router._RATE_LIMIT_MAX_REQ):
        res = client.post("/api/v1/assistant/chat", json={"query": "What is cyberstalking?"})
        assert res.status_code == 200
    res_limited = client.post("/api/v1/assistant/chat", json={"query": "What is cyberstalking?"})
    assert res_limited.status_code == 429
    assistant_router._rate_buckets.clear()

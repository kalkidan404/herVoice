from __future__ import annotations

import io
import uuid

import httpx
from fastapi.testclient import TestClient
from PIL import Image

from app.ai.taxonomy import AI_DISCLAIMER
from app.connectors.base import resolve_url
from app.connectors.youtube import YouTubeConnector
from app.db import SessionLocal
from app.jobs.queue import run_one_job
from app.jobs.worker import register_all_handlers
from app.seed.seed_data import DEMO_ADMIN_TOTP_SECRET
from tests.conftest import login_staff


def test_public_endpoints_and_report_tracking(client: TestClient):
    r_home = client.get("/api/v1/public/home")
    assert r_home.status_code == 200
    data = r_home.json()
    assert len(data["topics"]) == 10
    assert len(data["stats"]) >= 1

    # Emergency assistant bypasses LLM
    r_em = client.post("/api/v1/public/assistant/query", json={"query": "I am in immediate danger right now"})
    assert r_em.status_code == 200
    assert r_em.json()["mode"] == "emergency"
    assert "991" in r_em.json()["answer"]

    # Submit anonymous report
    r_rep = client.post(
        "/api/v1/reports",
        json={
            "incident_type": "cyberstalking",
            "description": "Synthetic test report narrative",
            "consent_contact": False,
            "consent_evidence_review": True,
            "links": [{"url": "https://youtu.be/dQw4w9WgXcQ", "link_role": "content"}],
        },
    )
    assert r_rep.status_code == 201
    ref = r_rep.json()["public_ref"]
    code = r_rep.json()["tracking_code"]

    # Wrong tracking code -> 401
    assert client.post("/api/v1/reports/track", json={"public_ref": ref, "tracking_code": "wrong"}).status_code == 401
    # Unknown ref -> indistinguishable 401
    assert client.post("/api/v1/reports/track", json={"public_ref": "TFG-00000000", "tracking_code": code}).status_code == 401

    # Correct tracking -> coarse status only
    r_trk = client.post("/api/v1/reports/track", json={"public_ref": ref, "tracking_code": code})
    assert r_trk.status_code == 200
    assert r_trk.json()["status"] == "RECEIVED"
    assert "description" not in r_trk.json()


def test_upload_magic_bytes_and_malware_scan(client: TestClient):
    register_all_handlers()
    r_slot = client.post("/api/v1/reports/TFG-TEST1234/uploads")
    assert r_slot.status_code == 201
    uid = r_slot.json()["upload_id"]

    # Spoofed text file rejected with 415
    r_bad = client.put(f"/api/v1/reports/TFG-TEST1234/uploads/{uid}", content=b"not an image")
    assert r_bad.status_code == 415

    # Valid PNG accepted
    buf = io.BytesIO()
    Image.new("RGB", (10, 10), color=(89, 23, 27)).save(buf, format="PNG")
    r_ok = client.put(f"/api/v1/reports/TFG-TEST1234/uploads/{uid}", content=buf.getvalue())
    assert r_ok.status_code == 200
    with SessionLocal() as db:
        run_one_job(db, "test-worker")
    r_st = client.get(f"/api/v1/reports/TFG-TEST1234/uploads/{uid}/status")
    assert r_st.json()["scan_status"] == "CLEAN"


def test_url_resolver_and_youtube_connector():
    urls = [
        "https://www.youtube.com/watch?v=abc123",
        "https://youtu.be/abc123",
        "https://www.youtube.com/shorts/abc123",
        "https://www.youtube.com/watch?v=abc123&lc=cmt999",
        "https://x.com/user/status/1234567890",
        "https://twitter.com/user/status/1234567890",
        "https://t.me/somechannel/42",
        "https://www.facebook.com/somepage",
        "https://www.instagram.com/p/xyz/",
        "https://www.tiktok.com/@user/video/123",
    ]
    for u in urls:
        res = resolve_url(u)
        assert res.platform in {"youtube", "x", "telegram", "facebook", "instagram", "tiktok"}

    # Mock YouTube 403 commentsDisabled
    def handler(_req: httpx.Request) -> httpx.Response:
        return httpx.Response(403, json={"error": {"errors": [{"reason": "commentsDisabled"}]}})

    mock_client = httpx.Client(transport=httpx.MockTransport(handler))
    conn = YouTubeConnector(api_key="fake-key", client=mock_client)
    out = conn.collect(resolve_url("https://www.youtube.com/watch?v=abc123"), {"max_comments": 50})
    assert out["status"] == "SOURCE_UNAVAILABLE"
    assert out["error_code"] == "COMMENTS_DISABLED"


def test_seven_step_mvp_workflow_demo_path(client: TestClient):
    register_all_handlers()
    headers = login_staff(client, "admin@example.org", "SafeVoiceAdmin!2026", DEMO_ADMIN_TOTP_SECRET)

    # Step 1: Create DEMO collection job
    r_job = client.post(
        "/api/v1/collection/jobs",
        json={
            "platform": "demo",
            "target_type": "VIDEO",
            "target_url": "https://www.youtube.com/watch?v=DEMO_VIDEO_01",
            "scope": {"max_comments": 50},
            "mode": "DEMO",
        },
        headers=headers,
    )
    assert r_job.status_code == 201

    # Step 2 & 3: Worker runs demo_load -> then classify_content -> creates evidence_records
    with SessionLocal() as db:
        run_one_job(db, "test-worker")
        run_one_job(db, "test-worker")

    # Step 5: Check review queue
    r_q = client.get("/api/v1/review/queue")
    assert r_q.status_code == 200
    items = r_q.json()["items"]
    assert len(items) >= 1
    ev_ref = items[0]["evidence_ref"]

    r_det = client.get(f"/api/v1/evidence/{ev_ref}")
    assert r_det.status_code == 200
    assert r_det.json()["classification"]["disclaimer"] == AI_DISCLAIMER

    # Claim & Record human decision (Step 6)
    assert client.post(f"/api/v1/review/{ev_ref}/claim", headers=headers).status_code == 200
    r_dec = client.post(
        f"/api/v1/review/{ev_ref}/decision",
        json={
            "decision": "RELEVANT_EVIDENCE",
            "rationale": "Reviewed synthetic demo comment and confirmed threat indicator.",
            "attestation": True,
            "reviewer_category": "THREAT_INTIMIDATION",
            "agrees_with_ai": True,
        },
        headers=headers,
    )
    assert r_dec.status_code == 200

    # Step 7: Generate PDF report, download, and verify integrity
    r_rpt = client.post("/api/v1/reports/evidence", json={"evidence_refs": [ev_ref]}, headers=headers)
    assert r_rpt.status_code == 201
    rpt_ref = r_rpt.json()["report_ref"]
    assert r_rpt.json()["mode"] == "DEMO"

    r_dl = client.get(f"/api/v1/reports/evidence/{rpt_ref}/download")
    assert r_dl.status_code == 200
    assert r_dl.content.startswith(b"%PDF")

    r_ver = client.post(f"/api/v1/reports/evidence/{rpt_ref}/verify", headers=headers)
    assert r_ver.status_code == 200
    assert r_ver.json()["status"] == "PASS"

    r_ev_ver = client.post(f"/api/v1/evidence/{ev_ref}/integrity/verify", headers=headers)
    assert r_ev_ver.status_code == 200
    assert r_ev_ver.json()["status"] == "PASS"

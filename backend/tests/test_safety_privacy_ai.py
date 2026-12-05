from __future__ import annotations

import io
import uuid
from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient
from PIL import Image

from app.ai.taxonomy import AI_DISCLAIMER, AI_LIMITATIONS_EXPLANATION
from app.config import get_settings
from app.db import SessionLocal
from app.models.evidence import EvidenceFile, EvidenceRecord, EvidenceShareLink, IncidentTimelineEvent
from app.models.system import AuditLog
from app.security.crypto import decrypt_bytes, encrypt_bytes, hmac_digest
from app.seed.seed_data import DEMO_INVESTIGATOR_TOTP_SECRET
from app.services.storage_service import storage_service
from tests.conftest import login_staff


def _png_bytes() -> bytes:
    img = Image.new("RGB", (120, 60), color=(240, 240, 240))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_evidence_encrypted_at_rest_and_no_store_headers(client: TestClient, monkeypatch):
    headers = login_staff(
        client, "investigator@example.org", "SafeVoiceInv!2026", DEMO_INVESTIGATOR_TOTP_SECRET
    )

    class _MockOcr:
        name = "mock-ocr"

        def is_available(self):
            return True

        def extract_text(self, image_bytes: bytes, language_hint=None):
            return "Telegram\n@alice: Stop messaging me 10:15 AM", 0.88

    monkeypatch.setattr("app.services.extraction_service.get_default_ocr_engine", lambda: _MockOcr())

    raw_png = _png_bytes()
    resp = client.post(
        "/api/v1/evidence/screenshots",
        content=raw_png,
        headers={**headers, "Content-Type": "image/png", "Idempotency-Key": f"enc-{uuid.uuid4()}"},
    )
    assert resp.status_code == 201
    # Verify Cache-Control: no-store and Referrer-Policy on restricted responses
    assert "no-store" in resp.headers.get("cache-control", "")
    assert resp.headers.get("referrer-policy") == "no-referrer"

    ev_ref = resp.json()["evidence_ref"]
    file_id = resp.json()["file_id"]

    # Verify raw file on disk is AES-256-GCM ciphertext (NOT raw PNG!)
    with SessionLocal() as db:
        ev = db.query(EvidenceRecord).filter(EvidenceRecord.evidence_ref == ev_ref).one()
        ef = db.query(EvidenceFile).filter(EvidenceFile.evidence_record_id == ev.id).one()
        settings = get_settings()
        disk_path = storage_service._local_path(settings.s3_bucket_evidence, ef.object_key)
        on_disk = disk_path.read_bytes()
        assert on_disk.startswith(b"SVE1")
        assert not on_disk.startswith(b"\x89PNG")
        assert decrypt_bytes(on_disk) == raw_png

    # Authenticated retrieval still returns decrypted original PNG and passes integrity check
    dl = client.get(f"/api/v1/evidence/{ev_ref}/files/{file_id}", headers=headers)
    assert dl.status_code == 200
    assert dl.content == raw_png
    assert "no-store" in dl.headers.get("cache-control", "")

    ver = client.post(f"/api/v1/evidence/{ev_ref}/integrity/verify", headers=headers)
    assert ver.status_code == 200
    assert ver.json()["status"] == "PASS"


def test_scoped_expiring_and_revocable_evidence_sharing(client: TestClient):
    headers = login_staff(
        client, "investigator@example.org", "SafeVoiceInv!2026", DEMO_INVESTIGATOR_TOTP_SECRET
    )
    resp = client.post(
        "/api/v1/evidence/screenshots",
        content=_png_bytes(),
        headers={**headers, "Content-Type": "image/png", "Idempotency-Key": f"share-{uuid.uuid4()}"},
    )
    assert resp.status_code == 201
    ev_ref = resp.json()["evidence_ref"]

    # Create share token
    r_sh = client.post(
        f"/api/v1/evidence/{ev_ref}/shares",
        json={"scope": "READ_METADATA", "expires_in_minutes": 30},
        headers=headers,
    )
    assert r_sh.status_code == 201
    share_id = r_sh.json()["id"]
    token = r_sh.json()["share_token"]

    # Unauthenticated access with share token alone must STILL fail (401)
    saved_cookies = dict(client.cookies)
    client.cookies.clear()
    assert client.get("/api/v1/evidence/shared/view", headers={"X-Share-Token": token}).status_code == 401
    for k, v in saved_cookies.items():
        client.cookies.set(k, v)

    # Authorized access with valid share token succeeds & audits
    r_view = client.get("/api/v1/evidence/shared/view", headers={"X-Share-Token": token})
    assert r_view.status_code == 200
    assert r_view.json()["evidence_ref"] == ev_ref
    assert r_view.json()["files"] == []  # READ_METADATA excludes files

    # Revoking share token immediately blocks access
    r_rev = client.post(f"/api/v1/evidence/{ev_ref}/shares/{share_id}/revoke", headers=headers)
    assert r_rev.status_code == 200
    assert client.get("/api/v1/evidence/shared/view", headers={"X-Share-Token": token}).status_code == 403

    # Expired share token fails
    with SessionLocal() as db:
        ev = db.query(EvidenceRecord).filter(EvidenceRecord.evidence_ref == ev_ref).one()
        exp_tok = "expired-share-token-test-123"
        db.add(
            EvidenceShareLink(
                evidence_record_id=ev.id,
                created_by=ev.created_by,
                token_hash=hmac_digest(exp_tok),
                scope="READ_METADATA",
                expires_at=datetime.now(timezone.utc) - timedelta(minutes=1),
            )
        )
        db.commit()
    assert client.get("/api/v1/evidence/shared/view", headers={"X-Share-Token": exp_tok}).status_code == 403


def test_responsible_ai_human_reviewed_timeline_preserves_original_and_limitations(
    client: TestClient, monkeypatch
):
    headers = login_staff(
        client, "investigator@example.org", "SafeVoiceInv!2026", DEMO_INVESTIGATOR_TOTP_SECRET
    )

    class _MockOcr:
        name = "mock-ocr"

        def is_available(self):
            return True

        def extract_text(self, image_bytes: bytes, language_hint=None):
            return "Telegram\n@sender_x: Leave me alone\n@sender_x [11:05 AM]: Watch out", 0.85

    monkeypatch.setattr("app.services.extraction_service.get_default_ocr_engine", lambda: _MockOcr())

    raw_png = _png_bytes()
    resp = client.post(
        "/api/v1/evidence/screenshots",
        content=raw_png,
        headers={**headers, "Content-Type": "image/png", "Idempotency-Key": f"tl-{uuid.uuid4()}"},
    )
    assert resp.status_code == 201
    ev_ref = resp.json()["evidence_ref"]
    file_id = resp.json()["file_id"]

    # Generate AI timeline suggestions
    r_gen = client.post(f"/api/v1/evidence/{ev_ref}/timeline/generate", headers=headers)
    assert r_gen.status_code == 200
    tl = r_gen.json()
    assert tl["ai_disclaimer"] == AI_DISCLAIMER
    assert tl["ai_limitations"] == AI_LIMITATIONS_EXPLANATION
    assert len(tl["events"]) == 2
    # First message had no visible timestamp -> marked uncertain, never invented!
    assert tl["events"][0]["event_date_or_time"] is None
    assert tl["events"][0]["is_time_uncertain"] is True
    assert tl["events"][0]["review_status"] == "PENDING_REVIEW"

    # Human edits event 1 and rejects event 2; original AI suggestion preserved!
    ev1_id = tl["events"][0]["id"]
    orig_ai_sum = tl["events"][0]["ai_original_summary"]
    r_edit = client.patch(
        f"/api/v1/evidence/{ev_ref}/timeline/{ev1_id}",
        json={
            "action": "EDIT",
            "human_approved_summary": "Verified unwanted contact message from @sender_x.",
            "human_approved_time": "11:04 AM (approx)",
        },
        headers=headers,
    )
    assert r_edit.status_code == 200
    assert r_edit.json()["review_status"] == "EDITED"
    assert r_edit.json()["ai_original_summary"] == orig_ai_sum
    assert r_edit.json()["human_approved_summary"] == "Verified unwanted contact message from @sender_x."

    ev2_id = tl["events"][1]["id"]
    r_rej = client.patch(
        f"/api/v1/evidence/{ev_ref}/timeline/{ev2_id}",
        json={"action": "REJECT"},
        headers=headers,
    )
    assert r_rej.status_code == 200
    assert r_rej.json()["review_status"] == "REJECTED"

    # Original evidence file remains untouched and passes SHA-256 verification
    assert client.get(f"/api/v1/evidence/{ev_ref}/files/{file_id}", headers=headers).content == raw_png
    assert client.post(f"/api/v1/evidence/{ev_ref}/integrity/verify", headers=headers).json()["status"] == "PASS"

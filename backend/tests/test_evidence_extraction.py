from __future__ import annotations

import io
import uuid

from fastapi.testclient import TestClient
from PIL import Image, ImageDraw, ImageFont

from app.db import SessionLocal
from app.models.evidence import EvidenceFile, EvidenceRecord
from app.models.extraction import (
    EvidenceExtractionJob,
    ExtractedAccount,
    ExtractedMessage,
    ExtractedParticipant,
    ExtractedSourceMetadata,
    ExtractionCorrection,
)
from app.models.incidents import Incident
from app.recording.ocr import get_default_ocr_engine
from app.recording.pipeline import process_recording_session
from app.seed.seed_data import DEMO_ADMIN_TOTP_SECRET, DEMO_INVESTIGATOR_TOTP_SECRET
from tests.conftest import login_staff


def _make_conversation_png() -> bytes:
    img = Image.new("RGB", (900, 420), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)
    font = ImageFont.load_default()
    lines = [
        "Telegram",
        "URL: https://t.me/safevoice_case_chat",
        "Chat: Direct Message",
        "From: Selam Tesfaye (@selam_t)",
        "To: Dawit Kebede (@dawit_k)",
        "Selam Tesfaye (@selam_t) [10:42 AM]: Please stop sending these threats.",
        "Dawit Kebede (@dawit_k) [10:44 AM]: I will post your private photos tonight.",
    ]
    y = 24
    for line in lines:
        draw.text((24, y), line, fill=(0, 0, 0), font=font)
        y += 44
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


class SyntheticConversationOcrEngine:
    name = "synthetic-test-ocr"

    def is_available(self) -> bool:
        return True

    def extract_text(self, image_bytes: bytes, language_hint: str | None = None):
        return (
            "Telegram\n"
            "URL: https://t.me/safevoice_case_chat\n"
            "Chat: Direct Message\n"
            "From: Selam Tesfaye (@selam_t)\n"
            "To: Dawit Kebede (@dawit_k)\n"
            "Selam Tesfaye (@selam_t) [10:42 AM]: Please stop sending these threats.\n"
            "Dawit Kebede (@dawit_k) [10:44 AM]: I will post your private photos tonight.",
            0.91,
        )


class FailingOcrEngine:
    name = "failing-test-ocr"

    def is_available(self) -> bool:
        return False

    def extract_text(self, image_bytes: bytes, language_hint: str | None = None):
        raise RuntimeError("OCR engine unavailable")


def test_instant_screenshot_triggers_structured_extraction_and_persists_across_relogin(
    client: TestClient, monkeypatch
):
    monkeypatch.setattr(
        "app.services.extraction_service.get_default_ocr_engine",
        lambda: SyntheticConversationOcrEngine(),
    )
    headers = login_staff(
        client, "investigator@example.org", "SafeVoiceInv!2026", DEMO_INVESTIGATOR_TOTP_SECRET
    )

    # Create an incident to associate with the screenshot
    with SessionLocal() as db:
        inc = Incident(
            public_ref=f"TFG-{uuid.uuid4().hex[:6].upper()}",
            mode="REAL",
            status="RECEIVED",
            incident_type="harassment",
        )
        db.add(inc)
        db.commit()
        incident_id = str(inc.id)

    png_bytes = _make_conversation_png()
    resp = client.post(
        f"/api/v1/evidence/screenshots?incident_id={incident_id}&source_type=browser_tab",
        content=png_bytes,
        headers={**headers, "Content-Type": "image/png", "Idempotency-Key": f"shot-{uuid.uuid4()}"},
    )
    assert resp.status_code == 201, resp.text
    body = resp.json()
    ev_ref = body["evidence_ref"]
    file_id = body["file_id"]
    assert body["extraction"]["status"] == "COMPLETED"

    # Verify DB persistence & linkage
    with SessionLocal() as db:
        ev = db.query(EvidenceRecord).filter(EvidenceRecord.evidence_ref == ev_ref).one()
        ef = db.query(EvidenceFile).filter(EvidenceFile.evidence_record_id == ev.id).one()
        job = db.query(EvidenceExtractionJob).filter(EvidenceExtractionJob.evidence_record_id == ev.id).one()
        accounts = db.query(ExtractedAccount).filter(ExtractedAccount.evidence_record_id == ev.id).all()
        participants = db.query(ExtractedParticipant).filter(ExtractedParticipant.evidence_record_id == ev.id).all()
        messages = (
            db.query(ExtractedMessage)
            .filter(ExtractedMessage.evidence_record_id == ev.id)
            .order_by(ExtractedMessage.sequence_no.asc())
            .all()
        )
        sources = db.query(ExtractedSourceMetadata).filter(ExtractedSourceMetadata.evidence_record_id == ev.id).all()

        assert str(ef.id) == file_id
        assert job.status == "COMPLETED"
        assert job.evidence_file_id == ef.id
        assert str(job.incident_id) == incident_id

        handles = {a.username_or_handle for a in accounts}
        names = {a.display_name for a in accounts}
        assert "@selam_t" in handles
        assert "@dawit_k" in handles
        assert "Selam Tesfaye" in names
        assert "Dawit Kebede" in names
        for a in accounts:
            assert a.evidence_record_id == ev.id
            assert a.evidence_file_id == ef.id
            assert str(a.incident_id) == incident_id

        assert len(participants) >= 2
        assert len(messages) == 2
        assert messages[0].sender_label == "Selam Tesfaye"
        assert messages[0].visible_timestamp == "10:42 AM"
        assert "stop sending these threats" in (messages[0].message_content or "")
        assert messages[1].sender_label == "Dawit Kebede"
        assert messages[1].visible_timestamp == "10:44 AM"
        assert len(sources) == 1
        assert sources[0].platform_name == "Telegram"
        assert sources[0].visible_url == "https://t.me/safevoice_case_chat"

    # Simulate fresh login / refresh: clear cookies and log in again
    client.cookies.clear()
    headers2 = login_staff(
        client, "investigator@example.org", "SafeVoiceInv!2026", DEMO_INVESTIGATOR_TOTP_SECRET
    )

    detail = client.get(f"/api/v1/evidence/{ev_ref}", headers=headers2)
    assert detail.status_code == 200
    d_json = detail.json()
    assert d_json["extraction"]["status"] == "COMPLETED"
    assert len(d_json["extraction"]["accounts"]) == 2
    assert len(d_json["extraction"]["messages"]) == 2
    assert d_json["extraction"]["source_metadata"][0]["platform_name"] == "Telegram"

    vault = client.get("/api/v1/evidence/vault", headers=headers2)
    assert vault.status_code == 200
    v_item = next(i for i in vault.json()["items"] if i["evidence_ref"] == ev_ref)
    assert v_item["extraction_summary"]["status"] == "COMPLETED"
    assert v_item["extraction_summary"]["account_count"] == 2
    assert v_item["extraction_summary"]["platform_name"] == "Telegram"


def test_failed_extraction_preserves_screenshot_and_retry_creates_no_duplicates(
    client: TestClient, monkeypatch
):
    monkeypatch.setattr(
        "app.services.extraction_service.get_default_ocr_engine",
        lambda: FailingOcrEngine(),
    )
    headers = login_staff(
        client, "investigator@example.org", "SafeVoiceInv!2026", DEMO_INVESTIGATOR_TOTP_SECRET
    )

    png_bytes = _make_conversation_png()
    resp = client.post(
        "/api/v1/evidence/screenshots",
        content=png_bytes,
        headers={**headers, "Content-Type": "image/png", "Idempotency-Key": f"fail-{uuid.uuid4()}"},
    )
    assert resp.status_code == 201
    ev_ref = resp.json()["evidence_ref"]
    file_id = resp.json()["file_id"]
    assert resp.json()["extraction"]["status"] == "FAILED"

    # Original screenshot is still preserved and downloadable
    img_resp = client.get(f"/api/v1/evidence/{ev_ref}/files/{file_id}", headers=headers)
    assert img_resp.status_code == 200
    assert img_resp.content == png_bytes

    # Now switch OCR engine to working and retry twice
    monkeypatch.setattr(
        "app.services.extraction_service.get_default_ocr_engine",
        lambda: SyntheticConversationOcrEngine(),
    )
    r1 = client.post(f"/api/v1/evidence/{ev_ref}/extraction/retry", headers=headers)
    assert r1.status_code == 200
    assert r1.json()["status"] == "COMPLETED"
    assert len(r1.json()["accounts"]) == 2
    assert len(r1.json()["messages"]) == 2

    r2 = client.post(f"/api/v1/evidence/{ev_ref}/extraction/retry", headers=headers)
    assert r2.status_code == 200
    assert len(r2.json()["accounts"]) == 2
    assert len(r2.json()["messages"]) == 2
    assert len(r2.json()["source_metadata"]) == 1
    assert r2.json()["latest_job"]["attempt_count"] == 3


def test_human_corrections_preserve_original_extraction_values(client: TestClient, monkeypatch):
    monkeypatch.setattr(
        "app.services.extraction_service.get_default_ocr_engine",
        lambda: SyntheticConversationOcrEngine(),
    )
    headers = login_staff(
        client, "investigator@example.org", "SafeVoiceInv!2026", DEMO_INVESTIGATOR_TOTP_SECRET
    )
    resp = client.post(
        "/api/v1/evidence/screenshots",
        content=_make_conversation_png(),
        headers={**headers, "Content-Type": "image/png", "Idempotency-Key": f"corr-{uuid.uuid4()}"},
    )
    assert resp.status_code == 201
    ev_ref = resp.json()["evidence_ref"]

    ext = client.get(f"/api/v1/evidence/{ev_ref}/extraction", headers=headers).json()
    acc = ext["accounts"][0]
    orig_display = acc["display_name"]
    msg = ext["messages"][0]
    orig_msg = msg["message_content"]

    patch_acc = client.patch(
        f"/api/v1/evidence/{ev_ref}/extraction/accounts/{acc['id']}",
        json={
            "verification_status": "CORRECTED",
            "corrected_display_name": "Selam T. (Corrected)",
            "rationale": "Clarified abbreviated surname from header.",
        },
        headers=headers,
    )
    assert patch_acc.status_code == 200
    updated_acc = next(a for a in patch_acc.json()["accounts"] if a["id"] == acc["id"])
    assert updated_acc["display_name"] == orig_display
    assert updated_acc["corrected_display_name"] == "Selam T. (Corrected)"
    assert updated_acc["verification_status"] == "CORRECTED"

    patch_msg = client.patch(
        f"/api/v1/evidence/{ev_ref}/extraction/messages/{msg['id']}",
        json={
            "verification_status": "VERIFIED",
            "corrected_message_content": "Please stop sending these threats.",
        },
        headers=headers,
    )
    assert patch_msg.status_code == 200
    updated_msg = next(m for m in patch_msg.json()["messages"] if m["id"] == msg["id"])
    assert updated_msg["message_content"] == orig_msg
    assert updated_msg["verification_status"] == "VERIFIED"

    with SessionLocal() as db:
        corr_rows = db.query(ExtractionCorrection).all()
        assert len(corr_rows) >= 2


def test_unauthorized_users_cannot_retrieve_extracted_information(client: TestClient, monkeypatch):
    monkeypatch.setattr(
        "app.services.extraction_service.get_default_ocr_engine",
        lambda: SyntheticConversationOcrEngine(),
    )
    admin_headers = login_staff(client, "admin@example.org", "SafeVoiceAdmin!2026", DEMO_ADMIN_TOTP_SECRET)

    # Create incident assigned specifically to admin
    with SessionLocal() as db:
        from app.models.identity import User

        admin_user = db.query(User).filter(User.email_norm == "admin@example.org").one()
        inc = Incident(
            public_ref=f"TFG-{uuid.uuid4().hex[:6].upper()}",
            mode="REAL",
            status="IN_REVIEW",
            incident_type="doxxing",
            assigned_to=admin_user.id,
        )
        db.add(inc)
        db.commit()
        inc_id = str(inc.id)

    resp = client.post(
        f"/api/v1/evidence/screenshots?incident_id={inc_id}",
        content=_make_conversation_png(),
        headers={**admin_headers, "Content-Type": "image/png", "Idempotency-Key": f"authz-{uuid.uuid4()}"},
    )
    assert resp.status_code == 201
    ev_ref = resp.json()["evidence_ref"]

    # Unauthenticated request must fail with 401
    client.cookies.clear()
    assert client.get(f"/api/v1/evidence/{ev_ref}/extraction").status_code == 401

    # Another investigator not assigned to that case must receive 403
    inv_headers = login_staff(
        client, "investigator@example.org", "SafeVoiceInv!2026", DEMO_INVESTIGATOR_TOTP_SECRET
    )
    assert client.get(f"/api/v1/evidence/{ev_ref}/extraction", headers=inv_headers).status_code == 403


def test_recording_frames_also_run_structured_extraction(client: TestClient):
    headers = login_staff(
        client, "investigator@example.org", "SafeVoiceInv!2026", DEMO_INVESTIGATOR_TOTP_SECRET
    )
    r_sess = client.post(
        "/api/v1/recordings/sessions",
        json={"authorization_confirmed": True, "capture_source_type": "tab"},
        headers=headers,
    )
    assert r_sess.status_code == 201
    sess_id = r_sess.json()["id"]

    # Upload a client-captured frame + a small video chunk
    r_frame = client.post(
        f"/api/v1/recordings/sessions/{sess_id}/frames?frame_seq=1&timestamp_ms=1000&extraction_reason=INTERVAL",
        content=_make_conversation_png(),
        headers={**headers, "Content-Type": "image/png"},
    )
    assert r_frame.status_code == 201

    r_chunk = client.post(
        f"/api/v1/recordings/sessions/{sess_id}/chunks?sequence_no=0",
        content=b"\x1a\x45\xdf\xa3" + b"\x00" * 64,
        headers={**headers, "Content-Type": "application/octet-stream"},
    )
    assert r_chunk.status_code == 201

    r_fin = client.post(
        f"/api/v1/recordings/sessions/{sess_id}/finalize?process_sync=false",
        headers=headers,
    )
    assert r_fin.status_code == 200
    ev_ref = r_fin.json()["evidence_ref"]

    with SessionLocal() as db:
        process_recording_session(db, uuid.UUID(sess_id), ocr_engine=SyntheticConversationOcrEngine())

    ext = client.get(f"/api/v1/evidence/{ev_ref}/extraction", headers=headers)
    assert ext.status_code == 200
    data = ext.json()
    assert data["status"] == "COMPLETED"
    assert len(data["accounts"]) == 2
    assert len(data["messages"]) == 2


def test_end_to_end_real_ocr_on_synthetic_png_if_available(client: TestClient):
    engine = get_default_ocr_engine()
    if hasattr(engine, "is_available") and not engine.is_available():
        return
    headers = login_staff(
        client, "investigator@example.org", "SafeVoiceInv!2026", DEMO_INVESTIGATOR_TOTP_SECRET
    )
    # Render a larger, crisp synthetic PNG for real OCR
    img = Image.new("RGB", (1200, 500), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)
    lines = [
        "Telegram",
        "From: Selam Tesfaye (@selam_t)",
        "To: Dawit Kebede (@dawit_k)",
        "Selam Tesfaye (@selam_t) [10:42 AM]: Please stop sending these threats.",
        "Dawit Kebede (@dawit_k) [10:44 AM]: I will post your photos tonight.",
    ]
    y = 30
    for line in lines:
        draw.text((30, y), line, fill=(0, 0, 0), font_size=24)
        y += 65
    buf = io.BytesIO()
    img.save(buf, format="PNG")

    resp = client.post(
        "/api/v1/evidence/screenshots",
        content=buf.getvalue(),
        headers={**headers, "Content-Type": "image/png", "Idempotency-Key": f"e2e-real-{uuid.uuid4()}"},
    )
    assert resp.status_code == 201
    ev_ref = resp.json()["evidence_ref"]
    ext = client.get(f"/api/v1/evidence/{ev_ref}/extraction", headers=headers).json()
    assert ext["status"] in ("COMPLETED", "PARTIALLY_COMPLETED")
    assert ext["latest_job"]["raw_ocr_text"]
    assert len(ext["accounts"]) >= 1

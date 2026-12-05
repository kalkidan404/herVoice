from __future__ import annotations

import hashlib
import io
import uuid

from fastapi.testclient import TestClient
from PIL import Image

from app.ai.taxonomy import AI_DISCLAIMER
from app.db import SessionLocal
from app.models.recording import ExtractedFrame, RecordingSession
from app.recording.ocr import deduplicate_transcript_entries, parse_ocr_lines
from app.recording.pipeline import process_recording_session
from app.seed.seed_data import DEMO_INVESTIGATOR_TOTP_SECRET
from app.services.storage_service import storage_service
from tests.conftest import login_staff


class FakeOcrEngine:
    name = "fake-ocr-test"

    def extract_text(self, image_bytes: bytes, language_hint: str | None = None):
        return (
            "Telegram\n"
            "@harasser_01: Keep talking and you will see what happens 10:15 AM\n"
            "@harasser_01: Keep talking and you will see what happens 10:15 AM\n"
            "ok",
            0.85,
        )


def test_recording_session_requires_authorization(client: TestClient):
    headers = login_staff(client, "investigator@example.org", "SafeVoiceInv!2026", DEMO_INVESTIGATOR_TOTP_SECRET)
    r_bad = client.post(
        "/api/v1/recordings/sessions",
        json={"authorization_confirmed": False},
        headers=headers,
    )
    assert r_bad.status_code == 400


def test_live_recording_chunk_finalize_ocr_and_ai_workflow(client: TestClient, monkeypatch):
    headers = login_staff(client, "investigator@example.org", "SafeVoiceInv!2026", DEMO_INVESTIGATOR_TOTP_SECRET)

    # 1. Create recording session
    r_sess = client.post(
        "/api/v1/recordings/sessions",
        json={"authorization_confirmed": True, "capture_source_type": "window", "mode": "DEMO"},
        headers=headers,
    )
    assert r_sess.status_code == 201
    sess_id = r_sess.json()["id"]

    # 2. State transitions: RECORDING -> PAUSED -> RECORDING
    assert client.patch(
        f"/api/v1/recordings/sessions/{sess_id}/state",
        json={"status": "RECORDING", "duration_ms": 1000},
        headers=headers,
    ).status_code == 200
    assert client.patch(
        f"/api/v1/recordings/sessions/{sess_id}/state",
        json={"status": "PAUSED", "duration_ms": 2500},
        headers=headers,
    ).status_code == 200

    # 3. Bookmark
    r_bm = client.post(
        f"/api/v1/recordings/sessions/{sess_id}/bookmarks",
        json={"timestamp_ms": 2000, "label": "Threat message visible"},
        headers=headers,
    )
    assert r_bm.status_code == 201

    # 4. Chunk upload + duplicate prevention
    chunk0 = b"WEBM_HEADER_CHUNK_0"
    chunk1 = b"WEBM_BODY_CHUNK_1"
    r_c0 = client.post(
        f"/api/v1/recordings/sessions/{sess_id}/chunks?sequence_no=0",
        content=chunk0,
        headers={**headers, "Idempotency-Key": "c0"},
    )
    assert r_c0.status_code == 201
    assert r_c0.json()["duplicate"] is False

    # Retry same sequence_no -> duplicate prevented
    r_c0_dup = client.post(
        f"/api/v1/recordings/sessions/{sess_id}/chunks?sequence_no=0",
        content=chunk0,
        headers={**headers, "Idempotency-Key": "c0"},
    )
    assert r_c0_dup.status_code == 201
    assert r_c0_dup.json()["duplicate"] is True

    r_c1 = client.post(
        f"/api/v1/recordings/sessions/{sess_id}/chunks?sequence_no=1",
        content=chunk1,
        headers={**headers, "Idempotency-Key": "c1"},
    )
    assert r_c1.status_code == 201

    # 5. Finalize recording (skip sync ffmpeg since ffmpeg may not be on Windows host; verify SHA-256)
    r_fin = client.post(
        f"/api/v1/recordings/sessions/{sess_id}/finalize?process_sync=false",
        headers=headers,
    )
    assert r_fin.status_code == 200
    expected_sha = hashlib.sha256(chunk0 + chunk1).hexdigest()
    assert r_fin.json()["original_sha256"] == expected_sha
    assert r_fin.json()["evidence_record_id"] is not None

    # Original media downloadable
    r_media = client.get(f"/api/v1/recordings/sessions/{sess_id}/media")
    assert r_media.status_code == 200
    assert r_media.content == chunk0 + chunk1

    # 6. Simulate extracted frame & run OCR + deduplication pipeline
    buf = io.BytesIO()
    Image.new("RGB", (64, 64), color=(89, 23, 27)).save(buf, format="PNG")
    png_bytes = buf.getvalue()

    def fake_extractor(video_bytes: bytes, **kwargs):
        from app.recording.extractor import ExtractedFrameData

        return [
            ExtractedFrameData(
                frame_seq=1,
                timestamp_ms=2000,
                image_bytes=png_bytes,
                sha256=hashlib.sha256(png_bytes).hexdigest(),
                extraction_reason="BOOKMARK",
            )
        ], []

    monkeypatch.setattr("app.recording.pipeline.extract_frames_from_video", fake_extractor)

    with SessionLocal() as db:
        res = process_recording_session(db, uuid.UUID(sess_id), ocr_engine=FakeOcrEngine())
        assert res["status"] == "COMPLETED"
        assert res["frame_count"] == 1
        assert res["transcript_entries"] == 3  # 1 duplicate line removed

    # 7. Retrieve frames & transcript
    r_frames = client.get(f"/api/v1/recordings/sessions/{sess_id}/frames")
    assert r_frames.status_code == 200
    assert len(r_frames.json()["items"]) == 1

    r_tr = client.get(f"/api/v1/recordings/sessions/{sess_id}/transcript")
    assert r_tr.status_code == 200
    entries = r_tr.json()["entries"]
    assert len(entries) == 3
    threat_entry = next(e for e in entries if "you will see what happens" in e["raw_ocr_text"])
    assert threat_entry["sender_name"] == "@harasser_01"
    assert threat_entry["platform_indicator"] == "telegram"
    # Short "ok" line is marked uncertain
    short_entry = next(e for e in entries if e["raw_ocr_text"] == "ok")
    assert short_entry["is_uncertain"] is True

    # 8. Human correction layer preserves raw_ocr_text
    r_edit = client.patch(
        f"/api/v1/recordings/sessions/{sess_id}/transcript/entries/{threat_entry['id']}",
        json={"reviewed_text": "Keep talking and you will see what happens."},
        headers=headers,
    )
    assert r_edit.status_code == 200

    # 9. AI analysis on selected transcript entries
    r_ai = client.post(
        f"/api/v1/recordings/sessions/{sess_id}/analyze",
        json={"entry_ids": [threat_entry["id"]]},
        headers=headers,
    )
    assert r_ai.status_code == 200
    ai_res = r_ai.json()
    assert ai_res["disclaimer"] == AI_DISCLAIMER
    assert ai_res["results"][0]["predicted_category"] == "THREAT_INTIMIDATION"
    assert ai_res["results"][0]["timestamp_ms"] == 2000


def test_ocr_deduplication_and_uncertainty():
    lines1 = parse_ocr_lines("Alice: Hello\nBob: See you", 0.90)
    lines2 = parse_ocr_lines("Bob: See you\nCharlie: ?", None)
    combined = [(0, None, l) for l in lines1] + [(3000, None, l) for l in lines2]
    deduped = deduplicate_transcript_entries(combined)
    assert len(deduped) == 3
    assert deduped[2][2].is_uncertain is True


def test_browser_frame_upload_case_link_and_persistence(client: TestClient):
    # 1. Create an incident to link the recording session to
    r_inc = client.post(
        "/api/v1/reports",
        json={
            "incident_type": "cyberstalking",
            "description": "Synthetic conversation capture test",
            "consent_evidence_review": True,
        },
    )
    assert r_inc.status_code == 201

    headers = login_staff(client, "investigator@example.org", "SafeVoiceInv!2026", DEMO_INVESTIGATOR_TOTP_SECRET)
    inc_id = client.get("/api/v1/incidents").json()["items"][0]["id"]

    # 2. Create recording session linked to case
    r_sess = client.post(
        "/api/v1/recordings/sessions",
        json={"incident_id": inc_id, "authorization_confirmed": True, "capture_source_type": "browser", "mode": "REAL"},
        headers=headers,
    )
    assert r_sess.status_code == 201
    sess_id = r_sess.json()["id"]

    # 3. Spoofed non-image frame rejected with 415
    r_bad = client.post(
        f"/api/v1/recordings/sessions/{sess_id}/frames?frame_seq=1&timestamp_ms=500&extraction_reason=SCENE_CHANGE",
        content=b"not a png",
        headers=headers,
    )
    assert r_bad.status_code == 415

    # 4. Upload real PNG screenshot
    buf = io.BytesIO()
    Image.new("RGB", (120, 80), color=(89, 23, 27)).save(buf, format="PNG")
    png_bytes = buf.getvalue()
    expected_png_sha = hashlib.sha256(png_bytes).hexdigest()

    r_f1 = client.post(
        f"/api/v1/recordings/sessions/{sess_id}/frames?frame_seq=1&timestamp_ms=1000&extraction_reason=SCENE_CHANGE",
        content=png_bytes,
        headers=headers,
    )
    assert r_f1.status_code == 201
    assert r_f1.json()["sha256"] == expected_png_sha
    assert r_f1.json()["duplicate"] is False
    frame_id = r_f1.json()["id"]

    # Duplicate frame_seq returns duplicate=True
    r_f1_dup = client.post(
        f"/api/v1/recordings/sessions/{sess_id}/frames?frame_seq=1&timestamp_ms=1000&extraction_reason=SCENE_CHANGE",
        content=png_bytes,
        headers=headers,
    )
    assert r_f1_dup.status_code == 201
    assert r_f1_dup.json()["duplicate"] is True

    # 5. Upload chunk and finalize (sync processing preserves browser frames even without ffmpeg)
    assert client.post(
        f"/api/v1/recordings/sessions/{sess_id}/chunks?sequence_no=0",
        content=b"WEBM_SYNTHETIC_STREAM",
        headers=headers,
    ).status_code == 201

    r_fin = client.post(f"/api/v1/recordings/sessions/{sess_id}/finalize", headers=headers)
    assert r_fin.status_code == 200
    assert r_fin.json()["status"] == "COMPLETED"
    ev_id = r_fin.json()["evidence_record_id"]
    assert ev_id is not None

    # 6. Retrieve persisted session, PNG image, enriched evidence detail, and verify integrity
    assert any(s["id"] == sess_id for s in client.get("/api/v1/recordings/sessions").json()["items"])
    r_img = client.get(f"/api/v1/recordings/sessions/{sess_id}/frames/{frame_id}/image")
    assert r_img.status_code == 200
    assert hashlib.sha256(r_img.content).hexdigest() == expected_png_sha

    ev_ref = client.get("/api/v1/review/queue").json()["items"][0]["evidence_ref"]
    r_ev = client.get(f"/api/v1/evidence/{ev_ref}")
    assert r_ev.status_code == 200
    assert r_ev.json()["incident_id"] == inc_id
    assert r_ev.json()["recording_session"]["id"] == sess_id
    assert len(r_ev.json()["extracted_frames"]) == 1

    r_ver = client.post(f"/api/v1/evidence/{ev_ref}/integrity/verify", headers=headers)
    assert r_ver.status_code == 200
    assert r_ver.json()["status"] == "PASS"


def test_instant_screenshot_and_evidence_vault(client: TestClient):
    # Unauthenticated access rejected
    assert client.post("/api/v1/evidence/screenshots", content=b"x").status_code == 401
    assert client.get("/api/v1/evidence/vault").status_code == 401

    headers = login_staff(client, "investigator@example.org", "SafeVoiceInv!2026", DEMO_INVESTIGATOR_TOTP_SECRET)

    # Create incident to associate screenshot with
    r_inc = client.post(
        "/api/v1/reports",
        json={"incident_type": "sextortion", "description": "Instant screenshot case", "consent_evidence_review": True},
    )
    assert r_inc.status_code == 201
    inc_id = client.get("/api/v1/incidents").json()["items"][0]["id"]

    # Reject non-image spoofed payload
    assert (
        client.post("/api/v1/evidence/screenshots", content=b"not-a-png", headers=headers).status_code == 415
    )

    # Upload valid PNG screenshot
    buf = io.BytesIO()
    Image.new("RGB", (200, 100), color=(254, 215, 184)).save(buf, format="PNG")
    png_bytes = buf.getvalue()
    expected_sha = hashlib.sha256(png_bytes).hexdigest()

    r_shot = client.post(
        f"/api/v1/evidence/screenshots?incident_id={inc_id}&captured_at=2026-12-05T12:00:00Z",
        content=png_bytes,
        headers={**headers, "Idempotency-Key": "instant-shot-1"},
    )
    assert r_shot.status_code == 201
    shot_data = r_shot.json()
    assert shot_data["sha256"] == expected_sha
    assert shot_data["duplicate"] is False
    ev_ref = shot_data["evidence_ref"]
    file_id = shot_data["file_id"]

    # Duplicate upload with same Idempotency-Key does not overwrite or duplicate
    r_dup = client.post(
        f"/api/v1/evidence/screenshots?incident_id={inc_id}",
        content=png_bytes,
        headers={**headers, "Idempotency-Key": "instant-shot-1"},
    )
    assert r_dup.status_code == 201
    assert r_dup.json()["duplicate"] is True
    assert r_dup.json()["evidence_ref"] == ev_ref

    # Retrieve from Evidence Vault with search filter
    r_vault = client.get(f"/api/v1/evidence/vault?q={ev_ref}&kind=SCREENSHOT")
    assert r_vault.status_code == 200
    items = r_vault.json()["items"]
    assert len(items) == 1
    assert items[0]["evidence_ref"] == ev_ref
    assert items[0]["incident_id"] == inc_id

    # Retrieve original immutable PNG & verify SHA-256
    r_file = client.get(f"/api/v1/evidence/{ev_ref}/files/{file_id}")
    assert r_file.status_code == 200
    assert hashlib.sha256(r_file.content).hexdigest() == expected_sha

    r_ver = client.post(f"/api/v1/evidence/{ev_ref}/integrity/verify", headers=headers)
    assert r_ver.status_code == 200
    assert r_ver.json()["status"] == "PASS"

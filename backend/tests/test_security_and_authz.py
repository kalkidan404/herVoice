from __future__ import annotations

import pyotp
import pytest
from fastapi.testclient import TestClient

from app.db import SessionLocal
from app.models.system import AuditLog
from app.security.crypto import decrypt_field, encrypt_field
from app.seed.seed_data import DEMO_INVESTIGATOR_TOTP_SECRET
from app.services.audit_service import verify_audit_chain
from tests.conftest import login_staff


def test_field_encryption_roundtrip_and_tamper():
    secret = "reporter@example.org"
    blob = encrypt_field(secret)
    assert blob is not None
    assert secret.encode("utf-8") not in blob
    assert decrypt_field(blob) == secret

    tampered = bytearray(blob)
    tampered[-1] ^= 0xFF
    with pytest.raises(Exception):
        decrypt_field(bytes(tampered))


def test_login_lockout_and_mfa_replay(client: TestClient):
    # Wrong password returns 401
    for _ in range(5):
        r = client.post("/api/v1/auth/login", json={"email": "investigator@example.org", "password": "wrong"})
        assert r.status_code == 401

    # 6th attempt is locked out (429)
    r_locked = client.post("/api/v1/auth/login", json={"email": "investigator@example.org", "password": "SafeVoiceInv!2026"})
    assert r_locked.status_code == 429

    # Reset lockout for subsequent tests
    with SessionLocal() as db:
        from sqlalchemy import select
        from app.models.identity import User

        u = db.scalar(select(User).where(User.email_norm == "investigator@example.org"))
        u.failed_login_count = 0
        u.locked_until = None
        u.last_totp_step = None
        db.commit()

    # Valid login + MFA replay check
    r1 = client.post("/api/v1/auth/login", json={"email": "investigator@example.org", "password": "SafeVoiceInv!2026"})
    assert r1.status_code == 200
    challenge = r1.json()["challenge_token"]
    code = pyotp.TOTP(DEMO_INVESTIGATOR_TOTP_SECRET).now()
    r2 = client.post("/api/v1/auth/mfa/verify", json={"challenge_token": challenge, "code": code})
    assert r2.status_code == 200

    # Replay same TOTP code on a new challenge must fail
    r3 = client.post("/api/v1/auth/login", json={"email": "investigator@example.org", "password": "SafeVoiceInv!2026"})
    ch2 = r3.json()["challenge_token"]
    r4 = client.post("/api/v1/auth/mfa/verify", json={"challenge_token": ch2, "code": code})
    assert r4.status_code == 401


@pytest.mark.authz
def test_rbac_and_csrf_enforcement(client: TestClient):
    # Unauthenticated access to restricted endpoints -> 401
    for path in ("/api/v1/incidents", "/api/v1/review/queue", "/api/v1/admin/users", "/api/v1/recordings/sessions"):
        assert client.get(path).status_code == 401

    # Login as investigator
    headers = login_staff(client, "investigator@example.org", "SafeVoiceInv!2026", DEMO_INVESTIGATOR_TOTP_SECRET)

    # Investigator can access review queue and incidents
    assert client.get("/api/v1/incidents").status_code == 200
    assert client.get("/api/v1/review/queue").status_code == 200

    # Investigator cannot access admin-only endpoints -> 403
    assert client.get("/api/v1/admin/users").status_code == 403
    assert client.get("/api/v1/admin/settings").status_code == 403
    assert client.get("/api/v1/admin/audit").status_code == 403

    # Write without CSRF token -> 403
    r_no_csrf = client.post(
        "/api/v1/recordings/sessions",
        json={"authorization_confirmed": True},
    )
    assert r_no_csrf.status_code == 403

    # Write with CSRF token -> 201
    r_ok = client.post(
        "/api/v1/recordings/sessions",
        json={"authorization_confirmed": True},
        headers=headers,
    )
    assert r_ok.status_code == 201


def test_audit_chain_integrity():
    with SessionLocal() as db:
        res = verify_audit_chain(db)
        assert res["valid"] is True
        assert res["checked_count"] >= 1

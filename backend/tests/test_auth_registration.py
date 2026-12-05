from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

import pyotp
from fastapi.testclient import TestClient

from app.db import SessionLocal
from app.models.identity import EmailVerificationToken, PasswordResetToken, User
from app.security.crypto import hmac_digest
from app.services import auth_service


def test_full_registration_verification_mfa_login_logout_and_password_reset_journey(client: TestClient):
    auth_service._RATE_LIMIT_BUCKETS.clear()
    email = f"newuser-{uuid.uuid4().hex[:8]}@example.org"
    pw1 = "StrongPass!2026#Safe"
    pw2 = "NewerPass!2026#Safe"

    # 1. Weak password rejected
    r_weak = client.post(
        "/api/v1/auth/register",
        json={
            "display_name": "Test Visitor",
            "email": email,
            "password": "short",
            "accept_terms": True,
        },
    )
    assert r_weak.status_code == 422 or r_weak.status_code == 400

    # 2. Valid registration creates DB user + verification token
    r_reg = client.post(
        "/api/v1/auth/register",
        json={
            "display_name": "Selam Visitor",
            "email": email,
            "password": pw1,
            "accept_terms": True,
        },
    )
    assert r_reg.status_code == 201, r_reg.text
    reg_data = r_reg.json()
    assert reg_data["email"] == email
    assert reg_data["email_verified"] is False
    dev_token = reg_data["dev_verification_token"]
    assert dev_token

    with SessionLocal() as db:
        u = db.query(User).filter(User.email_norm == email).one()
        assert u.password_hash != pw1
        assert u.password_hash.startswith("$argon2")

    # 3. Duplicate registration rejected (409)
    r_dup = client.post(
        "/api/v1/auth/register",
        json={
            "display_name": "Duplicate Visitor",
            "email": email,
            "password": pw1,
            "accept_terms": True,
        },
    )
    assert r_dup.status_code == 409

    # 4. Login before verification blocked (403)
    r_unverified = client.post("/api/v1/auth/login", json={"email": email, "password": pw1})
    assert r_unverified.status_code == 403
    assert "EMAIL_NOT_VERIFIED" in r_unverified.text

    # 5. Invalid verification token fails, resend works, valid token succeeds
    assert client.post("/api/v1/auth/verify-email", json={"token": "invalid-token-123456"}).status_code == 400
    r_resend = client.post("/api/v1/auth/verify-email/resend", json={"email": email})
    assert r_resend.status_code == 200
    new_verify_token = r_resend.json()["dev_verification_token"]

    r_ver = client.post("/api/v1/auth/verify-email", json={"token": new_verify_token})
    assert r_ver.status_code == 200
    assert r_ver.json()["verified"] is True

    # 6. Invalid credentials rejected (401)
    assert client.post("/api/v1/auth/login", json={"email": email, "password": "WrongPassword!99"}).status_code == 401

    # 7. Login succeeds -> MFA challenge -> first-time TOTP enrollment -> invalid code rejected -> valid TOTP succeeds
    r_login = client.post("/api/v1/auth/login", json={"email": email, "password": pw1, "remember_me": True})
    assert r_login.status_code == 200
    challenge_token = r_login.json()["challenge_token"]
    assert r_login.json()["mfa_enrolled"] is False

    r_enrol = client.post("/api/v1/auth/mfa/enrol-challenge", json={"challenge_token": challenge_token})
    assert r_enrol.status_code == 200
    secret = r_enrol.json()["secret"]
    assert len(r_enrol.json()["recovery_codes"]) == 8

    # Invalid MFA code fails
    assert (
        client.post(
            "/api/v1/auth/mfa/verify",
            json={"challenge_token": challenge_token, "code": "000000", "remember_me": True},
        ).status_code
        == 401
    )

    # Valid TOTP code creates authenticated session
    code = pyotp.TOTP(secret).now()
    r_mfa = client.post(
        "/api/v1/auth/mfa/verify",
        json={"challenge_token": challenge_token, "code": code, "remember_me": True},
    )
    assert r_mfa.status_code == 200, r_mfa.text
    csrf = r_mfa.json()["csrf_token"]
    headers = {"X-CSRF-Token": csrf}

    # 8. Authenticated /auth/me, onboarding, and dashboard summary work
    r_me = client.get("/api/v1/auth/me")
    assert r_me.status_code == 200
    assert r_me.json()["email"] == email
    assert r_me.json()["onboarding_completed"] is False

    r_onb = client.post("/api/v1/auth/onboarding/complete", headers=headers)
    assert r_onb.status_code == 200
    assert r_onb.json()["onboarding_completed"] is True

    # 9. Logout revokes session and blocks protected endpoints
    r_out = client.post("/api/v1/auth/logout", headers=headers)
    assert r_out.status_code == 200
    assert client.get("/api/v1/auth/me").status_code == 401
    assert client.get("/api/v1/evidence/vault").status_code == 401

    # 10. Forgot password never enumerates whether email exists
    r_fp_unknown = client.post("/api/v1/auth/forgot-password", json={"email": "nobody@example.org"})
    r_fp_known = client.post("/api/v1/auth/forgot-password", json={"email": email})
    assert r_fp_unknown.status_code == 200
    assert r_fp_known.status_code == 200
    assert r_fp_unknown.json()["status"] == r_fp_known.json()["status"]
    reset_token = r_fp_known.json()["dev_reset_token"]

    # 11. Reset password with valid single-use token succeeds, reuse fails
    r_reset = client.post("/api/v1/auth/reset-password", json={"token": reset_token, "new_password": pw2})
    assert r_reset.status_code == 200
    assert client.post("/api/v1/auth/reset-password", json={"token": reset_token, "new_password": pw2}).status_code == 400

    # Expired token rejected
    with SessionLocal() as db:
        u = db.query(User).filter(User.email_norm == email).one()
        exp_raw = "expired-reset-token-xyz-123"
        db.add(
            PasswordResetToken(
                user_id=u.id,
                token_hash=hmac_digest(exp_raw),
                expires_at=datetime.now(timezone.utc) - timedelta(minutes=5),
            )
        )
        db.commit()
    assert client.post("/api/v1/auth/reset-password", json={"token": exp_raw, "new_password": pw1}).status_code == 400

    # 12. Old password fails, new password succeeds
    assert client.post("/api/v1/auth/login", json={"email": email, "password": pw1}).status_code == 401
    assert client.post("/api/v1/auth/login", json={"email": email, "password": pw2}).status_code == 200

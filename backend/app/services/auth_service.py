from __future__ import annotations

import re
import smtplib
import time
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from typing import Optional

import pyotp
from fastapi import Cookie, Depends, Header, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import get_db
from app.models.identity import (
    EmailVerificationToken,
    MfaChallenge,
    PasswordResetToken,
    Permission,
    RecoveryCode,
    Role,
    RolePermission,
    User,
    UserRole,
    UserSession,
)
from app.security.crypto import (
    decrypt_field,
    dummy_verify,
    encrypt_field,
    generate_token,
    hash_password,
    hmac_digest,
    verify_password,
)
from app.services import audit_service

SESSION_COOKIE = "sv_session"
CSRF_COOKIE = "sv_csrf"

_EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")
_RATE_LIMIT_BUCKETS: dict[str, list[float]] = {}


def enforce_rate_limit(scope: str, key: str, max_requests: int = 12, window_seconds: int = 60) -> None:
    now = time.monotonic()
    bucket_key = f"{scope}:{key}"
    timestamps = [t for t in _RATE_LIMIT_BUCKETS.get(bucket_key, []) if (now - t) < window_seconds]
    if len(timestamps) >= max_requests:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many requests. Please wait a moment before trying again.",
        )
    timestamps.append(now)
    _RATE_LIMIT_BUCKETS[bucket_key] = timestamps


def validate_password_strength(password: str) -> None:
    if len(password) < 12:
        raise HTTPException(status_code=400, detail="Password must be at least 12 characters long")
    if not re.search(r"[A-Z]", password):
        raise HTTPException(status_code=400, detail="Password must include at least one uppercase letter")
    if not re.search(r"[a-z]", password):
        raise HTTPException(status_code=400, detail="Password must include at least one lowercase letter")
    if not re.search(r"\d", password):
        raise HTTPException(status_code=400, detail="Password must include at least one number")
    if not re.search(r"[^A-Za-z0-9]", password):
        raise HTTPException(status_code=400, detail="Password must include at least one special character")


def send_auth_email(*, to_email: str, subject: str, body_text: str) -> bool:
    settings = get_settings()
    if not settings.smtp_host or not settings.smtp_from_email:
        return False
    msg = EmailMessage()
    msg["From"] = settings.smtp_from_email
    msg["To"] = to_email
    msg["Subject"] = subject
    msg.set_content(body_text)
    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as smtp:
        smtp.starttls()
        smtp.send_message(msg)
    return True


@dataclass
class AuthContext:
    user: User
    session: UserSession
    permissions: set[str]
    roles: list[str]


def get_user_permissions(db: Session, user_id: uuid.UUID) -> tuple[list[str], set[str]]:
    role_rows = db.scalars(
        select(Role)
        .join(UserRole, UserRole.role_id == Role.id)
        .where(UserRole.user_id == user_id)
    ).all()
    role_keys = [r.key for r in role_rows]
    if not role_rows:
        return [], set()
    role_ids = [r.id for r in role_rows]
    perm_keys = db.scalars(
        select(Permission.key)
        .join(RolePermission, RolePermission.permission_id == Permission.id)
        .where(RolePermission.role_id.in_(role_ids))
    ).all()
    return role_keys, set(perm_keys)


def authenticate_password(
    db: Session, *, email: str, password: str, request_id: str, client_ip: Optional[str]
) -> tuple[User, str]:
    email_norm = email.strip().lower()
    user = db.scalar(select(User).where(User.email_norm == email_norm))
    now = datetime.now(timezone.utc)
    if user is None:
        dummy_verify()
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    if user.locked_until is not None:
        locked_until = user.locked_until if user.locked_until.tzinfo else user.locked_until.replace(tzinfo=timezone.utc)
        if locked_until > now:
            raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Account temporarily locked")

    if not user.is_active or not verify_password(password, user.password_hash):
        user.failed_login_count += 1
        if user.failed_login_count >= 5:
            user.locked_until = now + timedelta(minutes=15)
        audit_service.record(
            db,
            action="auth.login_failed",
            object_type="user",
            object_ref=str(user.id),
            actor_user_id=user.id,
            request_id=request_id,
            client_ip=client_ip,
        )
        db.commit()
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    settings = get_settings()
    if settings.email_verification_required and not user.email_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="EMAIL_NOT_VERIFIED",
        )

    user.failed_login_count = 0
    user.locked_until = None
    challenge_token = generate_token(32)
    challenge = MfaChallenge(
        user_id=user.id,
        token_hash=hmac_digest(challenge_token),
        expires_at=now + timedelta(minutes=10),
    )
    db.add(challenge)
    audit_service.record(
        db,
        action="auth.password_verified",
        object_type="user",
        object_ref=str(user.id),
        actor_user_id=user.id,
        request_id=request_id,
        client_ip=client_ip,
    )
    db.commit()
    return user, challenge_token


def verify_mfa_and_create_session(
    db: Session,
    *,
    challenge_token: str,
    code: str,
    remember_me: bool = False,
    request_id: str,
    client_ip: Optional[str],
) -> tuple[User, str, str]:
    now = datetime.now(timezone.utc)
    challenge = db.scalar(
        select(MfaChallenge).where(
            MfaChallenge.token_hash == hmac_digest(challenge_token),
            MfaChallenge.used_at.is_(None),
        )
    )
    if challenge is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired MFA challenge")
    exp = challenge.expires_at if challenge.expires_at.tzinfo else challenge.expires_at.replace(tzinfo=timezone.utc)
    if exp <= now:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="MFA challenge expired")

    user = db.get(User, challenge.user_id)
    if user is None or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Account inactive")

    verified = False
    if user.mfa_secret_enc:
        secret = decrypt_field(user.mfa_secret_enc)
        totp = pyotp.TOTP(secret)
        current_step = int(time.time() // 30)
        for offset in (-1, 0, 1):
            step = current_step + offset
            if totp.at(step * 30) == code.strip():
                if user.last_totp_step is not None and step <= user.last_totp_step:
                    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="TOTP code already used")
                user.last_totp_step = step
                if not user.mfa_enabled:
                    user.mfa_enabled = True
                verified = True
                break

    if not verified:
        # Check recovery codes
        rec_hash = hmac_digest(code.strip())
        rec = db.scalar(
            select(RecoveryCode).where(
                RecoveryCode.user_id == user.id,
                RecoveryCode.code_hash == rec_hash,
                RecoveryCode.used_at.is_(None),
            )
        )
        if rec is not None:
            rec.used_at = now
            verified = True

    if not verified:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid MFA code")

    challenge.used_at = now
    user.last_login_at = now
    raw_session = generate_token(32)
    raw_csrf = generate_token(24)
    settings = get_settings()
    ttl_hours = 168 if remember_me else settings.session_absolute_hours
    session = UserSession(
        user_id=user.id,
        token_hash=hmac_digest(raw_session),
        csrf_token_hash=hmac_digest(raw_csrf),
        mfa_verified=True,
        ip_hmac=hmac_digest(client_ip) if client_ip else None,
        expires_at=now + timedelta(hours=ttl_hours),
        last_seen_at=now,
    )
    db.add(session)
    audit_service.record(
        db,
        action="auth.login_mfa_succeeded",
        object_type="user",
        object_ref=str(user.id),
        actor_user_id=user.id,
        request_id=request_id,
        client_ip=client_ip,
    )
    db.commit()
    return user, raw_session, raw_csrf


def enroll_mfa(db: Session, user: User) -> tuple[str, str, list[str]]:
    secret = pyotp.random_base32()
    user.mfa_secret_enc = encrypt_field(secret)
    uri = pyotp.totp.TOTP(secret).provisioning_uri(name=user.email_norm, issuer_name="SafeVoice")
    recovery_codes = [generate_token(6) for _ in range(8)]
    for c in recovery_codes:
        db.add(RecoveryCode(user_id=user.id, code_hash=hmac_digest(c)))
    db.commit()
    return secret, uri, recovery_codes


def get_auth_context(
    request: Request,
    db: Session = Depends(get_db),
    sv_session: Optional[str] = Cookie(default=None, alias=SESSION_COOKIE),
    x_csrf_token: Optional[str] = Header(default=None, alias="X-CSRF-Token"),
) -> AuthContext:
    if not sv_session:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")

    now = datetime.now(timezone.utc)
    sess = db.scalar(
        select(UserSession).where(
            UserSession.token_hash == hmac_digest(sv_session),
            UserSession.revoked_at.is_(None),
        )
    )
    if sess is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session invalid or revoked")

    exp = sess.expires_at if sess.expires_at.tzinfo else sess.expires_at.replace(tzinfo=timezone.utc)
    if exp <= now:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session expired")

    settings = get_settings()
    last_seen = sess.last_seen_at if sess.last_seen_at.tzinfo else sess.last_seen_at.replace(tzinfo=timezone.utc)
    if (now - last_seen) > timedelta(minutes=settings.session_idle_minutes):
        sess.revoked_at = now
        db.commit()
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session idle timeout")

    if not sess.mfa_verified:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="MFA_REQUIRED")

    if request.method in ("POST", "PUT", "PATCH", "DELETE"):
        if not x_csrf_token or hmac_digest(x_csrf_token) != sess.csrf_token_hash:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="CSRF token missing or invalid")

    user = db.get(User, sess.user_id)
    if user is None or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Account inactive")

    sess.last_seen_at = now
    db.commit()
    roles, perms = get_user_permissions(db, user.id)
    return AuthContext(user=user, session=sess, permissions=perms, roles=roles)


def require_permission(permission_key: str):
    def _dep(ctx: AuthContext = Depends(get_auth_context)) -> AuthContext:
        if permission_key not in ctx.permissions:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Permission denied")
        return ctx

    return _dep


def register_user(
    db: Session,
    *,
    email: str,
    display_name: str,
    password: str,
    accept_terms: bool,
    request_id: str,
    client_ip: Optional[str],
) -> tuple[User, str, bool]:
    if not accept_terms:
        raise HTTPException(status_code=400, detail="You must agree to the Terms of Service and Privacy Policy")

    email_norm = email.strip().lower()
    if not _EMAIL_RE.match(email_norm):
        raise HTTPException(status_code=400, detail="Please provide a valid email address")

    validate_password_strength(password)

    existing = db.scalar(select(User).where(User.email_norm == email_norm))
    if existing is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An account with this email address already exists")

    now = datetime.now(timezone.utc)
    user = User(
        email_norm=email_norm,
        display_name=display_name.strip(),
        password_hash=hash_password(password),
        is_active=True,
        email_verified=False,
        terms_accepted_at=now,
        onboarding_completed=False,
        mfa_enabled=False,
    )
    db.add(user)
    db.flush()

    member_role = db.scalar(select(Role).where(Role.key == "member"))
    if member_role is not None:
        db.add(UserRole(user_id=user.id, role_id=member_role.id))

    raw_token = generate_token(32)
    db.add(
        EmailVerificationToken(
            user_id=user.id,
            token_hash=hmac_digest(raw_token),
            expires_at=now + timedelta(hours=24),
        )
    )
    audit_service.record(
        db,
        action="auth.user_registered",
        object_type="user",
        object_ref=str(user.id),
        actor_user_id=user.id,
        request_id=request_id,
        client_ip=client_ip,
    )
    db.commit()

    email_sent = False
    try:
        email_sent = send_auth_email(
            to_email=user.email_norm,
            subject="Verify your SafeVoice account",
            body_text=f"Use this verification token in SafeVoice: {raw_token}",
        )
    except Exception:
        email_sent = False

    return user, raw_token, email_sent


def verify_email_token(
    db: Session,
    *,
    token: str,
    request_id: str,
    client_ip: Optional[str],
) -> User:
    now = datetime.now(timezone.utc)
    rec = db.scalar(
        select(EmailVerificationToken).where(
            EmailVerificationToken.token_hash == hmac_digest(token.strip()),
            EmailVerificationToken.used_at.is_(None),
        )
    )
    if rec is None:
        raise HTTPException(status_code=400, detail="Invalid or already used verification token")
    exp = rec.expires_at if rec.expires_at.tzinfo else rec.expires_at.replace(tzinfo=timezone.utc)
    if exp <= now:
        raise HTTPException(status_code=400, detail="Verification token has expired")

    user = db.get(User, rec.user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="Account not found")

    rec.used_at = now
    user.email_verified = True
    user.email_verified_at = now
    audit_service.record(
        db,
        action="auth.email_verified",
        object_type="user",
        object_ref=str(user.id),
        actor_user_id=user.id,
        request_id=request_id,
        client_ip=client_ip,
    )
    db.commit()
    return user


def resend_verification_email(
    db: Session,
    *,
    email: str,
    request_id: str,
    client_ip: Optional[str],
) -> tuple[bool, Optional[str]]:
    email_norm = email.strip().lower()
    user = db.scalar(select(User).where(User.email_norm == email_norm))
    if user is None or user.email_verified:
        return False, None

    now = datetime.now(timezone.utc)
    for old_tok in db.scalars(
        select(EmailVerificationToken).where(
            EmailVerificationToken.user_id == user.id,
            EmailVerificationToken.used_at.is_(None),
        )
    ).all():
        old_tok.used_at = now

    raw_token = generate_token(32)
    db.add(
        EmailVerificationToken(
            user_id=user.id,
            token_hash=hmac_digest(raw_token),
            expires_at=now + timedelta(hours=24),
        )
    )
    audit_service.record(
        db,
        action="auth.verification_resent",
        object_type="user",
        object_ref=str(user.id),
        actor_user_id=user.id,
        request_id=request_id,
        client_ip=client_ip,
    )
    db.commit()

    email_sent = False
    try:
        email_sent = send_auth_email(
            to_email=user.email_norm,
            subject="Verify your SafeVoice account",
            body_text=f"Use this verification token in SafeVoice: {raw_token}",
        )
    except Exception:
        email_sent = False

    return email_sent, raw_token


def enroll_mfa_from_challenge(
    db: Session,
    *,
    challenge_token: str,
    request_id: str,
) -> tuple[str, str, list[str]]:
    now = datetime.now(timezone.utc)
    challenge = db.scalar(
        select(MfaChallenge).where(
            MfaChallenge.token_hash == hmac_digest(challenge_token),
            MfaChallenge.used_at.is_(None),
        )
    )
    if challenge is None:
        raise HTTPException(status_code=401, detail="Invalid or expired MFA challenge")
    exp = challenge.expires_at if challenge.expires_at.tzinfo else challenge.expires_at.replace(tzinfo=timezone.utc)
    if exp <= now:
        raise HTTPException(status_code=401, detail="MFA challenge expired")

    user = db.get(User, challenge.user_id)
    if user is None or not user.is_active:
        raise HTTPException(status_code=401, detail="Account inactive")
    if user.mfa_enabled:
        raise HTTPException(status_code=400, detail="MFA is already enabled for this account")

    secret, uri, recovery_codes = enroll_mfa(db, user)
    audit_service.record(
        db,
        action="auth.mfa_enrollment_started",
        object_type="user",
        object_ref=str(user.id),
        actor_user_id=user.id,
        request_id=request_id,
    )
    db.commit()
    return secret, uri, recovery_codes


def request_password_reset(
    db: Session,
    *,
    email: str,
    request_id: str,
    client_ip: Optional[str],
) -> tuple[bool, Optional[str]]:
    email_norm = email.strip().lower()
    user = db.scalar(select(User).where(User.email_norm == email_norm, User.is_active.is_(True)))
    if user is None:
        return False, None

    now = datetime.now(timezone.utc)
    for old_tok in db.scalars(
        select(PasswordResetToken).where(
            PasswordResetToken.user_id == user.id,
            PasswordResetToken.used_at.is_(None),
        )
    ).all():
        old_tok.used_at = now

    raw_token = generate_token(32)
    db.add(
        PasswordResetToken(
            user_id=user.id,
            token_hash=hmac_digest(raw_token),
            expires_at=now + timedelta(minutes=30),
        )
    )
    audit_service.record(
        db,
        action="auth.password_reset_requested",
        object_type="user",
        object_ref=str(user.id),
        actor_user_id=user.id,
        request_id=request_id,
        client_ip=client_ip,
    )
    db.commit()

    email_sent = False
    try:
        email_sent = send_auth_email(
            to_email=user.email_norm,
            subject="Reset your SafeVoice password",
            body_text=f"Use this password reset token in SafeVoice: {raw_token}",
        )
    except Exception:
        email_sent = False

    return email_sent, raw_token


def confirm_password_reset(
    db: Session,
    *,
    token: str,
    new_password: str,
    request_id: str,
    client_ip: Optional[str],
) -> None:
    validate_password_strength(new_password)
    now = datetime.now(timezone.utc)
    rec = db.scalar(
        select(PasswordResetToken).where(
            PasswordResetToken.token_hash == hmac_digest(token.strip()),
            PasswordResetToken.used_at.is_(None),
        )
    )
    if rec is None:
        raise HTTPException(status_code=400, detail="Invalid or already used password reset token")
    exp = rec.expires_at if rec.expires_at.tzinfo else rec.expires_at.replace(tzinfo=timezone.utc)
    if exp <= now:
        raise HTTPException(status_code=400, detail="Password reset token has expired")

    user = db.get(User, rec.user_id)
    if user is None or not user.is_active:
        raise HTTPException(status_code=404, detail="Account not found")

    rec.used_at = now
    user.password_hash = hash_password(new_password)
    user.failed_login_count = 0
    user.locked_until = None
    # Revoke all active sessions on password reset
    for sess in db.scalars(
        select(UserSession).where(UserSession.user_id == user.id, UserSession.revoked_at.is_(None))
    ).all():
        sess.revoked_at = now

    audit_service.record(
        db,
        action="auth.password_reset_completed",
        object_type="user",
        object_ref=str(user.id),
        actor_user_id=user.id,
        request_id=request_id,
        client_ip=client_ip,
    )
    db.commit()

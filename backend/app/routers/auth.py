from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import get_db
from app.models.identity import Permission, Role, User, UserRole, UserSession
from app.security.crypto import generate_token, hash_password
from app.services import audit_service, auth_service

router = APIRouter(tags=["auth"])


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class LoginRequest(StrictModel):
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=1, max_length=255)
    remember_me: bool = False


class MfaVerifyRequest(StrictModel):
    challenge_token: str
    code: str = Field(min_length=4, max_length=32)
    remember_me: bool = False


class RegisterRequest(StrictModel):
    display_name: str = Field(min_length=2, max_length=120)
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=12, max_length=255)
    accept_terms: bool


class VerifyEmailRequest(StrictModel):
    token: str = Field(min_length=10, max_length=255)


class ResendVerificationRequest(StrictModel):
    email: str = Field(min_length=3, max_length=255)


class ForgotPasswordRequest(StrictModel):
    email: str = Field(min_length=3, max_length=255)


class ResetPasswordRequest(StrictModel):
    token: str = Field(min_length=10, max_length=255)
    new_password: str = Field(min_length=12, max_length=255)


class EnrolChallengeRequest(StrictModel):
    challenge_token: str = Field(min_length=10, max_length=255)


class InviteUserRequest(StrictModel):
    email: str = Field(min_length=3, max_length=255)
    display_name: str = Field(min_length=2, max_length=120)
    role_keys: list[str] = Field(min_length=1)


class UpdateUserRequest(StrictModel):
    is_active: Optional[bool] = None
    display_name: Optional[str] = Field(default=None, min_length=2, max_length=120)


class ReplaceRolesRequest(StrictModel):
    role_keys: list[str] = Field(min_length=1)


class ChangePasswordRequest(StrictModel):
    current_password: str = Field(min_length=1, max_length=255)
    new_password: str = Field(min_length=12, max_length=255)


class ConfirmMfaRequest(StrictModel):
    code: str = Field(min_length=6, max_length=12)


@router.post("/auth/register", status_code=status.HTTP_201_CREATED)
def register(body: RegisterRequest, request: Request, db: Session = Depends(get_db)):
    req_id = getattr(request.state, "request_id", "unknown")
    client_ip = request.client.host if request.client else "unknown"
    auth_service.enforce_rate_limit("register", client_ip, max_requests=10, window_seconds=60)
    user, raw_token, email_sent = auth_service.register_user(
        db,
        email=body.email,
        display_name=body.display_name,
        password=body.password,
        accept_terms=body.accept_terms,
        request_id=req_id,
        client_ip=client_ip,
    )
    settings = get_settings()
    resp: dict = {
        "user_id": str(user.id),
        "email": user.email_norm,
        "display_name": user.display_name,
        "email_verified": user.email_verified,
        "email_verification_required": settings.email_verification_required,
        "email_sent": email_sent,
        "dev_mode": not email_sent and settings.app_env in ("local", "demo"),
    }
    if not email_sent and settings.app_env in ("local", "demo"):
        resp["dev_verification_token"] = raw_token
    return resp


@router.post("/auth/verify-email")
def verify_email(body: VerifyEmailRequest, request: Request, db: Session = Depends(get_db)):
    req_id = getattr(request.state, "request_id", "unknown")
    client_ip = request.client.host if request.client else "unknown"
    auth_service.enforce_rate_limit("verify_email", client_ip, max_requests=20, window_seconds=60)
    user = auth_service.verify_email_token(
        db, token=body.token, request_id=req_id, client_ip=client_ip
    )
    return {"verified": True, "email": user.email_norm}


@router.post("/auth/verify-email/resend")
def resend_verification(body: ResendVerificationRequest, request: Request, db: Session = Depends(get_db)):
    req_id = getattr(request.state, "request_id", "unknown")
    client_ip = request.client.host if request.client else "unknown"
    auth_service.enforce_rate_limit("resend_verify", client_ip, max_requests=6, window_seconds=60)
    email_sent, raw_token = auth_service.resend_verification_email(
        db, email=body.email, request_id=req_id, client_ip=client_ip
    )
    settings = get_settings()
    resp: dict = {
        "status": "If an unverified account exists for this email, verification instructions have been prepared.",
        "email_sent": email_sent,
        "dev_mode": not email_sent and settings.app_env in ("local", "demo"),
    }
    if raw_token and not email_sent and settings.app_env in ("local", "demo"):
        resp["dev_verification_token"] = raw_token
    return resp


@router.post("/auth/forgot-password")
def forgot_password(body: ForgotPasswordRequest, request: Request, db: Session = Depends(get_db)):
    req_id = getattr(request.state, "request_id", "unknown")
    client_ip = request.client.host if request.client else "unknown"
    auth_service.enforce_rate_limit("forgot_pw", client_ip, max_requests=6, window_seconds=60)
    email_sent, raw_token = auth_service.request_password_reset(
        db, email=body.email, request_id=req_id, client_ip=client_ip
    )
    settings = get_settings()
    resp: dict = {
        "status": "If an account exists for that email address, password reset instructions have been prepared.",
        "email_sent": email_sent,
        "dev_mode": not email_sent and settings.app_env in ("local", "demo"),
    }
    if raw_token and not email_sent and settings.app_env in ("local", "demo"):
        resp["dev_reset_token"] = raw_token
    return resp


@router.post("/auth/reset-password")
def reset_password(body: ResetPasswordRequest, request: Request, db: Session = Depends(get_db)):
    req_id = getattr(request.state, "request_id", "unknown")
    client_ip = request.client.host if request.client else "unknown"
    auth_service.enforce_rate_limit("reset_pw", client_ip, max_requests=10, window_seconds=60)
    auth_service.confirm_password_reset(
        db,
        token=body.token,
        new_password=body.new_password,
        request_id=req_id,
        client_ip=client_ip,
    )
    return {"status": "password_reset_complete"}


@router.post("/auth/login")
def login(body: LoginRequest, request: Request, response: Response, db: Session = Depends(get_db)):
    req_id = getattr(request.state, "request_id", "unknown")
    client_ip = request.client.host if request.client else "unknown"
    auth_service.enforce_rate_limit("login", client_ip, max_requests=15, window_seconds=60)
    user, challenge_token = auth_service.authenticate_password(
        db, email=body.email, password=body.password, request_id=req_id, client_ip=client_ip
    )
    roles, perms = auth_service.get_user_permissions(db, user.id)
    is_basic_member_without_mfa = (not user.mfa_enabled) and set(roles).issubset({"member"})
    if is_basic_member_without_mfa:
        from datetime import timedelta
        from app.models.identity import MfaChallenge
        from app.security.crypto import hmac_digest

        now = datetime.now(timezone.utc)
        chal = db.scalar(select(MfaChallenge).where(MfaChallenge.token_hash == hmac_digest(challenge_token)))
        if chal is not None:
            chal.used_at = now
        user.last_login_at = now
        raw_session = generate_token(32)
        raw_csrf = generate_token(24)
        settings = get_settings()
        ttl_hours = 168 if body.remember_me else settings.session_absolute_hours
        db.add(
            UserSession(
                user_id=user.id,
                token_hash=hmac_digest(raw_session),
                csrf_token_hash=hmac_digest(raw_csrf),
                mfa_verified=True,
                ip_hmac=hmac_digest(client_ip) if client_ip else None,
                expires_at=now + timedelta(hours=ttl_hours),
                last_seen_at=now,
            )
        )
        audit_service.record(
            db,
            action="auth.login_succeeded",
            object_type="user",
            object_ref=str(user.id),
            actor_user_id=user.id,
            request_id=req_id,
            client_ip=client_ip,
        )
        db.commit()
        response.set_cookie(
            key=auth_service.SESSION_COOKIE,
            value=raw_session,
            httponly=True,
            secure=settings.cookie_secure,
            samesite="lax",
            path="/",
        )
        response.set_cookie(
            key=auth_service.CSRF_COOKIE,
            value=raw_csrf,
            httponly=False,
            secure=settings.cookie_secure,
            samesite="lax",
            path="/",
        )
        return {
            "mfa_required": False,
            "mfa_enrolled": False,
            "remember_me": body.remember_me,
            "user": {
                "id": str(user.id),
                "email": user.email_norm,
                "display_name": user.display_name,
                "email_verified": user.email_verified,
                "onboarding_completed": user.onboarding_completed,
                "mfa_enabled": user.mfa_enabled,
                "roles": roles,
                "permissions": sorted(perms),
            },
            "csrf_token": raw_csrf,
        }

    return {
        "mfa_required": True,
        "challenge_token": challenge_token,
        "mfa_enrolled": user.mfa_enabled,
        "remember_me": body.remember_me,
    }


@router.post("/auth/mfa/enrol-challenge")
def enrol_mfa_from_challenge(body: EnrolChallengeRequest, request: Request, db: Session = Depends(get_db)):
    req_id = getattr(request.state, "request_id", "unknown")
    secret, uri, recovery = auth_service.enroll_mfa_from_challenge(
        db, challenge_token=body.challenge_token, request_id=req_id
    )
    return {"secret": secret, "provisioning_uri": uri, "recovery_codes": recovery}


@router.post("/auth/mfa/verify")
def verify_mfa(body: MfaVerifyRequest, request: Request, response: Response, db: Session = Depends(get_db)):
    req_id = getattr(request.state, "request_id", "unknown")
    client_ip = request.client.host if request.client else None
    user, raw_session, raw_csrf = auth_service.verify_mfa_and_create_session(
        db,
        challenge_token=body.challenge_token,
        code=body.code,
        remember_me=body.remember_me,
        request_id=req_id,
        client_ip=client_ip,
    )
    settings = get_settings()
    response.set_cookie(
        key=auth_service.SESSION_COOKIE,
        value=raw_session,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
        path="/",
    )
    response.set_cookie(
        key=auth_service.CSRF_COOKIE,
        value=raw_csrf,
        httponly=False,
        secure=settings.cookie_secure,
        samesite="lax",
        path="/",
    )
    roles, perms = auth_service.get_user_permissions(db, user.id)
    return {
        "user": {
            "id": str(user.id),
            "email": user.email_norm,
            "display_name": user.display_name,
            "email_verified": user.email_verified,
            "onboarding_completed": user.onboarding_completed,
            "mfa_enabled": user.mfa_enabled,
            "roles": roles,
            "permissions": sorted(perms),
        },
        "csrf_token": raw_csrf,
    }


@router.post("/auth/logout")
def logout(
    request: Request,
    response: Response,
    ctx: auth_service.AuthContext = Depends(auth_service.get_auth_context),
    db: Session = Depends(get_db),
):
    ctx.session.revoked_at = datetime.now(timezone.utc)
    audit_service.record(
        db,
        action="auth.logout",
        object_type="user_session",
        object_ref=str(ctx.session.id),
        actor_user_id=ctx.user.id,
        request_id=getattr(request.state, "request_id", "unknown"),
    )
    db.commit()
    response.delete_cookie(auth_service.SESSION_COOKIE, path="/")
    response.delete_cookie(auth_service.CSRF_COOKIE, path="/")
    return {"status": "logged_out"}


@router.get("/auth/me")
def me(ctx: auth_service.AuthContext = Depends(auth_service.get_auth_context)):
    return {
        "id": str(ctx.user.id),
        "email": ctx.user.email_norm,
        "display_name": ctx.user.display_name,
        "email_verified": ctx.user.email_verified,
        "onboarding_completed": ctx.user.onboarding_completed,
        "mfa_enabled": ctx.user.mfa_enabled,
        "roles": ctx.roles,
        "permissions": sorted(ctx.permissions),
    }


@router.post("/auth/onboarding/complete")
def complete_onboarding(
    ctx: auth_service.AuthContext = Depends(auth_service.get_auth_context),
    db: Session = Depends(get_db),
):
    ctx.user.onboarding_completed = True
    db.commit()
    return {"onboarding_completed": True}


@router.post("/auth/mfa/enrol")
def enrol_mfa(
    ctx: auth_service.AuthContext = Depends(auth_service.get_auth_context),
    db: Session = Depends(get_db),
):
    secret, uri, recovery = auth_service.enroll_mfa(db, ctx.user)
    return {"secret": secret, "provisioning_uri": uri, "recovery_codes": recovery}


@router.post("/auth/mfa/confirm")
def confirm_mfa(
    body: ConfirmMfaRequest,
    ctx: auth_service.AuthContext = Depends(auth_service.get_auth_context),
    db: Session = Depends(get_db),
):
    import pyotp
    from app.security.crypto import decrypt_field

    if not ctx.user.mfa_secret_enc:
        raise HTTPException(status_code=400, detail="MFA enrollment not initiated")
    secret = decrypt_field(ctx.user.mfa_secret_enc)
    if not pyotp.TOTP(secret).verify(body.code.strip(), valid_window=1):
        raise HTTPException(status_code=400, detail="Invalid TOTP code")
    ctx.user.mfa_enabled = True
    db.commit()
    return {"mfa_enabled": True}


@router.post("/auth/password/change")
def change_password(
    body: ChangePasswordRequest,
    request: Request,
    ctx: auth_service.AuthContext = Depends(auth_service.get_auth_context),
    db: Session = Depends(get_db),
):
    from app.security.crypto import verify_password

    if not verify_password(body.current_password, ctx.user.password_hash):
        raise HTTPException(status_code=401, detail="Current password is incorrect")
    ctx.user.password_hash = hash_password(body.new_password)
    ctx.user.must_change_password = False
    audit_service.record(
        db,
        action="auth.password_changed",
        object_type="user",
        object_ref=str(ctx.user.id),
        actor_user_id=ctx.user.id,
        request_id=getattr(request.state, "request_id", "unknown"),
    )
    db.commit()
    return {"status": "password_changed"}


@router.post("/admin/users/invitations", status_code=status.HTTP_201_CREATED)
def invite_user(
    body: InviteUserRequest,
    request: Request,
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("user.manage")),
    db: Session = Depends(get_db),
):
    email_norm = body.email.strip().lower()
    if db.scalar(select(User).where(User.email_norm == email_norm)):
        raise HTTPException(status_code=409, detail="User already exists")
    temp_pw = generate_token(12)
    user = User(
        email_norm=email_norm,
        display_name=body.display_name,
        password_hash=hash_password(temp_pw),
        is_active=True,
        must_change_password=True,
        invited_by=ctx.user.id,
    )
    db.add(user)
    db.flush()
    for rk in body.role_keys:
        role = db.scalar(select(Role).where(Role.key == rk))
        if role:
            db.add(UserRole(user_id=user.id, role_id=role.id, granted_by=ctx.user.id))
    audit_service.record(
        db,
        action="admin.user_invited",
        object_type="user",
        object_ref=str(user.id),
        actor_user_id=ctx.user.id,
        request_id=getattr(request.state, "request_id", "unknown"),
    )
    db.commit()
    return {"id": str(user.id), "email": user.email_norm, "temporary_password": temp_pw}


@router.get("/admin/users")
def list_users(
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("user.manage")),
    db: Session = Depends(get_db),
):
    users = db.scalars(select(User).order_by(User.created_at.desc())).all()
    items = []
    for u in users:
        roles, _ = auth_service.get_user_permissions(db, u.id)
        items.append(
            {
                "id": str(u.id),
                "email": u.email_norm,
                "display_name": u.display_name,
                "is_active": u.is_active,
                "mfa_enabled": u.mfa_enabled,
                "roles": roles,
                "created_at": u.created_at.isoformat(),
            }
        )
    return {"items": items, "next_cursor": None}


@router.patch("/admin/users/{user_id}")
def update_user(
    user_id: uuid.UUID,
    body: UpdateUserRequest,
    request: Request,
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("user.manage")),
    db: Session = Depends(get_db),
):
    target = db.get(User, user_id)
    if target is None:
        raise HTTPException(status_code=404, detail="User not found")
    if body.is_active is False:
        # Prevent deactivating last active admin
        target_roles, _ = auth_service.get_user_permissions(db, target.id)
        if "admin" in target_roles:
            active_admins = [
                u for u in db.scalars(select(User).where(User.is_active.is_(True))).all()
                if "admin" in auth_service.get_user_permissions(db, u.id)[0]
            ]
            if len(active_admins) <= 1:
                raise HTTPException(status_code=400, detail="Cannot deactivate last active administrator")
        target.is_active = False
        now = datetime.now(timezone.utc)
        for s in db.scalars(select(UserSession).where(UserSession.user_id == target.id, UserSession.revoked_at.is_(None))).all():
            s.revoked_at = now
    elif body.is_active is True:
        target.is_active = True

    if body.display_name is not None:
        target.display_name = body.display_name
    audit_service.record(
        db,
        action="admin.user_updated",
        object_type="user",
        object_ref=str(target.id),
        actor_user_id=ctx.user.id,
        request_id=getattr(request.state, "request_id", "unknown"),
    )
    db.commit()
    return {"id": str(target.id), "is_active": target.is_active, "display_name": target.display_name}


@router.get("/admin/roles")
def list_roles(
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("role.manage")),
    db: Session = Depends(get_db),
):
    roles = db.scalars(select(Role)).all()
    perms = db.scalars(select(Permission)).all()
    return {
        "roles": [{"key": r.key, "name": r.name, "description": r.description} for r in roles],
        "permissions": [{"key": p.key, "description": p.description} for p in perms],
    }


@router.put("/admin/users/{user_id}/roles")
def replace_user_roles(
    user_id: uuid.UUID,
    body: ReplaceRolesRequest,
    ctx: auth_service.AuthContext = Depends(auth_service.require_permission("role.manage")),
    db: Session = Depends(get_db),
):
    target = db.get(User, user_id)
    if target is None:
        raise HTTPException(status_code=404, detail="User not found")
    for ur in db.scalars(select(UserRole).where(UserRole.user_id == target.id)).all():
        db.delete(ur)
    db.flush()
    for rk in body.role_keys:
        role = db.scalar(select(Role).where(Role.key == rk))
        if role:
            db.add(UserRole(user_id=target.id, role_id=role.id, granted_by=ctx.user.id))
    db.commit()
    return {"status": "updated", "roles": body.role_keys}

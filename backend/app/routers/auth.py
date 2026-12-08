import hashlib
import json
import secrets
from datetime import datetime, timedelta, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session

from app.core.audit import record_audit_event
from app.core.config import settings
from app.core.database import get_db
from app.core.rbac import RoleName, get_current_user
from app.core.security import (
    client_ip,
    create_jwt_token,
    decode_jwt_token,
    generate_totp_secret,
    get_totp_provisioning_uri,
    hash_password,
    rate_limiter,
    verify_password,
    verify_totp_code,
)
from app.models.auth import Profile, User, UserSession
from app.models.knowledge import Notification
from app.models.provenance import ConsentRecord


router = APIRouter(prefix="/auth", tags=["Authentication & Account"])


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    display_name: str = Field(min_length=2, max_length=120)
    preferred_language: str = "en"
    onboarding_path: str = "explore"


class LoginRequest(BaseModel):
    email: EmailStr
    password: str
    mfa_code: Optional[str] = None


class RefreshRequest(BaseModel):
    refresh_token: str


class VerifyEmailRequest(BaseModel):
    token: str


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str = Field(min_length=8, max_length=128)


class MfaVerifyRequest(BaseModel):
    code: str


class OnboardingUpdateRequest(BaseModel):
    display_name: Optional[str] = None
    preferred_language: Optional[str] = None
    interests: Optional[List[str]] = None
    preferred_categories: Optional[List[str]] = None
    onboarding_path: Optional[str] = None
    region: Optional[str] = None
    bio: Optional[str] = None
    attribution_preference: Optional[str] = None
    onboarding_completed: bool = True


def _serialize_user(user: User, profile: Optional[Profile]) -> dict:
    return {
        "id": user.id,
        "email": user.email,
        "role": user.role,
        "is_verified": user.is_verified,
        "mfa_enabled": user.mfa_enabled,
        "auth_provider": user.auth_provider,
        "created_at": user.created_at,
        "profile": {
            "display_name": profile.display_name if profile else user.email.split("@")[0],
            "bio": profile.bio if profile else "",
            "preferred_language": profile.preferred_language if profile else "en",
            "interests": json.loads(profile.interests_json) if profile else [],
            "preferred_categories": json.loads(profile.preferred_categories_json) if profile else [],
            "onboarding_path": profile.onboarding_path if profile else "explore",
            "onboarding_completed": profile.onboarding_completed if profile else False,
            "region": profile.region if profile else None,
            "attribution_preference": profile.attribution_preference if profile else "named",
        },
    }


def _issue_session_tokens(db: Session, user: User, request: Request) -> dict:
    session_id = secrets.token_hex(16)
    refresh_token = create_jwt_token(
        subject=user.id,
        token_type="refresh",
        session_id=session_id,
        role=user.role,
        expires_delta=timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
    )
    access_token = create_jwt_token(
        subject=user.id,
        token_type="access",
        session_id=session_id,
        role=user.role,
        expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
    )
    refresh_hash = hashlib.sha256(refresh_token.encode("utf-8")).hexdigest()
    sess = UserSession(
        id=session_id,
        user_id=user.id,
        refresh_token_hash=refresh_hash,
        user_agent=(request.headers.get("user-agent") or "")[:250],
        ip_address=client_ip(request),
        expires_at=datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
    )
    db.add(sess)
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "session_id": session_id,
    }


@router.get("/providers")
def auth_providers():
    return {
        "local_email_password": True,
        "mfa_totp": True,
        "google_oauth_configured": bool(settings.GOOGLE_CLIENT_ID and settings.GOOGLE_CLIENT_SECRET),
        "google_oauth_note": (
            "Google OAuth configured."
            if settings.GOOGLE_CLIENT_ID
            else "Optional Google sign-in requires GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET in environment variables."
        ),
    }


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, request: Request, db: Session = Depends(get_db)):
    rate_limiter.check(f"register:{client_ip(request)}", limit=20, window_seconds=60)
    existing = db.query(User).filter(User.email == payload.email.lower().strip()).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An account with this email already exists.")

    verify_token = secrets.token_urlsafe(24)
    role = RoleName.CONTRIBUTOR.value if payload.onboarding_path == "contribute" else RoleName.EXPLORER.value
    user = User(
        email=payload.email.lower().strip(),
        password_hash=hash_password(payload.password),
        role=role,
        is_verified=False,
        email_verification_token=verify_token,
    )
    db.add(user)
    db.flush()

    profile = Profile(
        user_id=user.id,
        display_name=payload.display_name.strip(),
        preferred_language=payload.preferred_language,
        onboarding_path=payload.onboarding_path if payload.onboarding_path in ("explore", "contribute") else "explore",
        onboarding_completed=False,
    )
    db.add(profile)
    db.add(
        Notification(
            user_id=user.id,
            category="welcome",
            title="Welcome to The Living Heritage Archive",
            message="Complete your archival orientation or begin exploring the Five Worlds.",
            link_path="/hall",
        )
    )
    record_audit_event(
        db,
        actor_id=user.id,
        action="user.registered",
        entity_type="user",
        entity_id=user.id,
        summary=f"Registered account ({role})",
    )
    tokens = _issue_session_tokens(db, user, request)
    db.commit()
    db.refresh(user)
    db.refresh(profile)
    return {
        **tokens,
        "user": _serialize_user(user, profile),
        "verification_token_preview": verify_token if settings.APP_ENV == "development" else None,
    }


@router.post("/login")
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    rate_limiter.check(f"login:{client_ip(request)}", limit=30, window_seconds=60)
    user = db.query(User).filter(User.email == payload.email.lower().strip()).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password.")
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account has been deactivated.")

    if user.mfa_enabled:
        if not payload.mfa_code:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="MFA code required",
                headers={"X-MFA-Required": "true"},
            )
        if not user.mfa_secret or not verify_totp_code(user.mfa_secret, payload.mfa_code):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid MFA code.")

    tokens = _issue_session_tokens(db, user, request)
    record_audit_event(
        db,
        actor_id=user.id,
        action="user.login",
        entity_type="user",
        entity_id=user.id,
        summary="Authenticated session started",
    )
    db.commit()
    return {
        **tokens,
        "user": _serialize_user(user, user.profile),
    }


@router.post("/refresh")
def refresh_session(payload: RefreshRequest, request: Request, db: Session = Depends(get_db)):
    decoded = decode_jwt_token(payload.refresh_token)
    if decoded.get("type") != "refresh":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token")
    sess = (
        db.query(UserSession)
        .filter(UserSession.id == decoded.get("sid"), UserSession.is_revoked.is_(False))
        .first()
    )
    incoming_hash = hashlib.sha256(payload.refresh_token.encode("utf-8")).hexdigest()
    if not sess or sess.refresh_token_hash != incoming_hash:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session invalid or revoked")
    user = db.query(User).filter(User.id == sess.user_id, User.is_active.is_(True)).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Account not active")

    sess.is_revoked = True
    tokens = _issue_session_tokens(db, user, request)
    db.commit()
    return {**tokens, "user": _serialize_user(user, user.profile)}


@router.post("/logout")
def logout(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    auth_header = request.headers.get("authorization", "")
    if auth_header.lower().startswith("bearer "):
        decoded = decode_jwt_token(auth_header.split(" ", 1)[1])
        sess = db.query(UserSession).filter(UserSession.id == decoded.get("sid")).first()
        if sess:
            sess.is_revoked = True
    record_audit_event(
        db,
        actor_id=current_user.id,
        action="user.logout",
        entity_type="user",
        entity_id=current_user.id,
        summary="Session logged out",
    )
    db.commit()
    return {"status": "logged_out"}


@router.post("/verify-email")
def verify_email(payload: VerifyEmailRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email_verification_token == payload.token).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid verification token.")
    user.is_verified = True
    user.email_verification_token = None
    record_audit_event(
        db,
        actor_id=user.id,
        action="user.email_verified",
        entity_type="user",
        entity_id=user.id,
        summary="Email address verified",
    )
    db.commit()
    return {"verified": True}


@router.post("/forgot-password")
def forgot_password(payload: ForgotPasswordRequest, request: Request, db: Session = Depends(get_db)):
    rate_limiter.check(f"forgot:{client_ip(request)}", limit=10, window_seconds=60)
    user = db.query(User).filter(User.email == payload.email.lower().strip()).first()
    reset_token = None
    if user:
        reset_token = secrets.token_urlsafe(24)
        user.password_reset_token = reset_token
        user.password_reset_expires_at = datetime.now(timezone.utc) + timedelta(hours=1)
        record_audit_event(
            db,
            actor_id=user.id,
            action="user.password_reset_requested",
            entity_type="user",
            entity_id=user.id,
            summary="Password reset token generated",
        )
        db.commit()
    return {
        "message": "If an account exists for that email, reset instructions have been prepared.",
        "reset_token_preview": reset_token if (settings.APP_ENV == "development" and reset_token) else None,
    }


@router.post("/reset-password")
def reset_password(payload: ResetPasswordRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.password_reset_token == payload.token).first()
    if not user or not user.password_reset_expires_at:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired reset token.")
    expires = user.password_reset_expires_at
    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)
    if expires < datetime.now(timezone.utc):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Reset token has expired.")

    user.password_hash = hash_password(payload.new_password)
    user.password_reset_token = None
    user.password_reset_expires_at = None
    # Revoke active sessions after password reset
    db.query(UserSession).filter(UserSession.user_id == user.id).update({"is_revoked": True})
    record_audit_event(
        db,
        actor_id=user.id,
        action="user.password_reset_completed",
        entity_type="user",
        entity_id=user.id,
        summary="Password reset and existing sessions revoked",
    )
    db.commit()
    return {"reset": True}


@router.get("/me")
def get_me(current_user: User = Depends(get_current_user)):
    return _serialize_user(current_user, current_user.profile)


@router.put("/onboarding")
def update_onboarding(
    payload: OnboardingUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = current_user.profile
    if not profile:
        profile = Profile(user_id=current_user.id, display_name=current_user.email.split("@")[0])
        db.add(profile)

    if payload.display_name is not None and payload.display_name.strip():
        profile.display_name = payload.display_name.strip()
    if payload.preferred_language is not None:
        profile.preferred_language = payload.preferred_language
    if payload.interests is not None:
        profile.interests_json = json.dumps(payload.interests)
    if payload.preferred_categories is not None:
        profile.preferred_categories_json = json.dumps(payload.preferred_categories)
    if payload.onboarding_path in ("explore", "contribute"):
        profile.onboarding_path = payload.onboarding_path
        if payload.onboarding_path == "contribute" and current_user.role == RoleName.EXPLORER.value:
            current_user.role = RoleName.CONTRIBUTOR.value
    if payload.region is not None:
        profile.region = payload.region
    if payload.bio is not None:
        profile.bio = payload.bio
    if payload.attribution_preference is not None:
        profile.attribution_preference = payload.attribution_preference
    profile.onboarding_completed = payload.onboarding_completed

    db.commit()
    db.refresh(current_user)
    db.refresh(profile)
    return _serialize_user(current_user, profile)


@router.post("/mfa/setup")
def mfa_setup(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    secret = generate_totp_secret()
    current_user.mfa_secret = secret
    db.commit()
    return {
        "secret": secret,
        "provisioning_uri": get_totp_provisioning_uri(secret, current_user.email),
    }


@router.post("/mfa/enable")
def mfa_enable(
    payload: MfaVerifyRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not current_user.mfa_secret or not verify_totp_code(current_user.mfa_secret, payload.code):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid verification code.")
    current_user.mfa_enabled = True
    record_audit_event(
        db,
        actor_id=current_user.id,
        action="user.mfa_enabled",
        entity_type="user",
        entity_id=current_user.id,
        summary="TOTP multi-factor authentication enabled",
    )
    db.commit()
    return {"mfa_enabled": True}


@router.post("/mfa/disable")
def mfa_disable(
    payload: MfaVerifyRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not current_user.mfa_secret or not verify_totp_code(current_user.mfa_secret, payload.code):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid MFA code.")
    current_user.mfa_enabled = False
    current_user.mfa_secret = None
    record_audit_event(
        db,
        actor_id=current_user.id,
        action="user.mfa_disabled",
        entity_type="user",
        entity_id=current_user.id,
        summary="TOTP multi-factor authentication disabled",
    )
    db.commit()
    return {"mfa_enabled": False}


@router.get("/sessions")
def list_sessions(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(UserSession)
        .filter(UserSession.user_id == current_user.id)
        .order_by(UserSession.created_at.desc())
        .all()
    )
    return [
        {
            "id": s.id,
            "user_agent": s.user_agent,
            "ip_address": s.ip_address,
            "is_revoked": s.is_revoked,
            "expires_at": s.expires_at,
            "created_at": s.created_at,
        }
        for s in rows
    ]


@router.delete("/sessions/{session_id}")
def revoke_session(session_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    sess = (
        db.query(UserSession)
        .filter(UserSession.id == session_id, UserSession.user_id == current_user.id)
        .first()
    )
    if not sess:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found.")
    sess.is_revoked = True
    record_audit_event(
        db,
        actor_id=current_user.id,
        action="session.revoked",
        entity_type="user_session",
        entity_id=session_id,
        summary="User revoked active session",
    )
    db.commit()
    return {"revoked": True}


@router.get("/privacy/consents")
def list_my_consents(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(ConsentRecord).filter(ConsentRecord.user_id == current_user.id).all()
    return [
        {
            "id": c.id,
            "subject_type": c.subject_type,
            "subject_id": c.subject_id,
            "allow_recording": c.allow_recording,
            "allow_transcription": c.allow_transcription,
            "allow_ai_processing": c.allow_ai_processing,
            "allow_public_publication": c.allow_public_publication,
            "allow_research_citation": c.allow_research_citation,
            "allow_model_training": c.allow_model_training,
            "cultural_restriction_note": c.cultural_restriction_note,
            "withdrawn_at": c.withdrawn_at,
            "updated_at": c.updated_at,
        }
        for c in rows
    ]


@router.post("/privacy/withdraw/{consent_id}")
def withdraw_consent(
    consent_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    c = db.query(ConsentRecord).filter(ConsentRecord.id == consent_id, ConsentRecord.user_id == current_user.id).first()
    if not c:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Consent record not found.")
    c.allow_recording = False
    c.allow_transcription = False
    c.allow_ai_processing = False
    c.allow_public_publication = False
    c.allow_research_citation = False
    c.allow_model_training = False
    c.withdrawn_at = datetime.now(timezone.utc)
    record_audit_event(
        db,
        actor_id=current_user.id,
        action="consent.withdrawn",
        entity_type=c.subject_type,
        entity_id=c.subject_id,
        summary="Contributor withdrew consent permissions",
        consent_changed=True,
    )
    db.commit()
    return {"withdrawn": True, "consent_id": consent_id}


@router.delete("/account")
def delete_my_account(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    uid = current_user.id
    record_audit_event(
        db,
        actor_id=None,
        action="user.deleted",
        entity_type="user",
        entity_id=uid,
        summary="User requested permanent account deletion",
    )
    db.delete(current_user)
    db.commit()
    return {"deleted": True}

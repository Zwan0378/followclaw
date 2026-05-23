
import secrets
import logging
from datetime import datetime, timedelta, timezone
from typing import Optional
from sqlalchemy.orm import Session
from jose import JWTError

from app.doctor.models   import User, UserRole, PasswordResetToken
from app.doctor.schemas  import UserCreate, TokenResponse
from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
    decode_token,
    REFRESH_TOKEN_TYPE,
)
from app.core.config import settings
from app.core.exceptions import AppError

log = logging.getLogger(__name__)

_RESET_TOKEN_EXPIRE_HOURS = 2

# A valid bcrypt hash used for constant-time dummy verification when a user
# is not found — prevents timing attacks that could reveal valid emails.
_DUMMY_HASH = "$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36WQoeG6Lruj3vjPGga31lW"


class AuthError(AppError):
    def __init__(self, message: str, status_code: int = 401):
        super().__init__(message, status_code=status_code)


def _get_user_by_email(db: Session, email: str) -> Optional[User]:
    return (
        db.query(User)
        .filter(User.email == email.lower().strip(), User.is_deleted == False)  # noqa: E712
        .first()
    )


def _get_user_by_id(db: Session, user_id: str) -> Optional[User]:
    return (
        db.query(User)
        .filter(User.id == user_id, User.is_deleted == False)  # noqa: E712
        .first()
    )


def _build_token_response(user: User) -> TokenResponse:
    role_strings = [r.value for r in (user.roles or [])]
    return TokenResponse(
        access_token=create_access_token(str(user.id), role_strings),
        refresh_token=create_refresh_token(str(user.id)),
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


def login(db: Session, email: str, password: str) -> TokenResponse:
    user = _get_user_by_email(db, email)
    invalid_msg = "Invalid email or password"

    if not user:
        verify_password(password, _DUMMY_HASH)  # constant-time, result ignored
        raise AuthError(invalid_msg)

    if not verify_password(password, user.hashed_password):
        raise AuthError(invalid_msg)

    if not user.is_active:
        raise AuthError("Account is deactivated. Contact your administrator.", status_code=403)

    return _build_token_response(user)


def refresh_tokens(db: Session, refresh_token: str) -> TokenResponse:
    try:
        payload = decode_token(refresh_token)
    except JWTError:
        raise AuthError("Invalid or expired refresh token")

    if payload.get("type") != REFRESH_TOKEN_TYPE:
        raise AuthError("Invalid token type — refresh token required")

    user_id = payload.get("sub")
    if not user_id:
        raise AuthError("Malformed token")

    user = _get_user_by_id(db, user_id)
    if not user or not user.is_active:
        raise AuthError("User not found or deactivated")

    return _build_token_response(user)


def create_user(db: Session, payload: UserCreate, created_by: User) -> User:
    if UserRole.clinic_admin not in (created_by.roles or []):
        raise AuthError("Only clinic admins can create users", status_code=403)

    if _get_user_by_email(db, payload.email):
        raise AuthError(f"Email {payload.email} is already registered", status_code=409)

    user = User(
        full_name=payload.full_name,
        email=payload.email.lower().strip(),
        phone=payload.phone,
        hashed_password=hash_password(payload.password),
        roles=payload.roles,
        is_active=True,
        is_verified=False,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def get_me(db: Session, user_id: str) -> User:
    user = _get_user_by_id(db, user_id)
    if not user:
        raise AuthError("User not found", status_code=404)
    return user


def register_with_invite(db: Session, full_name: str, email: str, password: str, invite_code: str) -> User:
    from app.invitation.services import validate_and_consume, InvitationError

    if _get_user_by_email(db, email):
        raise AuthError(f"Email {email} is already registered", status_code=409)

    try:
        invitation = validate_and_consume(db, invite_code, email)
    except InvitationError as e:
        raise AuthError(e.message, status_code=e.status_code)

    user = User(
        full_name=full_name,
        email=email.lower().strip(),
        hashed_password=hash_password(password),
        roles=invitation.roles,
        is_active=True,
        is_verified=False,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def forgot_password(db: Session, email: str) -> None:
    user = _get_user_by_email(db, email)
    if not user:
        return

    db.query(PasswordResetToken).filter(
        PasswordResetToken.user_id == user.id,
        PasswordResetToken.is_used == False,  # noqa: E712
    ).update({"is_used": True})

    raw_token = secrets.token_urlsafe(32)
    reset = PasswordResetToken(
        user_id=user.id,
        token=raw_token,
        expires_at=datetime.now(timezone.utc) + timedelta(hours=_RESET_TOKEN_EXPIRE_HOURS),
    )
    db.add(reset)
    db.commit()

    reset_url = f"http://localhost:3000/reset-password?token={raw_token}"
    log.info("[Auth] Password reset link for %s → %s", email, reset_url)


def seed_admin_user(db: Session) -> User:
    """
    Idempotent — creates the demo admin+doctor account if it doesn't exist.
    Safe to call on every startup.
    """
    existing = _get_user_by_email(db, "admin@followclaw.demo")
    if existing:
        return existing

    demo = User(
        full_name="Dr. Demo",
        email="admin@followclaw.demo",
        hashed_password=hash_password("Admin1234"),
        roles=[UserRole.clinic_admin, UserRole.doctor],
        is_active=True,
        is_verified=True,
    )
    db.add(demo)
    db.commit()
    db.refresh(demo)
    print("[Seed] Demo user created → admin@followclaw.demo / Admin1234")
    return demo

"""
Doctor (staff) authentication and user-management business logic.

Domain logic for: login, token refresh, create user, fetch profile,
seed default admin. Callable from routes.py without depending on
FastAPI primitives — keeps services unit-testable in isolation.
"""

from typing import Optional
from sqlalchemy.orm import Session
from jose import JWTError

from app.doctor.models   import User, UserRole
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


# ─────────────────────────────────────────
# Domain exception
# ─────────────────────────────────────────

class AuthError(AppError):
    """
    Raised by this service for all auth failures.
    Inherits from AppError so the global handler in core/exceptions.py
    can convert it to a JSON response, but routes still catch it
    explicitly today for fine-grained control.
    """
    def __init__(self, message: str, status_code: int = 401):
        super().__init__(message, status_code=status_code)


# ─────────────────────────────────────────
# Internal helpers
# ─────────────────────────────────────────

def _get_user_by_email(db: Session, email: str) -> Optional[User]:
    """Case-insensitive email lookup. Returns None if not found."""
    return (
        db.query(User)
        .filter(
            User.email == email.lower().strip(),
            User.is_deleted == False,  # noqa: E712
        )
        .first()
    )


def _get_user_by_id(db: Session, user_id: str) -> Optional[User]:
    return (
        db.query(User)
        .filter(
            User.id == user_id,
            User.is_deleted == False,  # noqa: E712
        )
        .first()
    )


def _build_token_response(user: User) -> TokenResponse:
    """Single place where tokens are created."""
    access  = create_access_token(str(user.id), user.role.value)
    refresh = create_refresh_token(str(user.id))
    return TokenResponse(
        access_token=access,
        refresh_token=refresh,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


# ─────────────────────────────────────────
# Public service functions
# ─────────────────────────────────────────

def login(db: Session, email: str, password: str) -> TokenResponse:
    """
    Authenticate a user. Identical error for "not found" vs "wrong password"
    to prevent user enumeration. Always run verify_password to keep
    response time constant.
    """
    user = _get_user_by_email(db, email)

    invalid_msg = "Invalid email or password"

    if not user:
        verify_password(password, "$2b$12$dummyhashfordummychecksonly.........")
        raise AuthError(invalid_msg)

    if not verify_password(password, user.hashed_password):
        raise AuthError(invalid_msg)

    if not user.is_active:
        raise AuthError("Account is deactivated. Contact your administrator.", status_code=403)

    return _build_token_response(user)


def refresh_tokens(db: Session, refresh_token: str) -> TokenResponse:
    """Issue a new access + refresh token pair from a valid refresh token."""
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
    if not user:
        raise AuthError("User not found")

    if not user.is_active:
        raise AuthError("Account is deactivated", status_code=403)

    return _build_token_response(user)


def create_user(db: Session, payload: UserCreate, created_by: User) -> User:
    """Create a new user. Only clinic_admin can call this."""
    if created_by.role != UserRole.clinic_admin:
        raise AuthError(
            "Only clinic admins can create users",
            status_code=403,
        )

    existing = _get_user_by_email(db, payload.email)
    if existing:
        raise AuthError(
            f"Email {payload.email} is already registered",
            status_code=409,
        )

    user = User(
        full_name=payload.full_name,
        email=payload.email.lower().strip(),
        phone=payload.phone,
        hashed_password=hash_password(payload.password),
        role=payload.role,
        is_active=True,
        is_verified=False,
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    return user


def get_me(db: Session, user_id: str) -> User:
    """Fetch the currently authenticated user's profile."""
    user = _get_user_by_id(db, user_id)
    if not user:
        raise AuthError("User not found", status_code=404)
    return user


# ─────────────────────────────────────────
# Seed helper — only for local dev
# ─────────────────────────────────────────

def seed_admin_user(db: Session) -> User:
    """
    Creates a default clinic_admin if none exists.
    Idempotent — safe to call multiple times.
    """
    existing = _get_user_by_email(db, "admin@followclaw.demo")
    if existing:
        return existing

    admin = User(
        full_name="Demo Admin",
        email="admin@followclaw.demo",
        hashed_password=hash_password("Admin1234"),
        role=UserRole.clinic_admin,
        is_active=True,
        is_verified=True,
    )
    db.add(admin)
    db.commit()
    db.refresh(admin)

    print(f"[Seed] Admin user created → admin@followclaw.demo / Admin1234")
    return admin

from datetime import datetime, timezone
from typing import Optional
from sqlalchemy.orm import Session
from jose import JWTError

from app.models.user import User, UserRole
from app.schemas.user import UserCreate
from app.schemas.auth import TokenResponse, TokenPayload
from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
    decode_token,
    extract_user_id,
    extract_role,
    REFRESH_TOKEN_TYPE,
)
from app.core.config import settings


# ─────────────────────────────────────────
# Exceptions
# ─────────────────────────────────────────

class AuthError(Exception):
    """
    Raised by auth_service for all auth failures.
    Route handlers catch this and convert it to HTTP 401/403.
    Keeping it as a domain exception (not an HTTPException) means
    services stay free of FastAPI imports — testable in isolation.
    """
    def __init__(self, message: str, status_code: int = 401):
        self.message = message
        self.status_code = status_code
        super().__init__(message)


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
    """UUID lookup. Returns None if not found or soft-deleted."""
    return (
        db.query(User)
        .filter(
            User.id == user_id,
            User.is_deleted == False,  # noqa: E712
        )
        .first()
    )


def _build_token_response(user: User) -> TokenResponse:
    """
    Build the full TokenResponse for a user.
    Single place where tokens are created — if we change token
    structure later, only this function changes.
    """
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
    Authenticate a user by email + password.

    Raises AuthError if:
      - email not found
      - password incorrect
      - account inactive or soft-deleted

    Returns TokenResponse on success.

    Security note: we return the same error message for "not found"
    and "wrong password" to prevent user enumeration attacks.
    """
    user = _get_user_by_email(db, email)

    # Deliberately identical error for not-found vs wrong-password
    invalid_msg = "Invalid email or password"

    if not user:
        # Still call verify_password with a dummy hash to keep
        # response time consistent — prevents timing-based enumeration
        verify_password(password, "$2b$12$dummyhashfordummychecksonly.........")
        raise AuthError(invalid_msg)

    if not verify_password(password, user.hashed_password):
        raise AuthError(invalid_msg)

    if not user.is_active:
        raise AuthError("Account is deactivated. Contact your administrator.", status_code=403)

    return _build_token_response(user)


def refresh_tokens(db: Session, refresh_token: str) -> TokenResponse:
    """
    Issue a new access + refresh token pair from a valid refresh token.

    Raises AuthError if:
      - token is invalid or expired
      - token type is not "refresh"
      - user no longer exists or is inactive

    Always fetches fresh user data from DB so role changes
    take effect on next refresh.
    """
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
    """
    Create a new user. Only clinic_admin can call this.

    Raises AuthError if:
      - caller is not clinic_admin
      - email already exists

    Returns the newly created User ORM object.
    """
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
    db.refresh(user)  # reload from DB to get generated id, timestamps

    return user


def get_me(db: Session, user_id: str) -> User:
    """
    Fetch the currently authenticated user's profile.
    Used by GET /auth/me.

    Raises AuthError if user not found (shouldn't happen if
    token is valid, but guards against deleted-after-login edge case).
    """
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
    Called once on app startup in local ENV only.
    Safe to call multiple times — idempotent.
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
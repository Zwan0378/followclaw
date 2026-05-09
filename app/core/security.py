
from datetime import datetime, timedelta, timezone
from typing import Optional, List
from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core.config import settings


# --- Password hashing ---
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


# --- Token type constants ---
ACCESS_TOKEN_TYPE  = "access"
REFRESH_TOKEN_TYPE = "refresh"


# ─────────────────────────────────────────
# Password utilities
# ─────────────────────────────────────────

def hash_password(plain_password: str) -> str:
    """Hash a plain-text password. Store the result, never the original."""
    return pwd_context.hash(plain_password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Timing-safe verify."""
    return pwd_context.verify(plain_password, hashed_password)


# ─────────────────────────────────────────
# JWT utilities
# ─────────────────────────────────────────

def _build_token(
    subject: str,
    token_type: str,
    expires_delta: timedelta,
    extra_claims: Optional[dict] = None,
) -> str:
    """
    Internal builder. All tokens go through here.

    Payload claims:
      sub    — subject (user UUID as string)
      type   — "access" | "refresh"
      roles  — list of UserRole strings (access tokens only)
      exp    — expiry timestamp (UTC)
      iat    — issued-at timestamp (UTC)
    """
    now = datetime.now(timezone.utc)
    payload = {
        "sub":  subject,
        "type": token_type,
        "iat":  now,
        "exp":  now + expires_delta,
    }
    if extra_claims:
        payload.update(extra_claims)

    return jwt.encode(
        payload,
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM,
    )


def create_access_token(user_id: str, roles: List[str]) -> str:
    """
    Short-lived token. Carries the user's roles array so middleware
    can populate request.state without a DB lookup.
    """
    return _build_token(
        subject=user_id,
        token_type=ACCESS_TOKEN_TYPE,
        expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
        extra_claims={"roles": roles},
    )


def create_refresh_token(user_id: str) -> str:
    """
    Long-lived token used only to obtain a new access token.
    No roles claim — refresh always re-fetches roles from DB so
    role changes take effect on next refresh.
    """
    return _build_token(
        subject=user_id,
        token_type=REFRESH_TOKEN_TYPE,
        expires_delta=timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
    )


def decode_token(token: str) -> dict:
    """Decode and validate a JWT. Raises JWTError on any failure."""
    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM],
        )
        return payload
    except JWTError as e:
        raise JWTError(f"Token validation failed: {e}")


def extract_user_id(payload: dict) -> str:
    """Pull subject claim, raise clearly if missing."""
    user_id = payload.get("sub")
    if not user_id:
        raise JWTError("Token missing subject claim")
    return user_id


def extract_roles(payload: dict) -> List[str]:
    """Pull roles array from access token payload. Empty list if missing."""
    roles = payload.get("roles", [])
    if not isinstance(roles, list):
        return []
    return [str(r) for r in roles]
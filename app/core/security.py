from datetime import datetime, timedelta, timezone
from typing import Optional
from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core.config import settings


# --- Password hashing ---
# bcrypt is the standard for healthcare — slow by design, resistant to brute force.
# deprecated="auto" automatically upgrades weaker hashes on next login.
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


# --- Token type constants ---
# Stored in the JWT payload as "type" claim.
# Prevents an access token being used where a refresh token is expected.
ACCESS_TOKEN_TYPE  = "access"
REFRESH_TOKEN_TYPE = "refresh"


# ─────────────────────────────────────────
# Password utilities
# ─────────────────────────────────────────

def hash_password(plain_password: str) -> str:
    """Hash a plain-text password. Store the result, never the original."""
    return pwd_context.hash(plain_password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verify a plain-text password against a stored hash.
    Returns True if they match, False otherwise.
    Timing-safe — takes the same time regardless of match result.
    """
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
      sub   — subject (user UUID as string)
      type  — "access" | "refresh"
      role  — UserRole string, embedded so middleware doesn't need a DB hit
      exp   — expiry timestamp (UTC)
      iat   — issued-at timestamp (UTC)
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


def create_access_token(user_id: str, role: str) -> str:
    """
    Short-lived token sent with every API request.
    Expires in ACCESS_TOKEN_EXPIRE_MINUTES (default 60 min).
    """
    return _build_token(
        subject=user_id,
        token_type=ACCESS_TOKEN_TYPE,
        expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
        extra_claims={"role": role},
    )


def create_refresh_token(user_id: str) -> str:
    """
    Long-lived token used only to obtain a new access token.
    Expires in REFRESH_TOKEN_EXPIRE_DAYS (default 7 days).
    No role claim — must hit the DB on refresh to get fresh role.
    """
    return _build_token(
        subject=user_id,
        token_type=REFRESH_TOKEN_TYPE,
        expires_delta=timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
    )


def decode_token(token: str) -> dict:
    """
    Decode and validate a JWT.

    Raises:
        JWTError — if signature is invalid, token is expired, or malformed.

    Returns the full payload dict on success.
    Callers should check payload["type"] to confirm access vs refresh.
    """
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


def extract_role(payload: dict) -> str:
    """Pull role claim from access token payload."""
    role = payload.get("role")
    if not role:
        raise JWTError("Token missing role claim")
    return role
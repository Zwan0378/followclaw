from typing import Annotated
from fastapi import Depends, HTTPException, status, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from jose import JWTError

from app.core.database import SessionLocal
from app.core.security import decode_token, extract_user_id, ACCESS_TOKEN_TYPE
from app.models.user import User, UserRole


# ─────────────────────────────────────────
# Database dependency
# ─────────────────────────────────────────

def get_db():
    """
    Yields a SQLAlchemy session per request, always closes it after.

    FastAPI calls this as a dependency — the session opens when the
    request starts and closes (with rollback on error) when it ends.
    Never import SessionLocal directly in route handlers — use this.
    """
    db = SessionLocal()
    try:
        yield db
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


# ─────────────────────────────────────────
# Bearer token extractor
# ─────────────────────────────────────────

# HTTPBearer reads the Authorization: Bearer <token> header.
# auto_error=False means we handle the 401 ourselves with a clear message
# instead of FastAPI's generic "Not authenticated".
bearer_scheme = HTTPBearer(auto_error=False)


def _extract_token(
    credentials: HTTPAuthorizationCredentials | None,
) -> str:
    """
    Pull the raw JWT string from the Authorization header.
    Raises 401 if the header is missing or malformed.
    """
    if not credentials or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid Authorization header. Expected: Bearer <token>",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return credentials.credentials


def _decode_access_token(token: str) -> dict:
    """
    Decode the JWT and confirm it is an access token.
    Raises 401 on any failure — expired, tampered, wrong type.
    """
    try:
        payload = decode_token(token)
    except JWTError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Token invalid or expired: {e}",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if payload.get("type") != ACCESS_TOKEN_TYPE:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token type — access token required",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return payload


def _fetch_active_user(db: Session, user_id: str) -> User:
    """
    Load user from DB and confirm they are still active.
    Guards against tokens that were issued before a deactivation.
    """
    user = (
        db.query(User)
        .filter(
            User.id == user_id,
            User.is_active == True,    # noqa: E712
            User.is_deleted == False,  # noqa: E712
        )
        .first()
    )
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or account deactivated",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


# ─────────────────────────────────────────
# Core dependency — used by most routes
# ─────────────────────────────────────────

# Add this optimised version of get_current_user at the bottom of deps.py
# It reads from request.state (stamped by middleware) before falling back
# to full decode. Replace the existing get_current_user with this.


def get_current_user(
    request: Request,
    credentials: Annotated[
        HTTPAuthorizationCredentials | None,
        Depends(bearer_scheme)
    ],
    db: Annotated[Session, Depends(get_db)],
) -> User:
    """
    Reads user_id from request.state (set by AuthMiddleware).
    Falls back to full token decode if state is missing (e.g. tests).
    Then does one DB fetch to confirm user is still active.
    """
    # Fast path — middleware already decoded the token
    user_id = getattr(request.state, "user_id", None)

    # Slow path — no middleware (direct test calls, etc.)
    if not user_id:
        token   = _extract_token(credentials)
        payload = _decode_access_token(token)
        user_id = extract_user_id(payload)

    return _fetch_active_user(db, user_id)


# ─────────────────────────────────────────
# Role-gated dependencies
# ─────────────────────────────────────────

def _require_role(*allowed_roles: UserRole):
    """
    Factory that returns a dependency enforcing one or more roles.

    Usage:
        @router.post("/users")
        def create_user(user: AdminUser):
            ...
    """
    def role_checker(
        current_user: Annotated[User, Depends(get_current_user)]
    ) -> User:
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=(
                    f"Access denied. Required role(s): "
                    f"{[r.value for r in allowed_roles]}. "
                    f"Your role: {current_user.role.value}"
                ),
            )
        return current_user
    return role_checker


# Pre-built role dependencies — import these directly in route files
AdminUser  = Annotated[User, Depends(_require_role(UserRole.clinic_admin))]
DoctorUser = Annotated[User, Depends(_require_role(UserRole.doctor, UserRole.clinic_admin))]
AnyUser    = Annotated[User, Depends(get_current_user)]

# Type alias for the DB session dependency — keeps route signatures clean
DbSession  = Annotated[Session, Depends(get_db)]
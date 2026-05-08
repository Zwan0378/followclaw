"""
FastAPI dependency injection helpers.

These functions are passed to route handlers via Depends().
They wrap the common boilerplate (DB session, auth, role gating).

Lives in core/ because they are reusable across all feature modules.
"""

from typing import Annotated
from fastapi import Depends, HTTPException, status, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from jose import JWTError

from app.core.database import SessionLocal
from app.core.security import decode_token, extract_user_id, ACCESS_TOKEN_TYPE
from app.doctor.models import User, UserRole


# ─────────────────────────────────────────
# Database dependency
# ─────────────────────────────────────────

def get_db():
    """
    Yields a SQLAlchemy session per request, always closes it after.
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

bearer_scheme = HTTPBearer(auto_error=False)


def _extract_token(
    credentials: HTTPAuthorizationCredentials | None,
) -> str:
    if not credentials or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid Authorization header. Expected: Bearer <token>",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return credentials.credentials


def _decode_access_token(token: str) -> dict:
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
    """
    user_id = getattr(request.state, "user_id", None)

    if not user_id:
        token   = _extract_token(credentials)
        payload = _decode_access_token(token)
        user_id = extract_user_id(payload)

    return _fetch_active_user(db, user_id)


# ─────────────────────────────────────────
# Role-gated dependencies
# ─────────────────────────────────────────

def _require_role(*allowed_roles: UserRole):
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

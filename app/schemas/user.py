from pydantic import BaseModel, EmailStr, Field, field_validator
from datetime import datetime
from uuid import UUID

from app.models.user import UserRole


# ─────────────────────────────────────────
# Request schemas
# ─────────────────────────────────────────

class UserCreate(BaseModel):
    """
    Used by clinic_admin to create new users.
    POST /users
    """
    full_name: str      = Field(..., min_length=2, max_length=120, examples=["Dr. Sarah Khan"])
    email:     EmailStr = Field(..., examples=["sarah@demo.clinic"])
    phone:     str | None = Field(default=None, pattern=r"^\+?[0-9\s\-]{7,20}$")
    password:  str      = Field(..., min_length=8, examples=["StrongPass1!"])
    role:      UserRole = Field(default=UserRole.doctor)

    @field_validator("password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        """
        Basic strength check — at least one digit, one letter.
        Not NIST-compliant for production but good enough for MVP.
        """
        if not any(c.isdigit() for c in v):
            raise ValueError("Password must contain at least one digit")
        if not any(c.isalpha() for c in v):
            raise ValueError("Password must contain at least one letter")
        return v


class UserUpdate(BaseModel):
    """
    PATCH /users/{id} — all fields optional, only send what changes.
    """
    full_name:  str | None      = Field(default=None, min_length=2, max_length=120)
    phone:      str | None      = Field(default=None, pattern=r"^\+?[0-9\s\-]{7,20}$")
    role:       UserRole | None = None
    is_active:  bool | None     = None


# ─────────────────────────────────────────
# Response schemas
# ─────────────────────────────────────────

class UserOut(BaseModel):
    """
    Safe user representation — never exposes hashed_password.
    Returned by /auth/me and /users endpoints.
    """
    id:          UUID
    full_name:   str
    email:       EmailStr
    phone:       str | None
    role:        UserRole
    is_active:   bool
    is_verified: bool
    created_at:  datetime
    updated_at:  datetime

    model_config = {"from_attributes": True}
    # from_attributes=True lets Pydantic read directly from SQLAlchemy
    # ORM objects (model.id, model.email etc.) without .dict() conversion


class UserWithToken(BaseModel):
    """
    Returned on successful login — user profile + tokens in one response.
    Saves the client a second /auth/me call after login.
    """
    user:  UserOut
    tokens: "TokenResponse"


# Avoid circular import — TokenResponse lives in auth.py
from app.schemas.auth import TokenResponse  # noqa: E402
UserWithToken.model_rebuild()
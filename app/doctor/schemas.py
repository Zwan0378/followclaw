"""
Doctor (staff) authentication and user-management schemas.

Multi-role: roles is a list, allowing a user to be admin AND doctor
simultaneously.
"""

from pydantic import BaseModel, EmailStr, Field, field_validator
from datetime import datetime
from uuid import UUID
from typing import List

from app.doctor.models import UserRole


# ─────────────────────────────────────────
# Auth — request schemas
# ─────────────────────────────────────────

class LoginRequest(BaseModel):
    email:    EmailStr = Field(..., examples=["admin@followclaw.demo"])
    password: str      = Field(..., min_length=6, examples=["secret123"])


class RefreshRequest(BaseModel):
    refresh_token: str = Field(..., description="Valid refresh JWT")


# ─────────────────────────────────────────
# Auth — response schemas
# ─────────────────────────────────────────

class TokenResponse(BaseModel):
    access_token:  str = Field(..., description="JWT access token")
    refresh_token: str = Field(..., description="JWT refresh token")
    token_type:    str = Field(default="bearer")
    expires_in:    int = Field(..., description="Access token TTL in seconds")


class TokenPayload(BaseModel):
    sub:   str
    type:  str
    roles: List[UserRole] = []
    exp:   int
    iat:   int


# ─────────────────────────────────────────
# User — request schemas
# ─────────────────────────────────────────

class UserCreate(BaseModel):
    full_name: str           = Field(..., min_length=2, max_length=120, examples=["Dr. Sarah Khan"])
    email:     EmailStr      = Field(..., examples=["sarah@demo.clinic"])
    phone:     str | None    = Field(default=None, pattern=r"^\+?[0-9\s\-]{7,20}$")
    password:  str           = Field(..., min_length=8, examples=["StrongPass1!"])
    roles:     List[UserRole] = Field(default_factory=lambda: [UserRole.doctor])

    @field_validator("password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        if not any(c.isdigit() for c in v):
            raise ValueError("Password must contain at least one digit")
        if not any(c.isalpha() for c in v):
            raise ValueError("Password must contain at least one letter")
        return v

    @field_validator("roles")
    @classmethod
    def at_least_one_role(cls, v: List[UserRole]) -> List[UserRole]:
        if not v:
            raise ValueError("User must have at least one role")
        return v


class UserUpdate(BaseModel):
    full_name:  str | None           = Field(default=None, min_length=2, max_length=120)
    phone:      str | None           = Field(default=None, pattern=r"^\+?[0-9\s\-]{7,20}$")
    roles:      List[UserRole] | None = None
    is_active:  bool | None          = None


# ─────────────────────────────────────────
# User — response schemas
# ─────────────────────────────────────────

class UserOut(BaseModel):
    id:          UUID
    full_name:   str
    email:       EmailStr
    phone:       str | None
    roles:       List[UserRole]
    is_active:   bool
    is_verified: bool
    created_at:  datetime
    updated_at:  datetime

    model_config = {"from_attributes": True}


class UserWithToken(BaseModel):
    user:   UserOut
    tokens: TokenResponse


class RegisterRequest(BaseModel):
    full_name:   str      = Field(..., min_length=2, max_length=120, examples=["Jane Smith"])
    email:       EmailStr = Field(..., examples=["jane@demo.clinic"])
    password:    str      = Field(..., min_length=8, examples=["StrongPass1!"])
    invite_code: str      = Field(..., min_length=4, examples=["ABCD1234"])

    @field_validator("password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        if not any(c.isdigit() for c in v):
            raise ValueError("Password must contain at least one digit")
        if not any(c.isalpha() for c in v):
            raise ValueError("Password must contain at least one letter")
        return v


class ForgotPasswordRequest(BaseModel):
    email: EmailStr = Field(..., examples=["jane@demo.clinic"])
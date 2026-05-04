from pydantic import BaseModel, EmailStr, Field


# ─────────────────────────────────────────
# Request schemas (what the client sends)
# ─────────────────────────────────────────

class LoginRequest(BaseModel):
    """POST /auth/login body."""
    email:    EmailStr = Field(..., examples=["admin@followclaw.demo"])
    password: str      = Field(..., min_length=6, examples=["secret123"])


class RefreshRequest(BaseModel):
    """POST /auth/refresh body."""
    refresh_token: str = Field(..., description="Valid refresh JWT")


# ─────────────────────────────────────────
# Response schemas (what the server returns)
# ─────────────────────────────────────────

class TokenResponse(BaseModel):
    """
    Returned on successful login or token refresh.
    access_token  — short-lived, sent as Bearer on every request.
    refresh_token — long-lived, stored securely client-side (httpOnly cookie
                    or secure storage). Used only on /auth/refresh.
    """
    access_token:  str = Field(..., description="JWT access token")
    refresh_token: str = Field(..., description="JWT refresh token")
    token_type:    str = Field(default="bearer")
    expires_in:    int = Field(..., description="Access token TTL in seconds")


class TokenPayload(BaseModel):
    """
    Internal schema — the decoded JWT payload passed between
    middleware → deps → route handlers.
    Never returned to the client directly.
    """
    sub:  str           # user UUID
    type: str           # "access" | "refresh"
    role: str | None = None   # present on access tokens only
    exp:  int           # unix timestamp
    iat:  int           # unix timestamp
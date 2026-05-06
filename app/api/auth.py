from fastapi import APIRouter, HTTPException, status
from app.core.deps import DbSession, AnyUser, AdminUser
from app.schemas.auth import LoginRequest, RefreshRequest, TokenResponse
from app.schemas.user import UserCreate, UserOut, UserWithToken
from app.services.auth_service import (
    login,
    refresh_tokens,
    create_user,
    get_me,
    AuthError,
)

router = APIRouter(prefix="/auth", tags=["Auth"])


# ─────────────────────────────────────────
# Helper
# ─────────────────────────────────────────

def _handle_auth_error(e: AuthError) -> None:
    """
    Convert domain AuthError → HTTP response.
    Single place so every route gets consistent error shape.
    """
    raise HTTPException(status_code=e.status_code, detail=e.message)


# ─────────────────────────────────────────
# Public routes  (no auth required)
# ─────────────────────────────────────────

@router.post(
    "/login",
    response_model=UserWithToken,
    summary="Login with email + password",
    status_code=status.HTTP_200_OK,
)
def login_route(body: LoginRequest, db: DbSession):
    """
    Authenticates a user and returns:
    - Full user profile
    - Access token  (short-lived, send as Bearer on every request)
    - Refresh token (long-lived, use only on /auth/refresh)

    Returns 401 for invalid credentials, 403 for deactivated accounts.
    """
    try:
        tokens = login(db, body.email, body.password)
        user   = get_me(db, _get_sub_from_token(tokens.access_token))
        return UserWithToken(user=UserOut.model_validate(user), tokens=tokens)
    except AuthError as e:
        _handle_auth_error(e)


@router.post(
    "/refresh",
    response_model=TokenResponse,
    summary="Exchange refresh token for a new token pair",
    status_code=status.HTTP_200_OK,
)
def refresh_route(body: RefreshRequest, db: DbSession):
    """
    Accepts a valid refresh token and returns a fresh access + refresh
    token pair. The old refresh token is consumed — store the new one.

    Returns 401 if the refresh token is invalid or expired.
    """
    try:
        return refresh_tokens(db, body.refresh_token)
    except AuthError as e:
        _handle_auth_error(e)


# ─────────────────────────────────────────
# Protected routes  (Bearer token required)
# ─────────────────────────────────────────

@router.get(
    "/me",
    response_model=UserOut,
    summary="Get current authenticated user profile",
    status_code=status.HTTP_200_OK,
)
def me_route(current_user: AnyUser):
    """
    Returns the profile of the currently authenticated user.
    Useful for the frontend to populate the nav bar / settings page.
    No DB call needed — user is already loaded by get_current_user dep.
    """
    return UserOut.model_validate(current_user)


# ─────────────────────────────────────────
# User management  (clinic_admin only)
# ─────────────────────────────────────────

@router.post(
    "/users",
    response_model=UserOut,
    summary="Create a new user (clinic_admin only)",
    status_code=status.HTTP_201_CREATED,
)
def create_user_route(
    body: LoginRequest,
    db: DbSession,
    current_user: AdminUser,
):
    """
    Creates a new clinic user. Only clinic_admin can call this.
    Returns 403 if caller is not admin, 409 if email already exists.
    """
    try:
        user = create_user(db, UserCreate(**body.model_dump()), current_user)
        return UserOut.model_validate(user)
    except AuthError as e:
        _handle_auth_error(e)


@router.post(
    "/users/full",
    response_model=UserOut,
    summary="Create a new user with full details (clinic_admin only)",
    status_code=status.HTTP_201_CREATED,
)
def create_full_user_route(
    body: UserCreate,
    db: DbSession,
    current_user: AdminUser,
):
    """
    Creates a new user with role + phone.
    Use this over /users when you need to set role or phone at creation.
    """
    try:
        user = create_user(db, body, current_user)
        return UserOut.model_validate(user)
    except AuthError as e:
        _handle_auth_error(e)


# ─────────────────────────────────────────
# Internal helper
# ─────────────────────────────────────────

def _get_sub_from_token(access_token: str) -> str:
    """Pull user_id from access token without a full dependency call."""
    from app.core.security import decode_token, extract_user_id
    return extract_user_id(decode_token(access_token))
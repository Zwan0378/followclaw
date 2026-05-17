"""
Doctor (staff) routes — /auth/*

URLs unchanged from before the refactor — frontend doesn't change.
"""

from fastapi import APIRouter, HTTPException, status

from app.core.deps import DbSession, AnyUser, AdminUser
from app.doctor.schemas import (
    LoginRequest,
    RefreshRequest,
    RegisterRequest,
    ForgotPasswordRequest,
    TokenResponse,
    UserCreate,
    UserOut,
    UserWithToken,
)
from app.doctor.services import (
    login,
    refresh_tokens,
    create_user,
    get_me,
    register_with_invite,
    forgot_password,
    AuthError,
)


router = APIRouter(prefix="/auth", tags=["Auth"])


# ─────────────────────────────────────────
# Helper
# ─────────────────────────────────────────

def _handle_auth_error(e: AuthError) -> None:
    """Convert domain AuthError → HTTP response."""
    raise HTTPException(status_code=e.status_code, detail=e.message)


# ─────────────────────────────────────────
# Public routes  (no auth required)
# ─────────────────────────────────────────

@router.post(
    "/register",
    response_model=UserWithToken,
    summary="Register a new user with an invite code",
    status_code=status.HTTP_201_CREATED,
)
def register_route(body: RegisterRequest, db: DbSession):
    """
    Validates the invite code, creates the user with the roles defined on the
    invitation, and returns a full profile + token pair so the user is
    immediately logged in after registration.
    """
    try:
        user = register_with_invite(db, body.full_name, body.email, body.password, body.invite_code)
        tokens = login(db, body.email, body.password)
        return UserWithToken(user=UserOut.model_validate(user), tokens=tokens)
    except AuthError as e:
        _handle_auth_error(e)


@router.post(
    "/forgot-password",
    summary="Request a password reset link",
    status_code=status.HTTP_200_OK,
)
def forgot_password_route(body: ForgotPasswordRequest, db: DbSession):
    """
    Sends a password-reset link to the given email address.
    Always returns 200 — the response never reveals whether the address exists.
    """
    forgot_password(db, body.email)
    return {"message": "If that email is registered, a reset link has been sent."}


@router.post(
    "/login",
    response_model=UserWithToken,
    summary="Login with email + password",
    status_code=status.HTTP_200_OK,
)
def login_route(body: LoginRequest, db: DbSession):
    """
    Authenticates a user and returns full profile + access/refresh tokens.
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

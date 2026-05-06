from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp
from jose import JWTError

from app.core.security import decode_token, ACCESS_TOKEN_TYPE


# ─────────────────────────────────────────
# Routes that skip token validation
# ─────────────────────────────────────────

# Exact path matches — no token needed
PUBLIC_PATHS: set[str] = {
    "/",
    "/health",
    "/auth/login",
    "/auth/refresh",
    "/docs",
    "/redoc",
    "/openapi.json",
}

# Prefix matches — any path starting with these is public
PUBLIC_PREFIXES: tuple[str, ...] = (
    "/docs",
    "/redoc",
    "/openapi",
    "/static",
)


def _is_public(path: str) -> bool:
    """
    Returns True if the route should skip auth middleware.
    Checked before any token extraction — keeps public routes fast.
    """
    if path in PUBLIC_PATHS:
        return True
    return any(path.startswith(prefix) for prefix in PUBLIC_PREFIXES)


# ─────────────────────────────────────────
# Middleware
# ─────────────────────────────────────────

class AuthMiddleware(BaseHTTPMiddleware):
    """
    Request-level JWT guard.

    Responsibilities:
      1. Skip public routes entirely.
      2. Reject requests with no Authorization header on protected routes.
      3. Reject requests with an invalid / expired token.
      4. Inject decoded token claims into request.state so route handlers
         and dependencies can read them without re-decoding.

    What this does NOT do:
      - DB lookups (that's get_current_user in deps.py).
      - Role enforcement (that's _require_role in deps.py).
      - Business logic of any kind.

    Keeping middleware thin means it stays fast — it runs on every
    single request so every millisecond counts.
    """

    def __init__(self, app: ASGIApp):
        super().__init__(app)

    async def dispatch(self, request: Request, call_next) -> Response:
        path = request.url.path

        # ── Step 1: pass public routes straight through ──
        if _is_public(path):
            return await call_next(request)

        # ── Step 2: extract Authorization header ──
        auth_header = request.headers.get("Authorization")
        if not auth_header:
            return self._unauthorized(
                "Authorization header missing. "
                "Send: Authorization: Bearer <token>"
            )

        parts = auth_header.split()
        if len(parts) != 2 or parts[0].lower() != "bearer":
            return self._unauthorized(
                "Malformed Authorization header. "
                "Expected format: Bearer <token>"
            )

        token = parts[1]

        # ── Step 3: decode and validate token ──
        try:
            payload = decode_token(token)
        except JWTError as e:
            return self._unauthorized(f"Token invalid or expired: {e}")

        # ── Step 4: confirm it is an access token ──
        if payload.get("type") != ACCESS_TOKEN_TYPE:
            return self._unauthorized(
                "Wrong token type. Use your access token, not refresh token."
            )

        # ── Step 5: stamp decoded claims onto request.state ──
        # Downstream deps (get_current_user) can read these directly.
        # Avoids re-decoding the token for every dependency in the chain.
        request.state.user_id = payload.get("sub")
        request.state.role    = payload.get("role")
        request.state.token   = token
        request.state.payload = payload

        # ── Step 6: pass to the next handler ──
        return await call_next(request)

    # ─────────────────────────────────────────
    # Response helpers
    # ─────────────────────────────────────────

    @staticmethod
    def _unauthorized(detail: str) -> JSONResponse:
        return JSONResponse(
            status_code=401,
            content={"detail": detail},
            headers={"WWW-Authenticate": "Bearer"},
        )
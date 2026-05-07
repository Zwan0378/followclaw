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
    "/ws",          # ← WebSocket endpoints don't go through HTTP middleware,
                    #   but listing this here is documentation-as-code: it
                    #   reminds future devs that /ws/* is intentionally open.
)


def _is_public(path: str) -> bool:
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
    """

    def __init__(self, app: ASGIApp):
        super().__init__(app)

    async def dispatch(self, request: Request, call_next) -> Response:
        path = request.url.path

        if _is_public(path):
            return await call_next(request)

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

        try:
            payload = decode_token(token)
        except JWTError as e:
            return self._unauthorized(f"Token invalid or expired: {e}")

        if payload.get("type") != ACCESS_TOKEN_TYPE:
            return self._unauthorized(
                "Wrong token type. Use your access token, not refresh token."
            )

        request.state.user_id = payload.get("sub")
        request.state.role    = payload.get("role")
        request.state.token   = token
        request.state.payload = payload

        return await call_next(request)

    @staticmethod
    def _unauthorized(detail: str) -> JSONResponse:
        return JSONResponse(
            status_code=401,
            content={"detail": detail},
            headers={"WWW-Authenticate": "Bearer"},
        )

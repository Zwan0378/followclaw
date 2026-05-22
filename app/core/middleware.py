
from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp, Receive, Scope, Send
from jose import JWTError

from app.core.security import decode_token, ACCESS_TOKEN_TYPE


# ─────────────────────────────────────────
# Routes that skip token validation
# ─────────────────────────────────────────

PUBLIC_PATHS: set[str] = {
    "/",
    "/health",
    "/auth/login",
    "/auth/refresh",
    "/auth/register",
    "/auth/forgot-password",
    "/docs",
    "/redoc",
    "/openapi.json",
}

PUBLIC_PREFIXES: tuple[str, ...] = (
    "/docs",
    "/redoc",
    "/openapi",
    "/static",
    "/ws",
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
    JWT guard.
      1. Skip CORS preflight (OPTIONS).
      2. Skip public routes.
      3. Reject missing/invalid Bearer tokens.
      4. Stamp decoded claims onto request.state.
    """

    def __init__(self, app: ASGIApp):
        super().__init__(app)

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        # CRITICAL: Starlette's BaseHTTPMiddleware breaks WebSocket handshakes
        # if it is allowed to process them. WebSocket (and lifespan) traffic
        # must bypass the HTTP dispatch path entirely and go straight to the
        # inner app. Only HTTP requests get JWT-checked in dispatch().
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        await super().__call__(scope, receive, send)

    async def dispatch(self, request: Request, call_next) -> Response:
        path = request.url.path

        # OPTIONS preflight is handled by CORSMiddleware lower in the stack
        if request.method == "OPTIONS":
            return await call_next(request)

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

        # Stamp claims onto request.state — downstream deps read these
        request.state.user_id = payload.get("sub")
        # roles is a list[str] — empty list means user has no privileges
        roles_raw = payload.get("roles", [])
        request.state.roles = roles_raw if isinstance(roles_raw, list) else []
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
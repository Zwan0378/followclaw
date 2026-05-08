"""
Global custom exceptions and FastAPI exception handlers.

Domain exceptions raised by services should NOT inherit from
HTTPException — that would couple the service layer to FastAPI.
Instead, services raise these clean Python exceptions; route handlers
catch them and convert to HTTP responses.

Each feature module's services.py can define more specific subclasses
(e.g. AuthError extends AppError).
"""

from fastapi import Request, FastAPI
from fastapi.responses import JSONResponse


# ─────────────────────────────────────────
# Base exceptions
# ─────────────────────────────────────────

class AppError(Exception):
    """
    Base class for all domain-level exceptions.
    Carries an HTTP status code so route handlers know how to respond.
    """
    def __init__(self, message: str, status_code: int = 400):
        self.message = message
        self.status_code = status_code
        super().__init__(message)


class NotFoundError(AppError):
    """Resource lookup failed — return 404."""
    def __init__(self, message: str = "Resource not found"):
        super().__init__(message, status_code=404)


class PermissionError(AppError):
    """Authenticated but lacks required role/scope — return 403."""
    def __init__(self, message: str = "Permission denied"):
        super().__init__(message, status_code=403)


class ValidationError(AppError):
    """Business validation failed (not Pydantic-level) — return 422."""
    def __init__(self, message: str):
        super().__init__(message, status_code=422)


# ─────────────────────────────────────────
# FastAPI exception handler
# ─────────────────────────────────────────

async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
    """
    Converts any AppError raised inside a route handler into a clean
    JSON response. Hooked up via register_exception_handlers().
    """
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.message},
    )


def register_exception_handlers(app: FastAPI) -> None:
    """
    Call from main.py's create_app() to install the handler.
    Currently optional — feature modules still catch their own exceptions.
    Useful when we want a single global fallback.
    """
    app.add_exception_handler(AppError, app_error_handler)

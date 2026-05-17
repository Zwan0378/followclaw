"""
FastAPI app factory.

Mounts middleware, exception handlers, and each feature module's
router directly. No central app/api/router.py — each module owns
its routes.
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.database import verify_database_connection, create_all_tables
from app.core.logging import configure_logging
from app.core.middleware import AuthMiddleware
from app.core.exceptions import register_exception_handlers

# Feature module routers
from app.doctor.routes     import router as doctor_router
from app.patient.routes    import router as patient_router
from app.message.routes    import router as message_router, ws_router as message_ws_router
from app.invitation.routes import router as invitation_router
from app.admin.routes      import router as admin_router


# ─────────────────────────────────────────
# Lifespan — startup + shutdown hooks
# ─────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    # ── Startup ──
    configure_logging()

    print(f"\n{'='*40}")
    print(f"  {settings.APP_NAME}  [{settings.APP_ENV}]")
    print(f"{'='*40}")

    # 1. Confirm DB is reachable
    verify_database_connection()

    # 2. Create tables (local only — prod uses Alembic)
    if settings.APP_ENV == "local":
        create_all_tables()

    # 3. Seed demo admin (local only)
    if settings.APP_ENV == "local":
        from app.core.database import SessionLocal
        from app.doctor.services import seed_admin_user
        db = SessionLocal()
        try:
            seed_admin_user(db)
        finally:
            db.close()

    print(f"\n[App] Ready — http://localhost:8000")
    print(f"[App] Swagger  → http://localhost:8000/docs\n")

    yield  # server is running

    # ── Shutdown ──
    print("\n[App] Shutting down...")


# ─────────────────────────────────────────
# App factory
# ─────────────────────────────────────────

def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.APP_NAME,
        version="0.1.0",
        description="Patient follow-up management system",
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    # ── CORS ──
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # ── Auth middleware ──
    # Added after CORS — middleware executes bottom-up in Starlette,
    # so CORS headers are set before auth rejects a request.
    app.add_middleware(AuthMiddleware)

    # ── Exception handlers ──
    register_exception_handlers(app)

    # ── Feature routers ──
    # Each feature module owns its own router. We mount them here, in
    # main.py, instead of going through a central api/router.py file.
    app.include_router(doctor_router)
    app.include_router(patient_router)
    app.include_router(message_router)
    app.include_router(message_ws_router)   # WebSocket /ws/doctor
    app.include_router(invitation_router)
    app.include_router(admin_router)

    # ── Health check ──
    @app.get("/health", tags=["Health"], include_in_schema=False)
    def health():
        return {"status": "ok", "app": settings.APP_NAME}

    @app.get("/", tags=["Health"], include_in_schema=False)
    def root():
        return {"message": f"Welcome to {settings.APP_NAME} API"}

    return app


app = create_app()

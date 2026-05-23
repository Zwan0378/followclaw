from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.core.config import settings
from app.core.database import verify_database_connection, create_all_tables
from app.core.logging import configure_logging
from app.core.middleware import AuthMiddleware
from app.core.exceptions import register_exception_handlers

from app.doctor.routes     import router as doctor_router
from app.patient.routes    import router as patient_router
from app.message.routes    import router as message_router, ws_router, inbound_router
from app.invitation.routes import router as invitation_router
from app.admin.routes      import router as admin_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_logging()

    print(f"\n{'='*40}")
    print(f"  {settings.APP_NAME}  [{settings.APP_ENV}]")
    print(f"{'='*40}")

    verify_database_connection()
    create_all_tables()

    # Seed demo user on every startup — idempotent, safe in all envs
    from app.core.database import SessionLocal
    from app.doctor.services import seed_admin_user
    db = SessionLocal()
    try:
        seed_admin_user(db)
    finally:
        db.close()

    print(f"\n[App] Ready — Chatbot: {settings.CHATBOT_SERVICE_URL}")
    print(f"[App] Messaging: {settings.MESSAGING_SERVICE_URL}\n")

    yield
    print("\n[App] Shutting down...")


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.APP_NAME,
        version="0.1.0",
        description="FollowClaw — Hospital patient follow-up platform",
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.add_middleware(AuthMiddleware)
    register_exception_handlers(app)

    app.include_router(doctor_router)
    app.include_router(patient_router)
    app.include_router(message_router)
    app.include_router(inbound_router)
    app.include_router(ws_router)
    app.include_router(invitation_router)
    app.include_router(admin_router)

    @app.get("/health", tags=["Health"], include_in_schema=False)
    def health():
        return {"status": "ok", "app": settings.APP_NAME}

    @app.get("/", tags=["Health"], include_in_schema=False)
    def root():
        return {"message": f"Welcome to {settings.APP_NAME} API"}

    return app


app = create_app()

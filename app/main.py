"""
FollowClaw — Telegram Messaging Microservice
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.routes.telegram import router as telegram_router
from app.routes.outbound import router as outbound_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    print(f"\n[Messaging] Telegram messaging service starting")
    print(f"[Messaging] Webhook URL: {settings.TELEGRAM_WEBHOOK_URL}")
    yield
    print("[Messaging] Shutting down...")


def create_app() -> FastAPI:
    app = FastAPI(
        title="FollowClaw Messaging Service",
        version="0.1.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(telegram_router)
    app.include_router(outbound_router)

    @app.get("/health", include_in_schema=False)
    def health():
        return {"status": "ok", "service": "messaging"}

    return app


app = create_app()

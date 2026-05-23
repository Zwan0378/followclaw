"""
FollowClaw — MedGemma Chatbot Microservice
==========================================
Loads google/medgemma-4b-it in 4-bit quantization on startup.
Exposes a single /chat endpoint called by the backend.
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.model import load_model
from app.routes.chat import router as chat_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Model loading happens here — blocks until weights are on GPU
    # On first run this downloads ~8GB from HuggingFace
    load_model()
    yield
    print("[Chatbot] Shutting down...")


def create_app() -> FastAPI:
    app = FastAPI(
        title="FollowClaw Chatbot Service",
        version="0.1.0",
        description="MedGemma 4B inference microservice",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(chat_router)

    @app.get("/health", include_in_schema=False)
    def health():
        return {"status": "ok", "service": "chatbot"}

    return app


app = create_app()

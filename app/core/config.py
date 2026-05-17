from pydantic_settings import BaseSettings
from pydantic import AnyUrl, field_validator
from typing import List

import dotenv
import os

dotenv.load_dotenv()

class Settings(BaseSettings):
    # App
    APP_NAME: str = "Followclaw"
    APP_ENV: str = "local"
    SECRET_KEY: str = os.getenv("SECRET_KEY", "fallback-dev-key")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Database
    DATABASE_URL: str = os.getenv("DATABASE_URL", "")

    # License
    LICENSE_KEY: str = "DEMO-KEY-2024"
    LICENSE_SERVER_URL: str = "http://localhost:8001"

    # CORS — stored as a comma-separated string in .env, parsed into a list
    ALLOWED_ORIGINS: str = "http://localhost:3000"

    # ─────────────────────────────────────────
    # AI service — Anthropic Claude
    # ─────────────────────────────────────────
    # Get a key at: https://console.anthropic.com
    ANTHROPIC_API_KEY: str = ""

    # Default model — Sonnet is plenty for triage classification.
    ANTHROPIC_MODEL_REPLY: str  = "claude-sonnet-4-5"
    ANTHROPIC_MODEL_RISK:  str  = "claude-sonnet-4-5"

    # ─────────────────────────────────────────
    # Telegram bot — get token from @BotFather
    # ─────────────────────────────────────────
    TELEGRAM_BOT_TOKEN: str = ""

    @property
    def allowed_origins_list(self) -> List[str]:
        return [o.strip() for o in self.ALLOWED_ORIGINS.split(",")]

    class Config:
        env_file = ".env"
        case_sensitive = True


# Single instance imported everywhere — never instantiate Settings() again
settings = Settings()

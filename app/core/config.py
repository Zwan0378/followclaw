from pydantic_settings import BaseSettings
from typing import List
import os


class Settings(BaseSettings):
    # App
    APP_NAME: str = "Followclaw"
    APP_ENV: str = "local"
    SECRET_KEY: str = os.getenv("SECRET_KEY", "fallback-dev-key")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Database
    DATABASE_URL: str = ""

    # CORS
    ALLOWED_ORIGINS: str = "http://localhost:3000"

    # Microservice URLs
    CHATBOT_SERVICE_URL: str = "http://chatbot:8002"
    MESSAGING_SERVICE_URL: str = "http://messaging:8001"

    @property
    def allowed_origins_list(self) -> List[str]:
        return [o.strip() for o in self.ALLOWED_ORIGINS.split(",")]

    class Config:
        env_file = ".env"
        case_sensitive = True
        extra = "ignore"          # silently ignore any extra env vars (e.g. ANTHROPIC_*, TELEGRAM_*)


settings = Settings()

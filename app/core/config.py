from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    TELEGRAM_BOT_TOKEN: str = ""
    TELEGRAM_WEBHOOK_URL: str = ""
    DATABASE_URL: str = ""
    SECRET_KEY: str = ""
    BACKEND_URL: str = "http://backend:8000"

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()

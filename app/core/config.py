from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    MODEL_NAME: str = "google/medgemma-4b-it"
    MODEL_DEVICE: str = "cuda"
    HF_TOKEN: str = ""
    DATABASE_URL: str = ""
    SECRET_KEY: str = ""

    MAX_NEW_TOKENS: int = 512
    # Greedy decoding — most stable with 4-bit quantization
    DO_SAMPLE: bool = False
    TEMPERATURE: float = 1.0   # unused when do_sample=False, kept for reference

    class Config:
        env_file = ".env"
        case_sensitive = True
        extra = "ignore"


settings = Settings()

from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")

    database_url: str = "postgresql://postgres:postgres@localhost:5432/twiggy_genie"
    cors_origins: str = "http://localhost:5173"
    groq_api_key: str = ""
    order_speed: float = 3  # simulated minutes per real minute
    groq_model: str = "openai/gpt-oss-120b"
    groq_fallback_model: str = "openai/gpt-oss-20b"

    @field_validator("database_url")
    @classmethod
    def use_psycopg(cls, url: str) -> str:
        # Neon and others give postgresql://; SQLAlchemy needs the driver name.
        return url.replace("postgresql://", "postgresql+pg8000://", 1)


settings = Settings()

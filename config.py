# app/config.py
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional
import logging

logger = logging.getLogger(__name__)


class Settings(BaseSettings):
    """
    Application configuration loaded from environment variables (or .env file).
    Use pydantic-settings for safe validation and convenient overrides in tests.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
    )

    # App
    APP_ENV: str = "development"
    APP_HOST: str = "0.0.0.0"
    APP_PORT: int = 8000
    DEBUG: bool = True
    SECRET_KEY: str

    # Postgres (asyncpg)
    POSTGRES_USER: str = "postgres"
    POSTGRES_PASSWORD: str = "postgres"
    POSTGRES_DB: str = "ai_agent"
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432

    # Redis / Celery
    REDIS_URL: str = "redis://localhost:6379/0"

    # Vector & model
    VECTOR_DB: str = "faiss"
    VECTOR_PATH: str = "./data/faiss_index"

    # API keys (optional)
    OPENAI_API_KEY: Optional[str] = None
    HF_TOKEN: Optional[str] = None

    # Observability
    LOG_LEVEL: str = "INFO"

    def pg_dsn(self) -> str:
        """
        Return an asyncpg-compatible DSN suitable for SQLAlchemy async engine.
        Format: postgresql+asyncpg://user:pass@host:port/dbname
        """
        return (
            f"postgresql+asyncpg://{self.POSTGRES_USER}:"
            f"{self.POSTGRES_PASSWORD}@{self.POSTGRES_HOST}:"
            f"{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )


@lru_cache()
def get_settings() -> Settings:
    s = Settings()
    logging.basicConfig(level=getattr(logging, s.LOG_LEVEL.upper(), "INFO"))
    logger.info("Settings loaded: env=%s, host=%s:%s", s.APP_ENV, s.APP_HOST, s.APP_PORT)
    return s


settings = get_settings()

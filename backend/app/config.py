import logging
from functools import lru_cache
from pathlib import Path
from typing import List, Optional

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "LOTLINE"
    APP_ENV: str = "development"
    LOG_LEVEL: str = "INFO"
    FRONTEND_URL: str = "http://localhost:5173"
    BACKEND_URL: str = "http://localhost:8000"

    # Security & JWT
    JWT_SECRET: str = "lotline-dev-secret-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 480

    # Database
    DATABASE_URL: str = "postgresql+psycopg://postgres:postgres@localhost:5432/lotline"

    # Groq AI
    GROQ_API_KEY: str = ""
    GROQ_MODEL: str = "openai/gpt-oss-120b"
    GROQ_TIMEOUT_SECONDS: int = 45

    # Hindsight Cloud / Memory
    HINDSIGHT_API_URL: str = "https://api.hindsight.vectorize.io"
    HINDSIGHT_API_KEY: str = ""
    HINDSIGHT_BANK_ID: str = "lotline-food-safety"

    # File Uploads & Demo Controls
    UPLOAD_DIR: str = "./uploads"
    MAX_UPLOAD_SIZE_MB: int = 15
    DEMO_MODE_ENABLED: Optional[bool] = None
    DEMO_USER_PASSWORD: str = "LotlineDemo2026!"

    @property
    def effective_demo_mode(self) -> bool:
        if self.DEMO_MODE_ENABLED is not None:
            return self.DEMO_MODE_ENABLED
        return self.APP_ENV != "production"

    @field_validator("DATABASE_URL")
    @classmethod
    def normalize_database_url(cls, v: str) -> str:
        if v.startswith("postgres://"):
            return "postgresql+psycopg://" + v[len("postgres://"):]
        if v.startswith("postgresql://"):
            return "postgresql+psycopg://" + v[len("postgresql://"):]
        return v

    @field_validator("LOG_LEVEL")
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        return v.upper()

    @property
    def cors_origins(self) -> List[str]:
        origins = [self.FRONTEND_URL.rstrip("/")]
        if self.APP_ENV == "development":
            for dev_origin in ("http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:3000"):
                if dev_origin not in origins:
                    origins.append(dev_origin)
        return origins

    @property
    def upload_path(self) -> Path:
        path = Path(self.UPLOAD_DIR)
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def max_upload_bytes(self) -> int:
        return self.MAX_UPLOAD_SIZE_MB * 1024 * 1024

    def startup_diagnostics(self) -> dict:
        """Return non-secret configuration diagnostics for startup logging and health checks."""
        warnings = []
        if self.APP_ENV == "production" and self.JWT_SECRET == "lotline-dev-secret-change-in-production":
            warnings.append("JWT_SECRET is using the insecure development default.")
        if not self.GROQ_API_KEY:
            warnings.append("GROQ_API_KEY is not set; LLM reasoning will operate in deterministic fallback mode.")
        if not self.HINDSIGHT_API_KEY:
            warnings.append("HINDSIGHT_API_KEY is not set; Hindsight Cloud operations will report unavailable unless configured.")
        return {
            "app_env": self.APP_ENV,
            "database_configured": bool(self.DATABASE_URL),
            "groq_configured": bool(self.GROQ_API_KEY),
            "groq_model": self.GROQ_MODEL,
            "hindsight_configured": bool(self.HINDSIGHT_API_KEY),
            "hindsight_api_url": self.HINDSIGHT_API_URL,
            "hindsight_bank_id": self.HINDSIGHT_BANK_ID,
            "warnings": warnings,
        }


@lru_cache
def get_settings() -> Settings:
    return Settings()


def configure_logging() -> logging.Logger:
    settings = get_settings()
    logging.basicConfig(
        level=getattr(logging, settings.LOG_LEVEL, logging.INFO),
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )
    return logging.getLogger("lotline")

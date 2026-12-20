from __future__ import annotations

from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "Observatório Geral dos Municípios Brasileiros - API"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    API_PREFIX: str = "/api/v1"

    DATABASE_URL: str = "sqlite+aiosqlite:///./ogmb_dev.db"
    REDIS_URL: str = "redis://localhost:6379/0"

    MINIO_ENDPOINT: str = "localhost:9000"
    MINIO_ROOT_USER: str = "ogmb_minio_root"
    MINIO_ROOT_PASSWORD: str = "ogmb_minio_password"
    MINIO_BUCKET: str = "ogmb-documents"
    MINIO_SECURE: bool = False

    CORS_ORIGINS: str = "http://localhost:4200,http://127.0.0.1:4200"
    AUTO_CREATE_TABLES: bool = True

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def _coerce_cors(cls, v: object) -> str:
        if isinstance(v, list):
            return ",".join(str(item) for item in v)
        return str(v)

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

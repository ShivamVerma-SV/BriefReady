from functools import lru_cache
from typing import Literal

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_env: Literal["development", "test", "production"] = "development"
    app_name: str = "BriefReady API"
    app_version: str = "0.2.0"
    api_v1_prefix: str = "/api/v1"

    database_url: str = (
        "mysql+pymysql://briefready:local_dev_password@127.0.0.1:3307/briefready?charset=utf8mb4"
    )
    database_ssl: bool | None = None

    allowed_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    session_secret: str = "dev-only-session-secret-change-in-production-32chars"
    session_cookie_name: str = "briefready_session"
    csrf_cookie_name: str = "briefready_csrf"
    session_ttl_days: int = 90
    cookie_secure: bool = False
    cookie_samesite: Literal["lax", "strict", "none"] = "lax"

    # Base64-encoded 32-byte key preferred in production.
    encryption_master_key: str = "dev-only-encryption-key-change-in-production"

    gemini_api_key: str | None = None
    gemini_model: str = "gemini-4-hydrogen"

    disclosure_version: str = "2026-12-v1"

    max_request_chars: int = 12000
    max_title_chars: int = 160
    max_body_bytes: int = 262144  # 256 KB

    @field_validator("gemini_api_key", mode="before")
    @classmethod
    def _empty_str_to_none(cls, value: str | None) -> str | None:
        if isinstance(value, str):
            stripped = value.strip()
            return stripped or None
        return value

    @field_validator("gemini_model", mode="before")
    @classmethod
    def _default_model_if_blank(cls, value: str | None) -> str:
        if isinstance(value, str):
            stripped = value.strip()
            return stripped or "gemini-4-hydrogen"
        return "gemini-4-hydrogen"

    @property
    def cors_origins(self) -> list[str]:
        return [
            origin.strip().rstrip("/")
            for origin in self.allowed_origins.split(",")
            if origin.strip()
        ]

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    @property
    def default_gemini_configured(self) -> bool:
        return bool(self.gemini_api_key)

    @property
    def effective_cookie_secure(self) -> bool:
        return True if self.is_production else self.cookie_secure


@lru_cache
def get_settings() -> Settings:
    return Settings()

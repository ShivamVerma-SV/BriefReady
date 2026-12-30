from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator


class ApiKeyInput(BaseModel):
    api_key: str = Field(..., min_length=10, max_length=256)

    @field_validator("api_key")
    @classmethod
    def _clean_key(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 10:
            raise ValueError("API key appears too short.")
        if any(ch.isspace() for ch in cleaned):
            raise ValueError("API key must not contain whitespace.")
        return cleaned


class ApiKeyStatusResponse(BaseModel):
    source: Literal["custom", "default", "none"]
    configured: bool
    has_custom_key: bool
    has_default_key: bool
    custom_key_hint: str | None = None
    custom_key_updated_at: datetime | None = None
    model: str


class ApiKeyValidationResponse(BaseModel):
    valid: bool
    message: str
    error_code: str | None = None

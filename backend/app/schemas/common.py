from typing import Any

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str
    service: str
    version: str
    database: str | None = None
    default_gemini_configured: bool | None = None


class ErrorDetail(BaseModel):
    code: str
    message: str
    details: dict[str, Any] = Field(default_factory=dict)


class ErrorResponse(BaseModel):
    error: ErrorDetail


class SessionInfoResponse(BaseModel):
    session_active: bool
    expires_at: str
    csrf_token: str
    retention_policy_days: int
    consent_acknowledged: bool
    disclosure_version: str
    api_key_source: str
    gemini_model: str

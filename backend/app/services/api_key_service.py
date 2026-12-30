from typing import Literal

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.security import EncryptionService, derive_key_hint
from app.repositories.api_key_repo import ApiKeyRepository
from app.schemas.settings import ApiKeyStatusResponse, ApiKeyValidationResponse
from app.services.gemini_service import GeminiService


class ApiKeyService:
    """Handles encrypted storage, resolution precedence, and validation of session API keys."""

    def __init__(
        self,
        db: Session,
        settings: Settings,
        gemini_service: GeminiService | None = None,
    ) -> None:
        self.repo = ApiKeyRepository(db)
        self.settings = settings
        self.encryption = EncryptionService(settings.encryption_master_key)
        self.gemini = gemini_service or GeminiService(model=settings.gemini_model)

    def get_status(self, session_id: str) -> ApiKeyStatusResponse:
        record = self.repo.get_by_session(session_id)
        has_custom = record is not None
        has_default = self.settings.default_gemini_configured

        source: Literal["custom", "default", "none"]
        if has_custom:
            source = "custom"
        elif has_default:
            source = "default"
        else:
            source = "none"

        return ApiKeyStatusResponse(
            source=source,
            configured=(source != "none"),
            has_custom_key=has_custom,
            has_default_key=has_default,
            custom_key_hint=record.key_hint if record else None,
            custom_key_updated_at=record.updated_at if record else None,
            model=self.settings.gemini_model,
        )

    def resolve_active_key(self, session_id: str) -> tuple[str | None, Literal["custom", "default", "none"]]:
        """Custom session key always takes precedence over the default environment key."""
        record = self.repo.get_by_session(session_id)
        if record is not None:
            decrypted = self.encryption.decrypt(
                record.encrypted_key,
                record.encryption_metadata,
                aad=session_id,
            )
            return decrypted, "custom"

        if self.settings.gemini_api_key:
            return self.settings.gemini_api_key, "default"

        return None, "none"

    def save_key(self, session_id: str, raw_key: str) -> ApiKeyStatusResponse:
        cleaned = raw_key.strip()
        encrypted = self.encryption.encrypt(cleaned, aad=session_id)
        hint = derive_key_hint(cleaned)
        self.repo.upsert(
            session_id=session_id,
            encrypted_key=encrypted.ciphertext_b64,
            encryption_metadata=encrypted.metadata,
            key_hint=hint,
        )
        return self.get_status(session_id)

    def remove_key(self, session_id: str) -> ApiKeyStatusResponse:
        self.repo.delete_by_session(session_id)
        return self.get_status(session_id)

    def validate_key(self, raw_key: str) -> ApiKeyValidationResponse:
        valid, message, error_code = self.gemini.validate_api_key(raw_key.strip())
        return ApiKeyValidationResponse(valid=valid, message=message, error_code=error_code)

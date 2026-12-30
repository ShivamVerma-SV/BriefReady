from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_gemini_service, get_or_create_session
from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.schemas.common import SessionInfoResponse
from app.services.api_key_service import ApiKeyService
from app.services.consent_service import ConsentService
from app.services.gemini_service import GeminiService
from app.services.session_service import ResolvedSession

router = APIRouter(prefix="/session", tags=["session"])


@router.get("", response_model=SessionInfoResponse)
def get_session_info(
    resolved: ResolvedSession = Depends(get_or_create_session),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    gemini: GeminiService = Depends(get_gemini_service),
) -> SessionInfoResponse:
    session_id = resolved.user_session.id
    consent = ConsentService(db, settings).get_status(session_id)
    api_key_status = ApiKeyService(db, settings, gemini_service=gemini).get_status(session_id)
    return SessionInfoResponse(
        session_active=True,
        expires_at=resolved.user_session.expires_at.isoformat(),
        csrf_token=resolved.csrf_token,
        retention_policy_days=settings.session_ttl_days,
        consent_acknowledged=consent.acknowledged,
        disclosure_version=settings.disclosure_version,
        api_key_source=api_key_status.source,
        gemini_model=settings.gemini_model,
    )

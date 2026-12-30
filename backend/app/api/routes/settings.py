from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_gemini_service, get_or_create_session, require_csrf
from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.schemas.settings import ApiKeyInput, ApiKeyStatusResponse, ApiKeyValidationResponse
from app.services.api_key_service import ApiKeyService
from app.services.gemini_service import GeminiService
from app.services.session_service import ResolvedSession

router = APIRouter(prefix="/settings/api-key", tags=["settings"])


@router.get("", response_model=ApiKeyStatusResponse)
def get_api_key_status(
    resolved: ResolvedSession = Depends(get_or_create_session),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    gemini: GeminiService = Depends(get_gemini_service),
) -> ApiKeyStatusResponse:
    return ApiKeyService(db, settings, gemini_service=gemini).get_status(resolved.user_session.id)


@router.post(
    "/validate",
    response_model=ApiKeyValidationResponse,
    dependencies=[Depends(require_csrf)],
)
def validate_api_key(
    payload: ApiKeyInput,
    _resolved: ResolvedSession = Depends(get_or_create_session),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    gemini: GeminiService = Depends(get_gemini_service),
) -> ApiKeyValidationResponse:
    return ApiKeyService(db, settings, gemini_service=gemini).validate_key(payload.api_key)


@router.put(
    "",
    response_model=ApiKeyStatusResponse,
    dependencies=[Depends(require_csrf)],
)
def save_api_key(
    payload: ApiKeyInput,
    resolved: ResolvedSession = Depends(get_or_create_session),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    gemini: GeminiService = Depends(get_gemini_service),
) -> ApiKeyStatusResponse:
    return ApiKeyService(db, settings, gemini_service=gemini).save_key(
        resolved.user_session.id, payload.api_key
    )


@router.delete(
    "",
    response_model=ApiKeyStatusResponse,
    dependencies=[Depends(require_csrf)],
)
def remove_api_key(
    resolved: ResolvedSession = Depends(get_or_create_session),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    gemini: GeminiService = Depends(get_gemini_service),
) -> ApiKeyStatusResponse:
    return ApiKeyService(db, settings, gemini_service=gemini).remove_key(resolved.user_session.id)

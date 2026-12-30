from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_gemini_service, get_or_create_session, require_csrf
from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.errors import ValidationAppError
from app.schemas.analysis import AnalyzeRequest, AnalyzeResponse
from app.services.analysis_service import AnalysisService
from app.services.demo_service import SAMPLE_PROJECT_REQUEST
from app.services.gemini_service import GeminiService
from app.services.session_service import ResolvedSession

router = APIRouter(prefix="/analyze", tags=["analysis"])


@router.post("", response_model=AnalyzeResponse, dependencies=[Depends(require_csrf)])
def analyze_project(
    payload: AnalyzeRequest,
    resolved: ResolvedSession = Depends(get_or_create_session),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    gemini: GeminiService = Depends(get_gemini_service),
) -> AnalyzeResponse:
    if len(payload.project_request) > settings.max_request_chars:
        raise ValidationAppError(
            message=f"Project request exceeds the maximum limit of {settings.max_request_chars} characters.",
            code="request_too_long",
        )
    service = AnalysisService(db, settings, gemini_service=gemini)
    return service.analyze_real(resolved.user_session.id, payload.project_request)


@router.post("/demo", response_model=AnalyzeResponse)
def analyze_demo(
    resolved: ResolvedSession = Depends(get_or_create_session),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    gemini: GeminiService = Depends(get_gemini_service),
) -> AnalyzeResponse:
    service = AnalysisService(db, settings, gemini_service=gemini)
    return service.analyze_demo(resolved.user_session.id)


@router.get("/sample-request")
def get_sample_request() -> dict[str, str]:
    return {"sample_request": SAMPLE_PROJECT_REQUEST}

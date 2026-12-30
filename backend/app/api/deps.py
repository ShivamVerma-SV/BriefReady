from fastapi import Depends, Request, Response
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.errors import CsrfError
from app.core.security import verify_csrf_token
from app.services.gemini_service import GeminiService
from app.services.session_service import ResolvedSession, SessionService


def get_gemini_service(settings: Settings = Depends(get_settings)) -> GeminiService:
    return GeminiService(model=settings.gemini_model)


def get_or_create_session(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ResolvedSession:
    service = SessionService(db, settings)
    return service.resolve_or_create(request, response)


def require_csrf(
    request: Request,
    settings: Settings = Depends(get_settings),
) -> None:
    """Enforce double-submit CSRF protection on state-changing & sensitive endpoints."""
    cookie_token = request.cookies.get(settings.csrf_cookie_name)
    header_token = request.headers.get("X-CSRF-Token")
    if not verify_csrf_token(cookie_token, header_token):
        raise CsrfError()

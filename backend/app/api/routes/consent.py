from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_or_create_session, require_csrf
from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.schemas.consent import ConsentAcknowledgeRequest, ConsentStatusResponse
from app.services.consent_service import ConsentService
from app.services.session_service import ResolvedSession

router = APIRouter(prefix="/consent", tags=["consent"])


@router.get("", response_model=ConsentStatusResponse)
def get_consent_status(
    resolved: ResolvedSession = Depends(get_or_create_session),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ConsentStatusResponse:
    return ConsentService(db, settings).get_status(resolved.user_session.id)


@router.post(
    "/acknowledge",
    response_model=ConsentStatusResponse,
    dependencies=[Depends(require_csrf)],
)
def acknowledge_consent(
    payload: ConsentAcknowledgeRequest,
    resolved: ResolvedSession = Depends(get_or_create_session),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ConsentStatusResponse:
    return ConsentService(db, settings).acknowledge(
        session_id=resolved.user_session.id,
        acknowledged=payload.acknowledged,
        disclosure_version=payload.disclosure_version,
    )

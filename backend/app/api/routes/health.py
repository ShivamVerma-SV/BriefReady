from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.database import check_db_connection, get_db
from app.schemas.common import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health_check(
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> HealthResponse:
    db_ok = check_db_connection(db)
    return HealthResponse(
        status="healthy" if db_ok else "degraded",
        service="briefready-api",
        version=settings.app_version,
        database="connected" if db_ok else "unavailable",
        default_gemini_configured=settings.default_gemini_configured,
    )

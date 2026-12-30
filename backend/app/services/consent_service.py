from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import ValidationAppError
from app.repositories.consent_repo import ConsentRepository
from app.schemas.consent import ConsentStatusResponse, DisclosureLink

DISCLOSURE_LINKS = [
    DisclosureLink(
        label="Gemini API Additional Terms of Service",
        url="https://ai.google.dev/gemini-api/terms",
    ),
    DisclosureLink(
        label="Google Privacy Policy",
        url="https://policies.google.com/privacy",
    ),
    DisclosureLink(
        label="Google APIs Terms of Service",
        url="https://developers.google.com/terms",
    ),
]


class ConsentService:
    """Tracks acknowledgement of the Privacy and AI Disclosure per anonymous session."""

    def __init__(self, db: Session, settings: Settings) -> None:
        self.repo = ConsentRepository(db)
        self.settings = settings

    def get_status(self, session_id: str) -> ConsentStatusResponse:
        version = self.settings.disclosure_version
        record = self.repo.get_for_version(session_id, version)
        return ConsentStatusResponse(
            disclosure_version=version,
            acknowledged=record is not None,
            acknowledged_at=record.acknowledged_at if record else None,
            gemini_model=self.settings.gemini_model,
            links=DISCLOSURE_LINKS,
        )

    def has_acknowledged(self, session_id: str) -> bool:
        return self.repo.get_for_version(session_id, self.settings.disclosure_version) is not None

    def acknowledge(
        self,
        session_id: str,
        acknowledged: bool,
        disclosure_version: str | None = None,
    ) -> ConsentStatusResponse:
        if not acknowledged:
            raise ValidationAppError(
                message="You must check the acknowledgement box before continuing.",
                code="consent_not_checked",
            )
        target_version = self.settings.disclosure_version
        if disclosure_version and disclosure_version != target_version:
            raise ValidationAppError(
                message="The disclosure version has changed. Please review the latest version.",
                code="disclosure_version_mismatch",
            )
        record = self.repo.record(session_id, target_version)
        return ConsentStatusResponse(
            disclosure_version=target_version,
            acknowledged=True,
            acknowledged_at=record.acknowledged_at,
            gemini_model=self.settings.gemini_model,
            links=DISCLOSURE_LINKS,
        )

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import ConsentRequiredError, MissingApiKeyError
from app.schemas.analysis import AnalyzeResponse
from app.services.api_key_service import ApiKeyService
from app.services.consent_service import ConsentService
from app.services.demo_service import DemoService
from app.services.evidence_validator import validate_and_enforce_evidence
from app.services.gemini_service import GeminiService


class AnalysisService:
    """Orchestrates consent checks, key resolution, Gemini calls, and evidence validation."""

    def __init__(
        self,
        db: Session,
        settings: Settings,
        gemini_service: GeminiService | None = None,
    ) -> None:
        self.settings = settings
        self.gemini = gemini_service or GeminiService(model=settings.gemini_model)
        self.api_key_service = ApiKeyService(db, settings, gemini_service=self.gemini)
        self.consent_service = ConsentService(db, settings)
        self.demo_service = DemoService()

    def analyze_real(self, session_id: str, project_request: str) -> AnalyzeResponse:
        # 1. Enforce first-time Privacy & AI disclosure before ANY Gemini call.
        if not self.consent_service.has_acknowledged(session_id):
            raise ConsentRequiredError(self.settings.disclosure_version)

        # 2. Resolve key strictly (custom overrides default; NEVER fall back on custom failure).
        api_key, source = self.api_key_service.resolve_active_key(session_id)
        if not api_key or source == "none":
            raise MissingApiKeyError()

        # 3. Execute Gemini analysis (may raise typed GeminiProviderError).
        raw_analysis = self.gemini.analyze_request(
            project_request=project_request,
            api_key=api_key,
            using_custom_key=(source == "custom"),
        )

        # 4. Enforce deterministic source-quote verification.
        validated, warnings, stats = validate_and_enforce_evidence(raw_analysis, project_request)

        return AnalyzeResponse(
            original_request=project_request,
            analysis=validated,
            is_demo=False,
            label=None,
            provider="Google Gemini API",
            model=self.settings.gemini_model,
            api_key_source=source,
            warnings=warnings,
            evidence_stats=stats,
        )

    def analyze_demo(self, session_id: str) -> AnalyzeResponse:
        # Demo mode NEVER sends data to Gemini and does NOT require consent or a key.
        status = self.api_key_service.get_status(session_id)
        return self.demo_service.analyze_demo(api_key_source=status.source)

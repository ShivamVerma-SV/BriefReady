import json
import logging
import re
from typing import Any

from google import genai
from google.genai import errors as genai_errors
from google.genai import types
from pydantic import ValidationError

from app.core.errors import GeminiProviderError
from app.schemas.analysis import AnalysisResult

logger = logging.getLogger(__name__)

_SYSTEM_INSTRUCTION = """You are BriefReady, a careful software requirements clarification analyst.
Your job is to convert an informal or vague client project request into a structured,
evidence-backed JSON brief.

STRICT RULES:
1. "confirmed": ONLY facts explicitly stated in the original request. Every item MUST include
   an exact verbatim substring copied from the original request in "source_quote".
2. "unclear": aspects that ARE mentioned in the original request but are ambiguous, subjective,
   or open to multiple interpretations (e.g., "modern", "simple", "ASAP", "fast"). Include the
   exact verbatim substring from the original request in "source_quote".
3. "missing": important project decisions NOT addressed in the request (e.g., payments, hosting,
   roles, content ownership, launch date, budget, acceptance criteria). Always set status to
   "To be confirmed".
4. "assumptions": potential implicit assumptions that require human review — NEVER place
   assumptions inside "confirmed".
5. "contradictions": ONLY flag statements that genuinely appear inconsistent with each other
   as neutral human-review prompts. Return an empty array if there are none.
6. "deliverables": concrete deliverables grounded strictly in the request. Do NOT invent
   unrequested features; clearly note unresolved decisions as "to be confirmed".
7. "client_questions": concise, practical, project-specific questions prioritized by scope,
   functionality, or delivery impact. Avoid generic filler unrelated to this request.
8. Never invent requirements, deadlines, budgets, or technical stacks the client did not state.
9. Return strictly valid JSON matching the requested schema. No markdown fences or extra prose.
"""

_JSON_FENCE_RE = re.compile(r"^\s*```(?:json)?\s*|\s*```\s*$", re.IGNORECASE)


def _strip_json_fences(raw_text: str) -> str:
    return _JSON_FENCE_RE.sub("", raw_text.strip()).strip()


def map_gemini_exception(exc: Exception, using_custom_key: bool) -> GeminiProviderError:
    """Translate Google GenAI SDK errors into clear, safe, actionable application errors."""
    status = getattr(exc, "code", None)
    if not isinstance(status, int):
        status = getattr(exc, "status_code", None)
    raw_msg = str(exc).lower()

    settings_hint = (
        "Update your custom API key in Settings or remove it to revert to the server default."
        if using_custom_key
        else "Configure your own Gemini API key in Settings or wait and retry."
    )

    # Check invalid/revoked API key FIRST (some 400/403 responses mention api key).
    if status in (401, 403) or any(
        token in raw_msg
        for token in (
            "api_key_invalid",
            "api key not valid",
            "invalid api key",
            "permission denied",
            "unauthenticated",
            "key expired",
            "key revoked",
        )
    ):
        return GeminiProviderError(
            code="invalid_api_key",
            message=(
                f"The configured Gemini API key appears invalid, expired, or lacks permission. "
                f"{settings_hint}"
            ),
            status_code=401,
            using_custom_key=using_custom_key,
        )

    # Distinguish quota exhaustion from transient rate limiting.
    if status == 429 or "resource_exhausted" in raw_msg or "quota" in raw_msg or "rate" in raw_msg:
        is_quota = any(
            token in raw_msg
            for token in (
                "quota",
                "billing",
                "insufficient",
                "exceeded your current quota",
                "daily limit",
                "free_tier",
            )
        )
        if is_quota:
            return GeminiProviderError(
                code="quota_exhausted",
                message=(
                    "Gemini API quota is exhausted for the active API key. "
                    "You can update your API key in Settings or wait for your quota to reset."
                ),
                status_code=429,
                using_custom_key=using_custom_key,
            )
        return GeminiProviderError(
            code="rate_limited",
            message=(
                "Gemini API rate limit reached. Please wait a moment and try again."
            ),
            status_code=429,
            using_custom_key=using_custom_key,
        )

    if status in (500, 502, 503, 504) or any(
        token in raw_msg
        for token in ("unavailable", "overloaded", "deadline exceeded", "timeout", "connection")
    ):
        return GeminiProviderError(
            code="provider_unavailable",
            message=(
                "The Gemini service is temporarily unavailable. Please wait a moment and try again."
            ),
            status_code=503,
            using_custom_key=using_custom_key,
        )

    if isinstance(exc, (genai_errors.ServerError, TimeoutError, ConnectionError)):
        return GeminiProviderError(
            code="provider_unavailable",
            message=(
                "The Gemini service is temporarily unavailable. Please wait a moment and try again."
            ),
            status_code=503,
            using_custom_key=using_custom_key,
        )

    return GeminiProviderError(
        code="provider_error",
        message=(
            "Gemini could not complete the analysis request. Please review your settings and try again."
        ),
        status_code=502,
        using_custom_key=using_custom_key,
    )


def _extract_response_text(response: Any) -> str:
    text = getattr(response, "text", None)
    if isinstance(text, str) and text.strip():
        return text
    return ""


class GeminiService:
    """Backend-only wrapper around the official Google GenAI SDK (`google-genai`)."""

    def __init__(self, model: str = "gemini-4-hydrogen") -> None:
        self.model = model

    def _build_client(self, api_key: str) -> genai.Client:
        return genai.Client(api_key=api_key)

    def _build_prompt(self, project_request: str, retry_hint: bool = False) -> str:
        prefix = (
            "Your previous response was malformed JSON or did not match the required schema. "
            "Return ONLY valid JSON matching the schema with all required fields.\n\n"
            if retry_hint
            else ""
        )
        return (
            f"{prefix}Analyse the following client project request.\n"
            "Preserve exact wording when quoting source_quote substrings.\n\n"
            "<project_request>\n"
            f"{project_request}\n"
            "</project_request>"
        )

    def _parse_and_validate(self, raw_text: str) -> AnalysisResult:
        cleaned = _strip_json_fences(raw_text)
        if not cleaned:
            raise ValueError("Empty response from Gemini.")
        payload = json.loads(cleaned)
        return AnalysisResult.model_validate(payload)

    def analyze_request(
        self,
        project_request: str,
        api_key: str,
        using_custom_key: bool = False,
    ) -> AnalysisResult:
        """Execute one primary Gemini structured-output call, retrying at most once if malformed."""
        client = self._build_client(api_key)
        config = types.GenerateContentConfig(
            system_instruction=_SYSTEM_INSTRUCTION,
            response_mime_type="application/json",
            response_schema=AnalysisResult,
            thinking_config=types.ThinkingConfig(
                thinking_level=types.ThinkingLevel.MEDIUM,
            ),
        )

        last_parse_error: Exception | None = None
        for attempt in range(2):
            try:
                response = client.models.generate_content(
                    model=self.model,
                    contents=self._build_prompt(project_request, retry_hint=(attempt == 1)),
                    config=config,
                )
            except Exception as exc:
                logger.warning(
                    "Gemini API request failed (status=%s, custom_key=%s)",
                    getattr(exc, "code", type(exc).__name__),
                    using_custom_key,
                )
                raise map_gemini_exception(exc, using_custom_key=using_custom_key) from exc

            raw_text = _extract_response_text(response)
            try:
                return self._parse_and_validate(raw_text)
            except (json.JSONDecodeError, ValidationError, ValueError) as exc:
                last_parse_error = exc
                logger.warning(
                    "Gemini returned malformed structured response on attempt %d.",
                    attempt + 1,
                )

        raise GeminiProviderError(
            code="malformed_response",
            message=(
                "Gemini returned an incomplete or invalid response twice. "
                "Please try analysing the request again."
            ),
            status_code=502,
            using_custom_key=using_custom_key,
        ) from last_parse_error

    def validate_api_key(self, api_key: str) -> tuple[bool, str, str | None]:
        """Perform a lightweight credential check without sending any project text."""
        client = self._build_client(api_key)
        try:
            # Lightweight model lookup avoids spending generation quota when possible.
            client.models.get(model=self.model)
            return True, f"API key validated successfully with {self.model}.", None
        except Exception as exc:
            mapped = map_gemini_exception(exc, using_custom_key=True)
            return False, mapped.message, mapped.code

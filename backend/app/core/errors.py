from typing import Any


class AppError(Exception):
    """Structured domain/application error translated to JSON at the API boundary."""

    def __init__(
        self,
        code: str,
        message: str,
        status_code: int = 400,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code
        self.details = details or {}


class NotFoundError(AppError):
    def __init__(self, message: str = "Resource not found.", code: str = "not_found") -> None:
        super().__init__(code=code, message=message, status_code=404)


class ValidationAppError(AppError):
    def __init__(
        self,
        message: str,
        code: str = "validation_error",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(code=code, message=message, status_code=422, details=details)


class CsrfError(AppError):
    def __init__(
        self,
        message: str = "Invalid or missing CSRF token. Refresh the page and try again.",
    ) -> None:
        super().__init__(code="csrf_invalid", message=message, status_code=403)


class ConsentRequiredError(AppError):
    def __init__(self, disclosure_version: str) -> None:
        super().__init__(
            code="consent_required",
            message=(
                "Please review and acknowledge the Privacy and AI Disclosure "
                "before sending a project request to Gemini."
            ),
            status_code=403,
            details={"disclosure_version": disclosure_version},
        )


class MissingApiKeyError(AppError):
    def __init__(self) -> None:
        super().__init__(
            code="api_key_missing",
            message=(
                "No Gemini API key is configured. Add your own key in Settings "
                "or try Sample/Demo mode."
            ),
            status_code=400,
        )


class GeminiProviderError(AppError):
    """Typed error for Gemini API failures (never leaks raw keys)."""

    def __init__(
        self,
        code: str,
        message: str,
        status_code: int = 502,
        using_custom_key: bool = False,
    ) -> None:
        super().__init__(
            code=code,
            message=message,
            status_code=status_code,
            details={"using_custom_key": using_custom_key},
        )

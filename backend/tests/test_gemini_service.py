from unittest.mock import MagicMock

import pytest

from app.services.gemini_service import GeminiService, map_gemini_exception


class FakeApiError(Exception):
    def __init__(self, message: str, code: int):
        super().__init__(message)
        self.code = code


def test_map_gemini_error_invalid_key():
    err = map_gemini_exception(FakeApiError("API_KEY_INVALID", 400), using_custom_key=True)
    assert err.code == "invalid_api_key"
    assert err.status_code == 401
    assert "custom API key" in err.message


def test_map_gemini_error_rate_limit():
    err = map_gemini_exception(FakeApiError("Rate limit exceeded", 429), using_custom_key=False)
    assert err.code == "rate_limited"
    assert err.status_code == 429
    assert "wait" in err.message.lower()


def test_map_gemini_error_quota_exhausted_does_not_invent_reset_time():
    err = map_gemini_exception(
        FakeApiError("You exceeded your current quota", 429),
        using_custom_key=False,
    )
    assert err.code == "quota_exhausted"
    assert err.status_code == 429
    assert "quota is exhausted" in err.message.lower()
    assert "Settings" in err.message
    assert "midnight" not in err.message.lower()
    assert "tomorrow" not in err.message.lower()


def test_map_gemini_error_provider_unavailable():
    err = map_gemini_exception(FakeApiError("Service unavailable", 503), using_custom_key=False)
    assert err.code == "provider_unavailable"
    assert err.status_code == 503


def test_gemini_retries_once_on_malformed_response_then_succeeds():
    service = GeminiService(model="gemini-2.5-flash")
    fake_client = MagicMock()
    bad_resp = MagicMock(text="not valid json")
    good_resp = MagicMock(
        text='{"project_title":"App","project_overview":"Desc","confirmed":[],"unclear":[],"missing":[],"assumptions":[],"contradictions":[],"deliverables":[],"client_questions":[]}'
    )
    fake_client.models.generate_content.side_effect = [bad_resp, good_resp]
    service._build_client = MagicMock(return_value=fake_client)  # type: ignore[method-assign]

    result = service.analyze_request("Build an app for my cafe.", api_key="fake-key")
    assert result.project_title == "App"
    assert fake_client.models.generate_content.call_count == 2


def test_gemini_fails_after_single_retry_on_repeated_malformed_response():
    service = GeminiService(model="gemini-2.5-flash")
    fake_client = MagicMock()
    fake_client.models.generate_content.return_value = MagicMock(text="{broken")
    service._build_client = MagicMock(return_value=fake_client)  # type: ignore[method-assign]

    with pytest.raises(Exception) as exc_info:
        service.analyze_request("Build an app for my cafe.", api_key="fake-key")

    assert getattr(exc_info.value, "code", None) == "malformed_response"
    assert fake_client.models.generate_content.call_count == 2

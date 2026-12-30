from unittest.mock import MagicMock

import pytest
from google.genai import types

from app.core.config import Settings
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


def test_settings_default_and_override_gemini_model(monkeypatch):
    monkeypatch.delenv("GEMINI_MODEL", raising=False)
    default_settings = Settings(_env_file=None)
    assert default_settings.gemini_model == "gemini-4-hydrogen"

    monkeypatch.setenv("GEMINI_MODEL", "   ")
    blank_settings = Settings(_env_file=None)
    assert blank_settings.gemini_model == "gemini-4-hydrogen"

    monkeypatch.setenv("GEMINI_MODEL", "gemini-custom-eval")
    override_settings = Settings(_env_file=None)
    assert override_settings.gemini_model == "gemini-custom-eval"


def test_gemini_passes_configured_model_and_hydrogen_thinking_config():
    service = GeminiService(model="gemini-4-hydrogen")
    fake_client = MagicMock()
    good_resp = MagicMock(
        text='{"project_title":"App","project_overview":"Desc","confirmed":[],"unclear":[],"missing":[],"assumptions":[],"contradictions":[],"deliverables":[],"client_questions":[]}'
    )
    fake_client.models.generate_content.return_value = good_resp
    service._build_client = MagicMock(return_value=fake_client)  # type: ignore[method-assign]

    service.analyze_request("Build an app for my cafe.", api_key="fake-key")

    call_kwargs = fake_client.models.generate_content.call_args.kwargs
    assert call_kwargs["model"] == "gemini-4-hydrogen"
    cfg = call_kwargs["config"]
    assert cfg.temperature is None
    assert cfg.top_p is None
    assert cfg.top_k is None
    assert cfg.response_mime_type == "application/json"
    assert cfg.thinking_config is not None
    assert cfg.thinking_config.thinking_level == types.ThinkingLevel.MEDIUM
    assert cfg.thinking_config.thinking_budget is None


def test_gemini_passes_custom_model_without_silent_fallback():
    service = GeminiService(model="gemini-custom-override")
    fake_client = MagicMock()
    fake_client.models.generate_content.side_effect = FakeApiError("Model unavailable", 503)
    service._build_client = MagicMock(return_value=fake_client)  # type: ignore[method-assign]

    with pytest.raises(Exception) as exc_info:
        service.analyze_request("Build an app for my cafe.", api_key="fake-key")

    assert getattr(exc_info.value, "code", None) == "provider_unavailable"
    assert fake_client.models.generate_content.call_count == 1
    assert fake_client.models.generate_content.call_args.kwargs["model"] == "gemini-custom-override"


def test_gemini_validate_api_key_uses_configured_model():
    service = GeminiService(model="gemini-custom-override")
    fake_client = MagicMock()
    service._build_client = MagicMock(return_value=fake_client)  # type: ignore[method-assign]

    valid, message, err_code = service.validate_api_key("fake-key")
    assert valid is True
    assert err_code is None
    assert "gemini-custom-override" in message
    fake_client.models.get.assert_called_once_with(model="gemini-custom-override")


def test_gemini_retries_once_on_malformed_response_then_succeeds():
    service = GeminiService(model="gemini-4-hydrogen")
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
    service = GeminiService(model="gemini-4-hydrogen")
    fake_client = MagicMock()
    fake_client.models.generate_content.return_value = MagicMock(text="{broken")
    service._build_client = MagicMock(return_value=fake_client)  # type: ignore[method-assign]

    with pytest.raises(Exception) as exc_info:
        service.analyze_request("Build an app for my cafe.", api_key="fake-key")

    assert getattr(exc_info.value, "code", None) == "malformed_response"
    assert fake_client.models.generate_content.call_count == 2

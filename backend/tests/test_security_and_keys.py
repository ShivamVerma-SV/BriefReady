from datetime import timedelta

import pytest

from app.core.errors import AppError, GeminiProviderError
from app.core.security import EncryptionService, derive_key_hint
from app.models.session import utcnow
from app.repositories.session_repo import SessionRepository
from app.services.api_key_service import ApiKeyService
from tests.conftest import accept_consent, bootstrap_session


def test_aes_gcm_encryption_roundtrip_and_aad_binding():
    svc = EncryptionService("dGVzdC1tYXN0ZXIta2V5LTMyLWJ5dGVzLWxvbmctMTI=")
    secret = "AIzaSyTestSecretKeyValue1234567890"

    enc1 = svc.encrypt(secret, aad="session-a")
    enc2 = svc.encrypt(secret, aad="session-a")

    assert enc1.ciphertext_b64 != enc2.ciphertext_b64  # fresh nonce each time
    assert secret not in enc1.ciphertext_b64
    assert enc1.metadata["alg"] == "AES-256-GCM"

    assert svc.decrypt(enc1.ciphertext_b64, enc1.metadata, aad="session-a") == secret

    # Cross-session decryption MUST fail authentication tag check.
    with pytest.raises(AppError) as exc_info:
        svc.decrypt(enc1.ciphertext_b64, enc1.metadata, aad="session-b")
    assert exc_info.value.code == "decryption_failed"


def test_derive_key_hint_masks_raw_key():
    hint = derive_key_hint("AIzaSySecret1234WXYZ")
    assert hint == "••••WXYZ"
    assert "Secret" not in hint


def test_api_key_lifecycle_precedence_and_no_silent_fallback(app_factory, mock_gemini, test_settings):
    from fastapi.testclient import TestClient

    client = TestClient(app_factory(test_settings))
    csrf = bootstrap_session(client)

    # Initially uses backend default key.
    status_res = client.get("/api/v1/settings/api-key")
    assert status_res.status_code == 200
    assert status_res.json()["source"] == "default"
    assert status_res.json()["has_default_key"] is True
    assert status_res.json()["has_custom_key"] is False

    # Save custom key (never returned raw).
    custom_key = "AIzaSyCustomUserKey00009999"
    save_res = client.put(
        "/api/v1/settings/api-key",
        json={"api_key": custom_key},
        headers={"X-CSRF-Token": csrf},
    )
    assert save_res.status_code == 200
    body = save_res.json()
    assert body["source"] == "custom"
    assert body["has_custom_key"] is True
    assert body["custom_key_hint"] == "••••9999"
    assert custom_key not in str(body)

    # Replace custom key.
    replacement = "AIzaSyReplacementKey00004321"
    rep_res = client.put(
        "/api/v1/settings/api-key",
        json={"api_key": replacement},
        headers={"X-CSRF-Token": csrf},
    )
    assert rep_res.status_code == 200
    assert rep_res.json()["custom_key_hint"] == "••••4321"

    # Custom key failure MUST NOT silently fall back to default key.
    accept_consent(client, csrf)
    mock_gemini.analyze_request.side_effect = GeminiProviderError(
        code="invalid_api_key",
        message="Custom key invalid.",
        status_code=401,
        using_custom_key=True,
    )
    fail_res = client.post(
        "/api/v1/analyze",
        json={"project_request": "Build a modern e-commerce website for my clothing business."},
        headers={"X-CSRF-Token": csrf},
    )
    assert fail_res.status_code == 401
    assert fail_res.json()["error"]["code"] == "invalid_api_key"
    assert mock_gemini.analyze_request.call_count == 1
    assert mock_gemini.analyze_request.call_args.kwargs["api_key"] == replacement
    assert mock_gemini.analyze_request.call_args.kwargs["using_custom_key"] is True

    # Removing custom key explicitly reverts to default key.
    del_res = client.delete("/api/v1/settings/api-key", headers={"X-CSRF-Token": csrf})
    assert del_res.status_code == 200
    assert del_res.json()["source"] == "default"
    assert del_res.json()["has_custom_key"] is False


def test_session_expiry_detection(db_session):
    repo = SessionRepository(db_session)
    user_session = repo.create("a" * 64, ttl_days=1)
    assert repo.is_expired(user_session) is False
    user_session.expires_at = utcnow() - timedelta(minutes=5)
    db_session.commit()
    assert repo.is_expired(user_session) is True


def test_api_key_service_no_default_configured(db_session, test_settings):
    settings_no_key = test_settings.model_copy(update={"gemini_api_key": None})
    session = SessionRepository(db_session).create("b" * 64, ttl_days=10)
    svc = ApiKeyService(db_session, settings_no_key)
    status = svc.get_status(session.id)
    assert status.source == "none"
    assert status.configured is False

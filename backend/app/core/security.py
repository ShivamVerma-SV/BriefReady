import base64
import binascii
import hashlib
import hmac
import os
import secrets
from contextlib import suppress
from dataclasses import dataclass

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.core.errors import AppError


def generate_session_token() -> str:
    """Cryptographically strong opaque session token (256+ bits of entropy)."""
    return secrets.token_urlsafe(32)


def hash_session_token(token: str, secret: str) -> str:
    """HMAC-SHA256 hash stored in DB instead of the raw session cookie value."""
    return hmac.new(
        secret.encode("utf-8"),
        token.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def generate_csrf_token() -> str:
    return secrets.token_urlsafe(32)


def verify_csrf_token(cookie_token: str | None, header_token: str | None) -> bool:
    if not cookie_token or not header_token:
        return False
    return hmac.compare_digest(cookie_token, header_token)


def derive_key_hint(raw_key: str) -> str:
    """Non-sensitive suffix indicator for UI display only (never exposes raw key)."""
    cleaned = raw_key.strip()
    if len(cleaned) <= 4:
        return "••••"
    return f"••••{cleaned[-4:]}"


def _resolve_master_key_bytes(master_key: str) -> bytes:
    """Accept base64-encoded 32-byte key, 64-char hex key, or derive via SHA-256."""
    stripped = master_key.strip()
    with suppress(ValueError, binascii.Error):
        decoded = base64.b64decode(stripped, validate=True)
        if len(decoded) == 32:
            return decoded

    if len(stripped) == 64:
        try:
            decoded_hex = bytes.fromhex(stripped)
            if len(decoded_hex) == 32:
                return decoded_hex
        except ValueError:
            pass

    return hashlib.sha256(stripped.encode("utf-8")).digest()


@dataclass(frozen=True)
class EncryptedPayload:
    ciphertext_b64: str
    metadata: dict[str, str | int]


class EncryptionService:
    """AES-256-GCM authenticated encryption for session-scoped API keys."""

    ALGORITHM = "AES-256-GCM"
    VERSION = 1

    def __init__(self, master_key: str) -> None:
        if not master_key or not master_key.strip():
            raise ValueError("ENCRYPTION_MASTER_KEY must not be empty.")
        self._key = _resolve_master_key_bytes(master_key)
        self._aesgcm = AESGCM(self._key)

    def encrypt(self, plaintext: str, aad: str) -> EncryptedPayload:
        nonce = os.urandom(12)
        ciphertext = self._aesgcm.encrypt(
            nonce,
            plaintext.encode("utf-8"),
            aad.encode("utf-8"),
        )
        return EncryptedPayload(
            ciphertext_b64=base64.b64encode(ciphertext).decode("ascii"),
            metadata={
                "alg": self.ALGORITHM,
                "v": self.VERSION,
                "nonce": base64.b64encode(nonce).decode("ascii"),
            },
        )

    def decrypt(self, ciphertext_b64: str, metadata: dict[str, str | int], aad: str) -> str:
        nonce_b64 = metadata.get("nonce")
        if not isinstance(nonce_b64, str):
            raise AppError(
                code="decryption_failed",
                message="Stored API key metadata is invalid. Please re-enter your key in Settings.",
                status_code=500,
            )
        try:
            nonce = base64.b64decode(nonce_b64)
            ciphertext = base64.b64decode(ciphertext_b64)
            plaintext = self._aesgcm.decrypt(nonce, ciphertext, aad.encode("utf-8"))
            return plaintext.decode("utf-8")
        except (InvalidTag, ValueError, UnicodeDecodeError) as exc:
            raise AppError(
                code="decryption_failed",
                message="Stored API key could not be decrypted. Please save your key again in Settings.",
                status_code=500,
            ) from exc

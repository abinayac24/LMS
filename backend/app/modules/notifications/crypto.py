"""Encryption at rest for secrets kept in the database (per-institution SMTP passwords)."""

import base64
import hashlib
import hmac

from cryptography.fernet import Fernet, InvalidToken

from app.core.config import Settings


def _fernet(settings: Settings) -> Fernet:
    if settings.settings_encryption_key is not None:
        return Fernet(settings.settings_encryption_key.get_secret_value().encode())
    derived = hmac.new(
        settings.jwt_refresh_secret.get_secret_value().encode(),
        b"agnohire-lms/settings-encryption/v1",
        hashlib.sha256,
    ).digest()
    return Fernet(base64.urlsafe_b64encode(derived))


def encrypt_secret(settings: Settings, plaintext: str) -> str:
    return _fernet(settings).encrypt(plaintext.encode()).decode()


def decrypt_secret(settings: Settings, token: str) -> str | None:
    """``None`` when the token cannot be decrypted (key changed): treated as 'password unset'."""
    try:
        return _fernet(settings).decrypt(token.encode()).decode()
    except (InvalidToken, ValueError):
        return None

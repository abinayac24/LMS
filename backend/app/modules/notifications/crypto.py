"""Encryption at rest for secrets kept in the database (per-institution SMTP passwords, queued credentials).

Key selection: ``SETTINGS_ENCRYPTION_KEY`` (a Fernet key) when set; otherwise a key derived from
``JWT_REFRESH_SECRET`` (the original behaviour). New secrets are always written with the primary key. When the
explicit key is set, decryption ALSO tries the derived key, so secrets stored before the explicit key was introduced
stay readable; they are re-encrypted with the explicit key the next time they are saved. A token that no key can read
is reported (a warning log with a stable code, never the token or any key) and returned as ``None``.
"""

import base64
import hashlib
import hmac

from cryptography.fernet import Fernet, InvalidToken

from app.core.config import Settings
from app.core.logging import get_logger

logger = get_logger(__name__)


def _derived(settings: Settings) -> Fernet:
    derived = hmac.new(
        settings.jwt_refresh_secret.get_secret_value().encode(),
        b"agnohire-lms/settings-encryption/v1",
        hashlib.sha256,
    ).digest()
    return Fernet(base64.urlsafe_b64encode(derived))


def _fernet(settings: Settings) -> Fernet:
    if settings.settings_encryption_key is not None:
        return Fernet(settings.settings_encryption_key.get_secret_value().encode())
    return _derived(settings)


def encrypt_secret(settings: Settings, plaintext: str) -> str:
    return _fernet(settings).encrypt(plaintext.encode()).decode()


def decrypt_secret(settings: Settings, token: str) -> str | None:
    """``None`` when no key can decrypt the token: callers treat it as 'password unset' (fail safe, never plaintext)."""
    candidates = [_fernet(settings)]
    if settings.settings_encryption_key is not None:
        candidates.append(_derived(settings))
    for fernet in candidates:
        try:
            return fernet.decrypt(token.encode()).decode()
        except (InvalidToken, ValueError):
            continue
    logger.warning("settings_secret_undecryptable", code="SETTINGS_SECRET_UNDECRYPTABLE")
    return None

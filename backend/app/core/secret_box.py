"""Encrypt small secrets that must live in the database (the SMTP password, ADR-0041).

Fernet (AES-128-CBC with an HMAC) from `cryptography`: authenticated, so a tampered or truncated
token is rejected, not decrypted to garbage. Keys come from `AGNOHIRE_SETTINGS_ENCRYPTION_KEY`
(comma-separated; the first encrypts, all decrypt, which is how a key is rotated). Plaintext is
never logged and errors carry no token or key material.
"""

from cryptography.fernet import Fernet, InvalidToken, MultiFernet

from app.core.config import Settings, get_settings


class SecretKeyMissingError(Exception):
    """No (valid) encryption key is configured, so a secret cannot be stored or read."""


class SecretDecryptError(Exception):
    """The stored token cannot be decrypted with any configured key (rotated away or corrupt)."""


def _box(settings: Settings | None = None) -> MultiFernet:
    raw = (settings or get_settings()).settings_encryption_key
    keys = [part.strip() for part in (raw.get_secret_value() if raw else "").split(",")]
    keys = [key for key in keys if key]
    if not keys:
        raise SecretKeyMissingError("AGNOHIRE_SETTINGS_ENCRYPTION_KEY is not configured")
    try:
        return MultiFernet([Fernet(key.encode("ascii")) for key in keys])
    except (ValueError, TypeError, UnicodeEncodeError):
        # Never echo the key: a malformed one is still a secret.
        raise SecretKeyMissingError("AGNOHIRE_SETTINGS_ENCRYPTION_KEY is not valid") from None


def encryption_available(settings: Settings | None = None) -> bool:
    try:
        _box(settings)
    except SecretKeyMissingError:
        return False
    return True


def encrypt_secret(plaintext: str, settings: Settings | None = None) -> str:
    return _box(settings).encrypt(plaintext.encode("utf-8")).decode("ascii")


def decrypt_secret(token: str, settings: Settings | None = None) -> str:
    try:
        return _box(settings).decrypt(token.encode("ascii")).decode("utf-8")
    except (InvalidToken, ValueError, UnicodeError):
        raise SecretDecryptError("stored secret cannot be decrypted") from None


def generate_key() -> str:
    """A fresh key for the operator to put in .env (the app never stores or prints it)."""
    return Fernet.generate_key().decode("ascii")

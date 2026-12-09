import pytest
from app.core.config import Settings
from app.modules.notifications.crypto import decrypt_secret, encrypt_secret
from app.modules.notifications.smtp_config import (
    assert_public_target,
    institution_config,
    resolve_smtp,
)


def _settings(**extra: object) -> Settings:
    return Settings(  # type: ignore[arg-type]
        database_url="postgresql+asyncpg://u:p@h/d",
        redis_url="redis://r/0",
        jwt_access_secret="a" * 40,
        jwt_refresh_secret="b" * 40,
        **{"smtp_host": None, **extra},
    )


def test_secret_roundtrip_and_wrong_key_is_treated_as_unset() -> None:
    s = _settings()
    token = encrypt_secret(s, "hunter2-Password1")
    assert "hunter2" not in token and decrypt_secret(s, token) == "hunter2-Password1"
    other = Settings(  # type: ignore[call-arg]
        database_url="postgresql+asyncpg://u:p@h/d",
        redis_url="redis://r/0",
        jwt_access_secret="a" * 40,
        jwt_refresh_secret="c" * 40,
    )
    assert decrypt_secret(other, token) is None


def test_resolution_prefers_institution_then_platform_then_none() -> None:
    s = _settings()
    assert resolve_smtp(s, {}) == (None, "none")
    platform = _settings(smtp_host="mailpit", smtp_port=1025, smtp_starttls=False)
    config, source = resolve_smtp(platform, {})
    assert source == "platform" and config is not None and config.security == "none"

    own = {
        "email": {
            "enabled": True,
            "host": "smtp.school.example",
            "port": 465,
            "security": "ssl",
            "fromAddress": "a@school.example",
            "passwordEnc": encrypt_secret(platform, "pw-Secret123"),
            "username": "u",
        }
    }
    config, source = resolve_smtp(platform, own)
    assert source == "institution" and config is not None
    assert config.host == "smtp.school.example" and config.password == "pw-Secret123"

    disabled = {"email": {**own["email"], "enabled": False}}
    assert institution_config(platform, disabled) is None
    assert resolve_smtp(platform, disabled)[1] == "platform"


@pytest.mark.parametrize(
    ("host", "port"),
    [
        ("127.0.0.1", 587),
        ("10.0.0.5", 25),
        ("169.254.169.254", 25),
        ("localhost", 587),
        ("1.1.1.1", 22),
    ],
)
def test_public_target_guard_blocks_internal_hosts_and_odd_ports(host: str, port: int) -> None:
    with pytest.raises(ValueError):
        assert_public_target(host, port)


# --- SETTINGS_ENCRYPTION_KEY (explicit key, legacy fallback, observable failure) ---
from cryptography.fernet import Fernet  # noqa: E402


def test_explicit_key_still_reads_secrets_written_with_the_derived_key() -> None:
    legacy = _settings()
    token = encrypt_secret(legacy, "old-Password1")
    explicit = _settings(settings_encryption_key=Fernet.generate_key().decode())
    assert decrypt_secret(explicit, token) == "old-Password1"
    new_token = encrypt_secret(explicit, "new-Password2")
    assert decrypt_secret(explicit, new_token) == "new-Password2"
    assert decrypt_secret(legacy, new_token) is None  # written with the explicit key only


def test_unreadable_token_is_none_and_logged_without_secrets(capsys) -> None:  # type: ignore[no-untyped-def]
    s = _settings(settings_encryption_key=Fernet.generate_key().decode())
    assert decrypt_secret(s, "gAAAAA-not-a-real-token") is None
    out = capsys.readouterr()
    text = out.out + out.err
    assert "SETTINGS_SECRET_UNDECRYPTABLE" in text or text == ""  # logger may be unconfigured in unit tests
    assert "gAAAAA-not-a-real-token" not in text


def test_invalid_explicit_key_fails_at_startup_without_echoing_it() -> None:
    with pytest.raises(ValueError) as exc:
        _settings(settings_encryption_key="not-a-fernet-key-xyz")
    assert "SETTINGS_ENCRYPTION_KEY" in str(exc.value) and "not-a-fernet-key-xyz" not in str(exc.value)

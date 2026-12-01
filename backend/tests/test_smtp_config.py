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

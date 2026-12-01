import pytest
from app.core.config import Settings
from pydantic import ValidationError

BASE = {
    "database_url": "postgresql+asyncpg://u:p@h/db",
    "redis_url": "redis://h:6379/0",
    "jwt_access_secret": "a" * 40,
    "jwt_refresh_secret": "b" * 40,
}


def make(**overrides: object) -> Settings:
    # Explicit defaults so a developer shell / compose environment cannot leak into the test.
    base = {**BASE, "dev_tenant_header_enabled": False, "cookie_secure": False}
    return Settings(_env_file=None, **{**base, **overrides})  # type: ignore[arg-type]


def test_missing_required_settings_fail_fast(monkeypatch: pytest.MonkeyPatch) -> None:
    for var in ("DATABASE_URL", "REDIS_URL", "JWT_ACCESS_SECRET", "JWT_REFRESH_SECRET"):
        monkeypatch.delenv(var, raising=False)
    with pytest.raises(ValidationError):
        Settings(_env_file=None)  # type: ignore[call-arg]


def test_cors_origins_parsed_from_comma_string() -> None:
    s = make(cors_origins="http://a.com, http://b.com")
    assert s.cors_origins == ["http://a.com", "http://b.com"]


def test_identical_jwt_secrets_rejected() -> None:
    with pytest.raises(ValidationError):
        make(jwt_refresh_secret="a" * 40)


def test_production_rejects_placeholder_secrets() -> None:
    with pytest.raises(ValidationError, match="placeholder"):
        make(
            env="production",
            jwt_access_secret="change-me-access-secret-min-32-chars-long",
            cookie_secure=True,
        )


def test_production_requires_secure_cookie_and_no_dev_header() -> None:
    with pytest.raises(ValidationError) as exc:
        make(env="production", cookie_secure=False, dev_tenant_header_enabled=True)
    assert "COOKIE_SECURE" in str(exc.value)
    assert "DEV_TENANT_HEADER_ENABLED" in str(exc.value)


def test_valid_production_config_and_docs_disabled() -> None:
    s = make(env="production", cookie_secure=True)
    assert s.is_production
    assert s.docs_enabled is False

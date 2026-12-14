"""Access-token and refresh-token primitives, and the settings that guard them (no database)."""

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt
import pytest

from app.auth.tokens import (
    ALGORITHM,
    Audience,
    InvalidAccessToken,
    create_access_token,
    decode_access_token,
    ensure_auth_configured,
    hash_token,
    new_refresh_token,
    signing_key,
)
from app.core.config import Settings, get_settings
from app.main import create_app

USER = uuid.uuid4()
SESSION = uuid.uuid4()


def make(audience: Audience = "tenant", now: datetime | None = None) -> str:
    token, _expires = create_access_token(
        user_id=USER, session_id=SESSION, audience=audience, now=now
    )
    return token


def forge(
    claims: dict[str, Any],
    *,
    key: str | None = None,
    algorithm: str = ALGORITHM,
    kid: str | None = None,
) -> str:
    """A token built by hand, to test what the decoder refuses. None removes a claim."""
    settings = get_settings()
    payload: dict[str, Any] = {
        "iss": settings.jwt_issuer,
        "aud": "tenant",
        "sub": str(USER),
        "sid": str(SESSION),
        "jti": str(uuid.uuid4()),
        "iat": int(datetime.now(UTC).timestamp()),
        "exp": int((datetime.now(UTC) + timedelta(minutes=5)).timestamp()),
    }
    payload.update(claims)
    return jwt.encode(
        {name: value for name, value in payload.items() if value is not None},
        key or signing_key(),
        algorithm=algorithm,
        headers={"kid": kid or settings.jwt_key_id},
    )


# --------------------------------------- access tokens ----------------------------------------


def test_round_trip_returns_identity_audience_and_expiry() -> None:
    token, expires = create_access_token(user_id=USER, session_id=SESSION, audience="tenant")
    claims = decode_access_token(token, "tenant")
    assert (claims.user_id, claims.session_id, claims.audience) == (USER, SESSION, "tenant")
    assert claims.amr == ("pwd",)
    assert abs((expires - datetime.now(UTC)).total_seconds() - 15 * 60) < 5
    assert claims.expires_at.replace(microsecond=0) == expires.replace(microsecond=0)


def test_token_carries_identity_only_never_a_workspace() -> None:
    payload = jwt.decode(make(), options={"verify_signature": False})
    assert set(payload) == {"iss", "aud", "sub", "sid", "jti", "amr", "iat", "exp"}


def test_audience_separates_tenant_and_platform_tokens() -> None:
    tenant, platform = make(audience="tenant"), make(audience="platform")
    assert decode_access_token(platform, "platform").audience == "platform"
    with pytest.raises(InvalidAccessToken):
        decode_access_token(tenant, "platform")
    with pytest.raises(InvalidAccessToken):
        decode_access_token(platform, "tenant")


def test_expired_token_is_rejected() -> None:
    with pytest.raises(InvalidAccessToken):
        decode_access_token(make(now=datetime.now(UTC) - timedelta(hours=1)), "tenant")


def test_tampered_signature_and_payload_are_rejected() -> None:
    header, payload, signature = make().split(".")
    flipped = ("A" if signature[0] != "A" else "B") + signature[1:]
    with pytest.raises(InvalidAccessToken):
        decode_access_token(f"{header}.{payload}.{flipped}", "tenant")
    other = forge({"sub": str(uuid.uuid4())}).split(".")
    with pytest.raises(InvalidAccessToken):  # real signature, swapped-in payload
        decode_access_token(f"{header}.{other[1]}.{signature}", "tenant")


def test_unsigned_and_foreign_algorithm_tokens_are_rejected() -> None:
    unsigned = jwt.encode({"sub": str(USER)}, key="", algorithm="none")
    with pytest.raises(InvalidAccessToken):
        decode_access_token(unsigned, "tenant")
    with pytest.raises(InvalidAccessToken):  # same key, different HMAC algorithm
        decode_access_token(forge({}, algorithm="HS512"), "tenant")


def test_token_signed_with_another_key_is_rejected() -> None:
    other = forge({}, key="another-key-that-is-at-least-32-characters-long")
    with pytest.raises(InvalidAccessToken):
        decode_access_token(other, "tenant")


@pytest.mark.parametrize(
    "claims",
    [
        {"iss": "someone-else"},
        {"sid": None},
        {"sub": None},
        {"jti": None},
        {"exp": None},
        {"sub": "not-a-uuid"},
        {"sid": "not-a-uuid"},
    ],
)
def test_wrong_or_missing_claims_are_rejected(claims: dict[str, Any]) -> None:
    with pytest.raises(InvalidAccessToken):
        decode_access_token(forge(claims), "tenant")


def test_unexpected_key_id_is_rejected() -> None:
    with pytest.raises(InvalidAccessToken):
        decode_access_token(forge({}, kid="retired-key"), "tenant")


@pytest.mark.parametrize("junk", ["", "abc", "a.b.c", "Bearer x", "....", "é.è.ê"])
def test_garbage_is_rejected(junk: str) -> None:
    with pytest.raises(InvalidAccessToken):
        decode_access_token(junk, "tenant")


# -------------------------------------- refresh tokens ----------------------------------------


def test_refresh_tokens_are_long_random_and_hash_deterministically() -> None:
    a, b = new_refresh_token(), new_refresh_token()
    assert a != b and len(a) >= 43
    assert hash_token(a) == hash_token(a) and len(hash_token(a)) == 64
    assert hash_token(a) != hash_token(b)
    assert a not in hash_token(a)


# ---------------------------------------- configuration ---------------------------------------


def make_settings(**kwargs: Any) -> Settings:
    return Settings(_env_file=None, **kwargs)


def test_missing_or_short_signing_key_is_refused() -> None:
    with pytest.raises(RuntimeError, match="not configured"):
        signing_key(make_settings(jwt_signing_key=None))
    with pytest.raises(RuntimeError, match="at least 32"):
        signing_key(make_settings(jwt_signing_key="too-short"))
    ensure_auth_configured()  # the test environment has a valid key


def test_blank_values_count_as_unset() -> None:
    # docker compose passes `VAR: ${VAR:-}`, so an unset variable arrives as an empty string.
    settings = make_settings(jwt_signing_key="   ", invitation_token_key="", auth_database_url="")
    assert settings.jwt_signing_key is None
    assert settings.invitation_token_key is None
    assert settings.auth_database_url is None


def test_allowed_origins_default_only_outside_production() -> None:
    assert make_settings(environment="local").cors_allowed_origins == {"http://localhost:5172"}
    for environment in ("staging", "production"):
        with pytest.raises(RuntimeError, match="ALLOWED_ORIGINS"):
            _ = make_settings(environment=environment).cors_allowed_origins
    configured = make_settings(
        environment="production", allowed_origins="https://a.example, https://b.example/"
    )
    assert configured.cors_allowed_origins == {"https://a.example", "https://b.example"}


def test_the_api_refuses_to_boot_without_a_usable_signing_key(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    get_settings.cache_clear()
    try:
        monkeypatch.setenv("AGNOHIRE_JWT_SIGNING_KEY", "")
        with pytest.raises(RuntimeError, match="not configured"):
            create_app()
        monkeypatch.setenv("AGNOHIRE_JWT_SIGNING_KEY", "short")
        get_settings.cache_clear()
        with pytest.raises(RuntimeError, match="at least 32"):
            create_app()
    finally:
        monkeypatch.undo()
        get_settings.cache_clear()

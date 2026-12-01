"""Access tokens (short-lived JWT, HS256) and opaque refresh tokens.

The access token carries IDENTITY ONLY: user, session, audience, authentication methods. It never
names an organization or workspace (ADR-0007): the active workspace comes from the URL path and is
validated against live membership on every request. `aud` is `tenant` or `platform`, so a token
minted for one surface is rejected by the other.

Refresh tokens are 256-bit random strings; only their SHA-256 is stored (they have no structure to
brute-force, so a fast hash is correct, unlike passwords).
"""

import hashlib
import secrets
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Literal
from uuid import UUID

import jwt

from app.core.config import Settings, get_settings

Audience = Literal["tenant", "platform"]
ALGORITHM = "HS256"
MIN_SIGNING_KEY_LENGTH = 32
_REQUIRED_CLAIMS = ["exp", "iat", "iss", "aud", "sub", "sid", "jti"]


class InvalidAccessToken(Exception):  # noqa: N818 - reads better than ...Error at call sites
    """The token is malformed, expired, tampered with, or for another audience."""


@dataclass(frozen=True)
class AccessClaims:
    user_id: UUID
    session_id: UUID
    audience: Audience
    amr: tuple[str, ...]
    expires_at: datetime


def signing_key(settings: Settings | None = None) -> str:
    cfg = settings or get_settings()
    if cfg.jwt_signing_key is None:
        raise RuntimeError("AGNOHIRE_JWT_SIGNING_KEY is not configured")
    key = cfg.jwt_signing_key.get_secret_value()
    if len(key) < MIN_SIGNING_KEY_LENGTH:
        raise RuntimeError(
            f"AGNOHIRE_JWT_SIGNING_KEY must be at least {MIN_SIGNING_KEY_LENGTH} characters"
        )
    return key


def ensure_auth_configured(settings: Settings | None = None) -> None:
    """Fail at startup, not at the first login, when the signing key is missing or weak."""
    signing_key(settings)


def create_access_token(
    *,
    user_id: UUID,
    session_id: UUID,
    audience: Audience,
    amr: tuple[str, ...] = ("pwd",),
    now: datetime | None = None,
    settings: Settings | None = None,
) -> tuple[str, datetime]:
    cfg = settings or get_settings()
    issued = now or datetime.now(UTC)
    expires = issued + timedelta(minutes=cfg.access_token_ttl_minutes)
    claims = {
        "iss": cfg.jwt_issuer,
        "aud": audience,
        "sub": str(user_id),
        "sid": str(session_id),
        "jti": str(uuid.uuid4()),
        "amr": list(amr),
        "iat": int(issued.timestamp()),
        "exp": int(expires.timestamp()),
    }
    token = jwt.encode(
        claims, signing_key(cfg), algorithm=ALGORITHM, headers={"kid": cfg.jwt_key_id}
    )
    return token, expires


def decode_access_token(
    token: str, audience: Audience, settings: Settings | None = None
) -> AccessClaims:
    """Validate signature, algorithm, issuer, audience, expiry and required claims."""
    cfg = settings or get_settings()
    try:
        header = jwt.get_unverified_header(token)
        if header.get("alg") != ALGORITHM or header.get("kid") != cfg.jwt_key_id:
            raise InvalidAccessToken("unexpected header")
        payload = jwt.decode(
            token,
            signing_key(cfg),
            algorithms=[ALGORITHM],  # never trust the token's own alg claim ("none", RS/HS mixups)
            audience=audience,
            issuer=cfg.jwt_issuer,
            options={"require": _REQUIRED_CLAIMS},
        )
        return AccessClaims(
            user_id=UUID(str(payload["sub"])),
            session_id=UUID(str(payload["sid"])),
            audience=audience,
            amr=tuple(str(m) for m in payload.get("amr", ())),
            expires_at=datetime.fromtimestamp(int(payload["exp"]), UTC),
        )
    except (jwt.PyJWTError, ValueError, TypeError, KeyError) as exc:
        raise InvalidAccessToken("invalid access token") from exc


def new_refresh_token() -> str:
    return secrets.token_urlsafe(32)


def hash_token(raw: str) -> str:
    return hashlib.sha256(raw.encode()).hexdigest()

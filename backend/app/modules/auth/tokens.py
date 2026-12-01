"""JWT access tokens and opaque refresh tokens.

Access token claims: ``sub`` (user), ``tid`` (tenant), ``mid`` (membership), ``sid``
(session row), ``utype``, ``iss``, ``aud``, ``iat``, ``exp``, ``jti``.
Refresh tokens are 256-bit random strings; only an HMAC-SHA256 digest (keyed with the
refresh secret) is stored, so a database leak does not yield usable tokens.
"""

import hashlib
import hmac
import secrets
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import jwt

from app.core.config import Settings
from app.core.errors import UnauthorizedError


@dataclass(frozen=True)
class AccessClaims:
    user_id: uuid.UUID
    tenant_id: uuid.UUID
    membership_id: uuid.UUID
    session_id: uuid.UUID
    user_type: str


def create_access_token(
    settings: Settings,
    *,
    user_id: uuid.UUID,
    tenant_id: uuid.UUID,
    membership_id: uuid.UUID,
    session_id: uuid.UUID,
    user_type: str,
) -> tuple[str, int]:
    """Returns ``(token, expires_in_seconds)``."""
    now = datetime.now(UTC)
    expires = now + timedelta(minutes=settings.access_ttl_min)
    payload = {
        "sub": str(user_id),
        "tid": str(tenant_id),
        "mid": str(membership_id),
        "sid": str(session_id),
        "utype": user_type,
        "iss": settings.jwt_issuer,
        "aud": settings.jwt_audience,
        "iat": now,
        "exp": expires,
        "jti": uuid.uuid4().hex,
    }
    token = jwt.encode(
        payload, settings.jwt_access_secret.get_secret_value(), algorithm=settings.jwt_algorithm
    )
    return token, settings.access_ttl_min * 60


def decode_access_token(settings: Settings, token: str) -> AccessClaims:
    try:
        payload = jwt.decode(
            token,
            settings.jwt_access_secret.get_secret_value(),
            algorithms=[settings.jwt_algorithm],  # pinned: never trust the token's own alg
            audience=settings.jwt_audience,
            issuer=settings.jwt_issuer,
            options={"require": ["exp", "iat", "sub", "tid", "mid", "sid", "iss", "aud"]},
        )
        return AccessClaims(
            user_id=uuid.UUID(payload["sub"]),
            tenant_id=uuid.UUID(payload["tid"]),
            membership_id=uuid.UUID(payload["mid"]),
            session_id=uuid.UUID(payload["sid"]),
            user_type=str(payload.get("utype", "")),
        )
    except (jwt.PyJWTError, ValueError, KeyError) as exc:
        raise UnauthorizedError("Invalid or expired access token", code="INVALID_TOKEN") from exc


def new_refresh_token() -> str:
    return secrets.token_urlsafe(48)


def hash_refresh_token(settings: Settings, token: str) -> str:
    key = settings.jwt_refresh_secret.get_secret_value().encode()
    return hmac.new(key, token.encode(), hashlib.sha256).hexdigest()

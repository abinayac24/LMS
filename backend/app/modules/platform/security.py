"""Platform-administrator tokens.

Deliberately NOT interchangeable with tenant tokens: a different audience, a key derived from the
access secret with a platform label, a ``typ`` claim, and no ``tid`` / ``mid`` / ``sid``. A tenant
token therefore never decodes here, and a platform token never satisfies ``get_auth_context``
(which requires ``tid``). Lifetime is short and there is no refresh token: expiry means signing in
again. Every request also re-reads the admin row, so disabling an admin takes effect at once.
"""

import hashlib
import hmac
import uuid
from datetime import UTC, datetime, timedelta

import jwt

from app.core.config import Settings
from app.core.errors import UnauthorizedError

_LABEL = b"agnohire-platform-token-v1"


def _key(settings: Settings) -> bytes:
    secret = settings.jwt_access_secret.get_secret_value().encode()
    return hmac.new(secret, _LABEL, hashlib.sha256).digest()


def create_platform_token(settings: Settings, admin_id: uuid.UUID) -> tuple[str, int]:
    now = datetime.now(UTC)
    ttl = settings.platform_access_ttl_min
    payload = {
        "sub": str(admin_id),
        "typ": "platform",
        "iss": settings.jwt_issuer,
        "aud": settings.jwt_platform_audience,
        "iat": now,
        "exp": now + timedelta(minutes=ttl),
        "jti": uuid.uuid4().hex,
    }
    return jwt.encode(payload, _key(settings), algorithm="HS256"), ttl * 60


def decode_platform_token(settings: Settings, token: str) -> uuid.UUID:
    try:
        payload = jwt.decode(
            token,
            _key(settings),
            algorithms=["HS256"],
            audience=settings.jwt_platform_audience,
            issuer=settings.jwt_issuer,
            options={"require": ["exp", "iat", "sub", "iss", "aud", "typ"]},
        )
        if payload.get("typ") != "platform":
            raise ValueError("not a platform token")
        return uuid.UUID(payload["sub"])
    except (jwt.PyJWTError, ValueError, KeyError) as exc:
        raise UnauthorizedError("Invalid or expired token", code="INVALID_TOKEN") from exc


def hash_invitation_token(token: str) -> str:
    """Invitation tokens are 256-bit random values, so a plain SHA-256 is sufficient."""
    return hashlib.sha256(token.encode()).hexdigest()

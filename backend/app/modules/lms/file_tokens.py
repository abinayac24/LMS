"""Short-lived signed URLs for learning-resource bytes.

``<video>``, ``<img>`` and download links cannot send the in-memory bearer token, so the API hands
out a signed token (``?token=``). It is deliberately NOT an access token: a different audience and
a key derived from the access secret with its own label, so neither kind decodes as the other. The
token only says WHO asked for WHICH file and why (``view`` / ``download``); it grants nothing by
itself. Every use re-checks tenant (must equal the host's), membership, session and live
authorisation, so revoking access, unpublishing or deleting takes effect immediately. A leaked URL
is usable only for its short lifetime, and only by passing those same checks as the same user.
The query parameter is named ``token``, which both gateways already redact from their logs.
"""

import hashlib
import hmac
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Literal

import jwt

from app.core.config import Settings
from app.core.errors import UnauthorizedError

_LABEL = b"agnohire-lms-file-token-v1"
_AUDIENCE = "agnohire-lms-file"
Purpose = Literal["view", "download", "preview"]


@dataclass(frozen=True)
class FileClaims:
    tenant_id: uuid.UUID
    user_id: uuid.UUID
    membership_id: uuid.UUID
    session_id: uuid.UUID
    file_id: uuid.UUID
    purpose: Purpose


def _key(settings: Settings) -> bytes:
    secret = settings.jwt_access_secret.get_secret_value().encode()
    return hmac.new(secret, _LABEL, hashlib.sha256).digest()


def create_file_token(
    settings: Settings,
    *,
    tenant_id: uuid.UUID,
    user_id: uuid.UUID,
    membership_id: uuid.UUID,
    session_id: uuid.UUID,
    file_id: uuid.UUID,
    purpose: Purpose,
) -> tuple[str, datetime]:
    now = datetime.now(UTC)
    expires = now + timedelta(seconds=settings.lms_file_url_ttl_seconds)
    payload = {
        "typ": "lms-file",
        "sub": str(user_id),
        "tid": str(tenant_id),
        "mid": str(membership_id),
        "sid": str(session_id),
        "fid": str(file_id),
        "pur": purpose,
        "iss": settings.jwt_issuer,
        "aud": _AUDIENCE,
        "iat": now,
        "exp": expires,
    }
    return jwt.encode(payload, _key(settings), algorithm="HS256"), expires


def decode_file_token(settings: Settings, token: str) -> FileClaims:
    try:
        payload = jwt.decode(
            token,
            _key(settings),
            algorithms=["HS256"],
            audience=_AUDIENCE,
            issuer=settings.jwt_issuer,
            options={"require": ["exp", "iat", "sub", "tid", "mid", "sid", "fid", "pur", "typ"]},
        )
        if payload.get("typ") != "lms-file" or payload.get("pur") not in (
            "view",
            "download",
            "preview",
        ):
            raise ValueError("not a file token")
        return FileClaims(
            tenant_id=uuid.UUID(payload["tid"]),
            user_id=uuid.UUID(payload["sub"]),
            membership_id=uuid.UUID(payload["mid"]),
            session_id=uuid.UUID(payload["sid"]),
            file_id=uuid.UUID(payload["fid"]),
            purpose=payload["pur"],
        )
    except (jwt.PyJWTError, ValueError, KeyError) as exc:
        raise UnauthorizedError("Invalid or expired link", code="INVALID_FILE_TOKEN") from exc

"""Invitation tokens (ADR-0026).

    token = "<invitation_id>.<base64url(HMAC-SHA256(key, "<invitation_id>:<token_version>"))>"

The database stores only `sha256(token)`. Because the secret half is derived from a server key, the
token can be recomputed when an email must be sent without ever storing it, and bumping the
version (a resend) produces a different token, which kills the old one. The key is as sensitive as
the JWT signing key and is kept separate from it. A token is looked up by its hash, so possession
of the full token is the only way to find an invitation.
"""

import base64
import hashlib
import hmac
from uuid import UUID

from app.core.config import Settings, get_settings

MIN_KEY_LENGTH = 32
_MAX_TOKEN_LENGTH = 200  # a real token is 36 + 1 + 43 characters


def invitation_key(settings: Settings | None = None) -> str:
    cfg = settings or get_settings()
    if cfg.invitation_token_key is None:
        raise RuntimeError("AGNOHIRE_INVITATION_TOKEN_KEY is not configured")
    key = cfg.invitation_token_key.get_secret_value()
    if len(key) < MIN_KEY_LENGTH:
        raise RuntimeError(
            f"AGNOHIRE_INVITATION_TOKEN_KEY must be at least {MIN_KEY_LENGTH} characters"
        )
    return key


def derive_token(invitation_id: UUID, version: int, key: str) -> str:
    mac = hmac.new(key.encode(), f"{invitation_id}:{version}".encode(), hashlib.sha256).digest()
    return f"{invitation_id}.{base64.urlsafe_b64encode(mac).rstrip(b'=').decode()}"


def hash_invitation_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def invitation_id_of(token: str) -> UUID | None:
    """The invitation id a presented token CLAIMS, or None if it is not even well formed."""
    if not token or len(token) > _MAX_TOKEN_LENGTH or token.count(".") != 1:
        return None
    claimed, secret = token.split(".")
    if not secret:
        return None
    try:
        return UUID(claimed)
    except ValueError:
        return None

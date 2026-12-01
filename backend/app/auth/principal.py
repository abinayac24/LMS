"""Who is calling: validate the access token AND that its session is still live.

A JWT alone cannot be revoked, so every request also checks the session row (user-only tenant
context: a user can read only their own sessions, ADR-0025). That makes logout, "revoke this
session" and refresh-reuse revocation take effect on the very next request instead of when the
15-minute token expires. The account must also still be ACTIVE and of the surface's account type.

This module authenticates only. Which workspace the request acts in, and what it may do there,
are decided later (tenant context in Step 4, permissions in Step 3); an access token never names a
workspace (ADR-0007).
"""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import text

from app.auth.service import ACCOUNT_TYPE_FOR_AUDIENCE
from app.auth.tokens import Audience, InvalidAccessToken, decode_access_token
from app.core.exceptions import AppError
from app.tenancy.context import TenantContext
from app.tenancy.session import tenant_session


@dataclass(frozen=True)
class Principal:
    user_id: UUID
    session_id: UUID
    audience: Audience
    amr: tuple[str, ...]


_SESSION_STATE = text(
    "SELECT s.audience, s.expires_at, s.revoked_at, u.status, u.account_type"
    " FROM auth_sessions s JOIN users u ON u.id = s.user_id WHERE s.id = :session_id"
)


def _not_authenticated() -> AppError:
    # One message for every cause (missing, malformed, expired, revoked, wrong surface).
    return AppError(401, "NOT_AUTHENTICATED", "Authentication required")


def authenticate(token: str, audience: Audience) -> Principal:
    try:
        claims = decode_access_token(token, audience)
    except InvalidAccessToken as exc:
        raise _not_authenticated() from exc
    with tenant_session(TenantContext(user_id=claims.user_id)) as session:
        row = session.execute(_SESSION_STATE, {"session_id": claims.session_id}).first()
    if (
        row is None  # no such session for this user (RLS shows only their own)
        or row.audience != audience
        or row.revoked_at is not None
        or row.expires_at <= datetime.now(UTC)
        or row.status != "ACTIVE"
        or row.account_type != ACCOUNT_TYPE_FOR_AUDIENCE[audience]
    ):
        raise _not_authenticated()
    return Principal(
        user_id=claims.user_id,
        session_id=claims.session_id,
        audience=audience,
        amr=claims.amr,
    )


_tenant_bearer = HTTPBearer(auto_error=False, scheme_name="TenantBearer")
_platform_bearer = HTTPBearer(auto_error=False, scheme_name="PlatformBearer")


def _make_dependency(
    audience: Audience, bearer: HTTPBearer
) -> Callable[[HTTPAuthorizationCredentials | None], Principal]:
    def dependency(
        credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
    ) -> Principal:
        if credentials is None:
            raise _not_authenticated()
        return authenticate(credentials.credentials, audience)

    return dependency


get_tenant_principal = _make_dependency("tenant", _tenant_bearer)
get_platform_principal = _make_dependency("platform", _platform_bearer)

TenantPrincipal = Annotated[Principal, Depends(get_tenant_principal)]
PlatformPrincipal = Annotated[Principal, Depends(get_platform_principal)]

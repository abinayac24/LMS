"""The platform actor: a Super Admin is someone who passes ALL of these checks, on every request.

1. The access token has the `platform` audience (a tenant token is useless here).
2. Its session is still live and the account is an ACTIVE platform account (`authenticate`).
3. The user holds at least one ACTIVE platform-scope role assignment right now: status ACTIVE, not
   soft-deleted, not past `expires_at`, and the role itself not soft-deleted.

Check 3 is re-evaluated per request, so revoking, suspending or expiring an assignment takes effect
on the next call even though the access token is still valid. A platform account WITHOUT such an
assignment can log in and manage its own sessions (those need only a principal) but is refused
everything else with one generic 403.

Reads go through the user-only tenant context (the `ra_app_self_select` policy: own rows only), so
no platform-role database access is involved in deciding who the caller is. Permissions per route
(Step 3) will be layered on this actor; this module deliberately decides nothing from role NAMES.
"""

from dataclasses import dataclass
from typing import Annotated
from uuid import UUID

from fastapi import Depends, Request
from sqlalchemy import text

from app.audit.denied import record_access_denied
from app.auth.principal import PlatformPrincipal, Principal
from app.core.client import client_ip
from app.core.exceptions import AppError
from app.core.responses import get_request_id
from app.tenancy.context import TenantContext
from app.tenancy.session import tenant_session

_ACTIVE_PLATFORM_ROLES = text(
    "SELECT r.code FROM role_assignments ra JOIN roles r ON r.id = ra.role_id"
    " WHERE ra.user_id = :user_id AND ra.scope = 'platform' AND ra.status = 'ACTIVE'"
    " AND ra.deleted_at IS NULL AND (ra.expires_at IS NULL OR ra.expires_at > now())"
    " AND r.deleted_at IS NULL ORDER BY r.code"
)


@dataclass(frozen=True)
class PlatformActor:
    user_id: UUID
    session_id: UUID
    # Informational (shown to the UI); never branch on these, use permissions (Step 3).
    role_codes: tuple[str, ...]


def load_platform_actor(principal: Principal) -> PlatformActor | None:
    """The actor for `principal`, or None when no platform assignment is active right now."""
    with tenant_session(TenantContext(user_id=principal.user_id)) as session:
        codes = tuple(
            row.code
            for row in session.execute(_ACTIVE_PLATFORM_ROLES, {"user_id": principal.user_id})
        )
    if not codes:
        return None
    return PlatformActor(
        user_id=principal.user_id, session_id=principal.session_id, role_codes=codes
    )


def get_platform_actor(request: Request, principal: PlatformPrincipal) -> PlatformActor:
    actor = load_platform_actor(principal)
    if actor is None:
        record_access_denied(
            user_id=principal.user_id,
            surface="platform",
            reason="no_active_platform_role",
            resource_type="platform",
            request_id=get_request_id(request),
            ip=client_ip(request),
        )
        raise AppError(403, "PLATFORM_ACCESS_DENIED", "Platform access denied")
    return actor


PlatformActorDep = Annotated[PlatformActor, Depends(get_platform_actor)]

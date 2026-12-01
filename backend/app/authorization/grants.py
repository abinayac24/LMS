"""Load a user's CURRENT grants from the database, on every request (no caching).

A grant exists only while all of these hold, evaluated against the database clock at query time:
the assignment is ACTIVE, not soft-deleted and not past `expires_at`, and its role is not
soft-deleted. So revoking, suspending, expiring or deleting an assignment (or changing a role's
permissions) takes effect on the very next request, even with the same access token.

Reads run under row-level security, so a caller can only ever see what its context allows:
- platform grants: the user-only context (own assignments; system platform roles, and custom
  platform roles the user holds, are readable there: ADR-0029 as amended by ADR-0037);
- tenant grants: the full organization/workspace/user context. Organization-scope grants of the
  user's organization and workspace-scope grants of the user's workspace are loaded; nothing else.
"""

from typing import Any
from uuid import UUID

from sqlalchemy import Row, text

from app.authorization.policy import Grant, Scope
from app.tenancy.context import TenantContext
from app.tenancy.session import tenant_session

_LIVE = (
    " ra.user_id = :user_id AND ra.status = 'ACTIVE' AND ra.deleted_at IS NULL"
    " AND (ra.expires_at IS NULL OR ra.expires_at > now()) AND r.deleted_at IS NULL"
)
_SELECT = (
    "SELECT p.code AS permission, ra.scope, ra.organization_id, ra.workspace_id,"
    " ra.resource_ids, rp.conditions, ra.expires_at"
    " FROM role_assignments ra"
    " JOIN roles r ON r.id = ra.role_id"
    " JOIN role_permissions rp ON rp.role_id = r.id"
    " JOIN permissions p ON p.id = rp.permission_id"
    " WHERE"
)
_PLATFORM_GRANTS = text(f"{_SELECT}{_LIVE} AND ra.scope = 'platform' ORDER BY p.code")
_TENANT_GRANTS = text(
    f"{_SELECT}{_LIVE} AND ("
    "(ra.scope = 'organization' AND ra.organization_id = :organization_id)"
    " OR (ra.scope = 'workspace' AND ra.workspace_id = :workspace_id"
    " AND ra.organization_id = :organization_id)) ORDER BY p.code"
)


def _allow_lists(raw: object) -> dict[str, tuple[str, ...]]:
    """`resource_ids` as a typed mapping. A malformed entry becomes an EMPTY list (matches
    nothing), so bad data can only narrow access, never widen it."""
    if not isinstance(raw, dict):
        return {}
    lists: dict[str, tuple[str, ...]] = {}
    for resource_type, ids in raw.items():
        if isinstance(ids, list) and all(isinstance(i, str) for i in ids):
            lists[str(resource_type)] = tuple(ids)
        else:
            lists[str(resource_type)] = ()
    return lists


def _to_grant(row: Row[Any]) -> Grant:
    values = row._mapping
    conditions = values["conditions"]
    return Grant(
        permission=values["permission"],
        scope=_scope(values["scope"]),
        organization_id=values["organization_id"],
        workspace_id=values["workspace_id"],
        resource_ids=_allow_lists(values["resource_ids"]),
        # A non-object condition set can only deny (an unknown key never passes).
        conditions=conditions if isinstance(conditions, dict) else {"malformed": True},
        expires_at=values["expires_at"],
    )


def _scope(value: object) -> Scope:
    if value == "platform":
        return "platform"
    if value == "organization":
        return "organization"
    if value == "workspace":
        return "workspace"
    raise ValueError(f"unknown assignment scope: {value!r}")


def load_platform_grants(user_id: UUID) -> list[Grant]:
    with tenant_session(TenantContext(user_id=user_id)) as session:
        return [_to_grant(row) for row in session.execute(_PLATFORM_GRANTS, {"user_id": user_id})]


def load_tenant_grants(context: TenantContext) -> list[Grant]:
    """Grants of `context.user_id` inside the (trusted, already verified) organization/workspace.

    The caller must have proven membership first (Step 4). An organization-only context loads
    organization-scope grants only; a workspace context loads both kinds.
    """
    if context.user_id is None or context.organization_id is None:
        raise ValueError("a tenant grant lookup needs a user and an organization")
    with tenant_session(context) as session:
        rows = session.execute(
            _TENANT_GRANTS,
            {
                "user_id": context.user_id,
                "organization_id": context.organization_id,
                "workspace_id": context.workspace_id,
            },
        )
        return [_to_grant(row) for row in rows]

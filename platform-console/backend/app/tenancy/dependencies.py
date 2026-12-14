"""`get_workspace_access`: the one place a request becomes a workspace-bearing tenant context.

    @router.get("/workspaces/{workspace_id}/things")
    def things(access: WorkspaceAccessDep): ...
    with access.session() as session: ...        # RLS context = this user, this workspace

The path workspace id is a CLAIM, never a fact. It is proven in two steps, both read-only:

1. Membership, in a USER-ONLY context: the caller's own `workspace_memberships` row for that
   workspace must be ACTIVE and not deleted (RLS shows a user only their own rows). The
   organization id is taken from that database row, never from the request.
2. State, in the FULL context that row justifies: the workspace and its organization must both be
   ACTIVE and not deleted.

Everything that fails, for any reason, is the same `403 WORKSPACE_ACCESS_DENIED`: not a member,
the workspace does not exist, the membership is invited/suspended/removed/deleted, the workspace
or its organization is suspended or inactive. An organization membership alone never opens a
workspace (only a workspace membership does). So the response never reveals which tenants exist
or why access was refused.

No timing oracle: every outcome runs the SAME sequence of statements. A miss in step 1 still runs
the step 2 query (in the user-only context, where row-level security returns nothing), so success,
not-a-member and nonexistent are indistinguishable by the work done. A test pins the statement
sequence; wall-clock time is not asserted (it would be flaky) and is not a guarantee, only the
shape of the work is.

Route code never builds a `TenantContext` itself (a test pins this): it receives `access.context`
and opens sessions with `access.session()`.
"""

from contextlib import AbstractContextManager
from dataclasses import dataclass
from typing import Annotated
from uuid import UUID

from fastapi import Depends, Request
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.audit.denied import record_access_denied
from app.auth.principal import Principal, TenantPrincipal
from app.authorization.policy import Grant
from app.core.client import client_ip
from app.core.exceptions import AppError
from app.core.rate_limit import limit_tenant
from app.core.responses import get_request_id
from app.tenancy.context import TenantContext
from app.tenancy.session import tenant_session

_MEMBERSHIP = text(
    "SELECT organization_id, workspace_id FROM workspace_memberships"
    " WHERE workspace_id = :workspace_id AND user_id = :user_id"
    " AND status = 'ACTIVE' AND deleted_at IS NULL"
)
_STATE = text(
    "SELECT w.status AS workspace_status, o.status AS organization_status"
    " FROM workspaces w JOIN organizations o ON o.id = w.organization_id"
    " WHERE w.id = :workspace_id AND w.organization_id = :organization_id"
    " AND w.deleted_at IS NULL AND o.deleted_at IS NULL"
)
# Used for the step 2 query when step 1 found nothing: matches no organization, so it returns no
# rows, but it is the same statement as the real one.
_NO_ORGANIZATION = UUID(int=0)


@dataclass(frozen=True)
class WorkspaceAccess:
    """A verified workspace request: who, and which organization/workspace they act in."""

    principal: Principal
    organization_id: UUID
    workspace_id: UUID
    context: TenantContext
    # Filled by `require_permission` (loaded once per request); None until then.
    grants: tuple[Grant, ...] | None = None
    # For audit of later refusals in the same request.
    request_id: str | None = None
    ip: str | None = None

    def session(self) -> AbstractContextManager[Session]:
        """A transaction on the app role with THIS verified context applied."""
        return tenant_session(self.context)


def workspace_access_denied() -> AppError:
    return AppError(403, "WORKSPACE_ACCESS_DENIED", "Workspace access denied")


def resolve_workspace_access(
    principal: Principal,
    workspace_id: UUID,
    *,
    request_id: str | None = None,
    ip: str | None = None,
) -> WorkspaceAccess:
    """Prove that `principal` may act in `workspace_id`, or raise the uniform 403."""
    with tenant_session(TenantContext(user_id=principal.user_id)) as session:
        membership = session.execute(
            _MEMBERSHIP, {"workspace_id": workspace_id, "user_id": principal.user_id}
        ).first()

    if membership is None:
        context = TenantContext(user_id=principal.user_id)
        organization_id = _NO_ORGANIZATION
    else:
        organization_id = membership.organization_id
        context = TenantContext(
            organization_id=organization_id,
            workspace_id=workspace_id,
            user_id=principal.user_id,
        )
    with tenant_session(context) as session:
        state = session.execute(
            _STATE, {"workspace_id": workspace_id, "organization_id": organization_id}
        ).first()

    reason: str | None = None
    if membership is None:
        reason = "no_membership"  # includes "no such workspace": indistinguishable
    elif state is None or state.workspace_status != "ACTIVE":
        reason = "workspace_inactive"
    elif state.organization_status != "ACTIVE":
        reason = "organization_inactive"
    if reason is not None:
        # The client always gets the same answer; the audit trail records the real reason.
        # The workspace id is only what the client NAMED, so it is stored as a claim, with
        # no organization/workspace columns (those are for verified ids only).
        record_access_denied(
            user_id=principal.user_id,
            surface="tenant",
            reason=reason,
            resource_type="workspace",
            claimed_id=workspace_id,
            request_id=request_id,
            ip=ip,
        )
        raise workspace_access_denied()
    # Only a proven member spends the tenant's per-user budget (fails open if Redis is down).
    limit_tenant(organization_id, workspace_id, principal.user_id)
    return WorkspaceAccess(
        principal=principal,
        organization_id=organization_id,
        workspace_id=workspace_id,
        context=context,
        request_id=request_id,
        ip=ip,
    )


def get_workspace_access(
    request: Request, workspace_id: UUID, principal: TenantPrincipal
) -> WorkspaceAccess:
    # `workspace_id` is the path parameter of the route this dependency is used on.
    return resolve_workspace_access(
        principal,
        workspace_id,
        request_id=get_request_id(request),
        ip=client_ip(request),
    )


WorkspaceAccessDep = Annotated[WorkspaceAccess, Depends(get_workspace_access)]

__all__ = [
    "WorkspaceAccess",
    "WorkspaceAccessDep",
    "get_workspace_access",
    "resolve_workspace_access",
    "workspace_access_denied",
]

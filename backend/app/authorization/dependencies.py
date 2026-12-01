"""`require_platform_permission`: the route-level gate for the Super Admin surface.

    gate = Depends(require_platform_permission("organization.view_all"))
    @router.get("/organizations", dependencies=[gate])

or, to also receive the actor:

    actor: Annotated[PlatformActor, Depends(require_platform_permission("organization.view_all"))]

It sits on top of the platform actor (platform audience + live session + an ACTIVE platform
assignment, all re-checked per request), then loads the CURRENT grants and evaluates the policy.
A denial is one uniform 403 that never says which permission was missing.

Every permitted request also spends the caller's platform budget (reads and writes separately,
`rate_limit.limit_platform`), so every platform route is rate limited by construction.
The tenant counterpart is `require_permission`, below: it sits on the verified workspace context
(app/tenancy/dependencies.py) and also returns the loaded grants for record-level `authorize`.
"""

from collections.abc import Callable
from dataclasses import replace
from typing import Annotated

from fastapi import Depends, Request

from app.audit.denied import record_access_denied
from app.authorization.grants import load_platform_grants, load_tenant_grants
from app.authorization.policy import Resource, Subject, evaluate, split_code
from app.core.client import client_ip
from app.core.exceptions import AppError
from app.core.rate_limit import limit_platform
from app.core.responses import get_request_id
from app.platform_admin.actor import PlatformActor, get_platform_actor
from app.tenancy.dependencies import WorkspaceAccess, get_workspace_access

_SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})


def permission_denied() -> AppError:
    return AppError(403, "PERMISSION_DENIED", "You do not have permission to do this")


def require_platform_permission(
    code: str,
) -> Callable[[Request, PlatformActor], PlatformActor]:
    # A malformed code is a programming error: fail when the route is defined, not per request.
    resource_type, _verb = split_code(code)

    def dependency(
        request: Request, actor: Annotated[PlatformActor, Depends(get_platform_actor)]
    ) -> PlatformActor:
        decision = evaluate(
            Subject(actor.user_id),
            code,
            Resource(type=resource_type),
            load_platform_grants(actor.user_id),
        )
        if not decision.allowed:
            record_access_denied(
                user_id=actor.user_id,
                surface="platform",
                reason=decision.reason,
                resource_type=resource_type,
                permission=code,
                request_id=get_request_id(request),
                ip=client_ip(request),
            )
            raise permission_denied()
        # Counted only AFTER the permission check, so a refused request never spends the budget.
        limit_platform(actor.user_id, write=request.method not in _SAFE_METHODS)
        return actor

    return dependency


def actor_holds(actor: PlatformActor, code: str) -> bool:
    """Whether `actor` may do `code` (no audit, no refusal): to shape a response by what the
    caller is allowed to see, e.g. effective permissions only for `role_assignment.view_all`."""
    resource_type, _verb = split_code(code)
    decision = evaluate(
        Subject(actor.user_id),
        code,
        Resource(type=resource_type),
        load_platform_grants(actor.user_id),
    )
    return decision.allowed


def _audit_denied(access: WorkspaceAccess, code: str, resource_type: str, reason: str) -> None:
    # Organization and workspace ids here are the VERIFIED ones from the access context.
    record_access_denied(
        user_id=access.principal.user_id,
        surface="tenant",
        reason=reason,
        resource_type=resource_type,
        permission=code,
        organization_id=access.organization_id,
        workspace_id=access.workspace_id,
        request_id=access.request_id,
        ip=access.ip,
    )


def require_permission(code: str) -> Callable[[WorkspaceAccess], WorkspaceAccess]:
    """Gate a workspace route on `code`, evaluated for the verified workspace as a whole.

    The resource is built from the VERIFIED context (organization and workspace the database
    proved), never from the request. Grants are loaded once here and carried on the returned
    access so record-level checks in the route (`authorize`) do not reload them.
    """
    resource_type, _verb = split_code(code)

    def dependency(
        access: Annotated[WorkspaceAccess, Depends(get_workspace_access)],
    ) -> WorkspaceAccess:
        grants = tuple(load_tenant_grants(access.context))
        decision = evaluate(
            Subject(access.principal.user_id),
            code,
            Resource(
                type=resource_type,
                organization_id=access.organization_id,
                workspace_id=access.workspace_id,
            ),
            grants,
        )
        if not decision.allowed:
            _audit_denied(access, code, resource_type, decision.reason)
            raise permission_denied()
        return replace(access, grants=grants)

    return dependency


def authorize(access: WorkspaceAccess, code: str, resource: Resource) -> None:
    """Record-level check inside a route: raise the uniform 403 unless `access` may do `code`.

    `resource` must describe a record the SERVER loaded (its own organization, workspace, owner and
    status), never ids copied from the request. Grants are loaded here if the route did not use
    `require_permission` first.
    """
    grants = (
        access.grants if access.grants is not None else tuple(load_tenant_grants(access.context))
    )
    decision = evaluate(Subject(access.principal.user_id), code, resource, grants)
    if not decision.allowed:
        _audit_denied(access, code, resource.type, decision.reason)
        raise permission_denied()

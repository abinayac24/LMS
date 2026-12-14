"""Enforcement entry point: refuse a request the institution's plan does not allow (Phase 4).

Called from `api.deps.build_auth_context`, i.e. AFTER the caller is authenticated, because the rule
depends on who is asking (staff or student). The cheap `entitlement_gate` router dependency keeps
recording what a plan would block in `report_only` mode; this one refuses, but only for institutions
whose enforcement switch is on.

Fail-open: when the snapshot cannot be loaded (Redis and database down) `resolver.load` answers None
and nothing is refused, exactly like an institution without a plan.
"""

from fastapi import Request

from app.core.errors import ForbiddenError
from app.entitlements import access, resolver
from app.modules.tenants.resolver import TenantInfo


async def enforce_request(request: Request, tenant: TenantInfo, user_type: str) -> None:
    snapshot = await resolver.load(request.app, tenant.id)
    refusal = access.decide(snapshot, request.method, request.url.path, user_type)
    if refusal is not None:
        raise ForbiddenError(refusal.message, code=refusal.code)

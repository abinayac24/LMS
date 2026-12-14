"""The entitlement gate: a request for a feature the institution's plan does not include.

PHASE 1 IS REPORT-ONLY. The gate never refuses anything: when a plan would have blocked the request
it records that (a log line and a per-tenant Redis counter the console can read) and lets it through.
Enforcement is a later, separate phase and will extend this one function, so no route changes again.

Not an authorization marker (those decide *who*; this decides *which product features*), so the
"one marker per route" rule is unaffected.
"""

from fastapi import Depends, Request

from app.api.deps import get_tenant
from app.entitlements import resolver
from app.entitlements.catalog import features_for
from app.modules.tenants.resolver import TenantInfo


async def entitlement_gate(request: Request, tenant: TenantInfo = Depends(get_tenant)) -> None:
    needed = features_for(request.method, request.url.path)
    if not needed:
        return
    snapshot = await resolver.load(request.app, tenant.id)
    if snapshot is None:  # no plan assigned: unrestricted
        return
    features = snapshot.get("features", {})
    missing = [name for name in needed if not features.get(name, {}).get("included", True)]
    if missing:
        await resolver.record_would_block(request.app, tenant.id, missing)

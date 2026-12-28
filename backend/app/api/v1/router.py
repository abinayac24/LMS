"""Versioned API router (``/api/v1``).

Each domain module exposes a ``router`` and is registered here. Future modules
(lms, training, assessments, placement, ...) are added with one ``include_router`` line.
Every operation must declare an authorization marker (see ``app.authz.dependencies``).
"""

from fastapi import APIRouter, Depends

from app.entitlements.gate import entitlement_gate
from app.modules.audit.router import router as audit_router
from app.modules.assessments.router import router as assessments_router
from app.modules.auth.router import router as auth_router
from app.modules.console.onboarding import onboarding_router
from app.modules.console.router import router as console_router
from app.modules.health.router import router as health_router
from app.modules.institution.router import router as institution_router
from app.modules.institution.scoping import register_hierarchy_authz
from app.modules.lms.router import router as lms_router
from app.modules.notifications.inbox import router as inbox_router
from app.modules.notifications.router import router as notifications_router
from app.modules.people.router import router as people_router
from app.modules.plan.router import router as plan_router

# ABAC: teach the authorization engine how institution resources nest (once per process).
register_hierarchy_authz()

api_v1_router = APIRouter()
api_v1_router.include_router(health_router)
api_v1_router.include_router(auth_router)
# Plan entitlements (Phase 1: REPORT-ONLY, never refuses): attached to the routers whose features
# a plan can include. See app.entitlements.
_gated = [Depends(entitlement_gate)]
api_v1_router.include_router(institution_router, dependencies=_gated)
api_v1_router.include_router(people_router, dependencies=_gated)
api_v1_router.include_router(lms_router, dependencies=_gated)
api_v1_router.include_router(assessments_router, dependencies=_gated)
api_v1_router.include_router(notifications_router, dependencies=_gated)
api_v1_router.include_router(inbox_router)
api_v1_router.include_router(plan_router)
api_v1_router.include_router(audit_router)
api_v1_router.include_router(onboarding_router)
api_v1_router.include_router(console_router)

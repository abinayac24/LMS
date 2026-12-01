"""Versioned API router (``/api/v1``).

Each domain module exposes a ``router`` and is registered here. Future modules
(lms, training, assessments, placement, ...) are added with one ``include_router`` line.
Every operation must declare an authorization marker (see ``app.authz.dependencies``).
"""

from fastapi import APIRouter

from app.modules.audit.router import router as audit_router
from app.modules.auth.router import router as auth_router
from app.modules.health.router import router as health_router
from app.modules.institution.router import router as institution_router
from app.modules.institution.scoping import register_hierarchy_authz
from app.modules.lms.router import router as lms_router
from app.modules.notifications.inbox import router as inbox_router
from app.modules.notifications.router import router as notifications_router
from app.modules.people.router import router as people_router
from app.modules.platform.router import onboarding_router
from app.modules.platform.router import router as platform_router

# ABAC: teach the authorization engine how institution resources nest (once per process).
register_hierarchy_authz()

api_v1_router = APIRouter()
api_v1_router.include_router(health_router)
api_v1_router.include_router(auth_router)
api_v1_router.include_router(institution_router)
api_v1_router.include_router(people_router)
api_v1_router.include_router(lms_router)
api_v1_router.include_router(notifications_router)
api_v1_router.include_router(inbox_router)
api_v1_router.include_router(audit_router)
api_v1_router.include_router(onboarding_router)
api_v1_router.include_router(platform_router)

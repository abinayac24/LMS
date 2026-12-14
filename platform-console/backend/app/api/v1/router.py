from fastapi import APIRouter

from app.api.v1 import (
    health,
    internal_institution,
    invitations,
    platform_analytics,
    platform_audit,
    platform_authorization,
    platform_billing,
    platform_dashboard,
    platform_invitations,
    platform_licenses,
    platform_notifications,
    platform_organizations,
    platform_plan_requests,
    platform_plans,
    platform_roles,
    platform_subscriptions,
    platform_users,
    webhooks,
)
from app.api.v1.auth import platform_auth_router, tenant_auth_router
from app.core.responses import ERROR_RESPONSES

API_V1_PREFIX = "/api/v1"

api_router = APIRouter(prefix=API_V1_PREFIX, responses=ERROR_RESPONSES)
api_router.include_router(health.router)
api_router.include_router(tenant_auth_router)
api_router.include_router(platform_auth_router)
api_router.include_router(invitations.router)
api_router.include_router(platform_invitations.router)
api_router.include_router(platform_users.router)
api_router.include_router(platform_roles.router)
api_router.include_router(platform_organizations.router)
api_router.include_router(platform_authorization.router)
api_router.include_router(platform_notifications.router)
api_router.include_router(platform_dashboard.router)
api_router.include_router(platform_plans.router)
api_router.include_router(platform_subscriptions.router)
api_router.include_router(platform_plan_requests.router)
api_router.include_router(platform_licenses.router)
api_router.include_router(platform_analytics.router)
api_router.include_router(platform_billing.router)
api_router.include_router(internal_institution.router)
api_router.include_router(platform_audit.router)
api_router.include_router(webhooks.router)
# Only platform routes live here (/api/v1/platform/...). The reference's workspace routes were not
# mounted: their tables belong to the Workspace module, which is not built, and customers' people
# use the institution app (the LMS).

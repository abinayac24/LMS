from fastapi import APIRouter

from app.api.v1 import (
    health,
    invitations,
    platform_authorization,
    platform_dashboard,
    platform_invitations,
    platform_notifications,
    platform_organizations,
    platform_roles,
    platform_users,
    workspace_invitations,
    workspaces,
)
from app.api.v1.auth import platform_auth_router, tenant_auth_router
from app.core.responses import ERROR_RESPONSES

API_V1_PREFIX = "/api/v1"

api_router = APIRouter(prefix=API_V1_PREFIX, responses=ERROR_RESPONSES)
api_router.include_router(health.router)
api_router.include_router(tenant_auth_router)
api_router.include_router(platform_auth_router)
api_router.include_router(invitations.router)
api_router.include_router(workspaces.router)
api_router.include_router(workspace_invitations.router)
api_router.include_router(platform_invitations.router)
api_router.include_router(platform_users.router)
api_router.include_router(platform_roles.router)
api_router.include_router(platform_organizations.router)
api_router.include_router(platform_authorization.router)
api_router.include_router(platform_notifications.router)
api_router.include_router(platform_dashboard.router)
# Tenant routes live under /api/v1/workspaces/{workspace_id}/... (each depends on
# WorkspaceAccessDep) and platform routes under /api/v1/platform/... (ADR-0007).

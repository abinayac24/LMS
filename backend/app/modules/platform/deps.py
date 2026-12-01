"""Platform authorization.

``require_platform_admin`` is the ONE marker for platform routes (the route-marker test counts it
like any other marker). It is independent of tenant RBAC: no tenant is resolved, no permission
catalogue is consulted, and an Institution Admin token is rejected because it neither decodes with
the platform key/audience nor names a platform admin.

The session handed to platform handlers carries the ``app.platform`` flag (``bind_platform``) and
NO tenant: tenant data is reachable only after the handler names a tenant explicitly.
"""

import uuid
from collections.abc import AsyncIterator
from dataclasses import dataclass

import structlog
from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_request_meta, get_settings_dep
from app.authz.dependencies import AUTHZ_MARKER
from app.core.config import Settings
from app.core.errors import ForbiddenError, UnauthorizedError
from app.db.tenant_context import bind_platform
from app.modules.audit.service import RequestMeta
from app.modules.platform.models import PlatformAdmin
from app.modules.platform.security import decode_platform_token


async def get_platform_db(request: Request) -> AsyncIterator[AsyncSession]:
    async with request.app.state.session_factory() as session:
        await bind_platform(session)
        try:
            yield session
        finally:
            if session.in_transaction():
                await session.rollback()


@dataclass
class PlatformContext:
    db: AsyncSession
    admin_id: uuid.UUID
    admin_email: str
    admin_name: str
    settings: Settings
    meta: RequestMeta


def _bearer(request: Request) -> str | None:
    scheme, _, token = request.headers.get("authorization", "").partition(" ")
    return token.strip() if scheme.lower() == "bearer" and token.strip() else None


async def require_platform_admin(
    request: Request,
    db: AsyncSession = Depends(get_platform_db),
    settings: Settings = Depends(get_settings_dep),
    meta: RequestMeta = Depends(get_request_meta),
) -> PlatformContext:
    token = _bearer(request)
    if token is None:
        raise UnauthorizedError()
    admin_id = decode_platform_token(settings, token)
    admin = await db.get(PlatformAdmin, admin_id)
    if admin is None:
        raise UnauthorizedError("Session is no longer valid", code="SESSION_INVALID")
    if admin.status != "active":
        raise ForbiddenError("Account is not active", code="ACCOUNT_INACTIVE")
    structlog.contextvars.bind_contextvars(platform_admin_id=str(admin.id))
    return PlatformContext(db, admin.id, admin.email, admin.full_name, settings, meta)


setattr(require_platform_admin, AUTHZ_MARKER, "platform")

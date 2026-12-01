"""Job authorization for background work done on behalf of a user.

A worker has no request, no bearer token and no login session. This module re-creates, from the
database, the checks ``api.deps.build_auth_context`` performs per request, so a job can only do what
its initiating user may do *now*:

* the tenant id and user id come from the job's trusted, server-side record (never from an uploaded
  package or any file content) and the tenant must still be ``active``;
* the session is bound with ``bind_tenant`` (forced RLS) before anything is read;
* the user must still hold an ``active`` membership in that tenant and an ``active`` account, and
  must not be waiting on the first-login password change (same rules as the API);
* the permissions the job needs are required through the normal authorizer, so RBAC and scope are
  the ones the web API uses (no second implementation).

Lifecycle of a long job (see ``docs/CONTENT_IMPORT_EXECUTION_READINESS.md``):

1. ``JobAuthorization.start(...)`` once, when the job starts: full checks, returns the context.
2. ``await job.revalidate()`` at the start of every logical chunk (for example every course or
   every N lessons, before the chunk's first service call). It repeats the tenant, membership,
   account-state and permission checks against the database and replaces ``ctx.authz`` with a FRESH
   authorizer: an ``Authorizer`` memoizes grants for its lifetime, so reusing the original would
   never notice a revoked role. Grants come from the Redis cache, which every grant change already
   invalidates (``people/access.py``), or from the database when there is no cache.
3. Individual service calls do NOT re-query authorization state; they keep their own scope checks
   (``course_for`` etc.), which run against the context's current authorizer.

Revalidation raises (``TenantError`` / ``ForbiddenError``); the job must stop and report failure.
It never re-authenticates or extends anything: there is no token or session to refresh, and none is
invented. The caller owns the session and the transaction (commit per chunk; the check reads the
latest committed state because PostgreSQL runs at READ COMMITTED).
"""

import uuid
from collections.abc import Iterable
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.authz.context import AuthContext
from app.authz.engine import build_authorizer
from app.core.config import Settings
from app.core.errors import ForbiddenError, TenantError
from app.db.tenant_context import bind_tenant
from app.modules.audit.bulk import BulkAuditCollector
from app.modules.audit.service import RequestMeta
from app.modules.identity.repository import ActiveMember, load_active_member
from app.modules.tenants.models import Tenant
from app.modules.tenants.resolver import TenantInfo

# A job has no login session; this id never matches a session row and the session flags that
# ``load_active_member`` derives from it are intentionally ignored.
_NO_SESSION = uuid.UUID(int=0)


async def _check_principal(
    session: AsyncSession, tenant_id: uuid.UUID, user_id: uuid.UUID
) -> tuple[Tenant, ActiveMember]:
    tenant = await session.scalar(select(Tenant).where(Tenant.id == tenant_id))
    if tenant is None or tenant.status != "active":
        raise TenantError("This institution is not active", code="TENANT_INACTIVE")

    member = await load_active_member(session, user_id, _NO_SESSION)
    if member is None:
        # No membership in THIS tenant (RLS hides other tenants' memberships).
        raise ForbiddenError("The importing user no longer has access", code="ACCOUNT_INACTIVE")
    if member.membership_status != "active" or member.user_status != "active":
        raise ForbiddenError("The importing user's account is not active", code="ACCOUNT_INACTIVE")
    if member.must_change_password:
        raise ForbiddenError(
            "The importing user must change their temporary password",
            code="PASSWORD_CHANGE_REQUIRED",
        )
    return tenant, member


def _fresh_authorizer(
    session: AsyncSession,
    settings: Settings,
    redis: Any,
    tenant_id: uuid.UUID,
    user_id: uuid.UUID,
    meta: RequestMeta,
) -> Any:
    authz = build_authorizer(
        session, redis, settings.permission_cache_ttl_seconds, tenant_id, user_id
    )
    authz.meta = meta
    authz.request_path = "JOB"
    return authz


class JobAuthorization:
    """A job's authorization lifecycle: ``start`` once, ``revalidate`` before each chunk."""

    def __init__(
        self,
        ctx: AuthContext,
        settings: Settings,
        permissions: tuple[str, ...],
        redis: Any,
    ) -> None:
        self.ctx = ctx
        self._settings = settings
        self._permissions = permissions
        self._redis = redis
        self.revalidations = 0

    @classmethod
    async def start(
        cls,
        session: AsyncSession,
        settings: Settings,
        *,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        permissions: Iterable[str] = (),
        redis: Any = None,
        meta: RequestMeta | None = None,
        audit_collector: BulkAuditCollector | None = None,
    ) -> "JobAuthorization":
        """Bind ``session`` to ``tenant_id``/``user_id`` and return the job with its context.

        Raises ``TenantError`` (inactive/unknown institution) or ``ForbiddenError`` (user missing,
        deactivated, must change password, or lacking a required permission). Never commits.
        """
        await bind_tenant(session, tenant_id, user_id)  # explicit tenant context (RLS)
        tenant, member = await _check_principal(session, tenant_id, user_id)
        meta = meta or RequestMeta()
        ctx = AuthContext(
            tenant=TenantInfo(
                id=tenant.id,
                slug=tenant.slug,
                name=tenant.name,
                type=tenant.type,
                status=tenant.status,
                branding=dict(tenant.branding or {}),
            ),
            user_id=user_id,
            membership_id=member.membership_id,
            session_id=_NO_SESSION,
            user_type=member.user_type,
            email=member.email,
            full_name=member.full_name,
            db=session,
            authz=_fresh_authorizer(session, settings, redis, tenant.id, user_id, meta),
            meta=meta,
            must_change_password=False,
            audit_collector=audit_collector,
        )
        required = tuple(permissions)
        for permission in required:
            await ctx.authz.require(permission)
        return cls(ctx, settings, required, redis)

    async def revalidate(self) -> AuthContext:
        """Repeat the start-of-job checks (tenant, membership, account state, permissions) and
        swap in a fresh authorizer. Call before each logical chunk, not before each operation."""
        ctx = self.ctx
        await _check_principal(ctx.db, ctx.tenant_id, ctx.user_id)
        ctx.authz = _fresh_authorizer(
            ctx.db, self._settings, self._redis, ctx.tenant_id, ctx.user_id, ctx.meta
        )
        for permission in self._permissions:
            await ctx.authz.require(permission)
        self.revalidations += 1
        return ctx


async def build_job_context(
    session: AsyncSession,
    settings: Settings,
    *,
    tenant_id: uuid.UUID,
    user_id: uuid.UUID,
    permissions: Iterable[str] = (),
    redis: Any = None,
    meta: RequestMeta | None = None,
    audit_collector: BulkAuditCollector | None = None,
) -> AuthContext:
    """Start-of-job checks only; returns the ``AuthContext``. Use ``JobAuthorization.start`` when
    the job needs to revalidate between chunks."""
    job = await JobAuthorization.start(
        session,
        settings,
        tenant_id=tenant_id,
        user_id=user_id,
        permissions=permissions,
        redis=redis,
        meta=meta,
        audit_collector=audit_collector,
    )
    return job.ctx

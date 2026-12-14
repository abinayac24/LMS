"""Shared FastAPI dependencies: settings, tenant, request meta, bound DB session, auth context.

Dependency graph (FastAPI caches each per request, so a request has ONE session):

    get_tenant ──┐
    optional_claims ─► get_db_session ─┐
    required_claims ───────────────────┴─► get_auth_context
"""

from collections.abc import AsyncIterator

import structlog
from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.authz.context import AuthContext
from app.authz.engine import build_authorizer
from app.core.config import Settings
from app.core.context import get_correlation_id
from app.core.errors import ForbiddenError, TenantError, UnauthorizedError
from app.db.tenant_context import bind_tenant
from app.entitlements.enforce import enforce_request
from app.modules.audit.service import RequestMeta
from app.modules.auth.tokens import AccessClaims, decode_access_token
from app.modules.identity.repository import load_active_member
from app.modules.tenants.resolver import TenantInfo, resolve_tenant


def get_settings_dep(request: Request) -> Settings:
    settings: Settings = request.app.state.settings
    return settings


async def get_tenant(
    request: Request, settings: Settings = Depends(get_settings_dep)
) -> TenantInfo:
    """Resolve the tenant from the host (never from the body). Uses a short, unbound session
    that can only read the global tenant tables."""
    async with request.app.state.session_factory() as session:
        return await resolve_tenant(session, request, settings)


def get_request_meta(request: Request) -> RequestMeta:
    # request.client is already the real client: uvicorn (--proxy-headers) rewrites it from
    # X-Forwarded-For only when the TCP peer is in --forwarded-allow-ips (the reverse proxy).
    ip = request.client.host if request.client else None
    return RequestMeta(
        ip=ip,
        user_agent=request.headers.get("user-agent"),
        correlation_id=get_correlation_id(request),
    )


def _bearer_token(request: Request) -> str | None:
    header = request.headers.get("authorization", "")
    scheme, _, token = header.partition(" ")
    if scheme.lower() != "bearer" or not token.strip():
        return None
    return token.strip()


def required_claims(
    request: Request, settings: Settings = Depends(get_settings_dep)
) -> AccessClaims:
    token = _bearer_token(request)
    if token is None:
        raise UnauthorizedError()
    return decode_access_token(settings, token)


def optional_claims(
    request: Request, settings: Settings = Depends(get_settings_dep)
) -> AccessClaims | None:
    token = _bearer_token(request)
    if token is None:
        return None
    try:
        return decode_access_token(settings, token)
    except UnauthorizedError:
        return None


async def get_db_session(
    request: Request,
    tenant: TenantInfo = Depends(get_tenant),
    claims: AccessClaims | None = Depends(optional_claims),
) -> AsyncIterator[AsyncSession]:
    """Tenant-bound session. Services commit explicitly; teardown rolls back leftovers."""
    async with request.app.state.session_factory() as session:
        await bind_tenant(session, tenant.id, claims.user_id if claims else None)
        try:
            yield session
        finally:
            if session.in_transaction():
                await session.rollback()


async def get_auth_context(
    request: Request,
    tenant: TenantInfo = Depends(get_tenant),
    claims: AccessClaims = Depends(required_claims),
    db: AsyncSession = Depends(get_db_session),
    settings: Settings = Depends(get_settings_dep),
    meta: RequestMeta = Depends(get_request_meta),
) -> AuthContext:
    return await build_auth_context(request, tenant, claims, db, settings, meta)


async def build_auth_context(
    request: Request,
    tenant: TenantInfo,
    claims: AccessClaims,
    db: AsyncSession,
    settings: Settings,
    meta: RequestMeta,
) -> AuthContext:
    """Every per-request check (tenant, membership, session, account state, first-login rule) and
    the authorizer. Shared by bearer-token routes and by signed-URL routes (lms file bytes), so both
    paths enforce exactly the same rules."""
    # Layer 1: the token must belong to the tenant this host resolves to.
    if claims.tenant_id != tenant.id:
        raise TenantError("Token does not belong to this institution", code="TENANT_MISMATCH")

    # Layer 2: membership/user/session are re-validated in the database on every request,
    # so logout, suspension and refresh-family revocation take effect immediately.
    member = await load_active_member(db, claims.user_id, claims.session_id)
    if member is None or member.membership_id != claims.membership_id:
        raise UnauthorizedError("Session is no longer valid", code="SESSION_INVALID")
    if member.session_revoked or member.session_expired:
        raise UnauthorizedError("Session has ended", code="SESSION_REVOKED")
    if member.membership_status != "active" or member.user_status != "active":
        raise ForbiddenError("Account is not active", code="ACCOUNT_INACTIVE")

    # First-login rule: until the temporary password is replaced, only the profile and the
    # change-password endpoint work (enforced here, not just in the UI).
    if member.must_change_password:
        allowed = {f"{settings.api_prefix}/auth/me", f"{settings.api_prefix}/auth/change-password"}
        if request.url.path.rstrip("/") not in allowed:
            raise ForbiddenError(
                "You must change your temporary password before continuing",
                code="PASSWORD_CHANGE_REQUIRED",
            )

    # Plan enforcement (Phase 4): a no-op unless the institution's enforcement switch is on. Runs here
    # because the rule depends on who is asking (staff or student). Sign-in, /auth/me and the other
    # ungated routes are never refused (see entitlements.catalog.features_for).
    await enforce_request(request, tenant, member.user_type)

    structlog.contextvars.bind_contextvars(tenant_id=str(tenant.id), user_id=str(claims.user_id))
    authz = build_authorizer(
        db,
        getattr(request.app.state, "redis", None),
        settings.permission_cache_ttl_seconds,
        tenant.id,
        claims.user_id,
    )
    authz.meta = meta  # permission denials are audited with the request's network context
    authz.request_path = f"{request.method} {request.url.path}"
    return AuthContext(
        tenant=tenant,
        user_id=claims.user_id,
        membership_id=member.membership_id,
        session_id=claims.session_id,
        user_type=member.user_type,
        email=member.email,
        full_name=member.full_name,
        db=db,
        authz=authz,
        meta=meta,
        must_change_password=member.must_change_password,
    )


def require_csrf_header(request: Request) -> None:
    """Cookie-authenticated endpoints (refresh/logout) require a custom header. Browsers
    cannot add it cross-site without a CORS preflight, which our allow-list rejects."""
    if not request.headers.get("x-requested-with"):
        raise ForbiddenError("Missing X-Requested-With header", code="CSRF_HEADER_REQUIRED")

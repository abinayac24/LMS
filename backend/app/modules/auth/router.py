"""Authentication endpoints (``/api/v1/auth``)."""

from typing import Any

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import (
    get_db_session,
    get_request_meta,
    get_settings_dep,
    get_tenant,
    require_csrf_header,
)
from app.authz.context import AuthContext
from app.authz.dependencies import public_endpoint, require_authenticated
from app.core.config import Settings
from app.core.responses import Envelope, ok
from app.entitlements import profile as entitlements_profile
from app.entitlements import resolver as entitlements_resolver
from app.modules.audit.service import RequestMeta
from app.modules.auth import service
from app.modules.auth.cookies import clear_refresh_cookie, set_refresh_cookie
from app.modules.auth.portal import portal_of, refresh_cookie_name
from app.modules.auth.schemas import (
    ChangePasswordRequest,
    LoginRequest,
    ProfileOut,
    SessionData,
    TenantInfoOut,
)
from app.modules.tenants.resolver import TenantInfo

router = APIRouter(prefix="/auth", tags=["auth"])


@router.get(
    "/tenant-info",
    response_model=Envelope[TenantInfoOut],
    dependencies=[Depends(public_endpoint)],
    summary="Public institution branding for the login page",
)
async def tenant_info(tenant: TenantInfo = Depends(get_tenant)) -> dict[str, Any]:
    return ok(
        TenantInfoOut(
            slug=tenant.slug, name=tenant.name, type=tenant.type, branding=tenant.branding
        ).model_dump(by_alias=True)
    )


@router.post(
    "/login",
    response_model=Envelope[SessionData],
    dependencies=[Depends(public_endpoint)],
    summary="Sign in (sets the refresh cookie)",
)
async def login(
    body: LoginRequest,
    request: Request,
    response: Response,
    tenant: TenantInfo = Depends(get_tenant),
    db: AsyncSession = Depends(get_db_session),
    settings: Settings = Depends(get_settings_dep),
    meta: RequestMeta = Depends(get_request_meta),
) -> dict[str, Any]:
    data, refresh_token = await service.login(
        db,
        request.app.state.redis,
        settings,
        tenant,
        meta,
        email=body.email,
        password=body.password,
        portal=portal_of(request),
    )
    set_refresh_cookie(response, settings, refresh_token, portal_of(request))
    data.entitlements = entitlements_profile.build_block(
        await entitlements_resolver.load(request.app, tenant.id), data.user.user_type
    )
    return ok(data.model_dump(by_alias=True))


@router.post(
    "/refresh",
    response_model=Envelope[SessionData],
    dependencies=[Depends(public_endpoint), Depends(require_csrf_header)],
    summary="Rotate the refresh token and issue a new access token",
)
async def refresh(
    request: Request,
    response: Response,
    tenant: TenantInfo = Depends(get_tenant),
    db: AsyncSession = Depends(get_db_session),
    settings: Settings = Depends(get_settings_dep),
    meta: RequestMeta = Depends(get_request_meta),
) -> dict[str, Any]:
    portal = portal_of(request)
    token = request.cookies.get(refresh_cookie_name(settings, portal))
    data, new_token = await service.refresh(
        db, request.app.state.redis, settings, tenant, meta, refresh_token=token, portal=portal
    )
    set_refresh_cookie(response, settings, new_token, portal)
    data.entitlements = entitlements_profile.build_block(
        await entitlements_resolver.load(request.app, tenant.id), data.user.user_type
    )
    return ok(data.model_dump(by_alias=True))


@router.post(
    "/logout",
    status_code=204,
    dependencies=[Depends(public_endpoint), Depends(require_csrf_header)],
    summary="End the session (revokes the refresh-token family)",
)
async def logout(
    request: Request,
    response: Response,
    tenant: TenantInfo = Depends(get_tenant),
    db: AsyncSession = Depends(get_db_session),
    settings: Settings = Depends(get_settings_dep),
    meta: RequestMeta = Depends(get_request_meta),
) -> Response:
    portal = portal_of(request)
    token = request.cookies.get(refresh_cookie_name(settings, portal))
    await service.logout(db, settings, tenant, meta, refresh_token=token)
    out = Response(status_code=204)
    clear_refresh_cookie(out, settings, portal)
    return out


@router.get("/me", response_model=Envelope[ProfileOut], summary="Current user, roles, permissions")
async def me(request: Request, ctx: AuthContext = Depends(require_authenticated)) -> dict[str, Any]:
    profile = await service.build_profile(
        ctx.db,
        ctx.authz,
        ctx.tenant,
        user_id=ctx.user_id,
        email=ctx.email,
        full_name=ctx.full_name,
        user_type=ctx.user_type,
        must_change_password=ctx.must_change_password,
    )
    snapshot = await entitlements_resolver.load(request.app, ctx.tenant.id)
    profile.entitlements = entitlements_profile.build_block(snapshot, ctx.user_type)
    return ok(profile.model_dump(by_alias=True))


@router.post(
    "/change-password",
    status_code=204,
    summary="Change the password (required on first sign-in with a temporary password)",
)
async def change_password(
    body: ChangePasswordRequest,
    ctx: AuthContext = Depends(require_authenticated),
    settings: Settings = Depends(get_settings_dep),
) -> Response:
    await service.change_password(
        ctx.db,
        settings,
        ctx.tenant,
        ctx.meta,
        user_id=ctx.user_id,
        session_id=ctx.session_id,
        current_password=body.current_password,
        new_password=body.new_password,
    )
    return Response(status_code=204)

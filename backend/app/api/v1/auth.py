"""Auth endpoints, built once and mounted per surface (ADR-0007, ADR-0025).

    /api/v1/auth/...           tenant users   (audience `tenant`, cookie path /api/v1/auth)
    /api/v1/platform/auth/...  platform users (audience `platform`, cookie path
                               /api/v1/platform/auth)

The two surfaces never share a token, a cookie or an account: a platform account cannot log in on
the tenant endpoints and the reverse (it gets the same generic failure as a wrong password).
"""

from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy import text

from app.auth import password_reset, service
from app.auth import sessions as session_store
from app.auth.cookies import (
    clear_refresh_cookie,
    refresh_cookie_name,
    require_csrf_guard,
    set_refresh_cookie,
)
from app.auth.principal import Principal, get_platform_principal, get_tenant_principal
from app.auth.schemas import (
    LoginRequest,
    MeData,
    PasswordResetRequestOtp,
    PasswordResetVerifyAndReset,
    SessionOut,
    StatusData,
    TokenData,
    WorkspaceMembershipOut,
)
from app.auth.service import IssuedTokens
from app.auth.tokens import Audience
from app.authorization.grants import load_platform_grants
from app.core import rate_limit
from app.core.client import client_ip, user_agent
from app.core.config import get_settings
from app.core.exceptions import AppError
from app.core.pagination import PageDep, resolve_sort, validate_filters
from app.core.responses import SuccessEnvelope, get_request_id, success_body
from app.platform_admin.actor import PlatformActorDep
from app.tenancy.context import TenantContext
from app.tenancy.session import tenant_session

_ME_USER = text("SELECT id, email, full_name, account_type FROM users WHERE id = :user_id")
_ME_ORGANIZATIONS = text(
    "SELECT organization_id FROM organization_memberships"
    " WHERE status = 'ACTIVE' AND deleted_at IS NULL ORDER BY created_at, id"
)
_ME_WORKSPACES = text(
    "SELECT organization_id, workspace_id FROM workspace_memberships"
    " WHERE status = 'ACTIVE' AND deleted_at IS NULL ORDER BY created_at, id"
)


def _token_response(
    request: Request, issued: IssuedTokens, message: str
) -> SuccessEnvelope[TokenData]:
    data = TokenData(
        access_token=issued.access_token,
        expires_in=get_settings().access_token_ttl_minutes * 60,
        expires_at=issued.access_expires_at,
        session_id=issued.session_id,
    )
    return SuccessEnvelope[TokenData].model_validate(success_body(request, data, message))


def _load_me(
    user_id: UUID, platform_roles: tuple[str, ...], permissions: tuple[str, ...] = ()
) -> MeData:
    # User-only tenant context: the self-read policies return this user's own rows only.
    with tenant_session(TenantContext(user_id=user_id)) as session:
        user = session.execute(_ME_USER, {"user_id": user_id}).one()
        organizations = [r.organization_id for r in session.execute(_ME_ORGANIZATIONS)]
        workspaces = [
            WorkspaceMembershipOut(organization_id=r.organization_id, workspace_id=r.workspace_id)
            for r in session.execute(_ME_WORKSPACES)
        ]
    return MeData(
        user_id=user.id,
        email=user.email,
        full_name=user.full_name,
        account_type=user.account_type,
        organizations=organizations,
        workspaces=workspaces,
        platform_roles=list(platform_roles),
        permissions=list(permissions),
    )


def build_auth_router(audience: Audience, prefix: str, tag: str) -> APIRouter:
    router = APIRouter(prefix=prefix, tags=[tag])
    get_principal = get_tenant_principal if audience == "tenant" else get_platform_principal
    PrincipalDep = Annotated[Principal, Depends(get_principal)]  # noqa: N806 - a type alias
    cookie_name = refresh_cookie_name(audience)

    @router.post(
        "/login",
        summary="Log in with email and password",
        response_model_exclude_none=True,
        dependencies=[Depends(require_csrf_guard)],
    )
    def login(
        request: Request, response: Response, body: LoginRequest
    ) -> SuccessEnvelope[TokenData]:
        # Limited BEFORE any password hashing, per IP and per account (whether or not it exists).
        rate_limit.limit_login(client_ip(request), body.email)
        issued = service.login(
            email=body.email,
            password=body.password,
            audience=audience,
            ip=client_ip(request),
            user_agent=user_agent(request),
            request_id=get_request_id(request),
        )
        set_refresh_cookie(response, audience, issued.refresh_token)
        return _token_response(request, issued, "Logged in")

    @router.post(
        "/password-reset/request-otp",
        summary="Request a password reset OTP",
        response_model_exclude_none=True,
        dependencies=[Depends(require_csrf_guard)],
    )
    def request_otp(
        request: Request, body: PasswordResetRequestOtp
    ) -> SuccessEnvelope[dict[str, Any]]:
        result = password_reset.request_password_reset_otp(
            body.email,
            ip=client_ip(request),
            request_id=get_request_id(request),
        )
        return SuccessEnvelope[dict[str, Any]].model_validate(
            success_body(request, result, "Verification code sent")
        )

    @router.post(
        "/password-reset/verify",
        summary="Verify OTP and set a new password",
        response_model_exclude_none=True,
        dependencies=[Depends(require_csrf_guard)],
    )
    def verify_and_reset(
        request: Request, body: PasswordResetVerifyAndReset
    ) -> SuccessEnvelope[dict[str, Any]]:
        result = password_reset.verify_otp_and_reset_password(
            email=body.email,
            otp=body.otp,
            new_password=body.new_password,
            ip=client_ip(request),
            request_id=get_request_id(request),
        )
        return SuccessEnvelope[dict[str, Any]].model_validate(
            success_body(request, result, "Password reset successfully")
        )

    @router.post(
        "/refresh",
        summary="Rotate the refresh cookie and get a new access token",
        response_model_exclude_none=True,
        dependencies=[Depends(require_csrf_guard)],
    )
    def refresh(request: Request, response: Response) -> SuccessEnvelope[TokenData]:
        rate_limit.limit_cookie_endpoint(client_ip(request), "refresh")
        raw = request.cookies.get(cookie_name)
        if not raw:
            raise AppError(401, "INVALID_REFRESH_TOKEN", "Invalid or expired refresh token")
        issued = service.refresh(
            raw_refresh_token=raw,
            audience=audience,
            ip=client_ip(request),
            request_id=get_request_id(request),
        )
        set_refresh_cookie(response, audience, issued.refresh_token)
        return _token_response(request, issued, "Session refreshed")

    @router.post(
        "/logout",
        summary="End the current session",
        response_model_exclude_none=True,
        dependencies=[Depends(require_csrf_guard)],
    )
    def logout(request: Request, response: Response) -> SuccessEnvelope[StatusData]:
        rate_limit.limit_cookie_endpoint(client_ip(request), "logout")
        service.logout(
            raw_refresh_token=request.cookies.get(cookie_name),
            audience=audience,
            ip=client_ip(request),
            request_id=get_request_id(request),
        )
        clear_refresh_cookie(response, audience)
        return SuccessEnvelope[StatusData].model_validate(
            success_body(request, StatusData(status="logged_out"), "Logged out")
        )

    if audience == "tenant":

        @router.get("/me", summary="The authenticated user", response_model_exclude_none=True)
        def me(request: Request, principal: PrincipalDep) -> SuccessEnvelope[MeData]:
            rate_limit.limit_account(principal.user_id, "me", write=False)
            data = _load_me(principal.user_id, ())
            return SuccessEnvelope[MeData].model_validate(success_body(request, data, "OK"))

    else:

        @router.get(
            "/me",
            summary="The authenticated Super Admin (requires an active platform role)",
            response_model_exclude_none=True,
        )
        def platform_me(request: Request, actor: PlatformActorDep) -> SuccessEnvelope[MeData]:
            rate_limit.limit_account(actor.user_id, "me", write=False)
            permissions = tuple(
                sorted({grant.permission for grant in load_platform_grants(actor.user_id)})
            )
            data = _load_me(actor.user_id, actor.role_codes, permissions)
            return SuccessEnvelope[MeData].model_validate(success_body(request, data, "OK"))

    @router.get("/sessions", summary="Your sessions", response_model_exclude_none=True)
    def list_sessions(
        request: Request,
        principal: PrincipalDep,
        page: PageDep,
        sort_by: str | None = None,
        sort_order: str | None = None,
        status: str | None = None,
    ) -> SuccessEnvelope[list[SessionOut]]:
        rate_limit.limit_account(principal.user_id, "sessions", write=False)
        sort = resolve_sort(
            sort_by,
            sort_order or "desc",
            allowed=session_store.SORTABLE_COLUMNS,
            default="created_at",
        )
        filters = validate_filters({"status": status}, allowed={"status"})
        wanted = filters.get("status")
        if wanted is not None and wanted not in session_store.STATUS_FILTERS:
            raise AppError(
                422,
                "INVALID_FILTER_VALUE",
                "Unsupported filter value",
                [{"field": "status", "allowed": list(session_store.STATUS_FILTERS)}],
            )
        found, total = session_store.list_sessions(principal, page, sort, wanted)
        data = [SessionOut.model_validate(row, from_attributes=True) for row in found]
        return SuccessEnvelope[list[SessionOut]].model_validate(
            success_body(request, data, "OK", meta=page.meta(total))
        )

    @router.delete(
        "/sessions/{session_id}",
        summary="End one of your sessions",
        response_model_exclude_none=True,
    )
    def revoke_session(
        request: Request, principal: PrincipalDep, session_id: UUID
    ) -> SuccessEnvelope[StatusData]:
        rate_limit.limit_account(principal.user_id, "sessions-revoke", write=True)
        if not session_store.revoke_own_session(principal, session_id):
            # Someone else's session and a missing one look identical.
            raise AppError(404, "SESSION_NOT_FOUND", "Session not found")
        service.audit_session_revoked(
            user_id=principal.user_id,
            session_id=session_id,
            ip=client_ip(request),
            request_id=get_request_id(request),
        )
        return SuccessEnvelope[StatusData].model_validate(
            success_body(request, StatusData(status="revoked"), "Session ended")
        )

    return router


tenant_auth_router = build_auth_router("tenant", "/auth", "auth")
platform_auth_router = build_auth_router("platform", "/platform/auth", "platform-auth")

"""Subscription lifecycle: /platform/organizations/{id}/subscription and the billing settings.

Reading needs `subscription.view`; every change needs `subscription.manage` (enforced here, not just
hidden in the UI). Students and institution users never reach these routes (platform accounts only).
"""

from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.authorization.dependencies import require_platform_permission
from app.core.client import client_ip
from app.core.exceptions import AppError
from app.core.responses import get_request_id, success_body
from app.platform_admin import lifecycle, overview
from app.platform_admin.actor import PlatformActor

router = APIRouter(prefix="/platform", tags=["platform-subscriptions"])

ViewSub = Annotated[PlatformActor, Depends(require_platform_permission("subscription.view"))]
ManageSub = Annotated[PlatformActor, Depends(require_platform_permission("subscription.manage"))]

Reason = Annotated[str, StringConstraints(strip_whitespace=True, min_length=5, max_length=500)]
OptionalReason = Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)] | None


class RenewRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    from_now: bool = False
    reason: OptionalReason = None


class ExtendRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    seconds: int = Field(ge=1, le=lifecycle.MAX_SECONDS)
    reason: Reason


class GraceRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # None clears the institution's own grace so the platform default applies again.
    seconds: int | None = Field(ge=0, le=lifecycle.MAX_SECONDS)


class StatusRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reason: Reason


class EnforcementRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    mode: Literal["report_only", "enforce"]


class DefaultGraceRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    default_grace_seconds: int = Field(ge=0, le=lifecycle.MAX_SECONDS)


@router.get("/billing-settings", summary="Platform-wide billing settings (default grace)")
def get_billing_settings(request: Request, actor: ViewSub) -> Any:
    return success_body(request, lifecycle.get_billing_settings())


@router.put("/billing-settings", summary="Change the platform default grace period")
def put_billing_settings(request: Request, body: DefaultGraceRequest, actor: ManageSub) -> Any:
    result = lifecycle.set_default_grace(
        actor,
        body.default_grace_seconds,
        request_id=get_request_id(request),
        ip=client_ip(request),
    )
    return success_body(request, result, "Default grace saved")


@router.get(
    "/organizations/{organization_id}/subscription",
    summary="An institution's plan state, term, grace and history",
)
def get_subscription(request: Request, organization_id: UUID, actor: ViewSub) -> Any:
    detail = lifecycle.get_subscription(organization_id)
    if detail is None:
        raise AppError(404, "SUBSCRIPTION_NOT_FOUND", "This institution has no plan yet")
    return success_body(request, detail)


@router.get(
    "/organizations/{organization_id}/overview",
    summary="Institution 360: plan, usage, invoices, requests and reminders (read only)",
)
def get_overview(request: Request, organization_id: UUID, actor: ViewSub) -> Any:
    return success_body(request, overview.get_overview(organization_id))


@router.post("/organizations/{organization_id}/subscription/renew", summary="Add one plan term")
def renew(request: Request, organization_id: UUID, body: RenewRequest, actor: ManageSub) -> Any:
    detail = lifecycle.renew(
        actor,
        organization_id,
        from_now=body.from_now,
        reason=body.reason or None,
        request_id=get_request_id(request),
        ip=client_ip(request),
    )
    return success_body(request, detail, "Subscription renewed")


@router.post("/organizations/{organization_id}/subscription/extend", summary="Extend the term")
def extend(request: Request, organization_id: UUID, body: ExtendRequest, actor: ManageSub) -> Any:
    detail = lifecycle.extend(
        actor,
        organization_id,
        seconds=body.seconds,
        reason=body.reason,
        request_id=get_request_id(request),
        ip=client_ip(request),
    )
    return success_body(request, detail, "Term extended")


@router.put("/organizations/{organization_id}/subscription/grace", summary="Set or clear grace")
def set_grace(request: Request, organization_id: UUID, body: GraceRequest, actor: ManageSub) -> Any:
    detail = lifecycle.set_grace(
        actor,
        organization_id,
        seconds=body.seconds,
        request_id=get_request_id(request),
        ip=client_ip(request),
    )
    return success_body(request, detail, "Grace saved")


@router.put(
    "/organizations/{organization_id}/subscription/enforcement",
    summary="Turn plan enforcement on or off for this institution",
)
def set_enforcement(
    request: Request, organization_id: UUID, body: EnforcementRequest, actor: ManageSub
) -> Any:
    detail = lifecycle.set_enforcement(
        actor,
        organization_id,
        mode=body.mode,
        request_id=get_request_id(request),
        ip=client_ip(request),
    )
    return success_body(
        request,
        detail,
        "Enforcement is on" if body.mode == "enforce" else "Enforcement is off (report only)",
    )


def _status_route(action: str, message: str) -> None:
    def handler(
        request: Request, organization_id: UUID, body: StatusRequest, actor: ManageSub
    ) -> Any:
        detail = lifecycle.change_status(
            actor,
            organization_id,
            action=action,
            reason=body.reason,
            request_id=get_request_id(request),
            ip=client_ip(request),
        )
        return success_body(request, detail, message)

    router.add_api_route(
        f"/organizations/{{organization_id}}/subscription/{action}",
        handler,
        methods=["POST"],
        summary=f"{action.capitalize()} the subscription",
        name=f"subscription_{action}",
    )


_status_route("suspend", "Subscription suspended")
_status_route("cancel", "Subscription cancelled")
_status_route("reactivate", "Subscription reactivated")

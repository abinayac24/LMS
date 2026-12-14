"""Super Admin: /platform/plan-requests. Viewing needs `subscription.view`, deciding needs
`subscription.manage` (enforced here, not just hidden in the UI)."""

from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, ConfigDict, StringConstraints

from app.authorization.dependencies import require_platform_permission
from app.core.client import client_ip
from app.core.responses import get_request_id, success_body
from app.platform_admin import plan_requests
from app.platform_admin.actor import PlatformActor

router = APIRouter(prefix="/platform/plan-requests", tags=["platform-plan-requests"])

ViewSub = Annotated[PlatformActor, Depends(require_platform_permission("subscription.view"))]
ManageSub = Annotated[PlatformActor, Depends(require_platform_permission("subscription.manage"))]

Reason = Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=500)]


class ApproveRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    from_now: bool = False
    hold_until_paid: bool = False
    reason: Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)] | None = None


class RejectRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reason: Reason


@router.get("", summary="Plan requests, waiting ones first")
def list_requests(
    request: Request,
    actor: ViewSub,
    status: Literal["pending", "awaiting_payment", "approved", "rejected", "cancelled"]
    | None = None,
) -> Any:
    return success_body(request, plan_requests.list_requests(status))


@router.get("/pending-count", summary="How many requests wait for a decision")
def pending_count(request: Request, actor: ViewSub) -> Any:
    return success_body(request, {"pending": plan_requests.count_pending()})


@router.get("/{request_id}/impact", summary="Limits the requested plan would exceed")
def impact(request: Request, request_id: str, actor: ViewSub) -> Any:
    from uuid import UUID

    from app.platform_admin import purchases

    return success_body(request, purchases.request_impact(UUID(request_id)))


@router.post("/{request_id}/approve", summary="Approve: apply the requested plan")
def approve(request: Request, request_id: str, body: ApproveRequest, actor: ManageSub) -> Any:
    from uuid import UUID

    result = plan_requests.approve(
        actor,
        UUID(request_id),
        from_now=body.from_now,
        hold_until_paid=body.hold_until_paid,
        reason=body.reason or None,
        request_ip=client_ip(request),
        correlation_id=get_request_id(request),
    )
    return success_body(request, result, "Request approved and plan applied")


@router.post("/{request_id}/reject", summary="Reject with a reason")
def reject(request: Request, request_id: str, body: RejectRequest, actor: ManageSub) -> Any:
    from uuid import UUID

    return success_body(
        request,
        plan_requests.reject(actor, UUID(request_id), reason=body.reason),
        "Request rejected",
    )


@router.post("/{request_id}/retry-apply", summary="Apply the plan of a paid request again")
def retry_apply(request: Request, request_id: str, actor: ManageSub) -> Any:
    from uuid import UUID

    return success_body(
        request,
        plan_requests.retry_apply(
            actor,
            UUID(request_id),
            request_ip=client_ip(request),
            correlation_id=get_request_id(request),
        ),
        "Plan applied",
    )

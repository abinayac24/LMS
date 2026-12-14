"""Super Admin plan catalogue: /api/v1/platform/plans.

Every route needs a `plan.*` permission (enforced here, not just hidden in the UI). Plans are data:
the name of any plan, built-in ones included, can be edited.
"""

from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.authorization.dependencies import require_platform_permission
from app.core.client import client_ip
from app.core.exceptions import AppError
from app.core.responses import SuccessEnvelope, get_request_id, success_body
from app.platform_admin import plans as plan_service
from app.platform_admin.actor import PlatformActor

router = APIRouter(prefix="/platform/plans", tags=["platform-plans"])

ViewPlan = Annotated[PlatformActor, Depends(require_platform_permission("plan.view"))]
CreatePlan = Annotated[PlatformActor, Depends(require_platform_permission("plan.create"))]
UpdatePlan = Annotated[PlatformActor, Depends(require_platform_permission("plan.update"))]
DeletePlan = Annotated[PlatformActor, Depends(require_platform_permission("plan.delete"))]

AfterGrace = Literal["full", "view_only", "hidden"]


class FeatureIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    key: Annotated[str, StringConstraints(min_length=2, max_length=41)]
    included: bool
    staff_after_grace: AfterGrace = "view_only"
    student_after_grace: AfterGrace = "view_only"


class PlanContent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=80)]
    description: Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)] = ""
    price_minor: int = Field(default=0, ge=0, le=10_000_000_000)
    currency: Annotated[str, StringConstraints(pattern=r"^[A-Z]{3}$")] = "USD"
    term_seconds: int | None = Field(default=None, gt=0, le=315_360_000)
    export_when_restricted: bool = True
    visible_to_institutions: bool = True
    # None on create = "approval"; None on edit = keep what the plan has.
    purchase_method: Literal["approval", "self_serve", "both"] | None = None
    features: list[FeatureIn]
    limits: dict[str, int | None] = Field(default_factory=dict)


class PlanCreateRequest(PlanContent):
    code: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=41)]


class PlanUpdateRequest(PlanContent):
    version: int


class ArchiveRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    archived: bool


@router.get("", summary="List plans")
def list_plans(
    request: Request,
    actor: ViewPlan,
    status: Literal["active", "archived"] | None = None,
) -> Any:
    return success_body(request, plan_service.list_plans(status=status))


# Static path before "/{plan_id}".
@router.get("/catalog", summary="The feature and limit catalogues a plan is built from")
def catalog(request: Request, actor: ViewPlan) -> Any:
    return success_body(
        request,
        {
            "features": plan_service.list_features(),
            "limits": plan_service.list_limit_definitions(),
        },
    )


@router.get("/{plan_id}", summary="One plan with its full feature matrix and limits")
def get_plan(request: Request, plan_id: UUID, actor: ViewPlan) -> Any:
    return success_body(request, plan_service.get_plan(plan_id))


@router.post("", status_code=201, summary="Create a plan", response_model=SuccessEnvelope[Any])
def create_plan(request: Request, body: PlanCreateRequest, actor: CreatePlan) -> Any:
    plan = plan_service.create_plan(
        actor,
        data=body.model_dump(),
        request_id=get_request_id(request),
        ip=client_ip(request),
    )
    return success_body(request, plan, "Plan created")


@router.patch("/{plan_id}", summary="Edit a plan (name, price, term, features, limits)")
def update_plan(request: Request, plan_id: UUID, body: PlanUpdateRequest, actor: UpdatePlan) -> Any:
    plan = plan_service.update_plan(
        actor,
        plan_id,
        data=body.model_dump(),
        request_id=get_request_id(request),
        ip=client_ip(request),
    )
    return success_body(request, plan, "Plan saved")


@router.post("/{plan_id}/archive", summary="Archive or restore a plan")
def archive_plan(request: Request, plan_id: UUID, body: ArchiveRequest, actor: DeletePlan) -> Any:
    plan = plan_service.set_archived(
        actor,
        plan_id,
        archived=body.archived,
        request_id=get_request_id(request),
        ip=client_ip(request),
    )
    return success_body(request, plan, "Plan archived" if body.archived else "Plan restored")


@router.delete("/{plan_id}", summary="Delete a plan that no institution uses")
def delete_plan(request: Request, plan_id: UUID, actor: DeletePlan) -> Any:
    plan_service.delete_plan(
        actor, plan_id, request_id=get_request_id(request), ip=client_ip(request)
    )
    return success_body(request, None, "Plan deleted")


@router.post(
    "/{plan_id}/apply",
    summary="Give every institution on this plan its current version",
)
def apply_plan(request: Request, plan_id: UUID, actor: UpdatePlan) -> Any:
    result = plan_service.apply_to_subscribers(
        actor, plan_id, request_id=get_request_id(request), ip=client_ip(request)
    )
    if result["failed"] and not result["pushed"]:
        raise AppError(
            502,
            "APPLY_FAILED",
            "The institution service did not accept the plan. Try again.",
        )
    return success_body(request, result, "Plan applied")

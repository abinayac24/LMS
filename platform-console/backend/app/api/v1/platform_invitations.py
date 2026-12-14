"""Super Admin invitation management: /api/v1/platform/invitations (ADR-0007, ADR-0027).

Platform admins issue platform, organization (the organization-admin invitations that the tenant
surface does not offer until Phase 5, ADR-0027) and workspace invitations. Each route needs a
specific permission on top of an active platform role, create and resend need an Idempotency-Key,
and the invitation link is only ever delivered by email (queued after the commit).
"""

from typing import Annotated, Any, Literal, Self
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, ConfigDict, model_validator

from app.api.v1.invitation_common import (
    EmailStr,
    IdempotencyHeader,
    listing_params,
    many,
    normalize_email,
    one,
)
from app.authorization.dependencies import require_platform_permission
from app.core.client import client_ip
from app.core.idempotency import (
    fingerprint,
    idempotency_key,
    idempotent,
    platform_scope,
)
from app.core.pagination import PageDep
from app.core.responses import get_request_id
from app.invitations import platform_ops
from app.invitations.delivery import enqueue_invitation_email
from app.invitations.management import Target
from app.platform_admin.actor import PlatformActor

router = APIRouter(prefix="/platform/invitations", tags=["platform-invitations"])

Create = Annotated[PlatformActor, Depends(require_platform_permission("invitation.create"))]
View = Annotated[PlatformActor, Depends(require_platform_permission("invitation.view_all"))]
Update = Annotated[PlatformActor, Depends(require_platform_permission("invitation.update"))]
Delete = Annotated[PlatformActor, Depends(require_platform_permission("invitation.delete"))]


class CreateInvitationRequest(BaseModel):
    # Nothing the client sends beyond these fields is accepted (no status, no token, no inviter).
    model_config = ConfigDict(extra="forbid")

    scope: Literal["platform"]  # customer organizations are managed in the LMS
    email: EmailStr
    role_id: UUID
    organization_id: UUID | None = None
    workspace_id: UUID | None = None

    @model_validator(mode="after")
    def _ids_match_scope(self) -> Self:
        expected = {
            "platform": (False, False),
            "organization": (True, False),
            "workspace": (True, True),
        }[self.scope]
        if (
            self.organization_id is not None,
            self.workspace_id is not None,
        ) != expected:
            raise ValueError("organization_id / workspace_id do not match the scope")
        return self


@router.post(
    "",
    status_code=201,
    summary="Invite someone (any scope); the link is emailed",
    response_model_exclude_none=True,
)
def create_invitation(
    request: Request,
    body: CreateInvitationRequest,
    actor: Create,
    idempotency: IdempotencyHeader = None,
) -> Any:
    key = idempotency_key(idempotency)
    email = normalize_email(body.email)
    target = Target(body.scope, body.organization_id, body.workspace_id)
    fp = fingerprint(
        op="create",
        scope=body.scope,
        email=email,
        role=str(body.role_id),
        org=str(body.organization_id),
        ws=str(body.workspace_id),
    )
    with idempotent(platform_scope(actor.user_id, key), fp) as slot:
        if slot.replay is not None:
            row = platform_ops.get(actor, UUID(slot.replay["invitation_id"]))
            return one(request, row, "Invitation already created")
        delivery = platform_ops.create(
            actor,
            target=target,
            email=email,
            role_id=body.role_id,
            request_id=get_request_id(request),
            ip=client_ip(request),
        )
        slot.complete({"invitation_id": str(delivery.invitation_id)})
    queued = enqueue_invitation_email(delivery, initiated_by=actor.user_id)
    return one(
        request,
        platform_ops.get(actor, delivery.invitation_id),
        "Invitation created",
        queued,
    )


@router.get("", summary="List invitations", response_model_exclude_none=True)
def list_invitations(
    request: Request,
    actor: View,
    page: PageDep,
    sort_by: str | None = None,
    sort_order: str | None = None,
    status: str | None = None,
    email: str | None = None,
    scope: str | None = None,
) -> Any:
    sort, filters = listing_params(sort_by, sort_order, status, email, scope, allow_scope=True)
    rows, total = platform_ops.listing(
        actor,
        page,
        sort,
        status=filters.get("status"),
        email=filters.get("email"),
        scope=filters.get("scope"),
    )
    return many(request, rows, total, page)


@router.get("/{invitation_id}", summary="One invitation", response_model_exclude_none=True)
def get_invitation(request: Request, invitation_id: UUID, actor: View) -> Any:
    return one(request, platform_ops.get(actor, invitation_id), "OK")


@router.post(
    "/{invitation_id}/resend",
    summary="Send a new link (the old one stops working)",
    response_model_exclude_none=True,
)
def resend_invitation(
    request: Request,
    invitation_id: UUID,
    actor: Update,
    idempotency: IdempotencyHeader = None,
) -> Any:
    key = idempotency_key(idempotency)
    fp = fingerprint(op="resend", id=str(invitation_id))
    with idempotent(platform_scope(actor.user_id, key), fp) as slot:
        if slot.replay is not None:
            return one(
                request,
                platform_ops.get(actor, invitation_id),
                "Invitation already resent",
            )
        delivery = platform_ops.resend(
            actor,
            invitation_id,
            request_id=get_request_id(request),
            ip=client_ip(request),
        )
        slot.complete({"invitation_id": str(invitation_id)})
    queued = enqueue_invitation_email(delivery, initiated_by=actor.user_id)
    return one(request, platform_ops.get(actor, invitation_id), "Invitation resent", queued)


@router.post(
    "/{invitation_id}/revoke",
    summary="Revoke a pending invitation",
    response_model_exclude_none=True,
)
def revoke_invitation(request: Request, invitation_id: UUID, actor: Delete) -> Any:
    platform_ops.revoke(
        actor, invitation_id, request_id=get_request_id(request), ip=client_ip(request)
    )
    return one(request, platform_ops.get(actor, invitation_id), "Invitation revoked")

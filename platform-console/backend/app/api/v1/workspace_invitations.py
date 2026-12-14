"""Workspace admin invitation management: /api/v1/workspaces/{workspace_id}/invitations.

Every route depends on the verified workspace context plus a permission. The workspace comes from
the proven context, never from the request body; row-level security limits every statement to this
workspace's invitations (and the app role may only touch scope='workspace' rows), and the queries
also name the workspace explicitly. Organization-level invitations are NOT offered here
(ADR-0027): a Super Admin issues those until the organization routes exist (Phase 5).
"""

from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, ConfigDict

from app.api.v1.invitation_common import (
    EmailStr,
    IdempotencyHeader,
    listing_params,
    many,
    normalize_email,
    one,
)
from app.authorization.dependencies import require_permission
from app.core.idempotency import fingerprint, idempotency_key, idempotent, tenant_scope
from app.core.pagination import PageDep
from app.invitations import management
from app.invitations.delivery import enqueue_invitation_email
from app.invitations.management import Target
from app.tenancy.dependencies import WorkspaceAccess

router = APIRouter(prefix="/workspaces/{workspace_id}/invitations", tags=["workspace-invitations"])

Create = Annotated[WorkspaceAccess, Depends(require_permission("invitation.create"))]
View = Annotated[WorkspaceAccess, Depends(require_permission("invitation.view_all"))]
Update = Annotated[WorkspaceAccess, Depends(require_permission("invitation.update"))]
Delete = Annotated[WorkspaceAccess, Depends(require_permission("invitation.delete"))]


class CreateWorkspaceInvitation(BaseModel):
    # The workspace is the one in the path (proven by the access dependency); the body names only
    # who and which role. The database refuses a role that belongs to another workspace.
    model_config = ConfigDict(extra="forbid")

    email: EmailStr
    role_id: UUID


@router.post(
    "",
    status_code=201,
    summary="Invite someone to this workspace; the link is emailed",
    response_model_exclude_none=True,
)
def create_invitation(
    request: Request,
    workspace_id: UUID,
    body: CreateWorkspaceInvitation,
    access: Create,
    idempotency: IdempotencyHeader = None,
) -> Any:
    key = idempotency_key(idempotency)
    email = normalize_email(body.email)
    fp = fingerprint(op="create", email=email, role=str(body.role_id))
    scope_key = tenant_scope(
        access.organization_id, access.workspace_id, access.principal.user_id, key
    )
    with idempotent(scope_key, fp) as slot:
        if slot.replay is not None:
            with access.session() as session:
                row = management.get_invitation(
                    session,
                    UUID(slot.replay["invitation_id"]),
                    workspace_id=access.workspace_id,
                )
            return one(request, row, "Invitation already created")
        with access.session() as session:
            delivery = management.create_invitation(
                session,
                target=Target("workspace", access.organization_id, access.workspace_id),
                email=email,
                role_id=body.role_id,
                invited_by=access.principal.user_id,
                request_id=access.request_id,
                ip=access.ip,
            )
        slot.complete({"invitation_id": str(delivery.invitation_id)})
    queued = enqueue_invitation_email(delivery, initiated_by=access.principal.user_id)
    with access.session() as session:
        row = management.get_invitation(
            session, delivery.invitation_id, workspace_id=access.workspace_id
        )
    return one(request, row, "Invitation created", queued)


@router.get("", summary="List this workspace's invitations", response_model_exclude_none=True)
def list_invitations(
    request: Request,
    workspace_id: UUID,
    access: View,
    page: PageDep,
    sort_by: str | None = None,
    sort_order: str | None = None,
    status: str | None = None,
    email: str | None = None,
) -> Any:
    sort, filters = listing_params(sort_by, sort_order, status, email)
    with access.session() as session:
        rows, total = management.list_invitations(
            session,
            page,
            sort,
            status=filters.get("status"),
            email=filters.get("email"),
            workspace_id=access.workspace_id,
        )
    return many(request, rows, total, page)


@router.get("/{invitation_id}", summary="One invitation", response_model_exclude_none=True)
def get_invitation(request: Request, workspace_id: UUID, invitation_id: UUID, access: View) -> Any:
    with access.session() as session:
        row = management.get_invitation(session, invitation_id, workspace_id=access.workspace_id)
    return one(request, row, "OK")


@router.post(
    "/{invitation_id}/resend",
    summary="Send a new link (the old one stops working)",
    response_model_exclude_none=True,
)
def resend_invitation(
    request: Request,
    workspace_id: UUID,
    invitation_id: UUID,
    access: Update,
    idempotency: IdempotencyHeader = None,
) -> Any:
    key = idempotency_key(idempotency)
    fp = fingerprint(op="resend", id=str(invitation_id))
    scope_key = tenant_scope(
        access.organization_id, access.workspace_id, access.principal.user_id, key
    )
    with idempotent(scope_key, fp) as slot:
        if slot.replay is not None:
            with access.session() as session:
                row = management.get_invitation(
                    session, invitation_id, workspace_id=access.workspace_id
                )
            return one(request, row, "Invitation already resent")
        with access.session() as session:
            delivery = management.renew_invitation(
                session,
                invitation_id=invitation_id,
                actor=access.principal.user_id,
                request_id=access.request_id,
                ip=access.ip,
            )
        slot.complete({"invitation_id": str(invitation_id)})
    queued = enqueue_invitation_email(delivery, initiated_by=access.principal.user_id)
    with access.session() as session:
        row = management.get_invitation(session, invitation_id, workspace_id=access.workspace_id)
    return one(request, row, "Invitation resent", queued)


@router.post(
    "/{invitation_id}/revoke",
    summary="Revoke a pending invitation",
    response_model_exclude_none=True,
)
def revoke_invitation(
    request: Request, workspace_id: UUID, invitation_id: UUID, access: Delete
) -> Any:
    with access.session() as session:
        management.revoke_invitation(
            session,
            invitation_id=invitation_id,
            actor=access.principal.user_id,
            request_id=access.request_id,
            ip=access.ip,
        )
        row = management.get_invitation(session, invitation_id, workspace_id=access.workspace_id)
    return one(request, row, "Invitation revoked")

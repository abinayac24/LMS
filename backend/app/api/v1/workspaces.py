"""Workspace-scoped tenant routes (ADR-0007): everything lives under /workspaces/{workspace_id}.

Every route here depends on `WorkspaceAccessDep` (membership + active workspace and organization,
proven server-side) and then on a permission where it needs one.
"""

from fastapi import APIRouter, Request
from pydantic import BaseModel

from app.authorization.grants import load_tenant_grants
from app.core.responses import SuccessEnvelope, success_body
from app.tenancy.dependencies import WorkspaceAccessDep

router = APIRouter(prefix="/workspaces/{workspace_id}", tags=["workspaces"])


class AccessData(BaseModel):
    workspace_id: str
    organization_id: str
    # The distinct permission codes the caller holds in THIS workspace right now (for the UI to
    # hide what the server would refuse; the server still checks every request).
    permissions: list[str]


@router.get(
    "/access",
    summary="What the caller may do in this workspace",
    response_model_exclude_none=True,
)
def workspace_access(request: Request, access: WorkspaceAccessDep) -> SuccessEnvelope[AccessData]:
    grants = load_tenant_grants(access.context)
    data = AccessData(
        workspace_id=str(access.workspace_id),
        organization_id=str(access.organization_id),
        permissions=sorted({grant.permission for grant in grants}),
    )
    return SuccessEnvelope[AccessData].model_validate(success_body(request, data, "OK"))

"""Public invitation endpoints: look at an invitation, accept it.

Unauthenticated by design (the invitee has no account yet); the unguessable single-use token IS the
credential. Tokens travel in the request body, never in a URL, so they stay out of access logs.
No cookie is set and no session is created: after accepting, the person logs in normally.
"""

from fastapi import APIRouter, Request

from app.audit.denied import record_invitation_accept_failed
from app.auth.principal import TenantPrincipal
from app.core import rate_limit
from app.core.client import client_ip
from app.core.exceptions import AppError
from app.core.responses import SuccessEnvelope, get_request_id, success_body
from app.invitations import service
from app.invitations.schemas import (
    AcceptedData,
    AcceptExistingRequest,
    AcceptRequest,
    PreviewData,
    PreviewRequest,
)

router = APIRouter(prefix="/invitations", tags=["invitations"])


@router.post(
    "/preview",
    summary="Show the email and expiry behind an invitation token",
    response_model_exclude_none=True,
)
def preview(request: Request, body: PreviewRequest) -> SuccessEnvelope[PreviewData]:
    rate_limit.limit_invitation(client_ip(request), "preview")
    found = service.preview_invitation(body.token)
    data = PreviewData(
        email=found.email,
        scope=found.scope,
        expires_at=found.expires_at,
        account_exists=found.account_exists,
    )
    return SuccessEnvelope[PreviewData].model_validate(success_body(request, data, "OK"))


@router.post(
    "/accept",
    summary="Accept an invitation: choose a name and password",
    response_model_exclude_none=True,
)
def accept(request: Request, body: AcceptRequest) -> SuccessEnvelope[AcceptedData]:
    ip = client_ip(request)
    rate_limit.limit_invitation(ip, "accept")
    try:
        service.accept_invitation(
            token=body.token,
            full_name=body.full_name,
            password=body.password,
            ip=ip,
            request_id=get_request_id(request),
        )
    except AppError as exc:
        if exc.code == "INVALID_INVITATION":
            record_invitation_accept_failed(ip=ip, request_id=get_request_id(request))
        raise
    return SuccessEnvelope[AcceptedData].model_validate(
        success_body(request, AcceptedData(), "Invitation accepted")
    )


@router.post(
    "/accept-existing",
    summary="Signed in: join the organization or workspace behind an invitation",
    response_model_exclude_none=True,
)
def accept_existing(
    request: Request, body: AcceptExistingRequest, principal: TenantPrincipal
) -> SuccessEnvelope[AcceptedData]:
    ip = client_ip(request)
    rate_limit.limit_invitation(ip, "accept")
    try:
        service.accept_existing_invitation(
            token=body.token,
            user_id=principal.user_id,
            ip=ip,
            request_id=get_request_id(request),
        )
    except AppError as exc:
        if exc.code == "INVALID_INVITATION":
            record_invitation_accept_failed(ip=ip, request_id=get_request_id(request))
        raise
    return SuccessEnvelope[AcceptedData].model_validate(
        success_body(request, AcceptedData(), "Invitation accepted")
    )

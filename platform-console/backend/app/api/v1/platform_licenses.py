"""License Management: /platform/licenses (list, detail, usage, overrides, suspend, key, export).

Reading needs `license.view`; changes need `license.manage`; the signed export needs
`license.export`. Only organizations that HAVE a license appear (a license is issued with the first
plan). Platform accounts only: institution users and students never reach these routes.
"""

from datetime import datetime
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Query, Request, Response
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.audit.denied import record_access_denied
from app.authorization.dependencies import permission_denied, require_platform_permission
from app.authorization.grants import load_platform_grants
from app.authorization.policy import Resource, Subject, evaluate
from app.core.client import client_ip
from app.core.idempotency import fingerprint, idempotency_key, idempotent, platform_scope
from app.core.responses import get_request_id, success_body
from app.platform_admin import licenses
from app.platform_admin.actor import PlatformActor

router = APIRouter(prefix="/platform", tags=["platform-licenses"])

ViewLicense = Annotated[PlatformActor, Depends(require_platform_permission("license.view"))]
ManageLicense = Annotated[PlatformActor, Depends(require_platform_permission("license.manage"))]
ExportLicense = Annotated[PlatformActor, Depends(require_platform_permission("license.export"))]

Reason = Annotated[str, StringConstraints(strip_whitespace=True, min_length=5, max_length=500)]


class ReasonRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reason: Reason


class RegenerateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reason: Reason
    # The UI asks twice: a new key makes every license file exported before it stop verifying.
    confirm: Literal[True]


class OverrideRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kind: Literal["limit", "feature"]
    key: Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_]{1,40}$")]
    mode: Literal["add", "set", "unlimited", "enable"]
    value: int | None = Field(default=None, ge=0, le=10_000_000_000)
    reason: Reason
    expires_at: datetime | None = None
    # Billing (only for a limit `add` or a module `enable`): an invoice is issued for this amount,
    # before tax, in the smallest currency unit (paise). Leave all four out for a free override.
    amount_minor: int | None = Field(default=None, gt=0, le=1_000_000_000)
    activation_mode: Literal["hold_until_paid", "immediate"] | None = None
    due_days: int | None = Field(default=None, ge=1, le=365)
    apply_tax: bool | None = None
    description: Annotated[str, StringConstraints(strip_whitespace=True, max_length=200)] | None = (
        None
    )


class DomainRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    domain: Annotated[str, StringConstraints(strip_whitespace=True, max_length=253)] | None


@router.get("/licenses", summary="Organizations that have a License Key")
def list_licenses(
    request: Request,
    actor: ViewLicense,
    status: Literal["active", "in_grace", "restricted", "suspended"] | None = None,
    plan: Annotated[str | None, Query(max_length=60)] = None,
    expiring_days: Annotated[int | None, Query(ge=1, le=3650)] = None,
    search: Annotated[str | None, Query(max_length=120)] = None,
    page: Annotated[int, Query(ge=1, le=10_000)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 25,
) -> Any:
    result = licenses.list_licenses(
        status=status,
        plan=plan,
        expiring_days=expiring_days,
        search=search,
        page=page,
        page_size=page_size,
    )
    return success_body(request, result)


@router.get("/licenses/{organization_id}", summary="One license: key, plan, term, overrides")
def get_license(request: Request, organization_id: UUID, actor: ViewLicense) -> Any:
    return success_body(request, licenses.get_license(organization_id))


@router.get(
    "/licenses/{organization_id}/usage",
    summary="Effective limits against live usage (counts from the institution app)",
)
def get_usage(request: Request, organization_id: UUID, actor: ViewLicense) -> Any:
    return success_body(request, licenses.get_usage(organization_id))


@router.get("/licenses/{organization_id}/events", summary="License history")
def get_events(request: Request, organization_id: UUID, actor: ViewLicense) -> Any:
    return success_body(request, licenses.list_events(organization_id))


@router.get("/licenses/{organization_id}/events/export", summary="License history as CSV")
def export_events(organization_id: UUID, actor: ViewLicense) -> Response:
    return Response(
        licenses.events_csv(organization_id),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="license-history.csv"'},
    )


@router.post(
    "/licenses/{organization_id}/suspend", summary="Suspend: staff read-only, students unaffected"
)
def suspend(
    request: Request, organization_id: UUID, body: ReasonRequest, actor: ManageLicense
) -> Any:
    detail = licenses.suspend(
        actor,
        organization_id,
        reason=body.reason,
        request_id=get_request_id(request),
        ip=client_ip(request),
    )
    return success_body(request, detail, "License suspended")


@router.post("/licenses/{organization_id}/reactivate", summary="Reactivate a suspended license")
def reactivate(
    request: Request, organization_id: UUID, body: ReasonRequest, actor: ManageLicense
) -> Any:
    detail = licenses.reactivate(
        actor,
        organization_id,
        reason=body.reason,
        request_id=get_request_id(request),
        ip=client_ip(request),
    )
    return success_body(request, detail, "License reactivated")


@router.post(
    "/licenses/{organization_id}/regenerate-key", summary="Replace the key (only if compromised)"
)
def regenerate_key(
    request: Request, organization_id: UUID, body: RegenerateRequest, actor: ManageLicense
) -> Any:
    detail = licenses.regenerate_key(
        actor,
        organization_id,
        reason=body.reason,
        request_id=get_request_id(request),
        ip=client_ip(request),
    )
    return success_body(request, detail, "License key regenerated")


@router.post("/licenses/{organization_id}/overrides", summary="Override one limit or module")
def add_override(
    request: Request,
    organization_id: UUID,
    body: OverrideRequest,
    actor: ManageLicense,
    idempotency_key_header: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> Any:
    def run() -> dict[str, Any]:
        return licenses.add_override(
            actor,
            organization_id,
            kind=body.kind,
            key=body.key,
            mode=body.mode,
            value=body.value,
            reason=body.reason,
            expires_at=body.expires_at,
            request_id=get_request_id(request),
            ip=client_ip(request),
            amount_minor=body.amount_minor,
            activation_mode=body.activation_mode,
            due_days=body.due_days,
            description=body.description,
            apply_tax=body.apply_tax,
        )

    if body.amount_minor is None:
        return success_body(request, run(), "Override saved")

    # A billed override raises an invoice: it needs the billing permission too, and a retry or a
    # double click must never raise a second invoice.
    decision = evaluate(
        Subject(actor.user_id),
        "subscription.manage",
        Resource(type="subscription"),
        load_platform_grants(actor.user_id),
    )
    if not decision.allowed:
        record_access_denied(
            user_id=actor.user_id,
            surface="platform",
            reason=decision.reason,
            resource_type="subscription",
            permission="subscription.manage",
            request_id=get_request_id(request),
            ip=client_ip(request),
        )
        raise permission_denied()
    scope = platform_scope(actor.user_id, idempotency_key(idempotency_key_header))
    with idempotent(scope, fingerprint(org=str(organization_id), **body.model_dump())) as slot:
        if slot.replay is not None:
            return success_body(request, slot.replay, "Override saved")
        detail = run()
        slot.complete(detail)
        return success_body(request, detail, "Override saved")


@router.delete("/licenses/{organization_id}/overrides/{override_id}", summary="Revoke an override")
def revoke_override(
    request: Request, organization_id: UUID, override_id: UUID, actor: ManageLicense
) -> Any:
    detail = licenses.revoke_override(
        actor,
        organization_id,
        override_id,
        request_id=get_request_id(request),
        ip=client_ip(request),
    )
    return success_body(request, detail, "Override revoked")


@router.post(
    "/licenses/{organization_id}/overrides/{override_id}/reapply",
    summary="Re-apply an override that was revoked for an unpaid invoice (after it is paid)",
)
def reapply_override(
    request: Request, organization_id: UUID, override_id: UUID, actor: ManageLicense
) -> Any:
    detail = licenses.reapply_override(
        actor,
        organization_id,
        override_id,
        request_id=get_request_id(request),
        ip=client_ip(request),
    )
    return success_body(request, detail, "Override re-applied")


@router.put("/licenses/{organization_id}/domain", summary="Bind (or clear) the license domain")
def set_domain(
    request: Request, organization_id: UUID, body: DomainRequest, actor: ManageLicense
) -> Any:
    detail = licenses.set_domain(
        actor,
        organization_id,
        domain=body.domain or None,
        request_id=get_request_id(request),
        ip=client_ip(request),
    )
    return success_body(request, detail, "Domain saved")


@router.get("/licenses/{organization_id}/export", summary="Signed license file (EdDSA JWT)")
def export_license(request: Request, organization_id: UUID, actor: ExportLicense) -> Any:
    result = licenses.export_license(
        actor, organization_id, request_id=get_request_id(request), ip=client_ip(request)
    )
    return success_body(request, result, "License exported")


@router.get("/license-public-key", summary="Public key that verifies exported licenses")
def public_key(request: Request, actor: ViewLicense) -> Any:
    return success_body(
        request, {"algorithm": "EdDSA", "public_key_pem": licenses.public_key_pem()}
    )

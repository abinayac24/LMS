"""Super Admin organization management and Customer CRM endpoints.

All endpoints mounted under /api/v1/platform/organizations (ADR-0007, ADR-0042).
"""

import re
import zoneinfo
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Query, Request
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

from app.audit.denied import record_access_denied
from app.authorization.dependencies import (
    permission_denied,
    require_platform_permission,
)
from app.authorization.grants import load_platform_grants
from app.authorization.policy import Resource, Subject, evaluate
from app.core.client import client_ip
from app.core.exceptions import AppError
from app.core.idempotency import (
    fingerprint,
    idempotency_key,
    idempotent,
    platform_scope,
)
from app.core.pagination import PageDep, resolve_sort
from app.core.responses import SuccessEnvelope, get_request_id, success_body
from app.platform_admin import organizations as org_service
from app.platform_admin.actor import PlatformActor

router = APIRouter(prefix="/platform/organizations", tags=["platform-organizations"])

# Permission dependencies
CreateOrg = Annotated[PlatformActor, Depends(require_platform_permission("organization.create"))]
ViewOrg = Annotated[PlatformActor, Depends(require_platform_permission("organization.view_all"))]
UpdateOrg = Annotated[PlatformActor, Depends(require_platform_permission("organization.update"))]
ManageOrg = Annotated[PlatformActor, Depends(require_platform_permission("organization.manage"))]
DeleteOrg = Annotated[PlatformActor, Depends(require_platform_permission("organization.delete"))]
ViewCrm = Annotated[PlatformActor, Depends(require_platform_permission("customer.view_all"))]
UpdateCrm = Annotated[PlatformActor, Depends(require_platform_permission("customer.update"))]

_CODE_RE = re.compile(r"^[A-Z0-9][A-Z0-9_-]{1,31}$")
_CURRENCY_RE = re.compile(r"^[A-Z]{3}$")

OrganizationType = Literal[
    "EDUCATION_GROUP",
    "UNIVERSITY",
    "SINGLE_INSTITUTION",
    "CORPORATE",
    "TRAINING_PROVIDER",
]

DateFormat = Literal["YYYY-MM-DD", "DD/MM/YYYY", "MM/DD/YYYY"]

_BILLING_ADDR_FIELDS = (
    "billing_address_line1",
    "billing_address_line2",
    "billing_city",
    "billing_state",
    "billing_postal_code",
    "billing_country",
)


def _validate_tz(tz: str) -> str:
    if tz not in zoneinfo.available_timezones():
        raise AppError(
            422,
            "INVALID_TIMEZONE",
            f"Invalid IANA timezone identifier: '{tz}'",
            [{"field": "timezone", "message": "Unknown timezone"}],
        )
    return tz


class OrganizationCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)]
    code: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=32)]
    type: OrganizationType
    max_campuses: int = Field(default=1, ge=1, le=1000)
    billing_currency: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=3, max_length=3)
    ]
    timezone: str = Field(default="UTC", max_length=64)
    locale: str = Field(default="en", max_length=16)
    date_format: DateFormat = "YYYY-MM-DD"
    website: str | None = Field(default=None, max_length=255)
    description: str | None = Field(default=None, max_length=1000)
    logo_reference: str | None = Field(default=None, max_length=255)

    @field_validator("timezone")
    @classmethod
    def check_timezone(cls, v: str) -> str:
        return _validate_tz(v)

    # Legal & Tax
    legal_name: str | None = Field(default=None, max_length=255)
    registration_number: str | None = Field(default=None, max_length=100)
    tax_id: str | None = Field(default=None, max_length=100)

    # Registered Address
    registered_address_line1: str | None = Field(default=None, max_length=255)
    registered_address_line2: str | None = Field(default=None, max_length=255)
    registered_city: str | None = Field(default=None, max_length=100)
    registered_state: str | None = Field(default=None, max_length=100)
    registered_postal_code: str | None = Field(default=None, max_length=32)
    country: str | None = Field(default=None, max_length=100)

    # Primary Contact
    primary_contact_name: str | None = Field(default=None, max_length=255)
    primary_contact_designation: str | None = Field(default=None, max_length=100)
    primary_contact_email: str | None = Field(default=None, max_length=255)
    primary_contact_phone: str | None = Field(default=None, max_length=50)
    primary_contact_alternate_phone: str | None = Field(default=None, max_length=50)

    # Billing Address
    billing_same_as_registered: bool = False
    billing_address_line1: str | None = Field(default=None, max_length=255)
    billing_address_line2: str | None = Field(default=None, max_length=255)
    billing_city: str | None = Field(default=None, max_length=100)
    billing_state: str | None = Field(default=None, max_length=100)
    billing_postal_code: str | None = Field(default=None, max_length=32)
    billing_country: str | None = Field(default=None, max_length=100)

    # Billing Contact
    billing_contact_name: str | None = Field(default=None, max_length=255)
    billing_contact_email: str | None = Field(default=None, max_length=255)
    billing_contact_phone: str | None = Field(default=None, max_length=50)

    # Initial Tenant Admin
    admin_email: Annotated[
        str,
        StringConstraints(strip_whitespace=True, to_lower=True, min_length=3, max_length=255),
    ]
    admin_full_name: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)
    ]

    # Customer CRM
    account_manager_id: UUID | None = None
    lead_source: str | None = Field(default=None, max_length=100)
    internal_notes: str | None = Field(default=None, max_length=5000)

    # Plan (needs plan.update; omitted = the institution gets no subscription and is unrestricted)
    plan_id: UUID | None = None


class OrganizationProfileUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    version: int
    name: str | None = Field(default=None, min_length=1, max_length=255)
    type: OrganizationType | None = None
    max_campuses: int | None = Field(default=None, ge=1, le=1000)
    timezone: str | None = Field(default=None, max_length=64)
    locale: str | None = Field(default=None, max_length=16)
    date_format: DateFormat | None = None
    website: str | None = Field(default=None, max_length=255)
    description: str | None = Field(default=None, max_length=1000)
    logo_reference: str | None = Field(default=None, max_length=255)

    @field_validator("timezone")
    @classmethod
    def check_timezone(cls, v: str | None) -> str | None:
        if v is not None:
            return _validate_tz(v)
        return v

    legal_name: str | None = Field(default=None, max_length=255)
    registration_number: str | None = Field(default=None, max_length=100)
    tax_id: str | None = Field(default=None, max_length=100)

    registered_address_line1: str | None = Field(default=None, max_length=255)
    registered_address_line2: str | None = Field(default=None, max_length=255)
    registered_city: str | None = Field(default=None, max_length=100)
    registered_state: str | None = Field(default=None, max_length=100)
    registered_postal_code: str | None = Field(default=None, max_length=32)
    country: str | None = Field(default=None, max_length=100)

    primary_contact_name: str | None = Field(default=None, max_length=255)
    primary_contact_designation: str | None = Field(default=None, max_length=100)
    primary_contact_email: str | None = Field(default=None, max_length=255)
    primary_contact_phone: str | None = Field(default=None, max_length=50)
    primary_contact_alternate_phone: str | None = Field(default=None, max_length=50)

    billing_same_as_registered: bool | None = None
    billing_address_line1: str | None = Field(default=None, max_length=255)
    billing_address_line2: str | None = Field(default=None, max_length=255)
    billing_city: str | None = Field(default=None, max_length=100)
    billing_state: str | None = Field(default=None, max_length=100)
    billing_postal_code: str | None = Field(default=None, max_length=32)
    billing_country: str | None = Field(default=None, max_length=100)

    billing_contact_name: str | None = Field(default=None, max_length=255)
    billing_contact_email: str | None = Field(default=None, max_length=255)
    billing_contact_phone: str | None = Field(default=None, max_length=50)
    billing_currency: str | None = Field(default=None, min_length=3, max_length=3)

    admin_email: str | None = Field(default=None, max_length=255)
    admin_full_name: str | None = Field(default=None, min_length=1, max_length=255)
    resend_admin_invitation: bool | None = False
    revoke_previous_admin: bool | None = False

    # Plan: assign or change (needs plan.update)
    plan_id: UUID | None = None


class OrganizationStatusRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reason: Annotated[str, StringConstraints(strip_whitespace=True, min_length=5, max_length=500)]


class CustomerProfileUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    version: int
    account_manager_id: UUID | None = None
    lead_source: str | None = Field(default=None, max_length=100)
    internal_notes: str | None = Field(default=None, max_length=5000)


def _require_plan_update(actor: PlatformActor, request: Request) -> None:
    """Choosing or changing a plan is a plan permission, not just an organization one."""
    decision = evaluate(
        Subject(actor.user_id),
        "plan.update",
        Resource(type="plan"),
        load_platform_grants(actor.user_id),
    )
    if not decision.allowed:
        record_access_denied(
            user_id=actor.user_id,
            surface="platform",
            reason=decision.reason,
            resource_type="plan",
            permission="plan.update",
            request_id=get_request_id(request),
            ip=client_ip(request),
        )
        raise permission_denied()


@router.post("", status_code=201, response_model=SuccessEnvelope[dict[str, Any]])
def create_organization(
    request: Request,
    body: OrganizationCreateRequest,
    actor: CreateOrg,
    idempotency_key_header: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> Any:
    key = idempotency_key(idempotency_key_header)
    scope = platform_scope(actor.user_id, key)

    if not _CODE_RE.fullmatch(body.code):
        raise AppError(
            422,
            "INVALID_ORGANIZATION_CODE",
            "Organization code must be 2-32 uppercase alphanumeric characters, "
            "dashes, or underscores",
            [{"field": "code", "message": "Pattern mismatch"}],
        )
    if not _CURRENCY_RE.fullmatch(body.billing_currency):
        raise AppError(
            422,
            "INVALID_CURRENCY",
            "Currency must be a 3-letter ISO code",
            [{"field": "billing_currency", "message": "Must be 3 uppercase letters"}],
        )

    if body.billing_same_as_registered:
        has_custom_billing = any(getattr(body, f) is not None for f in _BILLING_ADDR_FIELDS)
        if has_custom_billing:
            raise AppError(
                422,
                "INVALID_BILLING_ADDRESS",
                "Cannot supply custom billing address fields when "
                "billing_same_as_registered is true",
                [{"field": "billing_address", "message": "Conflicting address fields"}],
            )

    req_id = get_request_id(request)
    ip = client_ip(request)

    # CRM fields require customer.create permission before claiming an idempotency slot
    has_crm = (
        body.lead_source is not None
        or body.internal_notes is not None
        or body.account_manager_id is not None
    )
    if has_crm:
        decision = evaluate(
            Subject(actor.user_id),
            "customer.create",
            Resource(type="customer"),
            load_platform_grants(actor.user_id),
        )
        if not decision.allowed:
            record_access_denied(
                user_id=actor.user_id,
                surface="platform",
                reason=decision.reason,
                resource_type="customer",
                permission="customer.create",
                request_id=req_id,
                ip=ip,
            )
            raise permission_denied()

    if body.plan_id is not None:
        _require_plan_update(actor, request)

    fp = fingerprint(**body.model_dump())

    with idempotent(scope, fp) as slot:
        if slot.replay is not None:
            return success_body(request, slot.replay, message="Organization created")

        result = org_service.create_organization(
            actor,
            data=body.model_dump(),
            request_id=req_id,
            ip=ip,
        )
        # Store structural identifiers in slot (NO tokens or links)
        safe_result = {k: str(v) if isinstance(v, UUID) else v for k, v in result.items()}
        slot.complete(safe_result)
        return success_body(request, result, message="Organization created")


@router.get("", response_model=SuccessEnvelope[list[dict[str, Any]]])
def list_organizations(
    request: Request,
    actor: ViewOrg,
    page: PageDep,
    sort_by: str | None = Query(default=None),
    sort_order: str | None = Query(default=None),
    status: str | None = Query(default=None),
    type: str | None = Query(default=None),
    q: str | None = Query(default=None),
    attention: Literal[
        "any",
        "expiring_soon",
        "in_grace",
        "restricted",
        "overdue_invoice",
        "open_request",
    ]
    | None = Query(default=None),
) -> Any:
    sort = resolve_sort(
        sort_by,
        sort_order,
        allowed=org_service.ORGANIZATION_SORTABLE.keys(),
        default="created_at",
    )
    if status and status not in org_service.ORGANIZATION_STATUS_FILTERS:
        allowed = ", ".join(org_service.ORGANIZATION_STATUS_FILTERS)
        raise AppError(
            422,
            "INVALID_STATUS_FILTER",
            f"Invalid status: {status}. Allowed: {allowed}",
        )

    items, total = org_service.list_organizations(
        actor,
        page=page,
        sort=sort,
        status=status,
        org_type=type,
        search=q,
        attention=attention,
    )
    return success_body(request, items, meta=page.meta(total))


class RevokeInvitationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    user_id: UUID


# Static path: declared before "/{org_id}" so "invitations" is never read as an id.
@router.get("/invitations", response_model=SuccessEnvelope[list[dict[str, Any]]])
def list_invitations(request: Request, actor: ViewOrg) -> Any:
    return success_body(request, org_service.list_invitations())


@router.post("/{org_id}/invitation/resend", response_model=SuccessEnvelope[dict[str, Any]])
def resend_invitation(request: Request, org_id: UUID, actor: UpdateOrg) -> Any:
    result = org_service.resend_invitation(
        actor, org_id, request_id=get_request_id(request), ip=client_ip(request)
    )
    return success_body(request, result)


@router.post("/{org_id}/invitation/revoke", response_model=SuccessEnvelope[dict[str, Any]])
def revoke_invitation(
    request: Request, org_id: UUID, body: RevokeInvitationRequest, actor: UpdateOrg
) -> Any:
    result = org_service.revoke_invitation(
        actor, org_id, body.user_id, request_id=get_request_id(request), ip=client_ip(request)
    )
    return success_body(request, result)


@router.get("/{org_id}", response_model=SuccessEnvelope[dict[str, Any]])
def get_organization(
    request: Request,
    org_id: UUID,
    actor: ViewOrg,
) -> Any:
    org = org_service.get_organization(actor, org_id)
    return success_body(request, org)


@router.patch("/{org_id}/profile", response_model=SuccessEnvelope[dict[str, Any]])
def update_organization_profile(
    request: Request,
    org_id: UUID,
    body: OrganizationProfileUpdateRequest,
    actor: UpdateOrg,
) -> Any:
    data = body.model_dump(exclude_unset=True)
    if data.get("plan_id") is not None:
        _require_plan_update(actor, request)
    currency = data.get("billing_currency")
    if currency is not None and not _CURRENCY_RE.fullmatch(currency):
        raise AppError(
            422,
            "INVALID_CURRENCY",
            "Currency must be a 3-letter ISO code",
            [{"field": "billing_currency"}],
        )

    if data.get("billing_same_as_registered") is True:
        has_custom_billing = any(f in data for f in _BILLING_ADDR_FIELDS)
        if has_custom_billing:
            raise AppError(
                422,
                "INVALID_BILLING_ADDRESS",
                "Cannot supply custom billing address fields when "
                "billing_same_as_registered is true",
                [{"field": "billing_address", "message": "Conflicting address fields"}],
            )

    result = org_service.update_organization_profile(
        actor,
        org_id,
        data=data,
        request_id=get_request_id(request),
        ip=client_ip(request),
    )
    return success_body(request, result)


@router.post("/{org_id}/suspend", response_model=SuccessEnvelope[dict[str, Any]])
def suspend_organization(
    request: Request,
    org_id: UUID,
    body: OrganizationStatusRequest,
    actor: ManageOrg,
) -> Any:
    result = org_service.suspend_organization(
        actor,
        org_id,
        reason=body.reason,
        request_id=get_request_id(request),
        ip=client_ip(request),
    )
    return success_body(request, result)


@router.post("/{org_id}/activate", response_model=SuccessEnvelope[dict[str, Any]])
def activate_organization(
    request: Request,
    org_id: UUID,
    body: OrganizationStatusRequest,
    actor: ManageOrg,
) -> Any:
    result = org_service.activate_organization(
        actor,
        org_id,
        reason=body.reason,
        request_id=get_request_id(request),
        ip=client_ip(request),
    )
    return success_body(request, result)


@router.delete("/{org_id}", response_model=SuccessEnvelope[dict[str, Any]])
def delete_organization(
    request: Request,
    org_id: UUID,
    actor: DeleteOrg,
) -> Any:
    result = org_service.delete_organization(
        actor,
        org_id,
        request_id=get_request_id(request),
        ip=client_ip(request),
    )
    return success_body(request, result)


@router.get("/{org_id}/crm", response_model=SuccessEnvelope[dict[str, Any]])
def get_crm_profile(
    request: Request,
    org_id: UUID,
    actor: ViewCrm,
) -> Any:
    crm = org_service.get_crm_profile(actor, org_id)
    return success_body(request, crm)


@router.patch("/{org_id}/crm", response_model=SuccessEnvelope[dict[str, Any]])
def update_crm_profile(
    request: Request,
    org_id: UUID,
    body: CustomerProfileUpdateRequest,
    actor: UpdateCrm,
) -> Any:
    result = org_service.update_crm_profile(
        actor,
        org_id,
        data=body.model_dump(exclude_unset=True),
        request_id=get_request_id(request),
        ip=client_ip(request),
    )
    return success_body(request, result)

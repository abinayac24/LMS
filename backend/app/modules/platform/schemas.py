import uuid
from datetime import datetime
from typing import Annotated, Any, Literal

from pydantic import AfterValidator, StringConstraints

from app.core.schemas import CamelModel, StrictRequest

InstitutionType = Literal["university", "college", "institute", "school", "other"]


def _email(value: str) -> str:
    value = value.strip().lower()
    local, _, domain = value.partition("@")
    if (
        not local
        or "." not in domain
        or " " in value
        or domain.startswith(".")
        or domain.endswith(".")
    ):
        raise ValueError("Enter a valid email address")
    return value


Email = Annotated[str, StringConstraints(min_length=3, max_length=254), AfterValidator(_email)]
Name = Annotated[str, StringConstraints(min_length=2, max_length=160)]
PersonName = Annotated[str, StringConstraints(min_length=2, max_length=120)]
# 3-32 characters: letters, digits and inner hyphens. Becomes the institution's URL slug.
Code = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9][A-Za-z0-9-]{1,30}[A-Za-z0-9]$")]
Phone = Annotated[str, StringConstraints(max_length=40)]
Address = Annotated[str, StringConstraints(max_length=300)]


class PlatformLogin(StrictRequest):
    email: Annotated[str, StringConstraints(min_length=3, max_length=254)]
    password: Annotated[str, StringConstraints(min_length=1, max_length=256)]


class PlatformAdminOut(CamelModel):
    id: uuid.UUID
    email: str
    full_name: str


class PlatformSession(CamelModel):
    access_token: str
    expires_in: int
    admin: PlatformAdminOut


class InstitutionCreate(StrictRequest):
    name: Name
    code: Code
    institution_type: InstitutionType = "college"
    contact_email: Email
    contact_phone: Phone | None = None
    address: Address | None = None
    timezone: Annotated[str, StringConstraints(max_length=64)] = "UTC"
    admin_name: PersonName
    admin_email: Email


class InstitutionUpdate(StrictRequest):
    name: Name | None = None
    institution_type: InstitutionType | None = None
    contact_email: Email | None = None
    contact_phone: Phone | None = None
    address: Address | None = None


class InstitutionSummary(CamelModel):
    id: uuid.UUID
    name: str
    slug: str
    institution_type: str
    status: str
    created_at: datetime


class InstitutionAdminOut(CamelModel):
    user_id: uuid.UUID
    full_name: str
    email: str
    # active (signed in / set a password) | invited | invitation_expired | suspended
    state: str
    invitation_expires_at: datetime | None = None


class InstitutionDetail(InstitutionSummary):
    institution_code: str | None = None
    contact_email: str | None = None
    contact_phone: str | None = None
    address: str | None = None
    timezone: str
    member_count: int
    admins: list[InstitutionAdminOut]


class ProvisionResult(CamelModel):
    institution: InstitutionDetail
    # Whether the invitation email was handed to the mail server. The link itself is never returned.
    invitation_email_sent: bool


class InvitationResult(CamelModel):
    invitation_email_sent: bool
    expires_at: datetime


class DashboardOut(CamelModel):
    total_institutions: int
    active_institutions: int
    inactive_institutions: int
    total_users: int
    recent_institutions: list[InstitutionSummary]


class PlatformAuditOut(CamelModel):
    id: uuid.UUID
    occurred_at: datetime
    action: str
    entity_type: str | None = None
    entity_id: uuid.UUID | None = None
    tenant_id: uuid.UUID | None = None
    tenant_name: str | None = None
    actor_name: str | None = None
    outcome: str
    metadata: dict[str, Any]


class AcceptInvitation(StrictRequest):
    token: Annotated[str, StringConstraints(min_length=20, max_length=200)]
    password: Annotated[str, StringConstraints(min_length=1, max_length=128)]

"""Request / response shapes of the console link (snake_case, internal)."""

import re
import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

TenantType = Literal["university", "college", "institute", "school", "other"]
_CODE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{1,31}$")
_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _email(value: str | None) -> str | None:
    """Light shape check (no extra dependency); the console has already validated the address."""
    if value is None:
        return None
    value = value.strip().lower()
    if len(value) > 254 or not _EMAIL.fullmatch(value):
        raise ValueError("Enter a valid email address")
    return value


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class ProfileFields(_Strict):
    """The institution's own profile (also editable by the institution admin on 5173)."""

    legal_name: str | None = Field(default=None, max_length=200)
    website_url: str | None = Field(default=None, max_length=300)
    description: str | None = Field(default=None, max_length=2000)
    primary_email: str | None = Field(default=None, max_length=200)
    primary_phone: str | None = Field(default=None, max_length=50)
    address_line_1: str | None = Field(default=None, max_length=200)
    address_line_2: str | None = Field(default=None, max_length=200)
    city: str | None = Field(default=None, max_length=100)
    state_region: str | None = Field(default=None, max_length=100)
    postal_code: str | None = Field(default=None, max_length=20)
    country_code: str | None = Field(default=None, pattern=r"^[A-Z]{2}$")
    locale: str | None = Field(default=None, max_length=35)


class OrganizationCreate(ProfileFields):
    name: str = Field(min_length=2, max_length=200)
    code: str
    type: TenantType = "college"
    timezone: str = Field(default="UTC", min_length=1, max_length=64)
    max_campuses: int = Field(ge=0, le=1000)
    admin_email: str
    admin_full_name: str = Field(min_length=2, max_length=200)

    @field_validator("admin_email")
    @classmethod
    def _admin_email(cls, v: str) -> str:
        return _email(v) or v

    @field_validator("code")
    @classmethod
    def _code(cls, v: str) -> str:
        if not _CODE.fullmatch(v):
            raise ValueError("2-32 characters: letters, digits, '_' or '-'")
        return v


class OrganizationUpdate(ProfileFields):
    name: str | None = Field(default=None, min_length=2, max_length=200)
    type: TenantType | None = None
    timezone: str | None = Field(default=None, min_length=1, max_length=64)


class LimitsIn(_Strict):
    max_campuses: int = Field(ge=0, le=1000)


class AdminInvitationIn(_Strict):
    """Re-issue the first administrator's invitation; with ``admin_email`` the administrator is
    replaced by a new person (the previous administrator is suspended in this institution)."""

    admin_email: str | None = None
    admin_full_name: str | None = Field(default=None, min_length=2, max_length=200)
    # Only meaningful with ``admin_email``: suspend the previous administrator(s) and end their
    # sessions NOW. False leaves them active.
    revoke_previous: bool = False

    @field_validator("admin_email")
    @classmethod
    def _admin_email(cls, v: str | None) -> str | None:
        return _email(v)


class AdminChangeIn(_Strict):
    """One atomic change of the organization's administrator(s).

    - ``admin_email``: omit (or send the current admin's address) to keep the administrator; a new
      address records that person as an administrator (their name is then required).
    - ``send_invitation``: the ONLY thing that produces an invitation token (to be e-mailed).
    - ``revoke_current``: suspend EVERY administrator that existed before this call and end their
      sessions now, whether or not the e-mail changed.
    """

    admin_email: str | None = None
    admin_full_name: str | None = Field(default=None, min_length=2, max_length=200)
    send_invitation: bool = False
    revoke_current: bool = False

    @field_validator("admin_email")
    @classmethod
    def _admin_email(cls, v: str | None) -> str | None:
        return _email(v)


class AdminChangeOut(BaseModel):
    user_id: uuid.UUID
    email: str
    full_name: str
    slug: str
    created: bool  # a new administrator was recorded
    revoked: int  # administrators suspended by this call
    invited: bool  # an invitation was issued: token and expires_at are then set
    token: str | None = None
    expires_at: datetime | None = None


class AdminOut(BaseModel):
    user_id: uuid.UUID
    full_name: str
    email: str
    state: Literal["active", "invited", "invitation_expired", "suspended"]
    invitation_expires_at: datetime | None = None


class OrganizationSummary(BaseModel):
    id: uuid.UUID
    name: str
    code: str | None
    slug: str
    type: str
    status: str
    created_at: datetime
    max_campuses: int | None
    campus_count: int
    member_count: int
    admin_email: str | None
    admin_state: str | None


class OrganizationDetail(OrganizationSummary):
    timezone: str
    institution_version: int | None
    profile: ProfileFields
    display_name: str | None
    admins: list[AdminOut]


class OrganizationPage(BaseModel):
    items: list[OrganizationSummary]
    total: int


class CreatedOrganization(BaseModel):
    organization: OrganizationDetail
    invitation: "InvitationIssued"


class InvitationIssued(BaseModel):
    user_id: uuid.UUID
    email: str
    full_name: str
    slug: str
    token: str  # single-use secret; the console puts it in the e-mail link and never stores it
    expires_at: datetime


class InvitationRow(BaseModel):
    """One administrator's invitation, newest state (no token, ever)."""

    organization_id: uuid.UUID
    organization_name: str
    organization_code: str | None = None
    user_id: uuid.UUID
    full_name: str
    email: str
    state: Literal["pending", "expired", "accepted", "suspended"]
    sent_at: datetime | None = None
    expires_at: datetime | None = None
    accepted_at: datetime | None = None


class InvitationList(BaseModel):
    items: list[InvitationRow]


class InvitationRevokeIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    user_id: uuid.UUID


class InvitationRevoked(BaseModel):
    user_id: uuid.UUID
    revoked: int


class Stats(BaseModel):
    organizations_total: int
    organizations_active: int
    organizations_suspended: int
    campuses_total: int
    campuses_active: int
    members_active: int
    admin_invitations_pending: int
    recent: list[OrganizationSummary]


CreatedOrganization.model_rebuild()


# ------------------------------------------------------------------------------- entitlements
AfterGrace = Literal["full", "view_only", "hidden"]


class FeatureEntitlement(_Strict):
    included: bool
    staff: AfterGrace = "view_only"
    student: AfterGrace = "view_only"


class EntitlementsIn(_Strict):
    """The plan snapshot the console pushes. ``version`` only grows: an older push is ignored."""

    plan_code: str = Field(min_length=2, max_length=41, pattern=r"^[a-z][a-z0-9_]+$")
    plan_name: str = Field(min_length=1, max_length=80)
    subscription_status: Literal["active", "suspended", "cancelled"] = "active"
    features: dict[str, FeatureEntitlement] = Field(max_length=100)
    limits: dict[str, int | None] = Field(max_length=50)
    term_end: datetime | None = None
    grace_seconds: int | None = Field(default=None, ge=0)
    export_when_restricted: bool = True
    # `report_only` records what a plan would block; `enforce` (Phase 4) refuses it. The console sets
    # it per institution and defaults to report_only.
    mode: Literal["report_only", "enforce"] = "report_only"
    # The organization's License (empty when it has none): status active|suspended, key_version,
    # state, overrides applied. Never the License Key itself.
    license: dict[str, Any] = Field(default_factory=dict)
    version: int = Field(ge=1)


class EntitlementsOut(BaseModel):
    entitlements: dict[str, object] | None
    shadow: dict[str, object]
    applied: bool | None = None

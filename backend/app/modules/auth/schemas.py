import uuid
from typing import Any

from pydantic import Field, field_validator

from app.core.schemas import CamelModel, StrictRequest


class LoginRequest(StrictRequest):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=1, max_length=256)

    @field_validator("email")
    @classmethod
    def _normalize_email(cls, value: str) -> str:
        value = value.strip().lower()
        if "@" not in value or value.startswith("@") or value.endswith("@"):
            raise ValueError("Enter a valid email address")
        return value


class UserOut(CamelModel):
    id: uuid.UUID
    email: str
    full_name: str
    user_type: str


class TenantBrief(CamelModel):
    slug: str
    name: str
    type: str
    branding: dict[str, Any]


class RoleOut(CamelModel):
    key: str
    name: str
    scope_type: str
    scope_id: uuid.UUID | None = None


class ProfileOut(CamelModel):
    """What the SPA needs to render itself. Permissions are for UI gating only; the API
    re-checks every request."""

    user: UserOut
    tenant: TenantBrief
    roles: list[RoleOut]
    permissions: list[str]
    must_change_password: bool = False
    # The plan summary (informational in Phase 1: nothing is hidden or refused because of it).
    entitlements: dict[str, Any] | None = None


class SessionData(ProfileOut):
    access_token: str
    token_type: str = "Bearer"  # noqa: S105 - OAuth token type, not a secret
    expires_in: int


class TenantInfoOut(CamelModel):
    """Public, pre-login branding. Deliberately omits the tenant id."""

    slug: str
    name: str
    type: str
    branding: dict[str, Any]


class ChangePasswordRequest(StrictRequest):
    current_password: str = Field(min_length=1, max_length=256)
    new_password: str = Field(min_length=1, max_length=256)

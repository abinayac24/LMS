"""Request and response models for the auth endpoints."""

from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints


class LoginRequest(BaseModel):
    # Unknown fields are rejected (422): a client can never smuggle an organization or workspace
    # id into the auth path (ADR-0007). The email check is deliberately loose; the real test is
    # whether an account exists, and that is never revealed.
    model_config = ConfigDict(extra="forbid")

    email: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True,
            min_length=3,
            max_length=254,
            pattern=r"^[^@\s]+@[^@\s]+$",
        ),
    ]
    # Upper bound only guards against absurd payloads; the password POLICY applies where a
    # password is set, never at login.
    password: Annotated[str, StringConstraints(min_length=1, max_length=1024)]


class TokenData(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"  # noqa: S105 - the OAuth token type, not a secret
    expires_in: int
    expires_at: datetime
    session_id: UUID
    # Reserved for MFA: a later second factor returns a different next_step instead of tokens.
    next_step: Literal["none"] = "none"


class StatusData(BaseModel):
    status: str


class PasswordResetRequestOtp(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True,
            min_length=3,
            max_length=254,
            pattern=r"^[^@\s]+@[^@\s]+$",
        ),
    ]


class PasswordResetVerifyAndReset(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True,
            min_length=3,
            max_length=254,
            pattern=r"^[^@\s]+@[^@\s]+$",
        ),
    ]
    otp: Annotated[
        str,
        StringConstraints(strip_whitespace=True, min_length=6, max_length=6, pattern=r"^\d{6}$"),
    ]
    new_password: Annotated[str, StringConstraints(min_length=1, max_length=1024)]


class WorkspaceMembershipOut(BaseModel):
    organization_id: UUID
    workspace_id: UUID


class MeData(BaseModel):
    user_id: UUID
    email: str
    full_name: str
    account_type: Literal["TENANT", "PLATFORM"]
    organizations: list[UUID]
    workspaces: list[WorkspaceMembershipOut]
    # Platform surface only: the codes of the caller's ACTIVE platform roles (display, not logic).
    platform_roles: list[str] = Field(default_factory=list)
    # Platform surface only: the distinct permission codes the caller holds right now (for the UI
    # to hide what the server would refuse; the server still checks every request). Tenant
    # permissions are per workspace and arrive with the tenant context.
    permissions: list[str] = Field(default_factory=list)


class SessionOut(BaseModel):
    id: UUID
    created_at: datetime
    last_used_at: datetime
    expires_at: datetime
    revoked_at: datetime | None = None
    # "Firefox on Windows": the raw User-Agent and the IP address are never sent (ADR-0036).
    device: str | None = None
    current: bool

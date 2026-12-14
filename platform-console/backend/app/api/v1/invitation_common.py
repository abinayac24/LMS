"""Shared request handling for the two invitation-management surfaces (platform and workspace)."""

import re
from datetime import datetime
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import Header, Request
from pydantic import BaseModel, ConfigDict, StringConstraints

from app.core.exceptions import AppError
from app.core.pagination import PageParams, SortSpec, resolve_sort, validate_filters
from app.core.responses import SuccessEnvelope, success_body
from app.invitations import management

_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+$")

IdempotencyHeader = Annotated[str | None, Header(alias="Idempotency-Key")]
EmailStr = Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=254)]


class InvitationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    scope: Literal["platform", "organization", "workspace"]
    organization_id: UUID | None
    workspace_id: UUID | None
    email: str
    role_id: UUID
    status: Literal["PENDING", "ACCEPTED", "REVOKED"]
    expires_at: datetime
    last_sent_at: datetime | None
    resend_count: int
    created_at: datetime
    # None when nothing was queued by this call (a read, or an idempotent replay). The token is
    # never part of any response: it is only ever delivered by email.
    email_queued: bool | None = None


def normalize_email(value: str) -> str:
    cleaned = value.strip().lower()
    if not _EMAIL.match(cleaned) or len(cleaned) > 254:
        raise AppError(
            422,
            "VALIDATION_ERROR",
            "Request validation failed",
            [
                {
                    "field": "email",
                    "location": "body",
                    "message": "Enter a valid email address",
                }
            ],
        )
    return cleaned


def one(request: Request, row: Any, message: str, email_queued: bool | None = None) -> Any:
    data = InvitationOut.model_validate(row, from_attributes=True)
    data.email_queued = email_queued
    return SuccessEnvelope[InvitationOut].model_validate(success_body(request, data, message))


def listing_params(
    sort_by: str | None,
    sort_order: str | None,
    status: str | None,
    email: str | None,
    scope: str | None = None,
    *,
    allow_scope: bool = False,
) -> tuple[SortSpec, dict[str, str]]:
    sort = resolve_sort(
        sort_by,
        sort_order or "desc",
        allowed=management.SORTABLE_COLUMNS,
        default="created_at",
    )
    allowed = {"status", "email"} | ({"scope"} if allow_scope else set())
    raw = {"status": status, "email": email}
    if allow_scope:
        raw["scope"] = scope
    filters = validate_filters(raw, allowed=allowed)
    if "status" in filters and filters["status"] not in management.STATUS_FILTERS:
        raise AppError(
            422,
            "INVALID_FILTER_VALUE",
            "Unsupported filter value",
            [{"field": "status", "allowed": list(management.STATUS_FILTERS)}],
        )
    if "scope" in filters and filters["scope"] not in (
        "platform",
        "organization",
        "workspace",
    ):
        raise AppError(
            422,
            "INVALID_FILTER_VALUE",
            "Unsupported filter value",
            [{"field": "scope", "allowed": ["platform", "organization", "workspace"]}],
        )
    if "email" in filters:
        filters["email"] = filters["email"].strip().lower()
    return sort, filters


def many(request: Request, rows: list[Any], total: int, page: PageParams) -> Any:
    data = [InvitationOut.model_validate(row, from_attributes=True) for row in rows]
    return SuccessEnvelope[list[InvitationOut]].model_validate(
        success_body(request, data, "OK", meta=page.meta(total))
    )

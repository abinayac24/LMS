"""Tenant-aware job plumbing: every job names the context it runs in, and the worker checks it.

A tenant job's payload carries the organization, the workspace (when it has one), who initiated it
and its scope. `@tenant_job` refuses to run a job unless:
- the payload has exactly the expected shape (extra fields are rejected),
- the scope matches which ids are present (platform: none; organization: organization only;
  workspace: both),
- the organization exists, is ACTIVE and is not deleted, and
- the workspace belongs to THAT organization, is ACTIVE and is not deleted.

A job that fails these checks is `JobRejected`: it is never retried and never runs, so a stale or
tampered payload cannot act in another tenant. The checks read metadata through the platform
database role (the worker has no tenant request to take a context from); that role has no tenant
data privileges (ADR-0018). This module is one of the reviewed users of the platform session.
"""

from collections.abc import Callable
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, ValidationError
from sqlalchemy import text

from app.database.platform import platform_session


class JobRejectedError(Exception):
    """The job must not run and must not be retried. `code` is a short, safe reason."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


class JobRetryError(Exception):
    """A temporary failure (mail server down, mail not configured): try again later."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


class TenantJobPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    scope: Literal["platform", "organization", "workspace"]
    organization_id: UUID | None = None
    workspace_id: UUID | None = None
    initiated_by: UUID | None = None


_ORGANIZATION = text("SELECT status, deleted_at FROM organizations WHERE id = :id")
_WORKSPACE = text(
    "SELECT status, deleted_at FROM workspaces"
    " WHERE id = :id AND organization_id = :organization_id"
)


def validate_context(payload: TenantJobPayload) -> None:
    scope, org, ws = payload.scope, payload.organization_id, payload.workspace_id
    shape_ok = (
        (scope == "platform" and org is None and ws is None)
        or (scope == "organization" and org is not None and ws is None)
        or (scope == "workspace" and org is not None and ws is not None)
    )
    if not shape_ok:
        raise JobRejectedError("scope_mismatch")
    if org is None:
        return
    with platform_session() as session:
        organization = session.execute(_ORGANIZATION, {"id": org}).first()
        workspace = (
            session.execute(_WORKSPACE, {"id": ws, "organization_id": org}).first()
            if ws is not None
            else None
        )
    if organization is None or organization.deleted_at is not None:
        raise JobRejectedError("organization_not_found")
    if organization.status != "ACTIVE":
        raise JobRejectedError("organization_inactive")
    if ws is not None:
        if workspace is None or workspace.deleted_at is not None:
            raise JobRejectedError("workspace_not_found")  # includes "belongs to another org"
        if workspace.status != "ACTIVE":
            raise JobRejectedError("workspace_inactive")


def tenant_job[P: TenantJobPayload](
    model: type[P],
) -> Callable[[Callable[[P], None]], Callable[[dict[str, Any]], None]]:
    """Wrap a job so it runs only for a well-formed payload in a valid tenant context."""

    def decorate(fn: Callable[[P], None]) -> Callable[[dict[str, Any]], None]:
        def run(raw_payload: dict[str, Any]) -> None:
            try:
                payload = model.model_validate(raw_payload)
            except ValidationError:
                raise JobRejectedError("invalid_payload") from None
            validate_context(payload)
            fn(payload)

        run.__name__ = fn.__name__
        return run

    return decorate

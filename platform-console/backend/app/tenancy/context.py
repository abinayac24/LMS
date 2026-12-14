"""Trusted, server-side tenant context.

Built by server code only, after membership/authorization checks (Phase 2). It must never be
built straight from client-supplied ids. The database treats it as three transaction-local
settings that RLS policies read (ADR-0017).
"""

from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True)
class TenantContext:
    """Who/where a database transaction acts as.

    - organization + workspace (+ user): a workspace request.
    - organization only: an organization-level request (never grants workspace data).
    - user only: resolving the caller's own memberships before a workspace is chosen.
    """

    organization_id: UUID | None = None
    workspace_id: UUID | None = None
    user_id: UUID | None = None

    def __post_init__(self) -> None:
        if self.workspace_id is not None and self.organization_id is None:
            raise ValueError("workspace_id requires organization_id")
        if self.organization_id is None and self.user_id is None:
            raise ValueError("an empty tenant context is not allowed")

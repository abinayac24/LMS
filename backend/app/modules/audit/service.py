"""Audit writer. Rows are append-only (see migration 0001)."""

import uuid
from dataclasses import dataclass
from typing import Any

from sqlalchemy import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.audit.models import AuditEvent


@dataclass(frozen=True)
class RequestMeta:
    """Network context attached to audit events."""

    ip: str | None = None
    user_agent: str | None = None
    correlation_id: str | None = None


async def record_audit(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    action: str,
    meta: RequestMeta,
    actor_user_id: uuid.UUID | None = None,
    entity_type: str | None = None,
    entity_id: uuid.UUID | None = None,
    metadata: dict[str, Any] | None = None,
    before_state: dict[str, Any] | None = None,
    after_state: dict[str, Any] | None = None,
    reason: str | None = None,
    outcome: str = "success",
) -> None:
    """Insert one audit event in the caller's transaction (no RETURNING: append-only)."""
    await session.execute(
        insert(AuditEvent).values(
            id=uuid.uuid4(),
            tenant_id=tenant_id,
            actor_user_id=actor_user_id,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            event_metadata=metadata or {},
            before_state=before_state,
            after_state=after_state,
            reason=(reason or "")[:500] or None,
            outcome=outcome,
            ip=meta.ip,
            user_agent=(meta.user_agent or "")[:512] or None,
            correlation_id=meta.correlation_id,
        )
    )

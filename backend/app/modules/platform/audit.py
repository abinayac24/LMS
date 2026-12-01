"""Platform audit writer (append-only ``platform_audit_events``)."""

import uuid
from typing import Any

from sqlalchemy import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.audit.service import RequestMeta
from app.modules.platform.models import PlatformAuditEvent


async def record_platform_audit(
    session: AsyncSession,
    *,
    action: str,
    meta: RequestMeta,
    actor_admin_id: uuid.UUID | None,
    entity_type: str | None = None,
    entity_id: uuid.UUID | None = None,
    tenant_id: uuid.UUID | None = None,
    metadata: dict[str, Any] | None = None,
    outcome: str = "success",
) -> None:
    """Inserts one row in the caller's transaction. ``metadata`` must never carry passwords,
    tokens or invitation links (only ids, names, emails and field names)."""
    await session.execute(
        insert(PlatformAuditEvent).values(
            id=uuid.uuid4(),
            actor_admin_id=actor_admin_id,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            tenant_id=tenant_id,
            event_metadata=metadata or {},
            outcome=outcome,
            ip=meta.ip,
            user_agent=(meta.user_agent or "")[:512] or None,
            correlation_id=meta.correlation_id,
        )
    )

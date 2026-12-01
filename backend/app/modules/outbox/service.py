"""Writing domain events. Events are inserted in the caller's transaction (the transactional
outbox pattern): they exist if and only if the change that caused them was committed.

Payloads are deliberately small (action, entity, actor); consumers load whatever else they need
under the tenant context the worker binds, so no personal data is copied into the queue.
"""

import uuid
from typing import Any

from sqlalchemy import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.outbox.models import OutboxEvent


async def emit_event(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    event_type: str,
    entity_type: str | None = None,
    entity_id: uuid.UUID | None = None,
    actor_user_id: uuid.UUID | None = None,
    payload: dict[str, Any] | None = None,
) -> None:
    await session.execute(
        insert(OutboxEvent).values(
            id=uuid.uuid4(),
            tenant_id=tenant_id,
            event_type=event_type,
            entity_type=entity_type,
            entity_id=entity_id,
            actor_user_id=actor_user_id,
            payload=payload or {},
        )
    )

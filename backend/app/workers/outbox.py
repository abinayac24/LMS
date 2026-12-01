"""Outbox dispatcher: delivers domain events to their handlers, one tenant at a time.

Tenant context is explicit. The worker has no request, so it enumerates tenants (a global table)
and, for each one, binds a *new* session to that tenant with ``bind_tenant`` before touching any
tenant data. Forced RLS then limits every query to that tenant: a bug or a hostile payload in one
tenant's event cannot read or change another tenant's rows.

Each event is processed in its own transaction (``FOR UPDATE SKIP LOCKED``), so several workers
can run side by side, a crash never leaves a half-handled event, and one failing event never
blocks the others. Failures are retried with exponential backoff, then marked ``failed``.
"""

import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.config import Settings
from app.core.logging import get_logger
from app.db.tenant_context import bind_tenant
from app.modules.outbox.models import OutboxEvent
from app.modules.tenants.models import Tenant
from app.workers.handlers import HANDLERS

logger = get_logger(__name__)

MAX_ATTEMPTS = 5
EVENTS_PER_TENANT_PER_RUN = 50
SessionFactory = async_sessionmaker[AsyncSession]


def backoff(attempts: int) -> timedelta:
    """1 min, 2 min, 4 min ... capped at one hour."""
    return timedelta(seconds=min(60 * 2 ** max(attempts - 1, 0), 3600))


def _describe(exc: Exception) -> str:
    # Type only: messages can carry addresses or other personal data.
    return type(exc).__name__ + (f": {exc}"[:200] if isinstance(exc, RuntimeError) else "")


async def dispatch_tenant(
    factory: SessionFactory,
    settings: Settings,
    tenant_id: uuid.UUID,
    limit: int = EVENTS_PER_TENANT_PER_RUN,
) -> int:
    """Handle up to ``limit`` due events of ONE tenant; returns how many were attempted."""
    attempted = 0
    for _ in range(limit):
        async with factory() as session:
            await bind_tenant(session, tenant_id)  # explicit tenant context (RLS)
            event = (
                await session.execute(
                    select(OutboxEvent)
                    .where(
                        OutboxEvent.status == "pending",
                        OutboxEvent.available_at <= datetime.now(UTC),
                    )
                    .order_by(OutboxEvent.created_at)
                    .limit(1)
                    .with_for_update(skip_locked=True)
                )
            ).scalar_one_or_none()
            if event is None:
                return attempted
            attempts = event.attempts + 1
            event_id, event_type = (
                event.id,
                event.event_type,
            )  # read now: a rollback expires `event`
            attempted += 1
            try:
                for handler in HANDLERS:
                    await handler(session, settings, event)
            except Exception as exc:  # noqa: BLE001 - any handler failure becomes a retry
                await session.rollback()
                await bind_tenant(session, tenant_id)
                exhausted = attempts >= MAX_ATTEMPTS
                await session.execute(
                    update(OutboxEvent)
                    .where(OutboxEvent.id == event_id)
                    .values(
                        attempts=attempts,
                        status="failed" if exhausted else "pending",
                        last_error=_describe(exc),
                        available_at=datetime.now(UTC) + backoff(attempts),
                    )
                )
                logger.warning(
                    "outbox_event_failed",
                    tenant_id=str(tenant_id),
                    event_type=event_type,
                    attempts=attempts,
                    exhausted=exhausted,
                )
            else:
                event.attempts = attempts
                event.status = "processed"
                event.processed_at = datetime.now(UTC)
                event.last_error = None
            await session.commit()
    return attempted


async def dispatch_all(factory: SessionFactory, settings: Settings) -> dict[uuid.UUID, int]:
    """One pass over every active tenant. Tenant data is only touched inside ``dispatch_tenant``."""
    async with factory() as session:  # unbound: ``tenants`` is a global table
        tenant_ids = list(
            (await session.execute(select(Tenant.id).where(Tenant.status == "active"))).scalars()
        )
    return {tid: await dispatch_tenant(factory, settings, tid) for tid in tenant_ids}

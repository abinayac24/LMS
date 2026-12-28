"""Auto-submit assessment attempts whose server deadline has passed (every ~30 s).

A student who closes the browser must still have the attempt end and be graded on time. Same tenant
discipline as the outbox dispatcher: for each tenant open a NEW session and ``bind_tenant`` before
touching a row; one attempt per transaction, ``FOR UPDATE SKIP LOCKED`` so a concurrent submit wins.
"""

from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.logging import get_logger
from app.db.tenant_context import bind_tenant
from app.modules.assessments.finalize import GRACE_SECONDS, finalize_attempt, now
from app.modules.assessments.models import AssessmentAttempt
from app.modules.tenants.models import Tenant

logger = get_logger(__name__)
BATCH = 50


async def expire_tenant(factory: async_sessionmaker[AsyncSession], tenant_id: object) -> int:
    done = 0
    for _ in range(20):
        async with factory() as session:
            await bind_tenant(session, tenant_id)  # type: ignore[arg-type]
            cutoff = now() - timedelta(seconds=GRACE_SECONDS)
            attempt = (
                await session.execute(
                    select(AssessmentAttempt)
                    .where(
                        AssessmentAttempt.status == "in_progress",
                        AssessmentAttempt.deadline_at < cutoff,
                    )
                    .order_by(AssessmentAttempt.deadline_at)
                    .limit(1)
                    .with_for_update(skip_locked=True)
                )
            ).scalar_one_or_none()
            if attempt is None:
                return done
            await finalize_attempt(session, attempt, reason="time_up", at=attempt.deadline_at)
            await session.commit()
            done += 1
    return done


async def expire_attempts(factory: async_sessionmaker[AsyncSession]) -> int:
    async with factory() as session:
        tenant_ids = list((await session.execute(select(Tenant.id))).scalars())
    total = 0
    for tenant_id in tenant_ids:
        try:
            total += await expire_tenant(factory, tenant_id)
        except Exception:  # one tenant's failure must not stop the others
            logger.exception("assessment_expiry_failed", tenant_id=str(tenant_id))
    if total:
        logger.info("assessment_attempts_expired", attempts=total)
    return total

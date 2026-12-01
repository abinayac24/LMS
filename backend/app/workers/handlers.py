"""Outbox event handlers. A handler receives a session that is *already bound to the event's
tenant* (the dispatcher binds it explicitly), so every query below is limited by RLS to that
tenant and it never needs, or accepts, a tenant id from the payload.

Delivery is at-least-once: a handler may run again after a failure, so handlers must be safe to
repeat (e.g. "send this notice" is acceptable, "create a row" must be idempotent).
"""

from collections.abc import Awaitable, Callable

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.logging import get_logger
from app.modules.identity.models import Role, User, UserRole
from app.modules.institution.settings import get_setting
from app.modules.notifications.email import OutgoingEmail, send_emails_detailed
from app.modules.notifications.smtp_config import enforce_public_target, resolve_smtp
from app.modules.outbox.models import OutboxEvent
from app.modules.tenants.models import Tenant

logger = get_logger(__name__)

Handler = Callable[[AsyncSession, Settings, OutboxEvent], Awaitable[None]]

LIFECYCLE_EVENTS = frozenset(
    f"institution.{entity}.{verb}"
    for entity in ("academic_year", "semester", "batch")
    for verb in ("closed", "reopened")
)


async def notify_lifecycle(session: AsyncSession, settings: Settings, event: OutboxEvent) -> None:
    """Email the institution's administrators when a year, semester or batch is closed or
    reopened, if the institution turned ``notifications.lifecycle_emails`` on (default: off)."""
    if event.event_type not in LIFECYCLE_EVENTS:
        return
    if not await get_setting(session, event.tenant_id, "notifications.lifecycle_emails"):
        return
    tenant = await session.get(Tenant, event.tenant_id)
    config, _source = resolve_smtp(settings, tenant.settings if tenant else None)
    if config is None:
        logger.info("lifecycle_email_skipped", reason="email_not_configured")
        return
    admins = (
        await session.execute(
            select(User.email, User.full_name)
            .join(UserRole, UserRole.user_id == User.id)
            .join(Role, Role.id == UserRole.role_id)
            .where(Role.key == "institution_admin", User.status == "active")
            .distinct()
        )
    ).all()
    entity = event.entity_type.replace("_", " ") if event.entity_type else "record"
    verb = event.event_type.rsplit(".", 1)[-1]
    institution = tenant.name if tenant else "your institution"
    mails = [
        OutgoingEmail(
            to=email,
            subject=f"{institution}: an {entity} was {verb}"
            if entity[0] in "aeiou"
            else f"{institution}: a {entity} was {verb}",
            text=(
                f"Hello {name},\n\nAn {entity} at {institution} was {verb}. "
                "Open the institution's audit history to see who made the change and when.\n"
            ),
        )
        for email, name in admins
    ]
    errors = await send_emails_detailed(
        config, mails, enforce_public=enforce_public_target(settings)
    )
    if any(errors):
        # Surfaces as a retry; only the count is kept (error texts can contain addresses).
        raise RuntimeError(f"{sum(1 for e in errors if e)} of {len(errors)} emails failed")


from app.workers.coursework_notifications import notify_coursework  # noqa: E402
from app.workers.inapp_notifications import notify_inapp  # noqa: E402

# In-app notices first: they use their own transaction, so an e-mail failure below cannot undo them.
HANDLERS: tuple[Handler, ...] = (notify_inapp, notify_lifecycle, notify_coursework)

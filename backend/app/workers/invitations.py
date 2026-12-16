"""Student invitation emails: delivers queued ``credential_deliveries``, one tenant at a time.

Same tenant discipline as the outbox dispatcher: the worker has no request, so for each active
tenant it opens a NEW session and binds it with ``bind_tenant`` before touching any row; forced
RLS then limits every query to that tenant.

The job payload carries nothing. The generated password is read from the tenant's own
``credential_deliveries`` row (encrypted with the application key), decrypted only in memory to
build the email, and wiped from the row as soon as the mail server accepts the message, the
delivery fails for good, or it expires. Passwords and addresses are never logged.
"""

import uuid
from datetime import UTC, datetime

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.config import Settings
from app.core.logging import get_logger
from app.db.tenant_context import bind_tenant
from app.modules.audit.service import RequestMeta, record_audit
from app.modules.identity.models import UserCredential
from app.modules.notifications.crypto import decrypt_secret
from app.modules.notifications.email import OutgoingEmail, send_emails_detailed
from app.modules.notifications.portal_url import student_login_url
from app.modules.notifications.smtp_config import enforce_public_target, resolve_smtp
from app.modules.notifications.templates import student_invitation_email
from app.modules.people.models import CredentialDelivery
from app.modules.tenants.models import Tenant
from app.workers.outbox import backoff

logger = get_logger(__name__)

MAX_ATTEMPTS = 5
BATCH = 10  # emails per transaction / SMTP connection
MAX_BATCHES_PER_RUN = 20
SessionFactory = async_sessionmaker[AsyncSession]

# Errors a retry cannot fix (bad address, rejected sender or login, no mail server configured).
PERMANENT = {
    "EMAIL_NOT_CONFIGURED",
    "SMTPRecipientsRefused",
    "SMTPSenderRefused",
    "SMTPAuthenticationError",
    "ValueError",
}


def error_code(error: str) -> str:
    """Short, address-free error code from the mail layer's text."""
    if error.startswith("Email is not configured"):
        return "EMAIL_NOT_CONFIGURED"
    return error.split(":", 1)[0].strip()[:80] or "SEND_FAILED"


async def deliver_tenant(factory: SessionFactory, settings: Settings, tenant_id: uuid.UUID) -> int:
    """Send up to ``MAX_BATCHES_PER_RUN * BATCH`` due invitations of ONE tenant."""
    attempted = 0
    for _ in range(MAX_BATCHES_PER_RUN):
        async with factory() as session:
            await bind_tenant(session, tenant_id)  # explicit tenant context (RLS)
            now = datetime.now(UTC)
            await session.execute(
                update(CredentialDelivery)
                .where(CredentialDelivery.status == "pending", CredentialDelivery.expires_at <= now)
                .values(status="expired", secret_enc=None, last_error="EXPIRED")
            )
            rows = list(
                (
                    await session.execute(
                        select(CredentialDelivery)
                        .where(
                            CredentialDelivery.status == "pending",
                            CredentialDelivery.available_at <= now,
                        )
                        .order_by(CredentialDelivery.created_at)
                        .limit(BATCH)
                        .with_for_update(skip_locked=True)
                    )
                ).scalars()
            )
            if not rows:
                await session.commit()
                return attempted
            tenant = await session.get(Tenant, tenant_id)
            if tenant is None:
                await session.commit()
                return attempted
            config, _source = resolve_smtp(settings, tenant.settings)
            login_url = student_login_url(settings, tenant.settings, tenant.slug)

            todo: list[CredentialDelivery] = []
            mails: list[OutgoingEmail] = []
            for d in rows:
                still_pending = await session.scalar(
                    select(UserCredential.must_change_password).where(
                        UserCredential.user_id == d.user_id
                    )
                )
                password = decrypt_secret(settings, d.secret_enc) if d.secret_enc else None
                if still_pending is False:  # the student already set a password: nothing to send
                    d.status, d.secret_enc, d.last_error = "cancelled", None, "ALREADY_ACTIVATED"
                elif password is None:
                    d.status, d.secret_enc, d.last_error = "failed", None, "SECRET_UNAVAILABLE"
                else:
                    todo.append(d)
                    mails.append(
                        student_invitation_email(
                            to=d.email,
                            full_name=d.full_name,
                            institution=tenant.name,
                            username=d.email,
                            password=password,
                            login_url=login_url,
                            expires_hours=settings.student_credential_ttl_hours,
                        )
                    )
            errors = await send_emails_detailed(
                config, mails, enforce_public=enforce_public_target(settings)
            )
            for d, error in zip(todo, errors, strict=True):
                attempted += 1
                d.attempts += 1
                if error is None:
                    d.status, d.secret_enc, d.sent_at, d.last_error = "sent", None, now, None
                    action, final = "people.student.invitation_sent", True
                else:
                    code = error_code(error)
                    d.last_error = code
                    final = code in PERMANENT or d.attempts >= MAX_ATTEMPTS
                    if final:
                        d.status, d.secret_enc = "failed", None
                    else:
                        d.available_at = now + backoff(d.attempts)
                    action = "people.student.invitation_failed"
                if final:
                    await record_audit(
                        session,
                        tenant_id=tenant_id,
                        action=action,
                        meta=RequestMeta(),
                        entity_type="user",
                        entity_id=d.user_id,
                        metadata={  # no address, no password
                            "delivery_id": str(d.id),
                            "attempts": d.attempts,
                            "error": d.last_error,
                        },
                        outcome="success" if error is None else "failed",
                    )
            logger.info(
                "student_invitations_processed",
                tenant_id=str(tenant_id),
                sent=sum(1 for e in errors if e is None),
                failed=sum(1 for e in errors if e is not None),
            )
            await session.commit()
    return attempted


async def deliver_all(factory: SessionFactory, settings: Settings) -> dict[uuid.UUID, int]:
    async with factory() as session:  # unbound: ``tenants`` is a global table
        tenant_ids = list(
            (await session.execute(select(Tenant.id).where(Tenant.status == "active"))).scalars()
        )
    return {tid: await deliver_tenant(factory, settings, tid) for tid in tenant_ids}

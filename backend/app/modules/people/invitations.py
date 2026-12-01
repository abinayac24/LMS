"""Student credentials: generate, hand over to the email worker, resend.

Every student account (manual create, bulk import, resend) gets its OWN random password from
``generate_password`` (``secrets``). The Argon2id hash goes on the user; the plaintext is needed
exactly once, by the email worker, so it is encrypted into ``credential_deliveries`` (never into
an ARQ payload or a log) and wiped when the email is accepted, cancelled or expired.

The API never returns a password. Delivery status (pending / sent / failed / expired) is tracked
per student, separately from account creation.
"""

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import func, insert, select, update

from app.authz.context import AuthContext
from app.core.config import get_settings
from app.core.errors import BusinessRuleError, NotFoundError
from app.modules.auth.passwords import generate_password, hash_password
from app.modules.crud.toolkit import audit
from app.modules.identity.models import TenantMembership, User, UserCredential
from app.modules.notifications.crypto import encrypt_secret
from app.modules.people.models import CredentialDelivery, StudentProfile


async def queue_delivery(
    ctx: AuthContext,
    *,
    user_id: uuid.UUID,
    email: str,
    full_name: str,
    password: str,
    import_job_id: uuid.UUID | None = None,
) -> uuid.UUID:
    """Queue the welcome email for an account whose password hash is already stored.
    Runs in the caller's transaction, so the account and its delivery commit together."""
    settings = get_settings()
    delivery_id = uuid.uuid4()
    await ctx.db.execute(
        insert(CredentialDelivery).values(
            id=delivery_id,
            tenant_id=ctx.tenant_id,
            user_id=user_id,
            import_job_id=import_job_id,
            email=email.lower(),
            full_name=full_name,
            secret_enc=encrypt_secret(settings, password),
            status="pending",
            expires_at=datetime.now(UTC) + timedelta(hours=settings.student_credential_ttl_hours),
        )
    )
    return delivery_id


async def cancel_pending(ctx: AuthContext, user_id: uuid.UUID) -> None:
    await ctx.db.execute(
        update(CredentialDelivery)
        .where(CredentialDelivery.user_id == user_id, CredentialDelivery.status == "pending")
        .values(status="cancelled", secret_enc=None)
    )


async def reissue(
    ctx: AuthContext, *, user_id: uuid.UUID, import_job_id: uuid.UUID | None = None
) -> uuid.UUID:
    """New random password and a new delivery for a student who has not activated yet.

    Refused once the student replaced the temporary password (an active account must use the
    normal password reset). Does not commit."""
    row = (
        await ctx.db.execute(
            select(User.email, User.full_name, UserCredential.must_change_password)
            .join(UserCredential, UserCredential.user_id == User.id)
            .join(TenantMembership, TenantMembership.user_id == User.id)
            .where(User.id == user_id, TenantMembership.user_type == "student")
            .with_for_update(of=UserCredential)
        )
    ).one_or_none()
    if row is None:
        raise NotFoundError("Student not found")
    email, full_name, pending_activation = row
    if not pending_activation:
        raise BusinessRuleError(
            "This student has already activated the account by choosing a password.",
            code="ALREADY_ACTIVATED",
        )
    password = generate_password()
    await ctx.db.execute(
        update(UserCredential)
        .where(UserCredential.user_id == user_id)
        .values(
            password_hash=await hash_password(password),
            must_change_password=True,
            failed_attempts=0,
            locked_until=None,
        )
    )
    await cancel_pending(ctx, user_id)
    return await queue_delivery(
        ctx,
        user_id=user_id,
        email=str(email),
        full_name=full_name,
        password=password,
        import_job_id=import_job_id,
    )


async def student_user_id(ctx: AuthContext, student_id: uuid.UUID) -> uuid.UUID:
    user_id = await ctx.db.scalar(
        select(StudentProfile.user_id).where(StudentProfile.id == student_id)
    )
    if user_id is None:
        raise NotFoundError("Student not found")
    return user_id


async def resend_student_invitation(ctx: AuthContext, student_id: uuid.UUID) -> None:
    user_id = await student_user_id(ctx, student_id)
    delivery_id = await reissue(ctx, user_id=user_id)
    await audit(
        ctx,
        "people.student.invitation_resent",
        "student",
        student_id,
        {"delivery_id": str(delivery_id)},  # never the password
    )
    await ctx.db.commit()


async def delivery_counts(ctx: AuthContext, import_job_id: uuid.UUID) -> dict[str, int]:
    rows = (
        await ctx.db.execute(
            select(CredentialDelivery.status, func.count())
            .where(CredentialDelivery.import_job_id == import_job_id)
            .group_by(CredentialDelivery.status)
        )
    ).all()
    counts = {"pending": 0, "sent": 0, "failed": 0, "expired": 0, "cancelled": 0}
    counts.update({status: n for status, n in rows})
    return counts


async def latest_delivery_by_user(
    ctx: AuthContext, user_ids: list[uuid.UUID]
) -> dict[uuid.UUID, dict[str, Any]]:
    """Newest delivery per user (status, short error code, sent time) for the student screens."""
    if not user_ids:
        return {}
    rows = (
        await ctx.db.execute(
            select(CredentialDelivery)
            .where(CredentialDelivery.user_id.in_(user_ids))
            .order_by(CredentialDelivery.created_at)
        )
    ).scalars()
    return {
        d.user_id: {"status": d.status, "error": d.last_error, "sentAt": d.sent_at} for d in rows
    }

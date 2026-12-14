"""The invitation email job.

The queue carries identifiers only. The job re-reads the invitation from the database and refuses
anything that no longer matches (revoked, accepted, expired, token version changed by a resend,
scope/organization/workspace differing from the payload). The token is DERIVED from the invitation
id and version (ADR-0026), and the recipient is the invitation's own email, never a payload field,
so nothing in the queue can redirect a credential to another address.
"""

from collections.abc import Callable
from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import text

from app.core.config import get_settings
from app.database.platform import platform_session
from app.invitations.tokens import derive_token, invitation_key
from app.mail.sender import (
    MailDeliveryError,
    MailNotConfiguredError,
    MailSender,
    build_invitation_message,
    get_sender,
)
from app.workers.jobs import (
    JobRejectedError,
    JobRetryError,
    TenantJobPayload,
    tenant_job,
)

JOB_NAME = "invitation.email"

_LOAD = text(
    "SELECT id, scope, organization_id, workspace_id, email, token_version, status, expires_at"
    " FROM invitations WHERE id = :id"
)

# Replaced in tests; production resolves the SMTP sender from settings per job.
sender_factory: Callable[[], MailSender] = get_sender


class InvitationEmailPayload(TenantJobPayload):
    invitation_id: UUID
    token_version: int


def invitation_link(token: str) -> str:
    return f"{get_settings().invitation_link_base}/accept-invitation#token={token}"


@tenant_job(InvitationEmailPayload)
def send_invitation_email(payload: InvitationEmailPayload) -> None:
    with platform_session() as session:
        row = session.execute(_LOAD, {"id": payload.invitation_id}).first()
    if row is None:
        raise JobRejectedError("invitation_not_found")
    if (
        row.scope != payload.scope
        or row.organization_id != payload.organization_id
        or row.workspace_id != payload.workspace_id
    ):
        raise JobRejectedError("context_mismatch")
    if row.status != "PENDING":
        raise JobRejectedError("invitation_not_pending")
    if row.expires_at <= datetime.now(UTC):
        raise JobRejectedError("invitation_expired")
    if row.token_version != payload.token_version:
        raise JobRejectedError("stale_token_version")  # a resend replaced this token

    token = derive_token(row.id, row.token_version, invitation_key())
    message = build_invitation_message(
        to=row.email, link=invitation_link(token), expires_at=row.expires_at
    )
    try:
        sender_factory().send(message)
    except MailNotConfiguredError:
        raise JobRetryError("mail_not_configured") from None
    except MailDeliveryError as exc:
        raise JobRetryError(f"delivery_{exc}") from None


def invitation_job_payload(
    *,
    invitation_id: UUID,
    token_version: int,
    scope: str,
    organization_id: UUID | None,
    workspace_id: UUID | None,
    initiated_by: UUID | None,
) -> dict[str, object]:
    return InvitationEmailPayload(
        invitation_id=invitation_id,
        token_version=token_version,
        scope=scope,
        organization_id=organization_id,
        workspace_id=workspace_id,
        initiated_by=initiated_by,
    ).model_dump(mode="json")

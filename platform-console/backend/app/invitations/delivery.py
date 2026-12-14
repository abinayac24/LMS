"""Hand a committed invitation to the email worker.

Always called AFTER the transaction that created or renewed the invitation has committed, so the
worker can never see (or email) an invitation that was rolled back. If the queue is unreachable the
invitation still exists and the caller reports `email_queued: false`; "resend" is the recovery.
That is a deliberate trade against a transactional outbox (recorded in docs/OWED_WORK.md).
"""

from uuid import UUID

from app.invitations.management import Delivery
from app.workers import queue
from app.workers.email_jobs import JOB_NAME, invitation_job_payload


def enqueue_invitation_email(delivery: Delivery, *, initiated_by: UUID | None) -> bool:
    try:
        queue.enqueue(
            JOB_NAME,
            invitation_job_payload(
                invitation_id=delivery.invitation_id,
                token_version=delivery.token_version,
                scope=delivery.scope,
                organization_id=delivery.organization_id,
                workspace_id=delivery.workspace_id,
                initiated_by=initiated_by,
            ),
        )
    except queue.QueueUnavailableError:
        return False
    return True

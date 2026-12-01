"""Test helper: run the student-invitation worker once and read what it would have emailed.

Student passwords are never returned by the API; the ARQ worker emails them. Tests drive that worker
directly (``deliver_tenant``) with the mail transport replaced by a capture.
"""

import uuid
from typing import Any

import pytest
from app.modules.notifications.email import OutgoingEmail
from app.workers.invitations import deliver_tenant
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tests.integration.conftest import make_settings


async def drain_invitations(
    app_sessions: async_sessionmaker[AsyncSession],
    tenant_id: uuid.UUID,
    monkeypatch: pytest.MonkeyPatch,
    *,
    error: str | None = None,
) -> list[OutgoingEmail]:
    """Process the tenant's pending invitations; ``error`` makes every send fail with that text."""
    sent: list[OutgoingEmail] = []

    async def fake_send(
        _config: Any, mails: list[OutgoingEmail], *, enforce_public: bool = False
    ) -> list[str | None]:
        sent.extend(mails)
        return [error] * len(mails)

    monkeypatch.setattr("app.workers.invitations.send_emails_detailed", fake_send)
    await deliver_tenant(app_sessions, make_settings(), tenant_id)
    return sent


def temporary_password(mail: OutgoingEmail) -> str:
    return next(
        line.split()[-1] for line in mail.text.splitlines() if line.startswith("Temporary password")
    )

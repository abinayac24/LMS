# ruff: noqa: E501  (long SQL strings and docstring lines)
"""Plan reminders (Phase 5): e-mails to the institution's administrators around the end of a term.

Stages, from the clock (exact to the second): `before_30`, `before_7`, `before_1` (days before the
end), `expired` (the moment it ends), `grace_day_N` (once a day while in grace) and `restricted` (when
grace is over). Only the CURRENT stage is ever sent, and each (institution, term end, stage) once:
the log row is written after the mail is accepted, so a restart or a retry never repeats a stage, and
a stage the clock already passed (for example the worker was down) is skipped rather than replayed.

Suspended or cancelled subscriptions and plans without an end date get no reminders. Students never
get any: the recipients are the institution's ACTIVE administrators only.
"""

import logging
from datetime import datetime, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy import text

from app.core.exceptions import AppError
from app.database.platform import platform_session
from app.platform_admin import lifecycle, lms_client, plan_mail

logger = logging.getLogger("app.platform_admin.reminders")

DAY = 86400
BEFORE_DAYS = (1, 7, 30)  # nearest first, so the smallest threshold already passed wins


def current_stage(*, now: datetime, term_end: datetime, grace_seconds: int) -> str | None:
    """The reminder stage `now` falls in, or None when no reminder is due yet. Pure."""
    until = (term_end - now).total_seconds()
    if until > 0:
        for days in BEFORE_DAYS:
            if until <= days * DAY:
                return f"before_{days}"
        return None
    grace_end = term_end + timedelta(seconds=grace_seconds)
    if now >= grace_end:
        return "restricted"
    day = int((now - term_end).total_seconds() // DAY)
    return "expired" if day == 0 else f"grace_day_{day}"


def run_once() -> int:
    """One pass. Returns how many reminders were sent."""
    with platform_session() as session:
        default = lifecycle.default_grace_seconds(session)
        rows = session.execute(
            text(
                "SELECT s.organization_id, s.term_end, COALESCE(s.grace_seconds, :default) AS grace,"
                " p.name AS plan_name, now() AS db_now FROM subscriptions s JOIN plans p ON p.id = s.plan_id"
                " WHERE s.status = 'active' AND s.term_end IS NOT NULL"
                " AND s.term_end < now() + interval '31 days'"
            ),
            {"default": default},
        ).all()
        due: list[tuple[Any, str]] = []
        for row in rows:
            stage = current_stage(
                now=row.db_now, term_end=row.term_end, grace_seconds=int(row.grace)
            )
            if stage is None:
                continue
            seen = session.execute(
                text(
                    "SELECT 1 FROM plan_reminders WHERE organization_id = :o AND term_end = :t AND stage = :s"
                ),
                {"o": row.organization_id, "t": row.term_end, "s": stage},
            ).first()
            if seen is None:
                due.append((row, stage))
    sent = 0
    for row, stage in due:
        if _send_one(row, stage):
            sent += 1
    return sent


def _admin_emails(org_id: UUID) -> tuple[str, list[str]]:
    detail = lms_client.get_organization(org_id)
    return (
        str(detail.get("name") or "your institution"),
        [str(a["email"]) for a in detail.get("admins", []) if a.get("state") == "active"],
    )


def _send_one(row: Any, stage: str) -> bool:
    try:
        name, emails = _admin_emails(row.organization_id)
    except AppError:
        return False  # the LMS is unreachable: try again on the next pass
    delivered = bool(emails) and plan_mail.reminder(
        to=emails,
        organization=name,
        plan=row.plan_name,
        stage=stage,
        term_end=row.term_end,
        grace_ends=row.term_end + timedelta(seconds=int(row.grace)),
    )
    if not delivered and emails:
        return False  # mail not configured or refused: retry next pass
    # No active administrator (or delivered): record the stage so it is not retried forever.
    with platform_session() as session:
        session.execute(
            text(
                "INSERT INTO plan_reminders (organization_id, term_end, stage) VALUES (:o, :t, :s)"
                " ON CONFLICT DO NOTHING"
            ),
            {"o": row.organization_id, "t": row.term_end, "s": stage},
        )
        if stage.startswith("before_"):  # the license history shows the expiry warning once
            from app.platform_admin import licenses  # local: licenses imports this package

            licenses.log_event(
                session,
                row.organization_id,
                "expiry_warning",
                actor_id=None,
                after={"stage": stage, "term_end": row.term_end.isoformat()},
            )
    return delivered

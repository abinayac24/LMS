"""Append one row to an attempt's proctoring timeline (insert-only; shared by learner and worker paths)."""

from datetime import datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.assessments.models import AssessmentAttempt, ProctorEvent


def log_event(
    db: AsyncSession,
    attempt: AssessmentAttempt,
    kind: str,
    *,
    counted: bool = False,
    violation_no: int | None = None,
    client_at: datetime | None = None,
    detail: dict[str, Any] | None = None,
) -> ProctorEvent:
    row = ProctorEvent(
        tenant_id=attempt.tenant_id,
        attempt_id=attempt.id,
        kind=kind,
        counted=counted,
        violation_no=violation_no,
        client_at=client_at,
        detail=detail or {},
    )
    db.add(row)
    return row

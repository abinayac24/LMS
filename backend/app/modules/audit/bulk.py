"""Bulk-operation audit collector: ONE summary audit row (and one outbox event) per imported course.

Why: ``crud.toolkit.audit`` writes an audit row AND an outbox event for every call, so importing a
course with hundreds of lessons would flood both tables. A caller that runs a bulk job (the future
importer) passes a :class:`BulkAuditCollector` explicitly when it builds its job context
(``build_job_context(..., audit_collector=...)``). It is stored on that one ``AuthContext`` and
nowhere else: there is no global state, and a request-bound context never has one, so every normal
API call keeps its per-operation audit.

What is absorbed: only *successful* routine content-creation events listed in
``ABSORBABLE_ACTIONS``. They are counted, not dropped: the summary records the counts per action.
Everything else keeps its normal audit + outbox event - permission denials, refusals
(``outcome != "success"``), publishing, deletion, role/permission changes, file access, anything
not in the list. A collector never decides what is security relevant; the allow-list is
deliberately small and explicit.
"""

import uuid
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.audit.service import RequestMeta, record_audit
from app.modules.outbox.service import emit_event

# Routine "create" events of the course tree plus saving a draft. Nothing else may be absorbed.
ABSORBABLE_ACTIONS: frozenset[str] = frozenset(
    {
        "lms.course.created",
        "lms.module.created",
        "lms.section.created",
        "lms.lesson.created",
        "lms.lesson.draft_saved",
    }
)

SUMMARY_ACTION = "lms.course.imported"


@dataclass
class BulkAuditCollector:
    """Collects the routine events of ONE course import and writes a single summary.

    ``import_id`` is the caller's identifier for the job (it is only recorded, never trusted for
    authorization). Create one collector per course; ``flush_summary`` resets it.
    """

    import_id: uuid.UUID
    absorbable: frozenset[str] = ABSORBABLE_ACTIONS
    counts: Counter[str] = field(default_factory=Counter)
    course_id: uuid.UUID | None = None

    def absorb(
        self,
        action: str,
        entity_type: str,
        entity_id: uuid.UUID | None,
        outcome: str = "success",
    ) -> bool:
        """True when the event was counted here (the caller then writes no audit/outbox row)."""
        if outcome != "success" or action not in self.absorbable:
            return False
        self.counts[action] += 1
        if action == "lms.course.created" and entity_id is not None:
            self.course_id = entity_id
        return True

    @property
    def absorbed(self) -> int:
        return sum(self.counts.values())

    async def flush_summary(
        self,
        session: AsyncSession,
        *,
        tenant_id: uuid.UUID,
        actor_user_id: uuid.UUID,
        meta: RequestMeta,
        outcome: str = "success",
        course_id: uuid.UUID | None = None,
        reason: str | None = None,
        extra: dict[str, Any] | None = None,
    ) -> None:
        """Write the one summary audit row (+ one outbox event on success), in the caller's
        transaction, then reset. Call it once per course, also for a failed or partial course
        (``outcome="failed"`` writes the audit row only, as ``audit()`` does for refusals)."""
        target = course_id or self.course_id
        metadata: dict[str, Any] = {
            "importId": str(self.import_id),
            "courseId": str(target) if target else None,
            "counts": dict(self.counts),
            "absorbedEvents": self.absorbed,
            **(extra or {}),
        }
        await record_audit(
            session,
            tenant_id=tenant_id,
            action=SUMMARY_ACTION,
            meta=meta,
            actor_user_id=actor_user_id,
            entity_type="course",
            entity_id=target,
            metadata=metadata,
            reason=reason,
            outcome=outcome,
        )
        if outcome == "success":
            await emit_event(
                session,
                tenant_id=tenant_id,
                event_type=SUMMARY_ACTION,
                entity_type="course",
                entity_id=target,
                actor_user_id=actor_user_id,
            )
        self.counts.clear()
        self.course_id = None


def absorbable_subset(actions: Iterable[str]) -> frozenset[str]:
    """Narrow a collector to fewer actions (never wider than the allow-list)."""
    return frozenset(actions) & ABSORBABLE_ACTIONS

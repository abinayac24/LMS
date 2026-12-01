"""Dependency / impact calculation shared by previews and enforcement.

Every "what will this affect?" function returns a list of ``Impact`` rows. The same list feeds
the ``/dependents`` preview endpoints and the backend guard that refuses the operation, so the
screen and the rules cannot drift apart:

* ``blocker``  - the operation is refused while ``count > 0``.
* ``confirm``  - allowed, but only with an explicit confirmation from the caller.
* ``warning``  - informational; shown before the operation, never blocks.

Nothing here modifies or deactivates related records. Blocked attempts are audited with
``deny`` (actor, action, record, reason and the blocking counts).
"""

import uuid
from dataclasses import dataclass
from typing import Any, Literal

from app.authz.context import AuthContext
from app.core.errors import ConflictError
from app.modules.crud.toolkit import audit

Severity = Literal["blocker", "warning", "confirm"]


@dataclass(frozen=True)
class Impact:
    label: str
    count: int
    severity: Severity = "blocker"
    # A full sentence used instead of "<count> <label>" in refusal messages (rule-style blockers).
    note: str | None = None


def blockers(impacts: list[Impact]) -> list[Impact]:
    return [i for i in impacts if i.severity == "blocker" and i.count > 0]


def blockers_message(impacts: list[Impact], noun: str, action: str) -> str | None:
    """Human refusal text for the blocking rows, or ``None`` when nothing blocks."""
    blocking = blockers(impacts)
    if not blocking:
        return None
    notes = [i.note for i in blocking if i.note]
    counts = [f"{i.count} {i.label}" for i in blocking if not i.note]
    parts = list(notes)
    if counts:
        parts.append(f"{', '.join(counts)} still depend on this {noun}. {action}")
    return " ".join(parts)


def payload(impacts: list[Impact]) -> dict[str, Any]:
    """Response body of every ``/dependents`` endpoint."""
    return {
        "items": [
            {"label": i.label, "count": i.count, "severity": i.severity, "note": i.note}
            for i in impacts
        ],
        "total": sum(i.count for i in impacts),
        "blockingTotal": sum(i.count for i in blockers(impacts)),
        "requiresConfirmation": any(i.severity == "confirm" and i.count > 0 for i in impacts),
    }


async def deny(
    ctx: AuthContext,
    *,
    action: str,
    entity_type: str,
    entity_id: uuid.UUID,
    reason: str,
    code: str | None = None,
    impacts: list[Impact] | None = None,
) -> None:
    """Record a refused operation. The request's transaction is rolled back first (nothing from
    the refused attempt may persist), then the audit row is written and committed on its own."""
    await ctx.db.rollback()
    await audit(
        ctx,
        f"institution.{entity_type}.{action}_denied",
        entity_type,
        entity_id,
        {
            "reason": reason,
            **({"code": code} if code else {}),
            "blockers": [{"label": i.label, "count": i.count} for i in blockers(impacts or [])],
        },
        reason=reason,
        outcome="denied",
    )
    await ctx.db.commit()


class Blocked(ConflictError):
    """A refusal that carries the blocking rows, so callers can audit them."""

    def __init__(self, message: str, impacts: list[Impact], code: str = "HAS_OPEN_DEPENDENTS"):
        super().__init__(message, code=code)
        self.impacts = impacts

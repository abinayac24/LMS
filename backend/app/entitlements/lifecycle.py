"""The subscription lifecycle state, worked out from the snapshot the console pushed.

Same rule as the console's `platform_admin/lifecycle.py` (keep them identical), exact to the second:

* active      the subscription is `active` and now < term_end (or there is no end date)
* grace       term_end <= now < term_end + grace_seconds
* restricted  now >= term_end + grace_seconds, or the subscription is suspended / cancelled

The snapshot's `grace_seconds` is already the grace that applies (the institution's own or the platform
default). Nothing here refuses anything: Phase 3 only REPORTS the state (enforcement is Phase 4).
STAFF-ONLY: never put this in a response a student can read.
"""

from datetime import UTC, datetime, timedelta
from typing import Any

DEFAULT_GRACE_SECONDS = 7 * 24 * 3600


def _parse(value: Any) -> datetime | None:
    if value is None:
        return None
    parsed = value if isinstance(value, datetime) else datetime.fromisoformat(str(value))
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=UTC)


def grace_end(snapshot: dict[str, Any]) -> datetime | None:
    term_end = _parse(snapshot.get("term_end"))
    if term_end is None:
        return None
    grace = snapshot.get("grace_seconds")
    return term_end + timedelta(seconds=DEFAULT_GRACE_SECONDS if grace is None else int(grace))


def compute_state(snapshot: dict[str, Any], now: datetime | None = None) -> str:
    """active | grace | restricted at `now` (default: the current time)."""
    if snapshot.get("subscription_status", "active") != "active":
        return "restricted"
    term_end = _parse(snapshot.get("term_end"))
    current = now or datetime.now(UTC)
    if term_end is None or current < term_end:
        return "active"
    end = grace_end(snapshot)
    if end is not None and current < end:
        return "grace"
    return "restricted"

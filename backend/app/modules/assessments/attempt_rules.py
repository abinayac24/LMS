"""Pure rules for the learner side of an assessment (no database, unit-tested)."""

from datetime import datetime, timedelta

DEFAULT_MAX_MINUTES = (
    1440  # an assessment without a duration is bounded by its close time or one day
)


def compute_deadline(
    started_at: datetime, duration_minutes: int | None, close_at: datetime | None
) -> datetime:
    """Server deadline: start + duration, never later than the assessment's close time."""
    deadline = started_at + timedelta(minutes=duration_minutes or DEFAULT_MAX_MINUTES)
    if close_at is not None and close_at < deadline:
        deadline = close_at
    return deadline


def assessment_state(
    *,
    status: str,
    open_at: datetime | None,
    close_at: datetime | None,
    now: datetime,
    attempts_used: int,
    max_attempts: int,
    has_open_attempt: bool,
) -> str:
    """``in_progress | available | upcoming | completed | missed`` for one learner."""
    if has_open_attempt:
        return "in_progress"
    window_over = status != "published" or (close_at is not None and now >= close_at)
    if not window_over and open_at is not None and now < open_at:
        return "upcoming"
    if attempts_used > 0 and (window_over or attempts_used >= max_attempts):
        return "completed"
    if window_over:
        return "missed"
    if attempts_used >= max_attempts:
        return "completed"
    return "available"


def percent(score: float | None, total: float) -> float | None:
    if score is None or total <= 0:
        return None
    return round(score * 100 / total, 1)

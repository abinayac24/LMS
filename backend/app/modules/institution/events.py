"""Sprint 3 rules for calendar events: all-day vs timed, audience and the read filter.

An event is *all-day* unless it has both a start and an end time; times are wall-clock times in
the event's ``timezone`` (defaulting to the institution's). The date columns always hold the day
range, so date-window queries and the campus/department impact checks work for both kinds.

Audience (``visibility``): ``all`` events are readable by everyone with calendar access,
``students`` events by students and staff, ``staff`` events by staff only. Student accounts
(``user_type == "student"``) are filtered; staff see every event.
"""

from typing import Any

from sqlalchemy import Select

from app.authz.context import AuthContext
from app.core.errors import ValidationFailedError
from app.modules.institution.models import CalendarEvent
from app.modules.institution.service import ensure_institution
from app.modules.institution.settings import get_setting

STUDENT_VISIBLE = ("all", "students")


def audience_filter(ctx: AuthContext, stmt: Select[Any]) -> Select[Any]:
    """Students never see staff-only or inactive events (lists and get-by-id)."""
    if ctx.user_type == "student":
        return stmt.where(
            CalendarEvent.visibility.in_(STUDENT_VISIBLE), CalendarEvent.status == "active"
        )
    return stmt


async def prepare_event(ctx: AuthContext, values: dict[str, Any], _existing: Any) -> None:
    """A new event without an explicit audience gets the institution's default."""
    if values.get("visibility") is None:
        values["visibility"] = await get_setting(
            ctx.db, ctx.tenant_id, "calendar.default_event_visibility"
        )


def _error(message: str, field: str) -> ValidationFailedError:
    return ValidationFailedError(message, details=[{"field": field, "message": message}])


async def validate_event_times(ctx: AuthContext, values: dict[str, Any], existing: Any) -> None:
    """Day range, time pairing, all-day/timed consistency and the timezone (create + update)."""
    if values["end_date"] < values["start_date"]:
        raise _error("End date cannot be before the start date", "endDate")
    start, end = values.get("start_time"), values.get("end_time")
    if (start is None) != (end is None):
        raise _error("Enter both the start time and the end time, or neither", "startTime")
    timed = start is not None and end is not None
    if (
        start is not None
        and end is not None
        and values["start_date"] == values["end_date"]
        and end < start
    ):
        raise _error("End time cannot be before the start time on a one-day event", "endTime")
    timezone = values.get("timezone")
    if timed and not timezone:
        timezone = (await ensure_institution(ctx.db, ctx.tenant_id)).timezone
    all_day = not timed
    values["is_all_day"] = all_day
    values["timezone"] = timezone
    if existing is not None:
        # derived columns are not part of the PATCH body, so they are set on the record itself
        existing.is_all_day = all_day
        existing.timezone = timezone

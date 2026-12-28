"""Section and per-question timers: a pure function from stored timestamps to "where is the student now".

Nothing here touches the database. A timeout is never written down: it is *derived* from the attempt's
start, the limits frozen into the paper and the few explicit actions the student took (``Next`` on a timed
question, ``Finish section``), so a refresh, a closed browser or a second device always gives the same
answer. The server clock decides; the browser only displays.

Paper shape (limits and navigation flags are optional, an old paper has none)::

    {"navigation": {"backSections"?: true},
     "sections": [{"id", "timeLimitSec"?, "backQuestions"?: true,
                   "questions": [{"versionId", "timeLimitSec"?}]}]}

Stored ``timing`` (only explicit actions)::

    {"sections": {sectionId: {"endedAt": iso}}, "questions": {versionId: {"closedAt": iso}}}

Rules
- An assessment with no limit anywhere is *untimed*: nothing is locked or hidden (today's behaviour).
- Otherwise sections run in order. A section's clock starts the moment the previous one is *left* (by its
  timeout or by ``Finish section``); a section with no limit stays open until the student finishes it (or
  the overall deadline passes).
- A section that has a question with a limit is *question-timed*: question k opens when k-1 is *left*, by
  timeout or by ``Next``. Every question's clock is absolute (it runs from the moment the question opened,
  also while the student is looking at another one).
- ``backQuestions`` (per section, default off): ``Next`` only moves on, it does not close the question, so
  the student may return to it until its own clock or the section's ends. Off: ``Next`` closes it for good.
- ``navigation.backSections`` (default off): leaving a section does not lock it; it stays open until its
  own clock (start + limit) or the overall deadline passes. Off: leaving a section locks it for good.
- A question or section whose own clock has run out is always locked, whatever the flags say.
- Every end is capped by the attempt's overall ``deadline_at``.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any

from app.modules.assessments.finalize import GRACE_SECONDS

#: Closing reasons. Only a timeout (not a deliberate Next / Finish) earns the autosave grace.
TIMEOUT = "timeout"
ADVANCE = "advance"
_ATTEMPT = "attempt"


def _limit(item: dict[str, Any]) -> int | None:
    value = item.get("timeLimitSec")
    return int(value) if value else None


def _when(value: Any) -> datetime | None:
    if not value:
        return None
    parsed = datetime.fromisoformat(str(value))
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=UTC)


def _first(options: list[tuple[datetime, str]]) -> tuple[datetime, str]:
    return min(options, key=lambda o: o[0])


def is_timed(paper: dict[str, Any]) -> bool:
    return any(_limit(s) or any(_limit(q) for q in s["questions"]) for s in paper["sections"])


def effective_duration_minutes(duration_minutes: int | None, paper: dict[str, Any]) -> int | None:
    """The overall duration; with none set, the sum of the section limits when every section has one."""
    if duration_minutes:
        return duration_minutes
    total = 0
    for s in paper["sections"]:
        if not s["questions"]:
            continue
        seconds = _limit(s)
        if seconds is None:
            per_q = [_limit(q) for q in s["questions"]]
            if any(v is None for v in per_q):
                return None  # an open-ended section: the platform default applies
            seconds = sum(v for v in per_q if v is not None)
        total += seconds
    return math.ceil(total / 60) if total else None


@dataclass
class TimingState:
    timed: bool = False
    finished: bool = False
    finished_at: datetime | None = None
    #: the section the student has reached furthest (the one "Finish section" ends)
    active_section_id: str | None = None
    section_deadline: datetime | None = None
    #: the newest opened question of the active section (the one "Next" closes or moves on from)
    active_question_id: str | None = None
    question_deadline: datetime | None = None
    locked_sections: list[str] = field(default_factory=list)
    locked_questions: list[str] = field(default_factory=list)
    hidden_questions: list[str] = field(default_factory=list)
    open_questions: set[str] = field(default_factory=set)
    #: every section the student may work in now: the active one plus earlier ones still open
    open_sections: list[str] = field(default_factory=list)
    #: section id -> when its own clock ends (only sections with a limit that is tighter than the attempt)
    section_deadlines: dict[str, datetime] = field(default_factory=dict)
    #: question id -> when its own clock ends (only open questions with a limit)
    question_deadlines: dict[str, datetime] = field(default_factory=dict)
    #: section id -> its newest opened question (only question-timed sections)
    frontier_questions: dict[str, str] = field(default_factory=dict)
    #: question id -> (closed at, reason) for every question that is no longer open
    closed: dict[str, tuple[datetime, str]] = field(default_factory=dict)

    def can_save(self, question_id: str, at: datetime) -> bool:
        """May an answer for this question be stored right now?"""
        if not self.timed:
            return True
        if question_id in self.open_questions:
            return True
        info = self.closed.get(question_id)
        if info is None:
            return False
        closed_at, reason = info
        return reason == TIMEOUT and at <= closed_at + timedelta(seconds=GRACE_SECONDS)


@dataclass
class _Row:
    vid: str
    opened: datetime | None = None  # None: not opened yet
    closed: datetime | None = None  # None: still open (or not opened)
    reason: str | None = None


@dataclass
class _Chain:
    rows: list[_Row]
    ends_at: datetime | None  # when the LAST question closed (None while any is still open)
    ends_reason: str | None


def _chain(
    section: dict[str, Any],
    start: datetime,
    hard_end: datetime | None,
    asked: dict[str, Any],
    hard_reason: str,
    back: bool,
) -> _Chain:
    """Open and close times of a question-timed section's questions, in order.

    A question is *left* when its limit runs out, the student presses ``Next`` or the section ends; the
    next question opens at that moment. Without ``back`` leaving closes it; with ``back`` it stays open
    until its own limit or the section's end.
    """
    rows: list[_Row] = []
    cursor: datetime | None = start
    for q in section["questions"]:
        vid = q["versionId"]
        if cursor is None:  # an earlier question is still current: this one has not opened
            rows.append(_Row(vid))
            continue
        opened = cursor
        lim = _limit(q)
        timeout = (opened + timedelta(seconds=lim), TIMEOUT) if lim else None
        left_options: list[tuple[datetime, str]] = []
        if timeout:
            left_options.append(timeout)
        explicit = _when((asked.get(vid) or {}).get("closedAt"))
        if explicit is not None:
            left_options.append((max(explicit, opened), ADVANCE))
        if hard_end is not None:
            left_options.append((hard_end, hard_reason))
        if not left_options:  # no limit, no Next yet, no section end: the student is still on it
            rows.append(_Row(vid, opened=opened))
            cursor = None
            continue
        left, left_reason = _first(left_options)
        if back:
            close_options = [timeout] if timeout else []
            if hard_end is not None:
                close_options.append((hard_end, hard_reason))
            closed, reason = _first(close_options) if close_options else (None, None)
        else:
            closed, reason = left, left_reason
        rows.append(_Row(vid, opened=opened, closed=closed, reason=reason))
        cursor = left
    ends_at: datetime | None = None
    ends_reason: str | None = None
    if rows and all(r.closed is not None for r in rows):
        for r in rows:
            if r.closed is not None and (ends_at is None or r.closed >= ends_at):
                ends_at, ends_reason = r.closed, r.reason
    return _Chain(rows, ends_at, ends_reason)


def _lock_section(
    state: TimingState,
    section: dict[str, Any],
    rows: list[_Row],
    end: datetime,
    reason: str,
) -> None:
    """The section is over for good at ``end``: every question of it is closed."""
    state.locked_sections.append(section["id"])
    for r in rows or [_Row(q["versionId"]) for q in section["questions"]]:
        shut = min(r.closed, end) if r.closed else end
        state.locked_questions.append(r.vid)
        state.closed[r.vid] = (
            shut,
            (r.reason or reason) if r.closed and r.closed < end else reason,
        )


def _open_section(
    state: TimingState,
    section: dict[str, Any],
    rows: list[_Row],
    *,
    at: datetime,
    lock: datetime,
    deadline: datetime | None,
    frontier: bool,
) -> None:
    """The student may work in this section now (the active one, or an earlier one still open)."""
    sid = section["id"]
    state.open_sections.append(sid)
    if deadline is not None:
        state.section_deadlines[sid] = deadline
    if frontier:
        state.active_section_id = sid
        state.section_deadline = deadline
    if not rows:  # free movement inside the section
        state.open_questions.update(q["versionId"] for q in section["questions"])
        return
    newest: str | None = None
    by_id = {q["versionId"]: q for q in section["questions"]}
    for r in rows:
        if r.closed is not None and r.closed <= at:
            state.locked_questions.append(r.vid)
            state.closed[r.vid] = (r.closed, r.reason or ADVANCE)
        elif r.opened is not None and r.opened <= at:
            state.open_questions.add(r.vid)
            newest = r.vid
            qlim = _limit(by_id[r.vid])
            if qlim:  # a question's own countdown starts when it opened
                state.question_deadlines[r.vid] = min(r.opened + timedelta(seconds=qlim), lock)
        else:
            state.hidden_questions.append(r.vid)
    if newest is not None:
        state.frontier_questions[sid] = newest
        if frontier:
            state.active_question_id = newest
            state.question_deadline = state.question_deadlines.get(newest)


def derive(
    paper: dict[str, Any],
    timing: dict[str, Any] | None,
    started_at: datetime,
    deadline_at: datetime,
    at: datetime,
) -> TimingState:
    """Where the student is at ``at``. Pure: the same inputs always give the same state."""
    state = TimingState(timed=is_timed(paper))
    if not state.timed:
        return state
    timing = timing or {}
    explicit_sections = timing.get("sections") or {}
    explicit_questions = timing.get("questions") or {}
    back_sections = bool((paper.get("navigation") or {}).get("backSections"))
    sections = [s for s in paper["sections"] if s["questions"]]

    if at >= deadline_at:  # the whole attempt is over; everything is closed
        state.finished = True
        state.finished_at = deadline_at
        for s in sections:
            state.locked_sections.append(s["id"])
            for q in s["questions"]:
                state.locked_questions.append(q["versionId"])
                state.closed[q["versionId"]] = (deadline_at, _ATTEMPT)
        return state

    cursor = started_at
    active = False
    last_reason = ADVANCE
    for s in sections:
        sid = s["id"]
        qids = [q["versionId"] for q in s["questions"]]
        if active:  # a later section: nothing of it has started
            state.hidden_questions.extend(qids)
            continue
        question_timed = any(_limit(q) for q in s["questions"])
        # The section's own clock (or the overall deadline), and the student pressing "Finish section".
        clock: list[tuple[datetime, str]] = [(deadline_at, _ATTEMPT)]
        lim = _limit(s)
        if lim:
            clock.append((cursor + timedelta(seconds=lim), TIMEOUT))
        clock_end, clock_reason = _first(clock)
        pressed = _when((explicit_sections.get(sid) or {}).get("endedAt"))
        leave_options = list(clock)
        if pressed is not None:
            leave_options.append((max(pressed, cursor), ADVANCE))
        # leave: the student moves on (the next section's clock starts).
        # lock: the section stops taking answers. Without backSections they are the same moment.
        leave, leave_reason = _first(leave_options)
        lock, lock_reason = (clock_end, clock_reason) if back_sections else (leave, leave_reason)
        rows: list[_Row] = []
        if question_timed:
            chain = _chain(
                s, cursor, lock, explicit_questions, lock_reason, bool(s.get("backQuestions"))
            )
            rows = chain.rows
            if chain.ends_at is not None and chain.ends_at <= lock:
                # every question closed before the section's own clock: the section is done
                done = TIMEOUT if chain.ends_reason == TIMEOUT else ADVANCE
                if chain.ends_at <= leave:
                    leave, leave_reason = chain.ends_at, done
                lock, lock_reason = chain.ends_at, done
        deadline = clock_end if clock_reason != _ATTEMPT else None
        if leave <= at:  # the student has moved on from this section
            state.finished_at = leave
            last_reason = leave_reason
            if lock <= at:  # and it is over for good
                _lock_section(state, s, rows, lock, lock_reason)
            else:  # it stays open for a return until its own clock runs out
                _open_section(state, s, rows, at=at, lock=lock, deadline=deadline, frontier=False)
            cursor = leave
            continue
        active = True  # this is the section the student is in
        _open_section(state, s, rows, at=at, lock=lock, deadline=deadline, frontier=True)
    if not active:  # every section has been left: nothing stays open
        state.finished = True
        for sid in state.open_sections:
            state.locked_sections.append(sid)
        for vid in sorted(state.open_questions):
            state.locked_questions.append(vid)
            state.closed[vid] = (state.finished_at or deadline_at, last_reason)
        state.open_sections.clear()
        state.open_questions.clear()
        state.section_deadlines.clear()
        state.question_deadlines.clear()
        state.frontier_questions.clear()
    return state

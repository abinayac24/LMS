"""Section / per-question timers: the pure state machine (no database)."""

from datetime import UTC, datetime, timedelta
from typing import Any

from app.modules.assessments.timing_rules import (
    GRACE_SECONDS,
    TimingState,
    derive,
    effective_duration_minutes,
    is_timed,
)

T0 = datetime(2030, 1, 1, 9, 0, tzinfo=UTC)


def at(seconds: int) -> datetime:
    return T0 + timedelta(seconds=seconds)


def q(vid: str, limit: int | None = None) -> dict[str, Any]:
    out: dict[str, Any] = {"versionId": vid, "qtype": "single_mcq", "marks": 1.0, "optionOrder": []}
    if limit:
        out["timeLimitSec"] = limit
    return out


def sec(
    sid: str,
    questions: list[dict[str, Any]],
    limit_min: int | None = None,
    back_questions: bool = False,
) -> dict[str, Any]:
    out: dict[str, Any] = {"id": sid, "title": sid, "questions": questions}
    if limit_min:
        out["timeLimitSec"] = limit_min * 60
    if back_questions:
        out["backQuestions"] = True
    return out


def paper_listening() -> dict[str, Any]:
    """Listening: 30 min section of 6 questions x 5 min; Reading: 10 min, free movement; Writing: open."""
    return {
        "sections": [
            sec("L", [q(f"l{i}", 300) for i in range(1, 7)], 30),
            sec("R", [q("r1"), q("r2")], 10),
            sec("W", [q("w1")]),
        ]
    }


DEADLINE = at(3 * 3600)


def state(paper: dict[str, Any], seconds: int, timing: dict[str, Any] | None = None) -> TimingState:
    return derive(paper, timing, T0, DEADLINE, at(seconds))


def test_untimed_paper_changes_nothing() -> None:
    paper = {"sections": [sec("A", [q("a"), q("b")])]}
    assert not is_timed(paper)
    s = state(paper, 99999)
    assert not s.timed and not s.finished and not s.locked_questions and not s.hidden_questions
    assert s.can_save("a", at(99999))


def test_forward_only_questions_open_one_at_a_time() -> None:
    s = state(paper_listening(), 10)
    assert s.active_section_id == "L" and s.active_question_id == "l1"
    assert s.question_deadline == at(300) and s.section_deadline == at(1800)
    assert s.hidden_questions[:5] == ["l2", "l3", "l4", "l5", "l6"]
    assert {"r1", "r2", "w1"} <= set(s.hidden_questions)
    assert s.can_save("l1", at(10)) and not s.can_save("l2", at(10))  # no peeking, no early save


def test_question_times_out_and_the_next_one_starts_from_that_moment() -> None:
    s = state(paper_listening(), 301)
    assert s.active_question_id == "l2" and s.locked_questions == ["l1"]
    assert s.question_deadline == at(600)
    assert not s.can_save("l1", at(301 + GRACE_SECONDS + 1))  # time is up


def test_last_autosave_of_a_timed_out_question_gets_a_short_grace() -> None:
    s = state(paper_listening(), 302)
    assert s.can_save("l1", at(302))  # closed at 300, inside the grace
    assert not s.can_save("l1", at(300 + GRACE_SECONDS + 1))


def test_explicit_next_moves_on_early_and_gets_no_grace() -> None:
    timing = {"questions": {"l1": {"closedAt": at(60).isoformat()}}}
    s = state(paper_listening(), 100, timing)
    assert s.active_question_id == "l2" and s.question_deadline == at(360)  # 5 min from the Next
    assert not s.can_save("l1", at(100))  # a deliberate Next is final


def test_time_spent_offline_still_counts() -> None:
    s = state(paper_listening(), 5 * 300 + 10)  # the browser was closed for 25 minutes
    assert s.active_question_id == "l6" and len(s.locked_questions) == 5


def test_section_timeout_moves_to_the_next_section_and_locks_the_old_one() -> None:
    s = state(paper_listening(), 1800 + 5)
    assert s.locked_sections == ["L"] and s.active_section_id == "R"
    assert set(s.locked_questions) == {f"l{i}" for i in range(1, 7)}
    # Reading is free movement: both questions open, the section clock started at 30:00
    assert s.open_questions == {"r1", "r2"} and s.active_question_id is None
    assert s.section_deadline == at(1800 + 600)
    assert s.hidden_questions == ["w1"]


def test_finish_section_early_starts_the_next_section_then() -> None:
    timing = {"sections": {"L": {"endedAt": at(120).isoformat()}}}
    s = state(paper_listening(), 130, timing)
    assert s.active_section_id == "R" and s.section_deadline == at(120 + 600)


def test_an_open_ended_section_never_times_out_but_the_attempt_does() -> None:
    s = state(paper_listening(), 1800 + 600 + 50)
    assert s.active_section_id == "W" and s.section_deadline is None
    assert s.open_questions == {"w1"}
    over = state(paper_listening(), 3 * 3600)
    assert over.finished and not over.can_save("w1", at(3 * 3600 + 60))


def test_section_clock_is_capped_by_the_overall_deadline() -> None:
    paper = {"sections": [sec("A", [q("a1"), q("a2")], 60)]}
    s = derive(paper, None, T0, at(600), at(100))  # 60 min section, but only 10 min overall
    assert s.active_section_id == "A"
    assert s.section_deadline is None  # the overall deadline is the tighter clock, shown separately
    assert derive(paper, None, T0, at(600), at(601)).finished


def test_finishing_the_last_section_finishes_the_attempt() -> None:
    paper = {"sections": [sec("A", [q("a1")], 5)]}
    s = derive(paper, {"sections": {"A": {"endedAt": at(30).isoformat()}}}, T0, DEADLINE, at(31))
    assert s.finished and s.finished_at == at(30)


def test_last_question_closing_ends_a_question_timed_section_without_a_section_limit() -> None:
    paper = {"sections": [sec("A", [q("a1", 60), q("a2", 60)])]}
    assert derive(paper, None, T0, DEADLINE, at(119)).active_question_id == "a2"
    done = derive(paper, None, T0, DEADLINE, at(121))
    assert done.finished and done.finished_at == at(120)


def test_stale_explicit_close_after_the_natural_timeout_is_ignored() -> None:
    timing = {"questions": {"l1": {"closedAt": at(900).isoformat()}}}
    s = state(paper_listening(), 400, timing)
    assert s.active_question_id == "l2"  # l1 timed out at 300 whatever was stored later


def test_effective_duration_uses_the_overall_value_or_the_section_sum() -> None:
    assert effective_duration_minutes(45, paper_listening()) == 45
    timed_all = {"sections": [sec("A", [q("a")], 20), sec("B", [q("b", 90), q("c", 90)])]}
    assert effective_duration_minutes(None, timed_all) == 23  # 20 min + 3 min
    assert effective_duration_minutes(None, paper_listening()) is None  # Writing is open-ended
    assert effective_duration_minutes(None, {"sections": [sec("A", [q("a")])]}) is None


# ------------------------------------------------------------- configurable back-navigation
def paper_example(back_questions: bool = False, back_sections: bool = False) -> dict[str, Any]:
    """Listening: 10 min section, 2 questions x 5 min. Reading: 5 min section, free movement."""
    paper: dict[str, Any] = {
        "sections": [
            sec("L", [q("l1", 300), q("l2", 300)], 10, back_questions),
            sec("R", [q("r1"), q("r2")], 5),
        ]
    }
    if back_sections:
        paper["navigation"] = {"backSections": True}
    return paper


def next_at(vid: str, seconds: int) -> dict[str, Any]:
    return {"questions": {vid: {"closedAt": at(seconds).isoformat()}}}


def test_back_questions_on_next_keeps_the_earlier_question_open() -> None:
    s = state(paper_example(back_questions=True), 130, next_at("l1", 120))
    assert s.open_questions == {"l1", "l2"} and not s.locked_questions
    assert s.active_question_id == "l2" and s.frontier_questions == {"L": "l2"}
    assert s.question_deadlines == {"l1": at(300), "l2": at(420)}  # both clocks keep running
    assert s.can_save("l1", at(130)) and s.can_save("l2", at(130))


def test_back_questions_off_next_closes_the_question_for_good() -> None:
    s = state(paper_example(), 130, next_at("l1", 120))
    assert s.open_questions == {"l2"} and s.locked_questions == ["l1"]
    assert s.frontier_questions == {"L": "l2"} and not s.can_save("l1", at(130))


def test_back_questions_on_an_earlier_question_still_times_out_by_itself() -> None:
    s = state(paper_example(back_questions=True), 301, next_at("l1", 120))
    assert s.locked_questions == ["l1"] and s.open_questions == {"l2"}  # l1's 5 min are over
    assert s.can_save("l1", at(302))  # a timeout earns the short autosave grace
    assert not s.can_save("l1", at(300 + GRACE_SECONDS + 1))


def test_back_questions_on_a_question_that_times_out_elsewhere_opens_the_next_one() -> None:
    paper = {"sections": [sec("L", [q("a", 300), q("b", 300), q("c", 300)], 30, True)]}
    timing = next_at("a", 100)  # on b since 100:00 (b closes at 400), a closes at 300
    early = derive(paper, timing, T0, DEADLINE, at(250))
    assert early.open_questions == {"a", "b"} and early.hidden_questions == ["c"]
    late = derive(paper, timing, T0, DEADLINE, at(405))  # b timed out: c opened at 400
    assert late.open_questions == {"c"} and late.locked_questions == ["a", "b"]
    assert late.active_question_id == "c" and late.question_deadlines == {"c": at(700)}


def test_back_questions_section_ends_when_the_last_question_closes() -> None:
    paper = {"sections": [sec("L", [q("a", 60), q("b", 60)], None, True), sec("R", [q("r")])]}
    s = derive(paper, next_at("a", 10), T0, DEADLINE, at(71))  # a: 0..60, b: 10..70
    assert s.locked_sections == ["L"] and s.active_section_id == "R"


def test_back_sections_off_a_finished_section_is_locked_for_good() -> None:
    timing = {"sections": {"L": {"endedAt": at(420).isoformat()}}}
    s = state(paper_example(), 430, timing)
    assert s.locked_sections == ["L"] and s.open_sections == ["R"]


def test_back_sections_on_the_example_listening_stays_open_until_its_own_clock() -> None:
    timing = {"sections": {"L": {"endedAt": at(420).isoformat()}}}  # finished Listening at 7 min
    s = state(paper_example(back_sections=True), 430, timing)
    assert s.active_section_id == "R" and s.open_sections == ["L", "R"]
    assert s.section_deadlines == {"L": at(600), "R": at(420 + 300)}  # Reading starts at 7:00
    # Questions inside it stay forward only: l1 timed out at 5:00, l2 is the one still open
    assert not s.locked_sections and s.open_questions >= {"l2"} and s.locked_questions == ["l1"]
    assert s.can_save("l2", at(430))
    gone = state(paper_example(back_sections=True), 601, timing)  # Listening's 10 minutes are over
    assert gone.locked_sections == ["L"] and gone.open_sections == ["R"]
    assert gone.can_save("l2", at(602)) and not gone.can_save("l2", at(600 + GRACE_SECONDS + 1))


def test_back_sections_on_timeout_of_the_next_section_does_not_lock_the_earlier_one() -> None:
    paper = {
        "navigation": {"backSections": True},
        "sections": [sec("A", [q("a")], 30), sec("B", [q("b")], 5), sec("C", [q("c")])],
    }
    s = derive(paper, {"sections": {"A": {"endedAt": at(60).isoformat()}}}, T0, DEADLINE, at(400))
    assert s.active_section_id == "C"  # B's 5 minutes (60..360) ran out
    assert s.locked_sections == ["B"] and s.open_sections == ["A", "C"]


def test_back_sections_on_an_open_ended_section_stays_open_with_no_deadline_of_its_own() -> None:
    paper = {
        "navigation": {"backSections": True},
        "sections": [sec("A", [q("a")]), sec("B", [q("b")], 5), sec("C", [q("c")])],
    }
    timing = {"sections": {"A": {"endedAt": at(60).isoformat()}}}
    s = derive(paper, timing, T0, DEADLINE, at(4000))  # B timed out long ago
    assert s.active_section_id == "C" and s.open_sections == ["A", "C"]
    assert s.locked_sections == ["B"] and "A" not in s.section_deadlines


def test_back_sections_on_finishing_the_last_section_locks_everything() -> None:
    paper = {
        "navigation": {"backSections": True},
        "sections": [sec("A", [q("a")], 10), sec("B", [q("b")], 5)],
    }
    timing = {
        "sections": {"A": {"endedAt": at(60).isoformat()}, "B": {"endedAt": at(120).isoformat()}}
    }
    s = derive(paper, timing, T0, DEADLINE, at(130))
    assert s.finished and s.finished_at == at(120)
    assert s.locked_sections == ["A", "B"] and not s.open_sections and not s.open_questions
    assert not s.can_save("a", at(130))


def test_both_flags_a_left_question_timed_section_continues_where_it_was() -> None:
    paper = paper_example(back_questions=True, back_sections=True)
    timing = {"sections": {"L": {"endedAt": at(100).isoformat()}}}  # left while on l1
    s = state(paper, 200, timing)
    assert s.active_section_id == "R" and s.open_sections == ["L", "R"]
    assert s.open_questions >= {"l1", "r1", "r2"} and s.hidden_questions == ["l2"]
    assert s.frontier_questions["L"] == "l1"
    back = {**timing, **next_at("l1", 250)}  # returns and presses Next on l1
    t = state(paper, 260, back)
    assert t.open_questions >= {"l1", "l2"} and t.frontier_questions["L"] == "l2"
    assert t.question_deadlines["l2"] == at(550)
    # Listening's own clock (10 min) ends everything in it, whatever the question clocks say
    end = state(paper, 601, back)
    assert "L" in end.locked_sections and {"l1", "l2"} <= set(end.locked_questions)


def test_old_paper_without_flags_behaves_as_before() -> None:
    s = state(paper_listening(), 1800 + 5)
    assert s.open_sections == ["R"] and s.frontier_questions == {}

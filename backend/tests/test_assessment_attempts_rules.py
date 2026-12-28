"""Pure tests for grading, paper building, attempt rules and the learner-side key-leak guard."""

import re
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from app.modules.assessments import attempt_rules as r
from app.modules.assessments.grading import build_paper, clean_answer, grade

APP = Path(__file__).resolve().parents[1] / "app" / "modules" / "assessments"


def g(qtype: str, key: dict, answer: dict | None, marks: float = 2, neg: float = 0):  # type: ignore[type-arg]
    return grade(qtype, key, answer, marks, neg)


def test_single_mcq_correct_wrong_blank_and_negative() -> None:
    key = {"correct": [1]}
    assert g("single_mcq", key, {"choice": [1]}).marks == 2
    assert g("single_mcq", key, {"choice": [0]}).marks == 0
    assert g("single_mcq", key, {"choice": [0]}, neg=0.25).marks == -0.5
    assert g("single_mcq", key, {"choice": []}, neg=0.25).marks == 0  # blank is never penalised
    assert g("single_mcq", key, None, neg=0.25).marks == 0


def test_multi_mcq_partial_credit() -> None:
    key = {"correct": [0, 2]}
    assert g("multi_mcq", key, {"choice": [0, 2]}).marks == 2
    assert g("multi_mcq", key, {"choice": [0]}).marks == 1
    assert g("multi_mcq", key, {"choice": [0, 1]}).marks == 0  # one right, one wrong cancels
    assert g("multi_mcq", key, {"choice": [1]}, neg=0.5).marks == -1


def test_fill_blank_per_blank_and_numeric() -> None:
    key = {"answers": [["Paris"], ["4", "four"]], "caseSensitive": False, "numeric": False}
    assert g("fill_blank", key, {"blanks": ["paris", "FOUR"]}).marks == 2
    assert g("fill_blank", key, {"blanks": ["paris", "x"]}).marks == 1
    num = {"answers": [["3.14"]], "numeric": True, "tolerance": 0.01}
    assert g("fill_blank", num, {"blanks": ["3.141"]}).marks == 2
    assert g("fill_blank", num, {"blanks": ["3.2"]}).marks == 0
    assert g("fill_blank", num, {"blanks": ["abc"]}).marks == 0


def test_short_answer_normalises_whitespace_and_case() -> None:
    key = {"answers": [["New Delhi"]], "caseSensitive": False}
    assert g("short_answer", key, {"text": "  new   delhi "}).marks == 2
    assert g("short_answer", {**key, "caseSensitive": True}, {"text": "new delhi"}).marks == 0


def test_descriptive_is_manual() -> None:
    out = g("descriptive", {"rubric": ""}, {"text": "anything"})
    assert out.status == "pending_manual" and out.marks == 0


def test_clean_answer_whitelists_and_bounds() -> None:
    assert clean_answer("single_mcq", {"choice": [1], "evil": 1}, 4, 0) == {"choice": [1]}
    with pytest.raises(ValueError):
        clean_answer("single_mcq", {"choice": [9]}, 4, 0)
    with pytest.raises(ValueError):
        clean_answer("single_mcq", {"choice": [0, 1]}, 4, 0)
    with pytest.raises(ValueError):
        clean_answer("fill_blank", {"blanks": ["a", "b"]}, 0, 1)
    with pytest.raises(ValueError):
        clean_answer("descriptive", {"text": "x" * 20001}, 0, 0)


def _paper(seed: str, shuffle: bool = True) -> dict:  # type: ignore[type-arg]
    versions = {f"v{i}": {"qtype": "single_mcq", "n_options": 4, "n_blanks": 0} for i in range(8)}
    items = [
        {
            "kind": "fixed",
            "section_id": "s1",
            "position": 1,
            "version_id": "v0",
            "marks": 1,
            "pick_count": 0,
            "pinned": [],
        },
        {
            "kind": "pool",
            "section_id": "s1",
            "position": 2,
            "version_id": None,
            "marks": 2,
            "pick_count": 3,
            "pinned": [f"v{i}" for i in range(1, 8)],
        },
    ]
    return build_paper(
        [{"id": "s1", "title": "A"}],
        items,
        versions,
        shuffle_questions=shuffle,
        shuffle_options=shuffle,
        seed=seed,
    )


def test_paper_is_deterministic_per_seed_and_varies_between_seeds() -> None:
    assert _paper("a") == _paper("a")
    qs = _paper("a")["sections"][0]["questions"]
    assert len(qs) == 4 and len({q["versionId"] for q in qs}) == 4
    assert any(_paper(s) != _paper("a") for s in "bcdefg")
    assert sorted(qs[0]["optionOrder"]) == [0, 1, 2, 3]


def test_paper_without_shuffle_keeps_order() -> None:
    qs = _paper("a", shuffle=False)["sections"][0]["questions"]
    assert qs[0]["versionId"] == "v0" and qs[0]["optionOrder"] == [0, 1, 2, 3]


def test_deadline_is_capped_by_close_time() -> None:
    t = datetime(2026, 1, 1, 10, 0, tzinfo=UTC)
    assert r.compute_deadline(t, 30, None) == t + timedelta(minutes=30)
    assert r.compute_deadline(t, 30, t + timedelta(minutes=10)) == t + timedelta(minutes=10)
    assert r.compute_deadline(t, None, None) == t + timedelta(minutes=1440)


@pytest.mark.parametrize(
    ("kw", "expected"),
    [
        ({"has_open_attempt": True}, "in_progress"),
        ({"open_offset": 5}, "upcoming"),
        ({}, "available"),
        ({"used": 1}, "completed"),
        ({"used": 1, "max": 3}, "available"),
        ({"used": 1, "max": 3, "close_offset": -1}, "completed"),
        ({"close_offset": -1}, "missed"),
        ({"status": "closed"}, "missed"),
    ],
)
def test_assessment_state(kw: dict, expected: str) -> None:  # type: ignore[type-arg]
    now = datetime(2026, 1, 1, 10, 0, tzinfo=UTC)
    state = r.assessment_state(
        status=kw.get("status", "published"),
        open_at=now + timedelta(minutes=kw["open_offset"]) if "open_offset" in kw else None,
        close_at=now + timedelta(minutes=kw["close_offset"]) if "close_offset" in kw else None,
        now=now,
        attempts_used=kw.get("used", 0),
        max_attempts=kw.get("max", 1),
        has_open_attempt=kw.get("has_open_attempt", False),
    )
    assert state == expected


def test_learner_module_never_touches_answer_keys() -> None:
    """The learner route file must not import or select the key table (see review.py for the gate)."""
    src = (APP / "learner.py").read_text(encoding="utf-8")
    assert "QuestionKey" not in src and "question_keys" not in src
    for field in ("explanation", "rubric", "correct", "accepted"):
        # only the review models (post-attempt) may carry these
        for match in re.finditer(rf"^\s+{field}\w*\s*:", src, flags=re.M):
            line = src[: match.start()].count("\n") + 1
            assert "class ReviewQuestion" in "\n".join(
                src.splitlines()[max(0, line - 25) : line]
            ), f"{field} found outside ReviewQuestion at line {line}"

"""Pure authoring rules: presets, schema shape and publish readiness (no database)."""

import uuid
from datetime import UTC, datetime, timedelta

import pytest
from app.core.errors import ValidationFailedError
from app.modules.assessments.authoring_rules import (
    PRESETS,
    AssessmentCreate,
    ItemIn,
    item_marks,
    preset_defaults,
    publish_issues,
)
from pydantic import ValidationError

NOW = datetime(2026, 1, 1, tzinfo=UTC)


def _ready(**over):  # type: ignore[no-untyped-def]
    base = dict(
        title="T",
        open_at=None,
        close_at=None,
        duration_minutes=30,
        audience_count=1,
        sections=[
            {"title": "S", "items": [{"kind": "fixed", "total": 2, "eligible": 0, "pick_count": 0}]}
        ],
        now=NOW,
    )
    base.update(over)
    return publish_issues(**base)


def test_every_type_has_a_preset_and_aptitude_enables_the_calculator() -> None:
    assert len(PRESETS) == 10
    assert preset_defaults("aptitude")["calculator"] == "scientific"
    assert preset_defaults("practice_quiz")["calculator"] == "off"
    assert preset_defaults("examination")["proctoring"]["enabled"] is True


def test_presets_do_not_share_mutable_state() -> None:
    a = preset_defaults("examination")
    a["proctoring"]["enabled"] = False
    assert preset_defaults("examination")["proctoring"]["enabled"] is True


def test_create_requires_only_title_and_type_and_rejects_unknown_fields() -> None:
    assert AssessmentCreate(title="x", atype="aptitude").max_attempts is None
    with pytest.raises(ValidationError):
        AssessmentCreate(title="x", atype="coding")  # type: ignore[arg-type]
    with pytest.raises(ValidationError):
        AssessmentCreate(title="x", atype="aptitude", tenant_id="a")  # type: ignore[call-arg]


def test_window_must_close_after_it_opens() -> None:
    with pytest.raises(ValidationFailedError):
        AssessmentCreate(title="x", atype="graded_quiz", open_at=NOW, close_at=NOW)


def test_item_shapes() -> None:
    q = uuid.uuid4()
    assert ItemIn(kind="fixed", question_id=q).marks is None
    with pytest.raises(ValidationFailedError):
        ItemIn(kind="fixed")
    with pytest.raises(ValidationFailedError):
        ItemIn(kind="pool", bank_id=uuid.uuid4(), pick_count=3)  # no marks
    with pytest.raises(ValidationFailedError):
        ItemIn(kind="pool", bank_id=uuid.uuid4(), pick_count=3, marks=1, question_id=q)


def test_marks_arithmetic() -> None:
    assert item_marks("fixed", None, 3, None) == 3
    assert item_marks("fixed", 5, 3, None) == 5
    assert item_marks("pool", 2, None, 4) == 8


def test_ready_assessment_has_no_issues() -> None:
    assert _ready() == []


def test_publish_blockers() -> None:
    assert any("batch or section" in m for m in _ready(audience_count=0))
    assert any("at least one question" in m for m in _ready(sections=[]))
    assert any("no questions" in m for m in _ready(sections=[{"title": "S", "items": []}]))
    assert any(
        "only 2 match" in m
        for m in _ready(
            sections=[
                {
                    "title": "S",
                    "items": [{"kind": "pool", "total": 6, "eligible": 2, "pick_count": 3}],
                }
            ]
        )
    )
    assert any(
        "archived" in m
        for m in _ready(
            sections=[
                {
                    "title": "S",
                    "items": [
                        {
                            "kind": "fixed",
                            "total": 1,
                            "inactive": True,
                            "eligible": 0,
                            "pick_count": 0,
                        }
                    ],
                }
            ]
        )
    )
    assert any("past" in m for m in _ready(close_at=NOW - timedelta(days=1)))
    assert any(
        "shorter than the duration" in m
        for m in _ready(open_at=NOW, close_at=NOW + timedelta(minutes=10), duration_minutes=30)
    )


# ----------------------------------------------------------------- section / question timers
def _timed(sec_limits, q_limits=None, **over):  # type: ignore[no-untyped-def]
    sections = [
        {
            "title": f"S{i}",
            "time_limit_minutes": m,
            "items": [
                {
                    "kind": "fixed",
                    "total": 1,
                    "eligible": 0,
                    "pick_count": 0,
                    "time_limit_seconds": (q_limits or {}).get(i),
                }
            ],
        }
        for i, m in enumerate(sec_limits)
    ]
    return _ready(sections=sections, **over)


def test_untimed_sections_add_no_timer_issues() -> None:
    assert _timed([None, None]) == []


def test_section_limits_within_the_duration_are_fine() -> None:
    assert _timed([10, 20], duration_minutes=30) == []


def test_section_limits_above_the_duration_block_publish() -> None:
    issues = _timed([20, 20], duration_minutes=30)
    assert any("add up to 40 min" in m and "30 min" in m for m in issues)


def test_question_limit_longer_than_its_section_blocks_publish() -> None:
    issues = _timed([1], q_limits={0: 90}, duration_minutes=30)
    assert any("question time limit is longer" in m for m in issues)
    assert _timed([1], q_limits={0: 60}, duration_minutes=30) == []


def test_no_duration_uses_the_sum_of_section_limits_for_the_window() -> None:
    opens = NOW + timedelta(days=1)
    short = _timed(
        [30], duration_minutes=None, open_at=opens, close_at=opens + timedelta(minutes=10)
    )
    assert any("combined section time limits" in m for m in short)
    ok = _timed([30], duration_minutes=None, open_at=opens, close_at=opens + timedelta(minutes=30))
    assert ok == []


def test_item_and_section_limit_bounds() -> None:
    from app.modules.assessments.authoring_rules import SectionIn

    ItemIn(kind="fixed", question_id=uuid.uuid4(), time_limit_seconds=10)
    for bad in (9, 86401, 0):
        with pytest.raises(ValidationError):
            ItemIn(kind="fixed", question_id=uuid.uuid4(), time_limit_seconds=bad)
    assert SectionIn(title="x", time_limit_minutes=1440).time_limit_minutes == 1440
    for bad in (0, 1441):
        with pytest.raises(ValidationError):
            SectionIn(title="x", time_limit_minutes=bad)

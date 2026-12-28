"""Pure proctoring rules: what counts as a violation, de-duplication, the limit, detail clean-up."""

from datetime import UTC, datetime, timedelta

from app.modules.assessments import proctor_rules as r

ALL = {
    "enabled": True,
    "fullscreen": True,
    "block_clipboard": True,
    "block_context_menu": True,
    "detect_tab_switch": True,
    "max_violations": 3,
}
T0 = datetime(2030, 1, 1, tzinfo=UTC)


def test_nothing_counts_when_proctoring_is_off_or_the_toggle_is_off() -> None:
    assert not r.would_count("tab_hidden", {**ALL, "enabled": False})
    assert not r.would_count("paste", {**ALL, "block_clipboard": False})
    assert not r.would_count("fullscreen_exit", {**ALL, "fullscreen": False})
    assert not r.would_count("context_menu", {**ALL, "block_context_menu": False})
    assert r.would_count("tab_hidden", ALL) and r.would_count("window_blur", ALL)
    assert r.would_count("copy", ALL) and r.would_count("cut", ALL) and r.would_count("paste", ALL)


def test_informational_events_never_count() -> None:
    for kind in (
        "tab_visible",
        "window_focus",
        "fullscreen_enter",
        "connection_lost",
        "connection_restored",
        "attempt_started",
        "attempt_ended",
        "session_takeover",
    ):
        assert not r.would_count(kind, ALL), kind


def test_one_action_with_two_browser_events_counts_once() -> None:
    last = {"focus": T0}
    assert not r.should_count("window_blur", ALL, last, T0 + timedelta(seconds=1))
    assert r.should_count("window_blur", ALL, last, T0 + timedelta(seconds=3))
    # different families do not hide each other
    assert r.should_count("paste", ALL, last, T0 + timedelta(seconds=1))
    # copy then paste together are one clipboard action
    assert not r.should_count("copy", ALL, {"clipboard": T0}, T0 + timedelta(seconds=1))


def test_limit_and_defaults() -> None:
    assert not r.limit_reached(2, ALL) and r.limit_reached(3, ALL) and r.limit_reached(9, ALL)
    assert r.max_violations({}) == 3 and r.max_violations({"max_violations": 0}) == 1


def test_detail_is_small_and_flat() -> None:
    out = r.sanitize_detail(
        {
            "a": "x" * 500,
            "b": {"nested": 1},
            "c": [1],
            "d": 4,
            "e": None,
            "f": True,
            **{f"k{i}": i for i in range(20)},
        }
    )
    assert len(out["a"]) == 200 and "b" not in out and "c" not in out
    assert out["d"] == 4 and out["e"] is None and out["f"] is True and len(out) <= 8
    assert r.sanitize_detail(None) == {}


def test_every_kind_has_a_label_and_the_kind_sets_do_not_overlap() -> None:
    assert not (r.CLIENT_KINDS & r.SERVER_KINDS)
    for kind in r.CLIENT_KINDS | r.SERVER_KINDS:
        assert r.LABELS.get(kind), kind

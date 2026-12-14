"""The payment step timer: names and milliseconds only, never an id, and a no-op outside a trace."""

import logging

import pytest

from app.core import steptimer


def test_label_never_contains_an_id() -> None:
    label = steptimer.label_for("GET", "/payments/pay_U9qaucFwC3llHK?x=1") + steptimer.label_for(
        "PUT", "/organizations/9fd73771-6712-426a-b85e-23bd48f0a27f/entitlements"
    )
    assert "pay_U9" not in label
    assert "9fd73771" not in label
    assert ":id" in label


def test_step_outside_a_trace_is_a_no_op() -> None:
    with steptimer.step("anything"):
        pass  # must not raise or log


def test_trace_logs_one_line_with_nested_steps(caplog: pytest.LogCaptureFixture) -> None:
    with (
        caplog.at_level(logging.INFO, logger="app.timing"),
        steptimer.trace("verify"),
        steptimer.step("outer"),
        steptimer.step("inner"),
    ):
        pass
    lines = [r.getMessage() for r in caplog.records if r.name == "app.timing"]
    assert len(lines) == 1
    assert "payment timing verify" in lines[0]
    assert ">outer" in lines[0] and ">>inner" in lines[0]
    assert "db_queries=0" in lines[0]


def test_a_trace_inside_a_trace_is_just_a_step(caplog: pytest.LogCaptureFixture) -> None:
    with (
        caplog.at_level(logging.INFO, logger="app.timing"),
        steptimer.trace("outer"),
        steptimer.trace("webhook"),
    ):
        pass
    lines = [r.getMessage() for r in caplog.records if r.name == "app.timing"]
    assert len(lines) == 1

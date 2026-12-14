"""Audit export (Phase 7): spreadsheet-formula safety, the CSV shape and the shared filter."""

import csv
import io
from datetime import UTC, datetime
from uuid import uuid4

import pytest

from app.platform_admin.audit_log import _safe_cell, _where, to_csv


@pytest.mark.parametrize("danger", ["=1+1", "+SUM(A1)", "-2", "@cmd", "\tx", "\rx"])
def test_cells_that_would_run_as_formulas_are_neutralised(danger: str) -> None:
    assert _safe_cell(danger) == "'" + danger


@pytest.mark.parametrize("fine", ["Invoice issued", "INV-2026-0004", "", None, 5])
def test_ordinary_cells_are_left_alone(fine: object) -> None:
    assert _safe_cell(fine) == ("" if fine is None else str(fine))


def _row(**over: object) -> dict[str, object]:
    base: dict[str, object] = {
        "occurred_at": datetime(2026, 12, 7, 9, 0, 0, tzinfo=UTC),
        "action": "invoice.voided",
        "resource_type": "invoice",
        "resource_id": uuid4(),
        "organization_id": uuid4(),
        "actor_name": "Super Admin",
        "reason": "Withdrawn by the institution",
        "before_values": None,
        "after_values": {"count": 1},
        "request_id": "abcd1234",
    }
    base.update(over)
    return base


def test_csv_has_a_header_and_one_line_per_entry() -> None:
    rows = list(csv.reader(io.StringIO(to_csv([_row(), _row(action="payment.recorded")]))))
    assert rows[0][:3] == ["when", "action", "record_type"]
    assert len(rows) == 3
    assert rows[1][1] == "invoice.voided"
    assert rows[1][8] == '{"count": 1}'


def test_a_hostile_actor_name_or_reason_cannot_become_a_formula() -> None:
    hostile = to_csv([_row(actor_name="=HYPERLINK(1)", reason="@x")])
    rows = list(csv.reader(io.StringIO(hostile)))
    assert rows[1][5] == "'=HYPERLINK(1)"
    assert rows[1][6] == "'@x"


def test_filter_clause_uses_bind_parameters_only() -> None:
    org = uuid4()
    where, params = _where(
        action="invoice.voided",
        resource_type=None,
        actor_user_id=None,
        organization_id=org,
        resource_id=None,
        occurred_from=datetime(2026, 1, 1, tzinfo=UTC),
        occurred_to=None,
    )
    assert where == (
        "true AND a.action = :action AND a.organization_id = :organization_id"
        " AND a.occurred_at >= :occurred_from"
    )
    assert params["organization_id"] == org
    assert "invoice.voided" not in where

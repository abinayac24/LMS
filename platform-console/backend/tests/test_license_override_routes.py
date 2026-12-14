"""Paid-override routes: they exist, are guarded, and the request body refuses bad billing input.

Pure (no database): the money path itself is covered by scripts/license_smoke."""

import pytest
from pydantic import ValidationError

from app.api.v1 import platform_licenses as routes
from app.api.v1.platform_licenses import OverrideRequest

BASE = {
    "kind": "limit",
    "key": "max_students",
    "mode": "add",
    "value": 100,
    "reason": "extra seats",
}


def _routes() -> set[tuple[str, str]]:
    return {
        (r.path, m)
        for r in routes.router.routes
        if hasattr(r, "path")
        for m in (getattr(r, "methods", None) or ())
    }


def test_override_routes_are_registered() -> None:
    have = _routes()
    assert ("/platform/licenses/{organization_id}/overrides", "POST") in have
    assert ("/platform/licenses/{organization_id}/overrides/{override_id}", "DELETE") in have
    assert ("/platform/licenses/{organization_id}/overrides/{override_id}/reapply", "POST") in have


def test_free_override_needs_no_billing_fields() -> None:
    body = OverrideRequest(**BASE)
    assert body.amount_minor is None and body.activation_mode is None


def test_billed_override_accepts_both_activation_modes() -> None:
    for mode in ("hold_until_paid", "immediate"):
        body = OverrideRequest(**BASE, amount_minor=50000, activation_mode=mode, due_days=14)
        assert body.activation_mode == mode


@pytest.mark.parametrize(
    "extra",
    [
        {"amount_minor": 0},
        {"amount_minor": -5},
        {"amount_minor": 1_000_000_001},
        {"amount_minor": 100, "activation_mode": "later"},
        {"amount_minor": 100, "due_days": 0},
        {"amount_minor": 100, "due_days": 366},
        {"amount_minor": 100, "description": "x" * 201},
        {"unknown_field": 1},
    ],
)
def test_bad_billing_input_is_refused(extra: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        OverrideRequest(**BASE, **extra)


def test_tax_choice_needs_an_amount_and_is_accepted_with_one() -> None:
    from app.core.exceptions import AppError
    from app.platform_admin.licenses import _check_billing_args

    with pytest.raises(AppError):
        _check_billing_args("limit", "add", None, None, None, None, False)
    assert _check_billing_args("limit", "add", 50000, "immediate", 30, None, False) is True
    assert _check_billing_args("limit", "add", 50000, "immediate", 365, None, True) is True
    assert _check_billing_args("limit", "add", None, None, None, None, None) is False
    body = OverrideRequest(**BASE, amount_minor=50000, activation_mode="immediate", apply_tax=False)
    assert body.apply_tax is False

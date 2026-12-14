"""Who may buy what online (Phase 8b-2): the eligibility matrix. Pure."""

import pytest

from app.platform_admin import purchase_rules as r
from app.platform_admin.purchase_rules import LimitShortfall, PurchaseFacts


def facts(**over: object) -> PurchaseFacts:
    base: dict[str, object] = {
        "gateway_enabled": True, "currency_enabled": True, "plan_active": True,
        "plan_visible": True, "plan_price_minor": 5_000_000, "plan_method": "self_serve",
        "institution_override": None, "subscription_status": "active", "is_current_plan": False,
        "has_overdue_invoice": False, "block_when_overdue": True, "has_open_request": False,
        "has_open_purchase": False, "shortfalls": [],
    }  # fmt: skip
    base.update(over)
    return PurchaseFacts(**base)  # type: ignore[arg-type]


def codes(f: PurchaseFacts, kind: str = "change") -> set[str]:
    return {x.code for x in r.refusals(f, kind=kind)}


def test_a_clean_self_serve_purchase_is_allowed() -> None:
    assert r.refusals(facts(), kind="change") == []


def test_a_clean_renewal_is_allowed() -> None:
    assert r.refusals(facts(is_current_plan=True), kind="renew") == []


@pytest.mark.parametrize("method", ["self_serve", "both"])
def test_plans_that_allow_online_purchase(method: str) -> None:
    assert r.allows_self_serve(method, None)


def test_an_approval_only_plan_is_not_bought_online() -> None:
    assert codes(facts(plan_method="approval")) == {"APPROVAL_ONLY"}
    assert r.allows_approval("approval", None)


def test_the_institution_setting_beats_the_plan_setting() -> None:
    assert (
        r.refusals(facts(plan_method="approval", institution_override="self_serve"), kind="change")
        == []
    )
    assert codes(facts(plan_method="self_serve", institution_override="approval")) == {
        "APPROVAL_ONLY"
    }


def test_a_blocked_institution_cannot_buy_online_or_by_request() -> None:
    assert codes(facts(institution_override="blocked")) == {"PURCHASE_BLOCKED"}
    assert not r.allows_approval("both", "blocked")
    assert not r.allows_self_serve("both", "blocked")


def test_a_free_plan_is_never_bought_online() -> None:
    assert "PLAN_NOT_PAID" in codes(facts(plan_price_minor=0))


@pytest.mark.parametrize("over", [{"plan_active": False}, {"plan_visible": False}])
def test_an_archived_or_hidden_plan_is_not_available(over: dict[str, bool]) -> None:
    assert "PLAN_NOT_AVAILABLE" in codes(facts(**over))


def test_payments_switched_off_or_currency_not_accepted() -> None:
    assert "PAYMENTS_OFF" in codes(facts(gateway_enabled=False))
    assert "CURRENCY_NOT_ACCEPTED" in codes(facts(currency_enabled=False))
    assert "CURRENCY_NOT_ACCEPTED" not in codes(
        facts(gateway_enabled=False, currency_enabled=False)
    )


@pytest.mark.parametrize("status", ["suspended", "cancelled"])
def test_a_suspended_or_cancelled_subscription_cannot_buy(status: str) -> None:
    assert "SUBSCRIPTION_RESTRICTED" in codes(facts(subscription_status=status))


def test_no_subscription_cannot_buy() -> None:
    assert "NO_SUBSCRIPTION" in codes(facts(subscription_status=None))


def test_choosing_the_current_plan_is_a_renewal_not_a_change() -> None:
    assert "SAME_PLAN" in codes(facts(is_current_plan=True), "change")
    assert "NOT_CURRENT_PLAN" in codes(facts(is_current_plan=False), "renew")


def test_an_overdue_invoice_blocks_only_when_the_switch_says_so() -> None:
    assert "INVOICE_OVERDUE" in codes(facts(has_overdue_invoice=True))
    assert "INVOICE_OVERDUE" not in codes(facts(has_overdue_invoice=True, block_when_overdue=False))


def test_an_open_request_or_purchase_blocks_a_second_one() -> None:
    assert "REQUEST_OPEN" in codes(facts(has_open_request=True))
    assert "PURCHASE_OPEN" in codes(facts(has_open_purchase=True))


def test_every_reason_is_reported_not_just_the_first() -> None:
    found = codes(
        facts(
            gateway_enabled=False,
            plan_price_minor=0,
            subscription_status="suspended",
            has_open_request=True,
        )
    )
    assert {"PAYMENTS_OFF", "PLAN_NOT_PAID", "SUBSCRIPTION_RESTRICTED", "REQUEST_OPEN"} <= found


def test_using_more_than_the_new_plan_allows_blocks_a_downgrade_with_exact_numbers() -> None:
    f = facts(shortfalls=[LimitShortfall("students", 120, 100)])
    [refusal] = r.refusals(f, kind="change")
    assert refusal.code == "OVER_LIMIT"
    assert "120 of the 100 students" in refusal.message


def test_shortfalls_compare_usage_with_limits() -> None:
    labels = {"students": "students", "campuses": "campuses"}
    got = r.shortfalls({"students": 120, "campuses": 2}, {"students": 100, "campuses": 5}, labels)
    assert got == [LimitShortfall("students", 120, 100)]


def test_no_limit_means_unlimited_and_exactly_at_the_limit_is_fine() -> None:
    labels = {"students": "students", "campuses": "campuses"}
    assert (
        r.shortfalls({"students": 100, "campuses": 9}, {"students": 100, "campuses": None}, labels)
        == []
    )


def test_unknown_usage_does_not_block() -> None:
    assert r.shortfalls({}, {"students": 100}, {"students": "students"}) == []

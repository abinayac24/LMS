# ruff: noqa: E501  (long SQL strings and docstring lines)
"""Who may buy what online (Phase 8b-2). PURE: no database, no network, easy to test.

`refusals()` answers one question: "may this institution start an online purchase of this plan right
now?" It returns EVERY reason that applies (not just the first) so the screen can explain all of them
at once. An empty list means yes.
"""

from dataclasses import dataclass, field

METHODS = ("approval", "self_serve", "both")
OVERRIDES = (*METHODS, "blocked")


@dataclass(frozen=True)
class Refusal:
    code: str
    message: str


@dataclass(frozen=True)
class LimitShortfall:
    """The institution already uses more than the target plan allows."""

    label: str
    used: int
    allowed: int


@dataclass(frozen=True)
class PurchaseFacts:
    gateway_enabled: bool
    currency_enabled: bool
    plan_active: bool
    plan_visible: bool
    plan_price_minor: int
    plan_method: str  # approval | self_serve | both
    institution_override: str | None  # approval | self_serve | both | blocked
    subscription_status: str | None  # active | suspended | cancelled | None (no subscription)
    is_current_plan: bool
    has_overdue_invoice: bool
    block_when_overdue: bool
    has_open_request: bool
    has_open_purchase: bool
    shortfalls: list[LimitShortfall] = field(default_factory=list)


def effective_method(plan_method: str, override: str | None) -> str:
    """The institution's own setting wins over the plan's; `blocked` only exists as an override."""
    return override if override is not None else plan_method


def allows_self_serve(plan_method: str, override: str | None) -> bool:
    return effective_method(plan_method, override) in ("self_serve", "both")


def allows_approval(plan_method: str, override: str | None) -> bool:
    return effective_method(plan_method, override) in ("approval", "both")


def refusals(facts: PurchaseFacts, *, kind: str) -> list[Refusal]:
    """`kind` is "change" (a different plan) or "renew" (the current plan again)."""
    out: list[Refusal] = []
    if not facts.gateway_enabled:
        out.append(Refusal("PAYMENTS_OFF", "Online payments are not available right now."))
    elif not facts.currency_enabled:
        out.append(
            Refusal(
                "CURRENCY_NOT_ACCEPTED",
                "Online payment is not available in this plan's currency.",
            )
        )
    if facts.institution_override == "blocked":
        out.append(
            Refusal(
                "PURCHASE_BLOCKED",
                "Online purchase is turned off for your institution. Contact your provider.",
            )
        )
    elif not allows_self_serve(facts.plan_method, facts.institution_override):
        out.append(
            Refusal(
                "APPROVAL_ONLY",
                "This plan is bought by request. Send a request and your provider will approve it.",
            )
        )
    if not facts.plan_active or not facts.plan_visible:
        out.append(Refusal("PLAN_NOT_AVAILABLE", "That plan is not available."))
    if facts.plan_price_minor <= 0:
        out.append(
            Refusal(
                "PLAN_NOT_PAID",
                "A free plan is not bought online. Send a request instead.",
            )
        )
    if facts.subscription_status is None:
        out.append(
            Refusal(
                "NO_SUBSCRIPTION",
                "Your institution has no plan yet. Contact your provider.",
            )
        )
    elif facts.subscription_status in ("suspended", "cancelled"):
        out.append(
            Refusal(
                "SUBSCRIPTION_RESTRICTED",
                f"Your subscription is {facts.subscription_status}. Contact your provider.",
            )
        )
    if kind == "change" and facts.is_current_plan:
        out.append(Refusal("SAME_PLAN", "That is your current plan. Choose Renew instead."))
    if kind == "renew" and not facts.is_current_plan:
        out.append(Refusal("NOT_CURRENT_PLAN", "Renewal is for your current plan."))
    if facts.has_overdue_invoice and facts.block_when_overdue:
        out.append(Refusal("INVOICE_OVERDUE", "Pay your overdue invoice first."))
    if facts.has_open_request:
        out.append(
            Refusal(
                "REQUEST_OPEN",
                "You already have a plan request waiting. Cancel it first.",
            )
        )
    if facts.has_open_purchase:
        out.append(Refusal("PURCHASE_OPEN", "You already have a payment in progress."))
    for s in facts.shortfalls:
        out.append(
            Refusal(
                "OVER_LIMIT",
                f"You use {s.used} of the {s.allowed} {s.label} this plan allows. Reduce first, or ask your provider.",
            )
        )
    return out


def shortfalls(
    usage: dict[str, int], limits: dict[str, int | None], labels: dict[str, str]
) -> list[LimitShortfall]:
    """Limits of the target plan that the current usage already exceeds. A missing or None limit
    means unlimited."""
    out: list[LimitShortfall] = []
    for key, allowed in sorted(limits.items()):
        used = usage.get(key)
        if allowed is not None and used is not None and used > allowed:
            out.append(LimitShortfall(labels.get(key, key), int(used), int(allowed)))
    return out

# ruff: noqa: E501  (long docstring and message lines)
"""Payment velocity guard (Phase 8b-5): a defence against card testing and tampering.

Counting REQUESTS does not catch the real abuse of a payment form: someone trying many cards or forged
results, mostly failing. So failures are counted per institution. When one institution reaches the
threshold inside the window (`payment_failure_*` settings), online payment STARTS are paused for the hold
time; the Super Admin is alerted, the pause is audited, and it can be cleared in the console.

* Only starts are paused. A payment already captured is always settled: money received is never refused.
* State lives in the console's Redis (a counter, and a hold key that expires by itself). The audit event
  is the durable record, so a Redis flush at worst ends a pause early.
* A Redis outage never blocks a payment: the check fails open and is logged.
* Nothing here stores a card, a payment id or an email: only the institution id and a count.
"""

import logging
import time
from typing import Any
from uuid import UUID

from app.core import rate_limit
from app.core.config import get_settings
from app.core.exceptions import AppError
from app.core.redis_client import get_redis

logger = logging.getLogger("app.platform_admin.payment_guard")

HOLD_PREFIX = "rl:payhold:"
FAIL_PREFIX = "rl:payfail:"
SEEN_PREFIX = "rl:payfailseen:"


def _hold_key(org_id: UUID) -> str:
    return f"{HOLD_PREFIX}{org_id}"


def pause_message(seconds_left: int) -> str:
    minutes = max(1, -(-seconds_left // 60))
    return (
        "Online payment is paused for a short time after several failed attempts. "
        f"Try again in about {minutes} minute{'s' if minutes != 1 else ''}, or contact your provider."
    )


def seconds_paused(org_id: UUID) -> int:
    """Seconds left on this institution's pause, 0 when not paused (or when Redis cannot say)."""
    try:
        ttl = int(get_redis().ttl(_hold_key(org_id)))
    except Exception:
        logger.warning("payment guard unavailable: not paused", exc_info=True)
        return 0
    return ttl if ttl > 0 else 0


def assert_not_paused(org_id: UUID) -> None:
    left = seconds_paused(org_id)
    if left > 0:
        raise AppError(
            429,
            "PAYMENTS_PAUSED",
            pause_message(left),
            headers={"Retry-After": str(left)},
        )


def record_failure(org_id: UUID, *, dedupe_id: str | None = None, reason: str = "failed") -> None:
    """Count one failed or tampered online payment. `dedupe_id` (a payment id) makes a failure that
    arrives twice (the browser AND the webhook) count once. Never raises."""
    settings = get_settings()
    window = settings.payment_failure_window_seconds
    try:
        redis = get_redis()
        if dedupe_id and not redis.set(f"{SEEN_PREFIX}{dedupe_id}", 1, nx=True, ex=window):
            return
        count, _ = rate_limit.hit(f"{FAIL_PREFIX}{org_id}", window)
        if count < settings.payment_failure_threshold:
            return
        hold = settings.payment_hold_seconds
        if not redis.set(_hold_key(org_id), int(time.time()), nx=True, ex=hold):
            return  # already paused: alert once per pause
    except Exception:
        logger.warning("payment guard could not count a failure", exc_info=True)
        return
    logger.warning("online payment paused for an institution after repeated failures")
    from app.platform_admin import settle  # local: settle imports this module

    try:
        settle._audit("payment.paused", "organization", org_id, org_id, correlation_id=None, ip=None, reason=reason, count=count)  # fmt: skip
        settle._alert(
            "Online payment paused for an institution",
            f"An institution had {count} failed or invalid online payments within "
            f"{window // 60} minutes. Starting a new online payment is paused for "
            f"{hold // 60} minutes. Payments already made are not affected. Review it under "
            "Reconciliation in the console, where the pause can also be cleared.",
        )
    except Exception:
        logger.warning("could not record the payment pause", exc_info=True)


def list_holds() -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    try:
        redis = get_redis()
        for raw in redis.scan_iter(match=f"{HOLD_PREFIX}*", count=200):
            key = raw.decode() if isinstance(raw, bytes) else str(raw)
            try:
                org_id = UUID(key[len(HOLD_PREFIX) :])
            except ValueError:
                continue
            ttl = int(redis.ttl(key))
            if ttl > 0:
                out.append({"organization_id": str(org_id), "seconds_left": ttl})
    except Exception:
        logger.warning("could not list payment pauses", exc_info=True)
        raise AppError(503, "SERVICE_UNAVAILABLE", "Service temporarily unavailable") from None
    return sorted(out, key=lambda h: -h["seconds_left"])


def clear(org_id: UUID) -> bool:
    """Lift the pause and forget the failure count. True when there was a pause."""
    try:
        redis = get_redis()
        had = bool(redis.delete(_hold_key(org_id)))
        for key in redis.scan_iter(match=f"{FAIL_PREFIX}{org_id}:*", count=50):
            redis.delete(key)
    except Exception:
        logger.warning("could not clear a payment pause", exc_info=True)
        raise AppError(503, "SERVICE_UNAVAILABLE", "Service temporarily unavailable") from None
    return had


def holds_for_admin() -> list[dict[str, Any]]:
    """The paused institutions with their names (a name that cannot be looked up falls back to the id)."""
    from app.platform_admin import lms_client  # local: keep this module light

    out = []
    for hold in list_holds():
        name: str | None = None
        try:
            name = str(lms_client.get_organization(UUID(hold["organization_id"])).get("name") or "")
        except AppError:
            name = None
        out.append({**hold, "organization_name": name or None})
    return out


def clear_by_admin(
    actor: Any, org_id: UUID, *, request_ip: str | None, correlation_id: str | None
) -> bool:
    """A Super Admin lifts a pause. Audited with who did it."""
    had = clear(org_id)
    from app.audit.writer import AuditEvent, write_audit_event
    from app.database.platform import platform_session

    with platform_session() as session:
        write_audit_event(
            session,
            AuditEvent(
                action="payment.pause_cleared", resource_type="organization", resource_id=org_id,
                organization_id=org_id, actor_user_id=actor.user_id, request_id=correlation_id,
                ip_address=request_ip, after_values={"outcome": "cleared" if had else "none"},
            ),
        )  # fmt: skip
    return had

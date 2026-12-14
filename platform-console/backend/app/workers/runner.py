"""The worker process: `python -m app.workers.runner`.

Takes jobs from the queue one at a time and runs them. Outcomes:
- done: acknowledged and removed;
- `JobRejectedError` (stale or invalid job): parked in the dead list with its reason, never retried;
- `JobRetryError` (temporary failure) or any unexpected error: retried after a delay up to
  `email_max_attempts`, then parked in the dead list.

Logs carry the job name, the attempt and a reason code only: never a payload, address or link.
"""

import json
import logging
import signal
import time
from collections.abc import Callable
from typing import Any

from app.core.config import get_settings
from app.core.redis_client import get_redis
from app.platform_admin import billing, licenses, lifecycle, purchases, reminders
from app.workers import queue
from app.workers.email_jobs import JOB_NAME, send_invitation_email
from app.workers.jobs import JobRejectedError, JobRetryError

logger = logging.getLogger("app.workers.runner")

JOBS: dict[str, Callable[[dict[str, Any]], None]] = {JOB_NAME: send_invitation_email}

# "A worker is running": rewritten every pass of the loop (at least every ~2 s), so it expires 30 s
# after the worker stops. The Dashboard's health check reads it (platform_admin/dashboard.py).
HEARTBEAT_KEY = "worker:heartbeat"
HEARTBEAT_TTL_SECONDS = 30
# How often the worker looks for subscriptions that moved to grace or restricted (Phase 3).
LIFECYCLE_SWEEP_SECONDS = 5
# How often plan reminders are looked for (Phase 5). Each one is e-mailed once, so this is cheap.
REMINDER_SECONDS = 60


def process(raw: str) -> str:
    """Run one fetched job and settle it. Returns done | rejected | retry | dead."""
    settings = get_settings()
    try:
        parsed = json.loads(raw)
        job = JOBS[parsed["job"]]
        payload = parsed["payload"]
        attempt = int(parsed.get("attempt", 0))
        if not isinstance(payload, dict):
            raise TypeError
    except (ValueError, KeyError, TypeError):
        queue.dead(raw, "malformed_job")
        logger.warning("job rejected: malformed_job")
        return "rejected"

    try:
        job(payload)
    except JobRejectedError as exc:
        queue.dead(raw, exc.code)
        logger.warning("job %s rejected: %s", parsed["job"], exc.code)
        return "rejected"
    except JobRetryError as exc:
        code = exc.code
    except Exception as exc:
        code = f"unexpected_{type(exc).__name__}"
        logger.error("job %s failed unexpectedly: %s", parsed["job"], code)
    else:
        queue.ack(raw)
        logger.info("job %s done", parsed["job"])
        return "done"

    if attempt + 1 >= settings.email_max_attempts:
        queue.dead(raw, f"gave_up:{code}")
        logger.error("job %s gave up after %d attempts: %s", parsed["job"], attempt + 1, code)
        return "dead"
    next_raw = queue.envelope(parsed["job"], payload, attempt + 1)
    queue.retry_later(raw, next_raw, settings.email_retry_seconds)
    logger.warning("job %s will retry (attempt %d): %s", parsed["job"], attempt + 1, code)
    return "retry"


def run_forever() -> None:
    stop = False

    def request_stop(*_: object) -> None:
        nonlocal stop
        stop = True

    signal.signal(signal.SIGTERM, request_stop)
    signal.signal(signal.SIGINT, request_stop)
    recovered = queue.recover()
    logger.info("worker started (recovered %d unfinished jobs)", recovered)
    heartbeat_client = get_redis()
    last_sweep = 0.0
    last_reminders = 0.0
    while not stop:
        try:
            # The dashboard reads this key: present means a worker is alive (ADR-0040).
            heartbeat_client.set(HEARTBEAT_KEY, "1", ex=HEARTBEAT_TTL_SECONDS)
            queue.promote_due()
            if time.monotonic() - last_sweep >= LIFECYCLE_SWEEP_SECONDS:
                last_sweep = time.monotonic()
                try:
                    lifecycle.sweep()
                except Exception:
                    # A failed sweep must never stop invitation e-mail; it runs again next time.
                    logger.error("lifecycle sweep failed", exc_info=True)
                try:
                    licenses.sweep_overrides()
                except Exception:
                    logger.error("license override sweep failed", exc_info=True)
            if time.monotonic() - last_reminders >= REMINDER_SECONDS:
                last_reminders = time.monotonic()
                try:
                    reminders.run_once()
                    billing.send_overdue_notices()
                except Exception:
                    logger.error("plan reminders or overdue notices failed", exc_info=True)
                try:
                    # Free abandoned orders, and settle any payment no webhook told us about.
                    purchases.expire_stale()
                    purchases.sweep_open_orders()
                except Exception:
                    logger.error("open-order sweep failed", exc_info=True)
            raw = queue.fetch(timeout_seconds=2)
            if raw is not None:
                process(raw)
        except Exception:
            logger.error("worker loop error; backing off", exc_info=True)
            time.sleep(2)
    logger.info("worker stopped")


if __name__ == "__main__":
    from app.core.logging import configure_logging

    configure_logging(get_settings().log_level)
    run_forever()

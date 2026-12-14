"""Run slow, best-effort follow-ups (e-mails) AFTER the work that matters has finished.

Inside `after_response()`, `run_later(fn)` queues `fn`. When the block ends WITHOUT an error the
queued jobs run one after another on a background thread, so a slow mail server never holds up the
payer's confirmation. If the block raises, the queued jobs are dropped (no "payment received" mail
for a payment that failed). Outside the block `run_later(fn)` simply calls `fn`, so every other
caller keeps its old, synchronous behaviour. A job never raises into the caller: it is logged.
"""

import contextvars
import logging
import threading
from collections.abc import Callable, Iterator
from contextlib import contextmanager

logger = logging.getLogger(__name__)

_pending: contextvars.ContextVar[list[Callable[[], object]] | None] = contextvars.ContextVar(
    "deferred_jobs", default=None
)


def is_deferring() -> bool:
    """True inside `after_response()`: follow-ups are queued instead of run on the spot."""
    return _pending.get() is not None


def run_later(job: Callable[[], object]) -> None:
    queue = _pending.get()
    if queue is None:
        job()
        return
    queue.append(job)


def _run_all(jobs: list[Callable[[], object]]) -> None:
    for job in jobs:
        try:
            job()
        except Exception:
            logger.warning("a deferred follow-up failed", exc_info=True)


@contextmanager
def after_response() -> Iterator[None]:
    if _pending.get() is not None:  # nested: the outer block owns the queue
        yield
        return
    jobs: list[Callable[[], object]] = []
    token = _pending.set(jobs)
    try:
        yield
    finally:
        _pending.reset(token)
    if jobs:  # only reached when the block did not raise
        threading.Thread(
            target=_run_all, args=(jobs,), name="deferred-followups", daemon=True
        ).start()

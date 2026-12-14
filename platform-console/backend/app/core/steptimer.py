"""Step timing for the payment path (diagnostics only).

Writes ONE log line per traced request: the total time, how many database round trips it made and
how long they took, and the named steps (Razorpay, the LMS, the settle stages). Only names and
milliseconds are recorded, never request data, keys or personal details. Outside `trace()` every
call is a no-op, so it costs nothing elsewhere. Steps nest (a step may contain others), so their
times overlap: read the indentation, do not add them up.
"""

import contextvars
import logging
import re
import time
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

from sqlalchemy import Engine, event

logger = logging.getLogger("app.timing")


class _Trace:
    __slots__ = (
        "checkouts",
        "connect_ms",
        "db_ms",
        "depth",
        "new_conns",
        "queries",
        "start",
        "steps",
        "sums",
    )

    def __init__(self) -> None:
        self.new_conns = 0
        self.connect_ms = 0.0
        self.sums: dict[str, list[float]] = {}
        self.start = time.perf_counter()
        self.steps: list[tuple[int, str, float]] = []
        self.depth = 0
        self.queries = 0
        self.db_ms = 0.0
        self.checkouts = 0


_current: contextvars.ContextVar[_Trace | None] = contextvars.ContextVar(
    "payment_trace", default=None
)
_ID = re.compile(r"[0-9a-fA-F]{8}-[0-9a-fA-F-]{27}|(?:pay|order|rfnd)_[A-Za-z0-9]+")


def label_for(method: str, path: str) -> str:
    """A step name from a request path with ids removed (never log an id)."""
    return f"{method} {_ID.sub(':id', path.split('?')[0])}"


@contextmanager
def trace(name: str, *, only_if_slower_than_ms: float = 0.0) -> Iterator[None]:
    """Time one request. With `only_if_slower_than_ms` the line is written only for a slow one."""
    if _current.get() is not None:  # already inside a trace: just a step
        with step(name):
            yield
        return
    tr = _Trace()
    token = _current.set(tr)
    try:
        yield
    finally:
        _current.reset(token)
        total = (time.perf_counter() - tr.start) * 1000
        if total >= only_if_slower_than_ms:
            lines = "; ".join(f"{'>' * (d + 1)}{n} {ms:.0f}ms" for d, n, ms in tr.steps)
            sums = ", ".join(f"{n} x{int(c)}={ms:.0f}ms" for n, (c, ms) in tr.sums.items())
            logger.info(
                "payment timing %s: total=%.0fms db_queries=%d db_checkouts=%d db_time=%.0fms"
                " new_connections=%d connect_time=%.0fms | sums: %s | %s",
                name, total, tr.queries, tr.checkouts, tr.db_ms, tr.new_conns, tr.connect_ms,
                sums or "-", lines or "(no steps)",
            )  # fmt: skip


@contextmanager
def step(name: str) -> Iterator[None]:
    tr = _current.get()
    if tr is None:
        yield
        return
    tr.depth += 1
    began = time.perf_counter()
    index = len(tr.steps)
    tr.steps.append((tr.depth - 1, name, 0.0))  # keeps start order; the time is filled in below
    try:
        yield
    finally:
        tr.depth -= 1
        tr.steps[index] = (tr.depth, name, (time.perf_counter() - began) * 1000)


@contextmanager
def accumulate(name: str) -> Iterator[None]:
    """Add up many small repeats (commits, closes) under one name instead of listing each."""
    tr = _current.get()
    if tr is None:
        yield
        return
    began = time.perf_counter()
    try:
        yield
    finally:
        entry = tr.sums.setdefault(name, [0.0, 0.0])
        entry[0] += 1
        entry[1] += (time.perf_counter() - began) * 1000


def instrument(engine: Engine) -> None:
    """Count the database round trips and their time inside a trace."""

    @event.listens_for(engine, "before_cursor_execute")
    def _before(
        conn: Any,
        cursor: Any,
        statement: str,
        parameters: Any,
        context: Any,
        many: bool,
    ) -> None:
        if _current.get() is not None:
            conn.info["_t0"] = time.perf_counter()

    @event.listens_for(engine, "after_cursor_execute")
    def _after(
        conn: Any,
        cursor: Any,
        statement: str,
        parameters: Any,
        context: Any,
        many: bool,
    ) -> None:
        tr = _current.get()
        began = conn.info.pop("_t0", None)
        if tr is not None and began is not None:
            tr.queries += 1
            tr.db_ms += (time.perf_counter() - began) * 1000

    @event.listens_for(engine, "do_connect")
    def _connect(dialect: Any, conn_rec: Any, cargs: Any, cparams: Any) -> Any:
        began = time.perf_counter()
        try:
            return dialect.loaded_dbapi.connect(*cargs, **cparams)
        finally:
            tr = _current.get()
            if tr is not None:
                tr.new_conns += 1
                tr.connect_ms += (time.perf_counter() - began) * 1000

    @event.listens_for(engine, "checkout")
    def _checkout(dbapi_conn: Any, record: Any, proxy: Any) -> None:
        tr = _current.get()
        if tr is not None:
            tr.checkouts += 1

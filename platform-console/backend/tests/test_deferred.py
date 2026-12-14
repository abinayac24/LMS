"""Deferred follow-ups and the request-scoped LMS read reuse (both used by the online settle)."""

import threading
from typing import Any

import pytest

from app.core import deferred
from app.platform_admin import lms_client


def _wait_for(event: threading.Event) -> None:
    assert event.wait(5), "the deferred job never ran"


def test_outside_a_block_the_job_runs_immediately() -> None:
    ran: list[int] = []
    deferred.run_later(lambda: ran.append(1))
    assert ran == [1]


def test_inside_a_block_the_job_runs_after_it_ends() -> None:
    done = threading.Event()
    seen: list[str] = []
    with deferred.after_response():
        deferred.run_later(lambda: (seen.append("job"), done.set()))
        seen.append("body")
    _wait_for(done)
    assert seen == ["body", "job"]


def test_a_block_that_raises_drops_its_jobs() -> None:
    ran: list[int] = []
    with pytest.raises(RuntimeError), deferred.after_response():
        deferred.run_later(lambda: ran.append(1))
        raise RuntimeError("payment failed")
    threading.Event().wait(0.2)
    assert ran == []


def test_a_failing_job_does_not_stop_the_next_one() -> None:
    done = threading.Event()

    def boom() -> None:
        raise ValueError("mail server down")

    with deferred.after_response():
        deferred.run_later(boom)
        deferred.run_later(done.set)
    _wait_for(done)


def test_reads_are_reused_and_a_write_clears_them(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[tuple[str, str]] = []

    def fake_fetch(method: str, path: str, body: Any = None, **query: Any) -> dict[str, Any]:
        calls.append((method, path))
        return {"name": f"call {len(calls)}"}

    monkeypatch.setattr(lms_client, "_fetch", fake_fetch)
    with lms_client.reuse_reads():
        first = lms_client.get_organization("11111111-1111-1111-1111-111111111111")  # type: ignore[arg-type]
        first["name"] = "changed by the caller"  # a caller's edit must not leak into the cache
        again = lms_client.get_organization("11111111-1111-1111-1111-111111111111")  # type: ignore[arg-type]
        assert again == {"name": "call 1"}
        assert len(calls) == 1
        lms_client.suspend("11111111-1111-1111-1111-111111111111")  # type: ignore[arg-type]
        lms_client.get_organization("11111111-1111-1111-1111-111111111111")  # type: ignore[arg-type]
        assert len(calls) == 3  # the write, then a fresh read
    # outside the block nothing is reused
    lms_client.get_organization("11111111-1111-1111-1111-111111111111")  # type: ignore[arg-type]
    lms_client.get_organization("11111111-1111-1111-1111-111111111111")  # type: ignore[arg-type]
    assert len(calls) == 5

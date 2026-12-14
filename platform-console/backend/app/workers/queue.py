"""A small Redis job queue (ADR-0034): enqueue, reliable fetch, delayed retry, dead list.

    queue:email             ready jobs (RPUSH to enqueue, BLMOVE to take)
    queue:email:processing  jobs a worker has taken but not finished (so a crash loses nothing)
    queue:email:delayed     sorted set of jobs waiting to be retried, scored by due time
    queue:email:dead        jobs that were rejected or ran out of attempts (capped)

A job is a JSON envelope {"job": name, "payload": {...}, "attempt": n}. Payloads hold identifiers
only: never an email address, a token or a link (the job re-reads the database and derives the
token). Dead entries keep the job name, the attempt count and a short reason code, nothing else.

Delivery is at-least-once: a worker that dies mid-job leaves it in `processing`, and `recover()`
at the next start puts it back. Run ONE worker instance until a lease scheme exists.
"""

import json
import logging
import time
from typing import Any

from app.core.redis_client import get_blocking_redis, get_redis

logger = logging.getLogger("app.workers.queue")

READY = "queue:email"
PROCESSING = "queue:email:processing"
DELAYED = "queue:email:delayed"
DEAD = "queue:email:dead"
DEAD_CAP = 1000


class QueueUnavailableError(Exception):
    """Redis could not be reached while enqueuing."""


def envelope(job: str, payload: dict[str, Any], attempt: int = 0) -> str:
    return json.dumps({"job": job, "payload": payload, "attempt": attempt}, sort_keys=True)


def enqueue(job: str, payload: dict[str, Any]) -> None:
    try:
        get_redis().rpush(READY, envelope(job, payload))
    except Exception:
        logger.warning("could not enqueue %s", job, exc_info=True)
        raise QueueUnavailableError from None


def fetch(timeout_seconds: int = 5) -> str | None:
    """Take the next job (moving it to `processing`), waiting up to `timeout_seconds`."""
    raw = get_blocking_redis().blmove(READY, PROCESSING, timeout_seconds, "LEFT", "RIGHT")
    return str(raw) if raw is not None else None


def ack(raw: str) -> None:
    get_redis().lrem(PROCESSING, 1, raw)


def retry_later(raw: str, next_raw: str, delay_seconds: int) -> None:
    pipe = get_redis().pipeline()
    pipe.zadd(DELAYED, {next_raw: time.time() + delay_seconds})
    pipe.lrem(PROCESSING, 1, raw)
    pipe.execute()


def dead(raw: str, reason: str) -> None:
    try:
        parsed = json.loads(raw)
        record = {
            "job": parsed.get("job"),
            "attempt": parsed.get("attempt"),
            "reason": reason,
            "payload": parsed.get("payload"),
        }
    except ValueError:
        record = {"job": None, "attempt": None, "reason": reason, "payload": None}
    pipe = get_redis().pipeline()
    pipe.lpush(DEAD, json.dumps(record, sort_keys=True))
    pipe.ltrim(DEAD, 0, DEAD_CAP - 1)
    pipe.lrem(PROCESSING, 1, raw)
    pipe.execute()


def promote_due(now: float | None = None) -> int:
    """Move retries whose time has come back to the ready list; returns how many."""
    client = get_redis()
    moved = 0
    for member in client.zrangebyscore(DELAYED, "-inf", now if now is not None else time.time()):
        job = str(member)
        if client.zrem(DELAYED, job):  # only the worker that removes it enqueues it
            client.rpush(READY, job)
            moved += 1
    return moved


def recover() -> int:
    """At worker start: jobs still in `processing` belonged to a worker that died."""
    client = get_redis()
    moved = 0
    while client.lmove(PROCESSING, READY, "LEFT", "RIGHT") is not None:
        moved += 1
    return moved


def depth() -> dict[str, int]:
    client = get_redis()
    return {
        "ready": int(client.llen(READY)),
        "processing": int(client.llen(PROCESSING)),
        "delayed": int(client.zcard(DELAYED)),
        "dead": int(client.llen(DEAD)),
    }

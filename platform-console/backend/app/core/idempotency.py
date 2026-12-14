"""Idempotency keys for create-style operations (invitation create / resend).

    key = idempotency_key(header_value)                      # validated Idempotency-Key header
    rkey = tenant_scope(org, workspace, user, key)           # or platform_scope(user, key)
    with idempotent(rkey, fingerprint(...)) as slot:
        if slot.replay is not None:
            return build_response_from(slot.replay)          # same key, same request: same answer
        ... do the work ...
        slot.complete({"invitation_id": str(new_id)})

Rules:
- The Redis key is scoped to organization + workspace + actor (or platform + actor), so two tenants,
  or two users, using the same client-chosen key never collide.
- The same key with a DIFFERENT request body is `422 IDEMPOTENCY_KEY_REUSED`; the same key while the
  first request is still running is `409 IDEMPOTENCY_IN_PROGRESS`.
- Only a result that is safe to store is kept: identifiers, never secrets. (Invitation tokens are
  derived from the invitation id, so a replay recomputes the token instead of reading it back.)
- If the operation raises, the key is released so the client can retry.
- Redis down fails CLOSED (503): without it a retry could create a duplicate. The database unique
  indexes remain the last line of defence.
"""

import hashlib
import json
import logging
import re
from types import TracebackType
from typing import Any
from uuid import UUID

from app.core.config import get_settings
from app.core.exceptions import AppError
from app.core.rate_limit import unavailable
from app.core.redis_client import get_redis

logger = logging.getLogger("app.idempotency")

_KEY = re.compile(r"[A-Za-z0-9_-]{8,128}")


def idempotency_key(value: str | None) -> str:
    if value is None or not _KEY.fullmatch(value):
        raise AppError(
            400,
            "IDEMPOTENCY_KEY_REQUIRED",
            "A valid Idempotency-Key header is required",
            [
                {
                    "field": "Idempotency-Key",
                    "message": "8-128 characters: letters, digits, _ or -",
                }
            ],
        )
    return value


def tenant_scope(organization_id: UUID, workspace_id: UUID, user_id: UUID, key: str) -> str:
    return f"idem:org:{organization_id}:workspace:{workspace_id}:actor:{user_id}:{key}"


def platform_scope(user_id: UUID, key: str) -> str:
    return f"idem:platform:actor:{user_id}:{key}"


def fingerprint(**request: object) -> str:
    """A stable hash of what the request asked for (never stored with secrets in it)."""
    canonical = json.dumps(request, sort_keys=True, default=str, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


class Slot:
    def __init__(self, redis_key: str, fp: str, replay: dict[str, Any] | None) -> None:
        self._key = redis_key
        self._fp = fp
        self.replay = replay
        self._done = replay is not None

    def complete(self, result: dict[str, str]) -> None:
        payload = json.dumps({"fp": self._fp, "state": "done", "result": result})
        try:
            get_redis().set(self._key, payload, ex=get_settings().idempotency_ttl_seconds)
        except Exception:
            logger.warning("could not store an idempotent result", exc_info=True)
            self.release()
            return
        self._done = True

    def release(self) -> None:
        try:
            get_redis().delete(self._key)
        except Exception:
            logger.warning("could not release an idempotency key", exc_info=True)

    def __enter__(self) -> "Slot":
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        if not self._done:
            self.release()  # failed or returned without completing: let the client retry


def idempotent(redis_key: str, fp: str) -> Slot:
    ttl = get_settings().idempotency_ttl_seconds
    pending = json.dumps({"fp": fp, "state": "pending"})
    try:
        client = get_redis()
        if client.set(redis_key, pending, nx=True, ex=ttl):
            return Slot(redis_key, fp, None)
        stored = client.get(redis_key)
    except Exception:
        logger.warning("idempotency store unavailable", exc_info=True)
        raise unavailable() from None
    if stored is None:  # expired between the two calls: treat as a fresh request
        return idempotent(redis_key, fp)
    record = json.loads(stored)
    if record["fp"] != fp:
        raise AppError(
            422,
            "IDEMPOTENCY_KEY_REUSED",
            "This Idempotency-Key was used for a different request",
        )
    if record["state"] != "done":
        raise AppError(409, "IDEMPOTENCY_IN_PROGRESS", "A request with this key is still running")
    return Slot(redis_key, fp, record["result"])

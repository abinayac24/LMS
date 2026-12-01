"""Idempotent creates: a client may send ``Idempotency-Key`` on a POST and safely retry it.

* Same key + same request  -> the stored response is replayed (header ``Idempotent-Replayed``);
  nothing is created twice, even for concurrent retries (advisory lock per key).
* Same key + different request -> 409 ``IDEMPOTENCY_KEY_REUSED``.
* Keys are scoped to (tenant, user), expire after 24 hours and are stored in the same
  transaction as the create, so a rolled-back create never leaves a key behind.
"""

import hashlib
import json
import re
from datetime import UTC, datetime, timedelta
from typing import Any

from fastapi import Request, Response
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel
from sqlalchemy import select, text
from sqlalchemy.dialects.postgresql import insert

from app.authz.context import AuthContext
from app.core.errors import ConflictError, ValidationFailedError
from app.modules.outbox.models import IdempotencyKey

HEADER = "Idempotency-Key"
TTL = timedelta(hours=24)
_VALID = re.compile(r"^[A-Za-z0-9._:\-]{1,128}$")


def request_key(request: Request) -> str | None:
    key = request.headers.get(HEADER)
    if key is None:
        return None
    if not _VALID.match(key):
        raise ValidationFailedError(
            "Invalid Idempotency-Key",
            details=[{"field": HEADER, "message": "Use 1-128 letters, digits and . _ : -"}],
        )
    return key


def fingerprint(request: Request, body: dict[str, Any]) -> str:
    canonical = json.dumps(body, sort_keys=True, default=str, separators=(",", ":"))
    return hashlib.sha256(f"{request.method} {request.url.path}\n{canonical}".encode()).hexdigest()


async def find_replay(
    ctx: AuthContext, request: Request, key: str, request_hash: str
) -> dict[str, Any] | None:
    """The stored response for ``key`` (None = first use). Serialises concurrent retries."""
    await ctx.db.execute(
        text("SELECT pg_advisory_xact_lock(hashtext('idem:' || :t || ':' || :u || ':' || :k))"),
        {"t": str(ctx.tenant_id), "u": str(ctx.user_id), "k": key},
    )
    row = (
        await ctx.db.execute(
            select(IdempotencyKey).where(
                IdempotencyKey.user_id == ctx.user_id,
                IdempotencyKey.key == key,
                IdempotencyKey.created_at > datetime.now(UTC) - TTL,
            )
        )
    ).scalar_one_or_none()
    if row is None:
        return None
    if row.request_hash != request_hash:
        raise ConflictError(
            "This Idempotency-Key was already used for a different request.",
            code="IDEMPOTENCY_KEY_REUSED",
        )
    response: dict[str, Any] = row.response
    return response


async def remember(
    ctx: AuthContext,
    request: Request,
    key: str,
    request_hash: str,
    status_code: int,
    response: Any,
) -> None:
    await ctx.db.execute(
        insert(IdempotencyKey)
        .values(
            tenant_id=ctx.tenant_id,
            user_id=ctx.user_id,
            key=key,
            method=request.method,
            path=request.url.path,
            request_hash=request_hash,
            status_code=status_code,
            response=jsonable_encoder(response),
        )
        .on_conflict_do_nothing()
    )


class Guard:
    """Idempotency for a create handler: ``guard = await begin(...)``; return ``guard.replay`` if
    set, otherwise do the work and call ``await guard.save(...)`` BEFORE the commit so the key is
    stored in the same transaction as the record (no key without a record, no record twice)."""

    def __init__(
        self,
        request: Request,
        key: str | None,
        request_hash: str,
        replay: dict[str, Any] | None,
    ) -> None:
        self.request = request
        self.key = key
        self.request_hash = request_hash
        self.replay = replay

    async def save(self, ctx: AuthContext, status_code: int, response: Any) -> None:
        if self.key is not None:
            await remember(ctx, self.request, self.key, self.request_hash, status_code, response)


async def begin(ctx: AuthContext, request: Request, response: Response, body: BaseModel) -> Guard:
    """Reads ``Idempotency-Key``; for a repeated key returns the stored response in ``.replay``
    (and marks the HTTP response), for a reused key with another body raises 409."""
    key = request_key(request)
    if key is None:
        return Guard(request, None, "", None)
    request_hash = fingerprint(request, body.model_dump(mode="json"))
    replay = await find_replay(ctx, request, key, request_hash)
    if replay is not None:
        response.headers["Idempotent-Replayed"] = "true"
    return Guard(request, key, request_hash, replay)

"""Shared building blocks for list/CRUD endpoints (pagination, sorting, search, errors, audit)."""

import re
import uuid
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from fastapi import Request
from sqlalchemy import Select, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.authz.context import AuthContext
from app.core.errors import ConflictError, ValidationFailedError
from app.modules.audit.service import record_audit
from app.modules.outbox.service import emit_event

MAX_PAGE_SIZE = 200


@dataclass(frozen=True)
class ListParams:
    page: int
    page_size: int
    q: str | None
    sort: str | None
    status: str | None
    raw: Mapping[str, str]

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size

    def uuid_filter(self, name: str) -> uuid.UUID | None:
        value = self.raw.get(name)
        if not value:
            return None
        try:
            return uuid.UUID(value)
        except ValueError as exc:
            raise ValidationFailedError(
                "Invalid filter", details=[{"field": name, "message": "Must be a UUID"}]
            ) from exc


def list_params(request: Request) -> ListParams:
    qp = request.query_params

    def integer(name: str, default: int, low: int, high: int) -> int:
        raw = qp.get(name)
        if raw is None or raw == "":
            return default
        try:
            value = int(raw)
        except ValueError as exc:
            raise ValidationFailedError(
                "Invalid pagination", details=[{"field": name, "message": "Must be an integer"}]
            ) from exc
        if not low <= value <= high:
            raise ValidationFailedError(
                "Invalid pagination", details=[{"field": name, "message": f"Must be {low}-{high}"}]
            )
        return value

    q = (qp.get("q") or "").strip() or None
    return ListParams(
        page=integer("page", 1, 1, 1_000_000),
        page_size=integer("pageSize", 25, 1, MAX_PAGE_SIZE),
        q=q[:100] if q else None,
        sort=qp.get("sort") or None,
        status=qp.get("status") or None,
        raw=dict(qp),
    )


def apply_sort(
    stmt: Select[Any], sort: str | None, allowed: Mapping[str, Any], default: str
) -> Select[Any]:
    """``sort=-name,code``; only whitelisted keys are accepted."""
    keys = [s for s in (sort or default).split(",") if s]
    for key in keys:
        descending = key.startswith("-")
        name = key.lstrip("-+")
        column = allowed.get(name)
        if column is None:
            raise ValidationFailedError(
                "Invalid sort", details=[{"field": "sort", "message": f"Unknown field {name!r}"}]
            )
        stmt = stmt.order_by(column.desc() if descending else column.asc())
    return stmt


def apply_search(stmt: Select[Any], q: str | None, columns: list[Any]) -> Select[Any]:
    if not q:
        return stmt
    pattern = "%" + q.replace("\\", "\\\\").replace("%", r"\%").replace("_", r"\_") + "%"
    return stmt.where(or_(*[c.ilike(pattern, escape="\\") for c in columns]))


async def paginate(
    session: AsyncSession, stmt: Select[Any], params: ListParams
) -> tuple[list[Any], dict[str, int]]:
    total = int(
        (
            await session.execute(select(func.count()).select_from(stmt.order_by(None).subquery()))
        ).scalar_one()
    )
    rows = (await session.execute(stmt.limit(params.page_size).offset(params.offset))).all()
    return list(rows), {"total": total, "page": params.page, "pageSize": params.page_size}


_CONSTRAINT = re.compile(r'constraint "([^"]+)"')


def integrity_to_conflict(
    exc: IntegrityError,
    messages: Mapping[str, str],
    fallback: str = "The change conflicts with existing data",
) -> ConflictError | ValidationFailedError:
    """Translate a database constraint violation into a friendly, non-leaky API error."""
    text = str(exc.orig)
    match = _CONSTRAINT.search(text)
    name = match.group(1) if match else ""
    if name == "tenant_plan_limit":  # people limit backstop, migration 0027
        return ConflictError("This is not available right now.", code="PLAN_LIMIT_REACHED")
    if name in messages:
        if name == "tenant_campus_limit":  # set by the Super Admin console; see migration 0024
            return ConflictError(messages[name], code="CAMPUS_LIMIT_REACHED")
        return ConflictError(
            messages[name], code="DUPLICATE" if name.startswith("uq_") else "CONFLICT"
        )
    if "foreign key" in text.lower():
        return ValidationFailedError(
            "A referenced record does not exist or belongs to a different parent",
            details=[{"message": "Invalid reference"}],
        )
    return ConflictError(fallback)


async def audit(
    ctx: AuthContext,
    action: str,
    entity_type: str,
    entity_id: uuid.UUID | None = None,
    metadata: dict[str, Any] | None = None,
    *,
    before_state: dict[str, Any] | None = None,
    after_state: dict[str, Any] | None = None,
    reason: str | None = None,
    outcome: str = "success",
) -> None:
    """Write an audit row; a successful action also becomes a domain event (outbox), in the
    same transaction. Refusals (``outcome != "success"``) are audited but never emitted.

    A bulk job may hand its context a ``BulkAuditCollector``; it absorbs only the routine
    content-creation events on its allow-list (counted into one summary row). Requests have no
    collector, so their behaviour is unchanged."""
    collector = ctx.audit_collector
    if collector is not None and collector.absorb(action, entity_type, entity_id, outcome):
        return
    await record_audit(
        ctx.db,
        tenant_id=ctx.tenant_id,
        action=action,
        meta=ctx.meta,
        actor_user_id=ctx.user_id,
        entity_type=entity_type,
        entity_id=entity_id,
        metadata=metadata,
        before_state=before_state,
        after_state=after_state,
        reason=reason,
        outcome=outcome,
    )
    if outcome == "success":
        await emit_event(
            ctx.db,
            tenant_id=ctx.tenant_id,
            event_type=action,
            entity_type=entity_type,
            entity_id=entity_id,
            actor_user_id=ctx.user_id,
        )


def diff(
    before: Mapping[str, Any], after: Mapping[str, Any], fields: list[str]
) -> dict[str, list[Any]]:
    out: dict[str, list[Any]] = {}
    for f in fields:
        if before.get(f) != after.get(f):
            out[f] = [_jsonable(before.get(f)), _jsonable(after.get(f))]
    return out


def _jsonable(value: Any) -> Any:
    if isinstance(value, uuid.UUID):
        return str(value)
    if isinstance(value, Decimal):
        return float(value)
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return value


Guard = Callable[[AsyncSession, uuid.UUID], Awaitable[str | None]]

"""The signed-in user's notification centre (``/api/v1/notifications``).

Every query is limited by RLS to the tenant AND filtered by the caller's own user id, so a user can
only ever list, read or dismiss their own notices (another user's id answers 404). Rows are written
only by the outbox worker (``workers/inapp_notifications.py``); nothing here accepts a recipient.
"""

import uuid
from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select, update

from app.authz.context import AuthContext
from app.authz.dependencies import require_authenticated
from app.core.errors import NotFoundError
from app.core.responses import Envelope, ok
from app.core.schemas import CamelModel
from app.modules.notifications.models import CATEGORIES, Notification

router = APIRouter(prefix="/notifications", tags=["notifications"])


class NotificationOut(CamelModel):
    id: uuid.UUID
    category: str
    kind: str
    title: str
    body: str
    priority: str
    resource_type: str | None = None
    resource_id: uuid.UUID | None = None
    course_id: uuid.UUID | None = None
    read: bool
    created_at: datetime


class UnreadOut(CamelModel):
    count: int
    by_category: dict[str, int]


def _out(n: Notification) -> NotificationOut:
    return NotificationOut(
        id=n.id,
        category=n.category,
        kind=n.kind,
        title=n.title,
        body=n.body,
        priority=n.priority,
        resource_type=n.resource_type,
        resource_id=n.resource_id,
        course_id=n.course_id,
        read=n.read_at is not None,
        created_at=n.created_at,
    )


def _mine(ctx: AuthContext) -> list[Any]:
    return [Notification.user_id == ctx.user_id, Notification.dismissed_at.is_(None)]


@router.get(
    "",
    response_model=Envelope[list[NotificationOut]],
    summary="My notifications, newest first (filters: category, unread)",
)
async def list_notifications(
    category: str | None = Query(default=None),
    unread: bool = Query(default=False),
    page: int = Query(default=1, ge=1, le=1000),
    page_size: int = Query(default=20, ge=1, le=100, alias="pageSize"),
    ctx: AuthContext = Depends(require_authenticated),
) -> dict[str, Any]:
    conds = _mine(ctx)
    if category in CATEGORIES:
        conds.append(Notification.category == category)
    if unread:
        conds.append(Notification.read_at.is_(None))
    total = await ctx.db.scalar(select(func.count()).select_from(Notification).where(*conds)) or 0
    rows = (
        await ctx.db.execute(
            select(Notification)
            .where(*conds)
            .order_by(Notification.created_at.desc(), Notification.id.desc())
            .limit(page_size)
            .offset((page - 1) * page_size)
        )
    ).scalars()
    return ok([_out(n) for n in rows], {"total": total, "page": page, "pageSize": page_size})


@router.get(
    "/unread-count",
    response_model=Envelope[UnreadOut],
    summary="Unread count (total and per category) for the bell",
)
async def unread_count(ctx: AuthContext = Depends(require_authenticated)) -> dict[str, Any]:
    rows = (
        await ctx.db.execute(
            select(Notification.category, func.count())
            .where(*_mine(ctx), Notification.read_at.is_(None))
            .group_by(Notification.category)
        )
    ).all()
    by = {c: n for c, n in rows}
    return ok(UnreadOut(count=sum(by.values()), by_category=by))


@router.post(
    "/read-all", response_model=Envelope[UnreadOut], summary="Mark my notifications as read"
)
async def read_all(
    category: str | None = Query(default=None),
    ctx: AuthContext = Depends(require_authenticated),
) -> dict[str, Any]:
    conds = [*_mine(ctx), Notification.read_at.is_(None)]
    if category in CATEGORIES:
        conds.append(Notification.category == category)
    await ctx.db.execute(update(Notification).where(*conds).values(read_at=datetime.now(UTC)))
    await ctx.db.commit()
    return await unread_count(ctx)


async def _touch(ctx: AuthContext, notification_id: uuid.UUID, **values: Any) -> None:
    result = await ctx.db.execute(
        update(Notification)
        .where(Notification.id == notification_id, *_mine(ctx))
        .values(**values)
        .returning(Notification.id)
    )
    if result.scalar_one_or_none() is None:
        raise NotFoundError("Notification not found")
    await ctx.db.commit()


@router.post(
    "/{notification_id}/read", response_model=Envelope[dict[str, bool]], summary="Mark one as read"
)
async def mark_read(
    notification_id: uuid.UUID, ctx: AuthContext = Depends(require_authenticated)
) -> dict[str, Any]:
    await _touch(
        ctx, notification_id, read_at=func.coalesce(Notification.read_at, datetime.now(UTC))
    )
    return ok({"read": True})


@router.delete(
    "/{notification_id}", response_model=Envelope[dict[str, bool]], summary="Dismiss one"
)
async def dismiss(
    notification_id: uuid.UUID, ctx: AuthContext = Depends(require_authenticated)
) -> dict[str, Any]:
    now = datetime.now(UTC)
    await _touch(
        ctx, notification_id, dismissed_at=now, read_at=func.coalesce(Notification.read_at, now)
    )
    return ok({"dismissed": True})

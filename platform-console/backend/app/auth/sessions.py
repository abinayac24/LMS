"""A user's own sessions: list and revoke (app role, user-only tenant context).

RLS (`as_app_self_select` / `as_app_self_revoke`) already limits every statement here to the
caller's own rows, so another user's session id simply matches nothing. Ending someone else's
session is not possible through this path at all; the route reports it as "not found" so a
session id's existence is not revealed (no IDOR oracle).
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Any, cast
from uuid import UUID

from sqlalchemy import (
    CursorResult,
    DateTime,
    Text,
    Uuid,
    column,
    func,
    or_,
    select,
    text,
)
from sqlalchemy.sql import table

from app.auth.principal import Principal
from app.auth.user_agent import describe_user_agent
from app.core.pagination import PageParams, SortSpec
from app.tenancy.context import TenantContext
from app.tenancy.session import tenant_session

SORTABLE_COLUMNS = ("created_at", "last_used_at", "expires_at")
STATUS_FILTERS = ("active", "ended")

_sessions = table(
    "auth_sessions",
    column("id", Uuid),
    column("audience", Text),
    column("created_at", DateTime(timezone=True)),
    column("last_used_at", DateTime(timezone=True)),
    column("expires_at", DateTime(timezone=True)),
    column("revoked_at", DateTime(timezone=True)),
    column("user_agent", Text),
)

_REVOKE = text(
    "UPDATE auth_sessions SET revoked_at = now(), revoked_reason = 'user_revoked'"
    " WHERE id = :session_id AND audience = :audience"
)


@dataclass(frozen=True)
class SessionRow:
    id: UUID
    created_at: datetime
    last_used_at: datetime
    expires_at: datetime
    revoked_at: datetime | None
    device: str | None  # reduced from the User-Agent; the IP address is not even read
    current: bool


def list_sessions(
    principal: Principal, page: PageParams, sort: SortSpec, status: str | None
) -> tuple[list[SessionRow], int]:
    conditions: list[Any] = [_sessions.c.audience == principal.audience]
    if status == "active":
        conditions += [
            _sessions.c.revoked_at.is_(None),
            _sessions.c.expires_at > func.now(),
        ]
    elif status == "ended":
        conditions.append(
            or_(
                _sessions.c.revoked_at.is_not(None),
                _sessions.c.expires_at <= func.now(),
            )
        )
    sort_column = getattr(_sessions.c, sort.field)  # field is validated against SORTABLE_COLUMNS
    ordering = sort_column.asc() if sort.order == "asc" else sort_column.desc()
    listing = (
        select(
            _sessions.c.id,
            _sessions.c.created_at,
            _sessions.c.last_used_at,
            _sessions.c.expires_at,
            _sessions.c.revoked_at,
            _sessions.c.user_agent,
        )
        .where(*conditions)
        .order_by(ordering, _sessions.c.id)
        .limit(page.page_size)
        .offset(page.offset)
    )
    counting = select(func.count()).select_from(_sessions).where(*conditions)
    with tenant_session(TenantContext(user_id=principal.user_id)) as session:
        found = session.execute(listing).all()
        total = int(session.execute(counting).scalar_one())
    return (
        [
            SessionRow(
                id=row.id,
                created_at=row.created_at,
                last_used_at=row.last_used_at,
                expires_at=row.expires_at,
                revoked_at=row.revoked_at,
                device=describe_user_agent(row.user_agent),
                current=row.id == principal.session_id,
            )
            for row in found
        ],
        total,
    )


def revoke_own_session(principal: Principal, session_id: UUID) -> bool:
    """True if one of the caller's active sessions was ended; False if nothing matched."""
    with tenant_session(TenantContext(user_id=principal.user_id)) as session:
        result = cast(
            "CursorResult[Any]",
            session.execute(_REVOKE, {"session_id": session_id, "audience": principal.audience}),
        )
        return result.rowcount == 1

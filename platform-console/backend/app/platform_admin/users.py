"""Platform user administration: accounts, their sessions and their role assignments.

Runs on the platform database role (ADR-0018), which cannot tell who is calling, so EVERY function
takes the `PlatformActor` that `require_platform_permission` produced. On top of the route's
specific permission, the rules of `authorization/escalation.py` apply (ADR-0039):

- nobody changes their OWN account status or ends their own sessions through this surface
  (their own sessions have their own routes);
- nobody acts on an account that holds more permissions than they do;
- a change may not leave the platform without an account of full administrative authority.

Audit events carry identifiers, status words and counts, never an email or a name (ADR-0021).
Sessions are described by browser and system only: the IP address is not even readable here and
the raw User-Agent never leaves this module (ADR-0036).
"""

from datetime import datetime
from typing import Any, cast
from uuid import UUID

from sqlalchemy import CursorResult, bindparam, text
from sqlalchemy.orm import Session

from app.audit.writer import AuditEvent, write_audit_event
from app.auth.user_agent import describe_user_agent
from app.authorization.escalation import (
    effective_permissions,
    preserves_full_authority,
    require_outranks,
)
from app.core.exceptions import AppError
from app.core.pagination import PageParams, SortSpec
from app.database.platform import platform_session
from app.platform_admin.actor import PlatformActor
from app.platform_admin.roles import like_pattern

USER_SORTABLE = {
    "created_at": "u.created_at",
    "email": "u.email",
    "full_name": "u.full_name",
    "status": "u.status",
}
STATUS_FILTERS = ("ACTIVE", "INVITED", "SUSPENDED", "DEACTIVATED")
SESSION_SORTABLE = {
    "created_at": "s.created_at",
    "last_used_at": "s.last_used_at",
    "expires_at": "s.expires_at",
}
SESSION_STATUS_FILTERS = ("active", "ended")
SUSPEND_REASON_CODES = ("security_concern", "policy_violation", "left_company", "other")

_IS_PLATFORM_USER = "u.account_type = 'PLATFORM' AND u.deleted_at IS NULL"  # list filter base
_ROLES_OF = text(
    "SELECT ra.user_id, ra.id AS assignment_id, ra.role_id, r.code, r.name, ra.status,"
    " ra.expires_at FROM role_assignments ra JOIN roles r ON r.id = ra.role_id"
    " WHERE ra.user_id IN :ids AND ra.scope = 'platform' AND ra.deleted_at IS NULL"
    " AND ra.status <> 'REVOKED' AND r.deleted_at IS NULL ORDER BY r.name, ra.id"
).bindparams(bindparam("ids", expanding=True))
_ONE_USER = text(
    "SELECT u.id, u.email, u.full_name, u.status, u.created_at FROM users u"
    " WHERE u.id = :id AND u.account_type = 'PLATFORM' AND u.deleted_at IS NULL"
)
_LOCK_USER = text(
    "SELECT u.id, u.status FROM users u"
    " WHERE u.id = :id AND u.account_type = 'PLATFORM' AND u.deleted_at IS NULL FOR UPDATE"
)
_SET_STATUS = text(
    "UPDATE users SET status = :status, updated_by = :actor WHERE id = :id"
    " AND account_type = 'PLATFORM'"
)
_REVOKE_ALL_ACTIVE = text(
    "UPDATE auth_sessions SET revoked_at = now(), revoked_reason = 'admin_revoked'"
    " WHERE user_id = :user_id AND revoked_at IS NULL AND expires_at > now()"
)
_REVOKE_ONE = text(
    "UPDATE auth_sessions SET revoked_at = now(), revoked_reason = 'admin_revoked'"
    " WHERE id = :session_id AND user_id = :user_id AND revoked_at IS NULL"
)
_ASSIGNMENT = text(
    "SELECT ra.id AS assignment_id, ra.role_id, r.code, r.name, ra.status, ra.expires_at"
    " FROM role_assignments ra JOIN roles r ON r.id = ra.role_id"
    " WHERE ra.id = :id AND ra.scope = 'platform' AND ra.deleted_at IS NULL"
)


def _user_not_found() -> AppError:
    return AppError(404, "USER_NOT_FOUND", "User not found")


def _own_account() -> AppError:
    return AppError(409, "CANNOT_CHANGE_OWN_ACCOUNT", "You cannot change your own account here")


def _rowcount(session: Session, statement: Any, params: dict[str, Any]) -> int:
    result = cast("CursorResult[Any]", session.execute(statement, params))
    return result.rowcount


def _attach_roles(session: Session, users: list[dict[str, Any]]) -> None:
    for user in users:
        user["roles"] = []
    if not users:
        return
    by_id = {user["id"]: user for user in users}
    for row in session.execute(_ROLES_OF, {"ids": list(by_id)}):
        by_id[row.user_id]["roles"].append(
            {
                "assignment_id": row.assignment_id,
                "role_id": row.role_id,
                "code": row.code,
                "name": row.name,
                "status": row.status,
                "expires_at": row.expires_at,
            }
        )


def _require_target(session: Session, user_id: UUID) -> None:
    if session.execute(_ONE_USER, {"id": user_id}).first() is None:
        raise _user_not_found()


# ------------------------------------------- users --------------------------------------------


def list_users(
    actor: PlatformActor,
    page: PageParams,
    sort: SortSpec,
    *,
    q: str | None,
    status: str | None,
    role_id: UUID | None,
) -> tuple[list[dict[str, Any]], int]:
    conditions = [_IS_PLATFORM_USER]
    params: dict[str, Any] = {"limit": page.page_size, "offset": page.offset}
    if q:
        conditions.append("(u.email ILIKE :q ESCAPE '\\' OR u.full_name ILIKE :q ESCAPE '\\')")
        params["q"] = like_pattern(q)
    if status:
        conditions.append("u.status = :status")
        params["status"] = status
    if role_id is not None:
        conditions.append(
            "EXISTS (SELECT 1 FROM role_assignments ra WHERE ra.user_id = u.id"
            " AND ra.role_id = :role_id AND ra.scope = 'platform' AND ra.deleted_at IS NULL"
            " AND ra.status <> 'REVOKED')"
        )
        params["role_id"] = role_id
    where = " AND ".join(conditions)
    order = f"{USER_SORTABLE[sort.field]} {'ASC' if sort.order == 'asc' else 'DESC'}"
    # S608 (here and below): `where` is built from fixed fragments and `order` comes from an
    # allow-list; every VALUE reaches the database as a bind parameter.
    listing = text(
        "SELECT u.id, u.email, u.full_name, u.status, u.created_at FROM users u"  # noqa: S608
        f" WHERE {where} ORDER BY {order}, u.id LIMIT :limit OFFSET :offset"
    )
    counting = text(f"SELECT count(*) FROM users u WHERE {where}")  # noqa: S608
    with platform_session() as session:
        users = [dict(row._mapping) for row in session.execute(listing, params)]
        total = int(session.execute(counting, params).scalar_one())
        _attach_roles(session, users)
    return users, total


def get_user(actor: PlatformActor, user_id: UUID, *, with_permissions: bool) -> dict[str, Any]:
    with platform_session() as session:
        row = session.execute(_ONE_USER, {"id": user_id}).first()
        if row is None:
            raise _user_not_found()
        user = dict(row._mapping)
        _attach_roles(session, [user])
    # None (not an empty list) tells the screen the viewer may not see permissions at all.
    user["effective_permissions"] = (
        sorted(effective_permissions(user_id)) if with_permissions else None
    )
    return user


def _change_status(
    actor: PlatformActor,
    user_id: UUID,
    *,
    expect: str,
    to: str,
    action: str,
    reason_code: str,
    end_sessions: bool,
    wrong_state: str,
    request_id: str | None,
    ip: str | None,
) -> None:
    if user_id == actor.user_id:
        raise _own_account()
    with platform_session() as session:
        current = session.execute(_LOCK_USER, {"id": user_id}).first()
        if current is None:
            raise _user_not_found()
        if current.status != expect:
            raise AppError(409, "INVALID_ACCOUNT_STATE", wrong_state)
        require_outranks(actor.user_id, user_id)
        with preserves_full_authority(session):
            session.execute(_SET_STATUS, {"id": user_id, "status": to, "actor": actor.user_id})
            ended = (
                _rowcount(session, _REVOKE_ALL_ACTIVE, {"user_id": user_id}) if end_sessions else 0
            )
        after: dict[str, object] = {"status": to}
        if end_sessions:
            after["count"] = ended
        write_audit_event(
            session,
            AuditEvent(
                action=action,
                resource_type="user",
                resource_id=user_id,
                actor_user_id=actor.user_id,
                request_id=request_id,
                ip_address=ip,
                before_values={"status": expect},
                after_values=after,
                reason=reason_code,
            ),
        )


def suspend_user(
    actor: PlatformActor,
    user_id: UUID,
    *,
    reason_code: str,
    request_id: str | None,
    ip: str | None,
) -> None:
    """Suspend an ACTIVE account and end all its sessions in one transaction. The account loses
    access on its very next request (the principal check re-reads status every time)."""
    _change_status(
        actor,
        user_id,
        expect="ACTIVE",
        to="SUSPENDED",
        action="user.suspended",
        reason_code=reason_code,
        end_sessions=True,
        wrong_state="Only an active account can be suspended",
        request_id=request_id,
        ip=ip,
    )


def reactivate_user(
    actor: PlatformActor,
    user_id: UUID,
    *,
    reason_code: str,
    request_id: str | None,
    ip: str | None,
) -> None:
    _change_status(
        actor,
        user_id,
        expect="SUSPENDED",
        to="ACTIVE",
        action="user.reactivated",
        reason_code=reason_code,
        end_sessions=False,
        wrong_state="Only a suspended account can be reactivated",
        request_id=request_id,
        ip=ip,
    )


# ------------------------------------------ sessions ------------------------------------------


def list_user_sessions(
    actor: PlatformActor,
    user_id: UUID,
    page: PageParams,
    sort: SortSpec,
    *,
    status: str | None,
) -> tuple[list[dict[str, Any]], int]:
    conditions = ["s.user_id = :user_id", "s.audience = 'platform'"]
    if status == "active":
        conditions.append("s.revoked_at IS NULL AND s.expires_at > now()")
    elif status == "ended":
        conditions.append("(s.revoked_at IS NOT NULL OR s.expires_at <= now())")
    where = " AND ".join(conditions)
    order = f"{SESSION_SORTABLE[sort.field]} {'ASC' if sort.order == 'asc' else 'DESC'}"
    params: dict[str, Any] = {
        "user_id": user_id,
        "limit": page.page_size,
        "offset": page.offset,
    }
    listing = text(
        "SELECT s.id, s.created_at, s.last_used_at, s.expires_at, s.revoked_at,"  # noqa: S608
        " s.revoked_reason, s.user_agent,"
        " (s.revoked_at IS NULL AND s.expires_at > now()) AS active"
        f" FROM auth_sessions s WHERE {where} ORDER BY {order}, s.id LIMIT :limit OFFSET :offset"
    )
    counting = text(f"SELECT count(*) FROM auth_sessions s WHERE {where}")  # noqa: S608
    with platform_session() as session:
        _require_target(session, user_id)
        found = [dict(row._mapping) for row in session.execute(listing, params)]
        total = int(session.execute(counting, params).scalar_one())
    for row in found:
        # The raw header stays in this module: the response only ever gets the reduced device.
        row["device"] = describe_user_agent(row.pop("user_agent"))
    return found, total


def _guard_session_change(session: Session, actor: PlatformActor, user_id: UUID) -> None:
    if user_id == actor.user_id:
        raise _own_account()
    _require_target(session, user_id)
    require_outranks(actor.user_id, user_id)


def revoke_user_session(
    actor: PlatformActor,
    user_id: UUID,
    session_id: UUID,
    *,
    request_id: str | None,
    ip: str | None,
) -> int:
    with platform_session() as session:
        _guard_session_change(session, actor, user_id)
        ended = _rowcount(session, _REVOKE_ONE, {"session_id": session_id, "user_id": user_id})
        if ended == 0:
            # Unknown, already ended and another account's session look the same.
            raise AppError(404, "SESSION_NOT_FOUND", "Session not found")
        write_audit_event(
            session,
            AuditEvent(
                action="session.revoked",
                resource_type="session",
                resource_id=session_id,
                actor_user_id=actor.user_id,
                request_id=request_id,
                ip_address=ip,
                after_values={"reason": "admin_revoked"},
            ),
        )
    return ended


def revoke_all_user_sessions(
    actor: PlatformActor,
    user_id: UUID,
    *,
    request_id: str | None,
    ip: str | None,
) -> int:
    with platform_session() as session:
        _guard_session_change(session, actor, user_id)
        ended = _rowcount(session, _REVOKE_ALL_ACTIVE, {"user_id": user_id})
        write_audit_event(
            session,
            AuditEvent(
                action="session.revoked_all",
                resource_type="user",
                resource_id=user_id,
                actor_user_id=actor.user_id,
                request_id=request_id,
                ip_address=ip,
                after_values={"reason": "admin_revoked", "count": ended},
            ),
        )
    return ended


# ----------------------------------------- assignments ----------------------------------------


def get_assignment(actor: PlatformActor, assignment_id: UUID) -> dict[str, Any]:
    with platform_session() as session:
        row = session.execute(_ASSIGNMENT, {"id": assignment_id}).first()
    if row is None:
        raise AppError(404, "ROLE_ASSIGNMENT_NOT_FOUND", "Role assignment not found")
    return dict(row._mapping)


def validate_expiry(expires_at: datetime | None) -> datetime | None:
    """An end date must carry a timezone and lie in the future."""
    if expires_at is None:
        return None
    if expires_at.tzinfo is None:
        raise ValueError("expires_at must include a timezone")
    if expires_at <= datetime.now(expires_at.tzinfo):
        raise ValueError("expires_at must be in the future")
    return expires_at

"""Platform roles as seen and edited by Super Admins.

Runs on the platform database role: `agnohire_platform` sees every platform role, including the
custom ones that tenant contexts must never see (ADR-0037). Every function takes the
`PlatformActor` that `require_platform_permission` produced: no actor, no platform session.

Writes follow the escalation rules (ADR-0039): system roles are read-only (the database refuses
them too), nobody edits a role they hold, every permission added or removed must be held by the
actor, and a change may not leave the platform without an account of full authority. Every change
is audited without names or free text.
"""

import uuid
from collections.abc import Collection
from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.audit.writer import AuditEvent, write_audit_event
from app.authorization.escalation import (
    preserves_full_authority,
    require_holds,
    role_permission_codes,
)
from app.core.exceptions import AppError
from app.core.pagination import PageParams, SortSpec
from app.database.platform import platform_session
from app.platform_admin.actor import PlatformActor

# API sort field -> SQL expression. Only these ever reach the query (allow-list).
SORTABLE_COLUMNS: dict[str, str] = {
    "name": "r.name",
    "code": "r.code",
    "created_at": "r.created_at",
}

_LIVE_ASSIGNMENT = (
    "ra.status = 'ACTIVE' AND ra.deleted_at IS NULL"
    " AND (ra.expires_at IS NULL OR ra.expires_at > now())"
)


def like_pattern(term: str) -> str:
    """`term` as a contains-pattern with LIKE wildcards escaped (the backslash is the escape)."""
    escaped = term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


def list_roles(
    actor: PlatformActor,
    page: PageParams,
    sort: SortSpec,
    *,
    is_system: bool | None,
    q: str | None,
) -> tuple[list[dict[str, Any]], int]:
    conditions = ["r.scope = 'platform'", "r.deleted_at IS NULL"]
    params: dict[str, Any] = {"limit": page.page_size, "offset": page.offset}
    if is_system is not None:
        conditions.append("r.is_system = :is_system")
        params["is_system"] = is_system
    if q:
        conditions.append("(r.name ILIKE :q ESCAPE '\\' OR r.code ILIKE :q ESCAPE '\\')")
        params["q"] = like_pattern(q)
    where = " AND ".join(conditions)
    order = f"{SORTABLE_COLUMNS[sort.field]} {'ASC' if sort.order == 'asc' else 'DESC'}"
    # S608: the interpolated parts are fixed fragments (`where`) and an allow-listed ORDER BY
    # expression (`order`); every VALUE reaches the database as a bind parameter.
    listing = text(
        "SELECT r.id, r.code, r.name, r.description, r.is_system, r.created_at, r.updated_at,"  # noqa: S608
        " r.version,"
        " (SELECT count(*) FROM role_permissions rp WHERE rp.role_id = r.id) AS permission_count,"
        " (SELECT count(*) FROM role_assignments ra WHERE ra.role_id = r.id"
        f" AND {_LIVE_ASSIGNMENT}) AS active_assignment_count"
        f" FROM roles r WHERE {where} ORDER BY {order}, r.id LIMIT :limit OFFSET :offset"
    )
    counting = text(f"SELECT count(*) FROM roles r WHERE {where}")  # noqa: S608
    with platform_session() as session:
        rows = [dict(row._mapping) for row in session.execute(listing, params)]
        total = int(session.execute(counting, params).scalar_one())
    return rows, total


# ------------------------------------------ one role ------------------------------------------

# S608: the only interpolated part is the module constant `_LIVE_ASSIGNMENT`; `:id` is a bind.
_ONE_ROLE = text(
    "SELECT r.id, r.code, r.name, r.description, r.is_system, r.created_at, r.updated_at,"  # noqa: S608
    " r.version,"
    " (SELECT count(*) FROM role_permissions rp WHERE rp.role_id = r.id) AS permission_count,"
    " (SELECT count(*) FROM role_assignments ra WHERE ra.role_id = r.id"
    f" AND {_LIVE_ASSIGNMENT}) AS active_assignment_count"
    " FROM roles r WHERE r.id = :id AND r.scope = 'platform' AND r.deleted_at IS NULL"
)
_LOCK_ROLE = text(
    "SELECT id, is_system, version FROM roles"
    " WHERE id = :id AND scope = 'platform' AND deleted_at IS NULL FOR UPDATE"
)
_HOLDS_ROLE = text(
    "SELECT 1 FROM role_assignments WHERE role_id = :role_id AND user_id = :user_id"
    " AND status <> 'REVOKED' AND deleted_at IS NULL LIMIT 1"
)
_IN_USE = text(
    "SELECT (EXISTS (SELECT 1 FROM role_assignments WHERE role_id = :id"
    "   AND status <> 'REVOKED' AND deleted_at IS NULL))"
    " OR (EXISTS (SELECT 1 FROM invitations WHERE role_id = :id AND status = 'PENDING'))"
)
_KNOWN_PERMISSIONS = text("SELECT code FROM permissions WHERE code = ANY(CAST(:codes AS text[]))")


def _not_found() -> AppError:
    return AppError(404, "ROLE_NOT_FOUND", "Role not found")


def get_role(actor: PlatformActor, role_id: UUID) -> dict[str, Any]:
    """One role with its permission codes (sorted)."""
    with platform_session() as session:
        row = session.execute(_ONE_ROLE, {"id": role_id}).first()
        if row is None:
            raise _not_found()
        detail: dict[str, Any] = dict(row._mapping)
        detail["permissions"] = sorted(role_permission_codes(session, role_id))
    return detail


def _lock_editable(
    session: Session, actor: PlatformActor, role_id: UUID, version: int | None
) -> Any:
    """Lock a role for change. Refuses system roles, a role the actor holds, and a stale version."""
    row = session.execute(_LOCK_ROLE, {"id": role_id}).first()
    if row is None:
        raise _not_found()
    if row.is_system:
        raise AppError(409, "SYSTEM_ROLE_READ_ONLY", "System roles cannot be changed")
    if session.execute(_HOLDS_ROLE, {"role_id": role_id, "user_id": actor.user_id}).first():
        raise AppError(409, "CANNOT_CHANGE_OWN_ROLE", "You cannot change a role you hold")
    if version is not None and row.version != version:
        raise AppError(409, "VERSION_CONFLICT", "The role was changed by someone else; reload it")
    return row


def _require_known(session: Session, codes: Collection[str]) -> None:
    found = {row.code for row in session.execute(_KNOWN_PERMISSIONS, {"codes": sorted(codes)})}
    unknown = sorted(set(codes) - found)
    if unknown:
        raise AppError(
            422,
            "UNKNOWN_PERMISSION",
            "Unknown permission code",
            [{"field": "permission_codes", "codes": unknown}],
        )


def _audit(
    session: Session,
    actor: PlatformActor,
    action: str,
    role_id: UUID,
    request_id: str | None,
    **after: object,
) -> None:
    write_audit_event(
        session,
        AuditEvent(
            action=action,
            resource_type="role",
            resource_id=role_id,
            actor_user_id=actor.user_id,
            request_id=request_id,
            after_values={"scope": "platform", **after},
        ),
    )


def create_role(
    actor: PlatformActor,
    *,
    code: str,
    name: str,
    description: str | None,
    permission_codes: Collection[str],
    request_id: str | None = None,
) -> UUID:
    role_id = uuid.uuid4()
    wanted = sorted(set(permission_codes))
    try:
        with platform_session() as session:
            _require_known(session, wanted)
            # Escalation: a role can only carry permissions its creator holds.
            require_holds(actor.user_id, wanted)
            session.execute(
                text(
                    "INSERT INTO roles (id, scope, code, name, description, is_system, created_by,"
                    " updated_by) VALUES (:id, 'platform', :code, :name, :description, false,"
                    " :actor, :actor)"
                ),
                {
                    "id": role_id,
                    "code": code,
                    "name": name,
                    "description": description,
                    "actor": actor.user_id,
                },
            )
            session.execute(
                text(
                    "INSERT INTO role_permissions (role_id, permission_id, created_by)"
                    " SELECT :role_id, id, :actor FROM permissions"
                    " WHERE code = ANY(CAST(:codes AS text[]))"
                ),
                {"role_id": role_id, "actor": actor.user_id, "codes": wanted},
            )
            _audit(session, actor, "role.created", role_id, request_id, count=len(wanted))
    except IntegrityError as exc:
        # uq_roles_platform_code_active: another live platform role already uses the code.
        raise AppError(409, "ROLE_CODE_TAKEN", "A role with this code already exists") from exc
    return role_id


def update_role(
    actor: PlatformActor,
    role_id: UUID,
    *,
    name: str | None,
    description: str | None,
    description_given: bool,
    version: int,
    request_id: str | None = None,
) -> None:
    with platform_session() as session:
        _lock_editable(session, actor, role_id, version)
        session.execute(
            text(
                "UPDATE roles SET name = COALESCE(:name, name),"
                " description = CASE WHEN :set_description THEN :description ELSE description END,"
                " updated_by = :actor WHERE id = :id"
            ),
            {
                "id": role_id,
                "name": name,
                "description": description,
                "set_description": description_given,
                "actor": actor.user_id,
            },
        )
        # No values: name and description are free text and never go into the audit trail.
        _audit(session, actor, "role.updated", role_id, request_id)


def set_role_permissions(
    actor: PlatformActor,
    role_id: UUID,
    *,
    permission_codes: Collection[str],
    version: int,
    request_id: str | None = None,
) -> None:
    """Make the role carry exactly `permission_codes`, applied as a diff."""
    wanted = set(permission_codes)
    with platform_session() as session:
        _lock_editable(session, actor, role_id, version)
        _require_known(session, wanted)
        current = set(role_permission_codes(session, role_id))
        added, removed = sorted(wanted - current), sorted(current - wanted)
        if not added and not removed:
            return
        # Escalation: every permission handed out or taken away must be one the actor holds.
        require_holds(actor.user_id, [*added, *removed])
        if removed:
            with preserves_full_authority(session):
                _apply_permission_diff(session, actor, role_id, added, removed, request_id)
        else:
            _apply_permission_diff(session, actor, role_id, added, removed, request_id)


def _apply_permission_diff(
    session: Session,
    actor: PlatformActor,
    role_id: UUID,
    added: list[str],
    removed: list[str],
    request_id: str | None,
) -> None:
    if removed:
        session.execute(
            text(
                "DELETE FROM role_permissions WHERE role_id = :role_id AND permission_id IN"
                " (SELECT id FROM permissions WHERE code = ANY(CAST(:codes AS text[])))"
            ),
            {"role_id": role_id, "codes": removed},
        )
    if added:
        session.execute(
            text(
                "INSERT INTO role_permissions (role_id, permission_id, created_by)"
                " SELECT :role_id, id, :actor FROM permissions"
                " WHERE code = ANY(CAST(:codes AS text[]))"
            ),
            {"role_id": role_id, "actor": actor.user_id, "codes": added},
        )
    # The touch trigger raises the version on any UPDATE, so a concurrent editor is told.
    session.execute(
        text("UPDATE roles SET updated_by = :actor WHERE id = :id"),
        {"id": role_id, "actor": actor.user_id},
    )
    for code in added:
        _audit(
            session,
            actor,
            "role.permission_added",
            role_id,
            request_id,
            permission=code,
        )
    for code in removed:
        _audit(
            session,
            actor,
            "role.permission_removed",
            role_id,
            request_id,
            permission=code,
        )


def delete_role(actor: PlatformActor, role_id: UUID, *, request_id: str | None = None) -> None:
    """Soft-delete a custom role that nobody holds and no pending invitation names."""
    with platform_session() as session:
        _lock_editable(session, actor, role_id, None)
        if session.execute(_IN_USE, {"id": role_id}).scalar_one():
            raise AppError(
                409,
                "ROLE_IN_USE",
                "The role is assigned or offered to someone and cannot be deleted",
            )
        with preserves_full_authority(session):
            session.execute(
                text("UPDATE roles SET deleted_at = now(), updated_by = :actor WHERE id = :id"),
                {"id": role_id, "actor": actor.user_id},
            )
        _audit(session, actor, "role.deleted", role_id, request_id)


# ------------------------------------------- catalog ------------------------------------------

PERMISSION_SORTABLE: dict[str, str] = {
    "code": "p.code",
    "resource": "split_part(p.code, '.', 1)",
}


def list_permissions(
    actor: PlatformActor,
    page: PageParams,
    sort: SortSpec,
    *,
    resource: str | None,
) -> tuple[list[dict[str, Any]], int]:
    where = "TRUE"
    params: dict[str, Any] = {"limit": page.page_size, "offset": page.offset}
    if resource:
        where = "split_part(p.code, '.', 1) = :resource"
        params["resource"] = resource
    order = f"{PERMISSION_SORTABLE[sort.field]} {'ASC' if sort.order == 'asc' else 'DESC'}"
    # S608: fixed fragments and an allow-listed ORDER BY; values are bind parameters.
    listing = text(
        "SELECT p.id, p.code, p.description, split_part(p.code, '.', 1) AS resource,"  # noqa: S608
        " substr(p.code, length(split_part(p.code, '.', 1)) + 2) AS action"
        f" FROM permissions p WHERE {where} ORDER BY {order}, p.code LIMIT :limit OFFSET :offset"
    )
    counting = text(f"SELECT count(*) FROM permissions p WHERE {where}")  # noqa: S608
    with platform_session() as session:
        rows = [dict(row._mapping) for row in session.execute(listing, params)]
        total = int(session.execute(counting, params).scalar_one())
    return rows, total


# ------------------------------------- authorization history ----------------------------------

# Only these actions ever leave the audit trail through the history screen (never tenant events,
# logins or anything else): the list is the allow-list.
HISTORY_ACTIONS: tuple[str, ...] = (
    "role.created",
    "role.updated",
    "role.deleted",
    "role.permission_added",
    "role.permission_removed",
    "role_assignment.created",
    "role_assignment.active",
    "role_assignment.suspended",
    "role_assignment.revoked",
    "user.suspended",
    "user.reactivated",
    "session.revoked",
    "session.revoked_all",
    "invitation.created",
    "invitation.resent",
    "invitation.revoked",
)
HISTORY_SORTABLE: dict[str, str] = {"occurred_at": "a.occurred_at"}


def list_authorization_history(
    actor: PlatformActor,
    page: PageParams,
    sort: SortSpec,
    *,
    action: str | None,
    actor_user_id: UUID | None,
    resource_id: UUID | None,
    occurred_from: datetime | None,
    occurred_to: datetime | None,
) -> tuple[list[dict[str, Any]], int]:
    conditions = [
        "a.action = ANY(CAST(:actions AS text[]))",
        # Platform-level events only: tenant events carry an organization.
        "a.organization_id IS NULL",
    ]
    params: dict[str, Any] = {
        "actions": list(HISTORY_ACTIONS),
        "limit": page.page_size,
        "offset": page.offset,
    }
    if action:
        conditions.append("a.action = :action")
        params["action"] = action
    if actor_user_id:
        conditions.append("a.actor_user_id = :actor_user_id")
        params["actor_user_id"] = actor_user_id
    if resource_id:
        conditions.append("a.resource_id = :resource_id")
        params["resource_id"] = resource_id
    if occurred_from:
        conditions.append("a.occurred_at >= :occurred_from")
        params["occurred_from"] = occurred_from
    if occurred_to:
        conditions.append("a.occurred_at <= :occurred_to")
        params["occurred_to"] = occurred_to
    where = " AND ".join(conditions)
    order = f"{HISTORY_SORTABLE[sort.field]} {'ASC' if sort.order == 'asc' else 'DESC'}"
    # The actor's display name comes from the account, not from the audit values (which carry
    # none); the join is limited to platform accounts.
    # S608: fixed fragments and an allow-listed ORDER BY; values are bind parameters.
    listing = text(
        "SELECT a.id, a.occurred_at, a.action, a.resource_type, a.resource_id, a.actor_user_id,"  # noqa: S608
        " u.full_name AS actor_name, a.reason, a.before_values, a.after_values, a.request_id"
        " FROM audit_events a LEFT JOIN users u"
        " ON u.id = a.actor_user_id AND u.account_type = 'PLATFORM'"
        f" WHERE {where} ORDER BY {order}, a.id LIMIT :limit OFFSET :offset"
    )
    counting = text(f"SELECT count(*) FROM audit_events a WHERE {where}")  # noqa: S608
    with platform_session() as session:
        rows = [dict(row._mapping) for row in session.execute(listing, params)]
        total = int(session.execute(counting, params).scalar_one())
    return rows, total

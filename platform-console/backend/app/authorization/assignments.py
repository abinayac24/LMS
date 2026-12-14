"""Platform role assignments: grant, suspend, restore and revoke, every change audited.

Only a `PlatformActor` that already passed `require_platform_permission` may call these (the
route layer's job); the functions never decide who the caller is. They add the escalation rules
of `authorization/escalation.py` (ADR-0039):

- you cannot change YOUR OWN assignment (nobody locks themselves out, or promotes themselves);
- you cannot give, or bring back, a role carrying permissions you do not hold yourself;
- you cannot change the assignments of an account more powerful than you;
- a change may not leave the platform without an account of full administrative authority;
- the audit event records what changed (assignment id, scope, status), never an email or a name.

Tenant-scope assignments are managed by organization/workspace admins in later phases, with their
own reviewed policies; none of that is reachable from here.
"""

import uuid
from datetime import datetime
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.audit.writer import AuditEvent, write_audit_event
from app.authorization.escalation import (
    preserves_full_authority,
    require_holds,
    require_outranks,
    role_permission_codes,
)
from app.core.exceptions import AppError
from app.database.platform import platform_session
from app.platform_admin.actor import PlatformActor

_STATUSES = {"suspend": "SUSPENDED", "restore": "ACTIVE", "revoke": "REVOKED"}
# Changes that take authority away (and so must leave someone with full authority).
_REDUCING = frozenset({"suspend", "revoke"})

_ROLE = text("SELECT id FROM roles WHERE id = :id AND scope = 'platform' AND deleted_at IS NULL")
_TARGET = text(
    "SELECT 1 FROM users WHERE id = :id AND account_type = 'PLATFORM' AND deleted_at IS NULL"
)
_INSERT = text(
    "INSERT INTO role_assignments (id, user_id, user_account_type, role_id, scope, created_by,"
    " updated_by, expires_at) VALUES (:id, :user_id, 'PLATFORM', :role_id, 'platform',"
    " :actor, :actor, :expires_at)"
)
_CURRENT = text(
    "SELECT user_id, role_id, status FROM role_assignments"
    " WHERE id = :id AND scope = 'platform' AND deleted_at IS NULL FOR UPDATE"
)
_SET_STATUS = text(
    "UPDATE role_assignments SET status = :status, updated_by = :actor WHERE id = :id"
)


def _not_found() -> AppError:
    return AppError(404, "ROLE_ASSIGNMENT_NOT_FOUND", "Role assignment not found")


def grant_platform_role(
    actor: PlatformActor,
    *,
    target_user_id: UUID,
    role_id: UUID,
    expires_at: datetime | None = None,
    request_id: str | None = None,
) -> UUID:
    if target_user_id == actor.user_id:
        raise AppError(409, "CANNOT_CHANGE_OWN_ASSIGNMENT", "You cannot change your own roles")
    assignment_id = uuid.uuid4()
    try:
        with platform_session() as session:
            role = session.execute(_ROLE, {"id": role_id}).first()
            if role is None:
                raise AppError(404, "ROLE_NOT_FOUND", "Role not found")
            if session.execute(_TARGET, {"id": target_user_id}).first() is None:
                raise AppError(404, "USER_NOT_FOUND", "User not found")
            # Escalation: only after the role and the user are known to exist, so the error
            # codes above keep their meaning.
            require_holds(actor.user_id, role_permission_codes(session, role_id))
            require_outranks(actor.user_id, target_user_id)
            session.execute(
                _INSERT,
                {
                    "id": assignment_id,
                    "user_id": target_user_id,
                    "role_id": role_id,
                    "actor": actor.user_id,
                    "expires_at": expires_at,
                },
            )
            write_audit_event(
                session,
                AuditEvent(
                    action="role_assignment.created",
                    resource_type="role_assignment",
                    resource_id=assignment_id,
                    actor_user_id=actor.user_id,
                    request_id=request_id,
                    after_values={"scope": "platform", "status": "ACTIVE"},
                ),
            )
    except IntegrityError as exc:
        # uq_role_assignments_active: the user already holds this role.
        raise AppError(409, "ROLE_ALREADY_ASSIGNED", "The user already has this role") from exc
    return assignment_id


def change_platform_assignment(
    actor: PlatformActor,
    *,
    assignment_id: UUID,
    change: str,
    request_id: str | None = None,
) -> None:
    """`change` is one of suspend | restore | revoke. A REVOKED assignment stays revoked."""
    if change not in _STATUSES:
        raise ValueError(f"unknown change: {change!r}")
    new_status = _STATUSES[change]
    with platform_session() as session:
        current = session.execute(_CURRENT, {"id": assignment_id}).first()
        if current is None:
            raise _not_found()
        if current.user_id == actor.user_id:
            raise AppError(409, "CANNOT_CHANGE_OWN_ASSIGNMENT", "You cannot change your own roles")
        if current.status == "REVOKED":
            raise AppError(409, "ASSIGNMENT_REVOKED", "A revoked assignment cannot be changed")
        require_outranks(actor.user_id, current.user_id)
        if change == "restore":
            # Bringing a role back hands its permissions out again: same rule as granting it.
            require_holds(actor.user_id, role_permission_codes(session, current.role_id))
        if change in _REDUCING:
            with preserves_full_authority(session):
                _apply(
                    session,
                    actor,
                    assignment_id,
                    current.status,
                    new_status,
                    request_id,
                )
        else:
            _apply(session, actor, assignment_id, current.status, new_status, request_id)


def _apply(
    session: Session,
    actor: PlatformActor,
    assignment_id: UUID,
    previous_status: str,
    new_status: str,
    request_id: str | None,
) -> None:
    session.execute(
        _SET_STATUS, {"id": assignment_id, "status": new_status, "actor": actor.user_id}
    )
    write_audit_event(
        session,
        AuditEvent(
            action=f"role_assignment.{new_status.lower()}",
            resource_type="role_assignment",
            resource_id=assignment_id,
            actor_user_id=actor.user_id,
            request_id=request_id,
            before_values={"status": previous_status},
            after_values={"scope": "platform", "status": new_status},
        ),
    )

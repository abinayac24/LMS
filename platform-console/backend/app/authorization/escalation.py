"""Privilege-escalation rules for platform administration (ADR-0039).

Every rule is stated in terms of PERMISSIONS, never role names:

1. HOLD WHAT YOU GRANT. Giving someone a role (or restoring an assignment of it) requires the
   actor to hold every permission that role carries. "Hold" means an unconditional platform grant
   (no conditions, no resource allow-list) through a live assignment, so a limited grant can never
   be amplified into an unlimited one.
2. NO ACTING ON A MORE POWERFUL ACCOUNT. The target's effective permissions must be a subset of
   the actor's held ones, so a lesser administrator can never suspend, demote or end the sessions
   of a stronger one.
3. FULL AUTHORITY SURVIVES. At least one ACTIVE platform account must always hold every
   MANAGEMENT permission below, unconditionally, through live assignments. A change that would
   leave none is refused (409 LAST_FULL_AUTHORITY). This keeps the platform administrable without
   naming any role; the check runs inside the changing transaction, serialised by an advisory
   lock, so two concurrent changes cannot each pass.

Denials never name the permission that was missing (same principle as the permission gate).
Not covered here: nobody changes their OWN assignment or status (checked where the change is made).
"""

from collections.abc import Collection, Iterator
from contextlib import contextmanager
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.authorization.grants import load_platform_grants
from app.core.exceptions import AppError

# What it takes to administer platform users and roles. Exact codes from the seeded catalog.
MANAGEMENT_PERMISSIONS: frozenset[str] = frozenset(
    {
        "role.view_all",
        "role.create",
        "role.update",
        "role.delete",
        "role_assignment.view_all",
        "role_assignment.create",
        "role_assignment.update",
        "role_assignment.delete",
        "user.view_all",
        "user.update",
        "session.view_all",
        "session.delete_all",
        "invitation.view_all",
        "invitation.create",
        "invitation.update",
        "invitation.delete",
    }
)

_AUTHORITY_LOCK = "platform.full_authority"

_ROLE_PERMISSIONS = text(
    "SELECT p.code FROM role_permissions rp JOIN permissions p ON p.id = rp.permission_id"
    " WHERE rp.role_id = :role_id"
)

# Active platform accounts that hold EVERY management permission, unconditionally, right now.
_COUNT_FULL_AUTHORITY = text(
    """
    SELECT count(*) FROM users u
    WHERE u.account_type = 'PLATFORM' AND u.status = 'ACTIVE' AND u.deleted_at IS NULL
      AND NOT EXISTS (
        SELECT 1 FROM unnest(CAST(:required AS text[])) AS needed(code)
        WHERE NOT EXISTS (
          SELECT 1
          FROM role_assignments ra
          JOIN roles r ON r.id = ra.role_id AND r.deleted_at IS NULL
          JOIN role_permissions rp ON rp.role_id = r.id AND rp.conditions = '{}'::jsonb
          JOIN permissions p ON p.id = rp.permission_id
          WHERE ra.user_id = u.id AND ra.scope = 'platform' AND ra.status = 'ACTIVE'
            AND ra.deleted_at IS NULL AND (ra.expires_at IS NULL OR ra.expires_at > now())
            AND ra.resource_ids = '{}'::jsonb AND p.code = needed.code
        )
      )
    """
)


def escalation_denied() -> AppError:
    return AppError(403, "ESCALATION_DENIED", "This would exceed your own permissions")


def missing_permissions(held: Collection[str], wanted: Collection[str]) -> list[str]:
    """The codes in `wanted` that `held` lacks (sorted). Pure."""
    return sorted(set(wanted) - set(held))


def held_permissions(user_id: UUID) -> frozenset[str]:
    """Permissions `user_id` holds UNCONDITIONALLY through live platform assignments (now)."""
    return frozenset(
        grant.permission
        for grant in load_platform_grants(user_id)
        if grant.scope == "platform" and not grant.conditions and not grant.resource_ids
    )


def effective_permissions(user_id: UUID) -> frozenset[str]:
    """Every permission code `user_id` could exercise in some way (conditions included)."""
    return frozenset(grant.permission for grant in load_platform_grants(user_id))


def role_permission_codes(session: Session, role_id: UUID) -> frozenset[str]:
    return frozenset(row.code for row in session.execute(_ROLE_PERMISSIONS, {"role_id": role_id}))


def require_holds(actor_id: UUID, wanted: Collection[str]) -> None:
    """Rule 1: raise unless the actor holds every code in `wanted`."""
    if missing_permissions(held_permissions(actor_id), wanted):
        raise escalation_denied()


def require_outranks(actor_id: UUID, target_id: UUID) -> None:
    """Rule 2: raise unless the target's effective permissions are within the actor's."""
    if missing_permissions(held_permissions(actor_id), effective_permissions(target_id)):
        raise escalation_denied()


def count_full_authority(session: Session) -> int:
    row = session.execute(_COUNT_FULL_AUTHORITY, {"required": sorted(MANAGEMENT_PERMISSIONS)})
    return int(row.scalar_one())


@contextmanager
def preserves_full_authority(session: Session) -> Iterator[None]:
    """Rule 3: run the change inside the block; raise (rolling the transaction back) if it left
    NO account with full authority where there was at least one before.

    An installation that already has none (nothing to protect) is not blocked from changes.
    """
    session.execute(
        text("SELECT pg_advisory_xact_lock(hashtext(:name))"), {"name": _AUTHORITY_LOCK}
    )
    before = count_full_authority(session)
    yield
    if before > 0 and count_full_authority(session) == 0:
        raise AppError(
            409,
            "LAST_FULL_AUTHORITY",
            "At least one active account must keep full administrative authority",
        )

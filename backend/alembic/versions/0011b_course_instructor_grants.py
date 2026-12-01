# ruff: noqa: S608  (migration SQL is built from frozen constants only, no user input)
"""Move Sprint-1A course instructors from `faculty` to `course_instructor`.

Revision ID: 0011b
Revises: 0011a

STATUS: reviewed and approved. Inspected with ``proposed/inspect_course_instructor_grants.sql``,
rehearsed (upgrade, downgrade, re-upgrade) on a restored copy of the development database, then
applied. The inspection script and README stay in ``alembic/proposed/`` for other environments.

Background. Sprint 1A granted the ``faculty`` role on ``course`` scope when an instructor was
assigned. New assignments now grant ``course_instructor`` (course.view, course.update,
course.content.manage only). Faculty carries more (assessment.manage, people.student.read, ...), so
old assignments hold more than an instructor needs.

What it changes, per institution, and ONLY this:

* a ``user_roles`` row is converted when ALL of these hold: role = ``faculty``, scope_type =
  ``course``, and a ``course_instructors`` row exists for the same (user, course). Those are exactly
  the grants the instructor-assignment endpoint created.
* The ``course_instructor`` role is created for the institution if missing (with its 3 permissions).
* The replacement grant keeps user, course, valid_from and valid_to. The old row is then deleted.
* Access is never removed: every candidate must have its replacement before anything is deleted,
  otherwise the whole migration aborts and rolls back.

What it never touches: Faculty grants on sections or on courses WITHOUT a ``course_instructors`` row
(administrators created those deliberately through Access > Assignments), other roles, users,
courses, custom roles, or any institution with no candidates (it creates nothing there).

Safety: row-level security stays FORCED afterwards (un-forced only inside this transaction, the same
technique as 0009). Idempotent: a second run finds no candidates. After applying, cached permissions
of the affected users are stale until their cache entry expires or the Redis permission cache is
cleared (see README).
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0011b"
down_revision: str | None = "0011a"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TABLES = ("roles", "role_permissions", "user_roles", "course_instructors")
PERMISSIONS = "('course.view', 'course.update', 'course.content.manage')"


def _x(sql: str) -> None:
    op.execute(sa.text(sql))


def upgrade() -> None:
    for table in TABLES:
        _x(f"ALTER TABLE {table} NO FORCE ROW LEVEL SECURITY")

    _x(
        """
        CREATE TEMP TABLE _ci_candidates ON COMMIT DROP AS
        SELECT ur.id AS grant_id, ur.tenant_id, ur.user_id, ur.scope_id, ur.valid_from, ur.valid_to
        FROM user_roles ur
        JOIN roles r ON r.tenant_id = ur.tenant_id AND r.id = ur.role_id AND r.key = 'faculty'
        WHERE ur.scope_type = 'course'
          AND EXISTS (SELECT 1 FROM course_instructors ci
                      WHERE ci.tenant_id = ur.tenant_id AND ci.user_id = ur.user_id
                        AND ci.course_id = ur.scope_id)
        """
    )

    # the role exists (with exactly its three permissions) in every affected institution
    _x(
        "INSERT INTO roles (tenant_id, key, name, description, is_system) "
        "SELECT DISTINCT c.tenant_id, 'course_instructor', 'Course Instructor', "
        "'Edits the content of the specific courses they are assigned to (draft authoring only).', true "
        "FROM _ci_candidates c "
        "ON CONFLICT (tenant_id, key) DO NOTHING"
    )
    _x(
        "INSERT INTO role_permissions (tenant_id, role_id, permission_id) "  # noqa: S608
        "SELECT r.tenant_id, r.id, p.id FROM roles r "
        f"JOIN permissions p ON p.key IN {PERMISSIONS} "
        "WHERE r.key = 'course_instructor' "
        "AND r.tenant_id IN (SELECT tenant_id FROM _ci_candidates) "
        "ON CONFLICT DO NOTHING"
    )

    # the replacement grants
    _x(
        "INSERT INTO user_roles (tenant_id, user_id, role_id, scope_type, scope_id, valid_from, valid_to) "
        "SELECT c.tenant_id, c.user_id, r.id, 'course', c.scope_id, c.valid_from, c.valid_to "
        "FROM _ci_candidates c "
        "JOIN roles r ON r.tenant_id = c.tenant_id AND r.key = 'course_instructor' "
        "ON CONFLICT DO NOTHING"
    )

    # never remove access: every candidate must now hold the replacement
    _x(
        """
        DO $$
        BEGIN
          IF EXISTS (
            SELECT 1 FROM _ci_candidates c
            WHERE NOT EXISTS (
              SELECT 1 FROM user_roles u
              JOIN roles r ON r.tenant_id = u.tenant_id AND r.id = u.role_id
                          AND r.key = 'course_instructor'
              WHERE u.tenant_id = c.tenant_id AND u.user_id = c.user_id
                AND u.scope_type = 'course' AND u.scope_id = c.scope_id)
          ) THEN
            RAISE EXCEPTION 'course_instructor migration: a replacement grant is missing; aborting';
          END IF;
        END
        $$
        """
    )
    _x("DELETE FROM user_roles WHERE id IN (SELECT grant_id FROM _ci_candidates)")

    for table in TABLES:
        _x(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")


def downgrade() -> None:
    """Restore the Sprint-1A shape: instructor-row grants of ``course_instructor`` become ``faculty``
    again. The ``course_instructor`` role rows stay (they are inert without holders)."""
    for table in TABLES:
        _x(f"ALTER TABLE {table} NO FORCE ROW LEVEL SECURITY")
    _x(
        """
        CREATE TEMP TABLE _ci_back ON COMMIT DROP AS
        SELECT ur.id AS grant_id, ur.tenant_id, ur.user_id, ur.scope_id, ur.valid_from, ur.valid_to
        FROM user_roles ur
        JOIN roles r ON r.tenant_id = ur.tenant_id AND r.id = ur.role_id
                    AND r.key = 'course_instructor'
        WHERE ur.scope_type = 'course'
          AND EXISTS (SELECT 1 FROM course_instructors ci
                      WHERE ci.tenant_id = ur.tenant_id AND ci.user_id = ur.user_id
                        AND ci.course_id = ur.scope_id)
        """
    )
    _x(
        "INSERT INTO user_roles (tenant_id, user_id, role_id, scope_type, scope_id, valid_from, valid_to) "
        "SELECT b.tenant_id, b.user_id, r.id, 'course', b.scope_id, b.valid_from, b.valid_to "
        "FROM _ci_back b JOIN roles r ON r.tenant_id = b.tenant_id AND r.key = 'faculty' "
        "ON CONFLICT DO NOTHING"
    )
    _x(
        """
        DO $$
        BEGIN
          IF EXISTS (
            SELECT 1 FROM _ci_back b
            WHERE NOT EXISTS (
              SELECT 1 FROM user_roles u
              JOIN roles r ON r.tenant_id = u.tenant_id AND r.id = u.role_id AND r.key = 'faculty'
              WHERE u.tenant_id = b.tenant_id AND u.user_id = b.user_id
                AND u.scope_type = 'course' AND u.scope_id = b.scope_id)
          ) THEN
            RAISE EXCEPTION 'course_instructor downgrade: the faculty role is missing; aborting';
          END IF;
        END
        $$
        """
    )
    _x("DELETE FROM user_roles WHERE id IN (SELECT grant_id FROM _ci_back)")
    for table in TABLES:
        _x(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")

"""Hard delete of a student: DELETE grants and a narrow function that purges an orphan login.

Revision ID: 0040
Revises: 0035

NUMBERING NOTE: this was written against head 0035. If other migrations (0036..0039) are merged
first, change ``down_revision`` below to the new head; nothing else depends on the number.

What the app role could not do until now (0001 / 0002 / 0005 / 0007):

* ``student_profiles``, ``student_enrollments``, ``student_documents``, ``user_invitations``,
  ``credential_deliveries`` had no DELETE grant. They are granted here, and nothing else widens.
  RLS (``tenant_isolation``) still applies to DELETE exactly as to every other command.
* ``users`` / ``user_credentials`` keep **no** DELETE grant for the app role ("identity is never
  deleted by the app"). Instead ``purge_orphan_user(user_id)`` (SECURITY DEFINER, owned by the
  migrator) removes ONE user, and only when no other record references it: the foreign keys are
  the guard (a membership in another tenant, a course-instructor row, ... make the delete fail and
  the function returns false). Row-level security on ``users`` is FORCED, so the owner needs
  explicit, owner-only policies; they match a single user id that the function sets with a
  transaction-local setting. ``user_credentials`` goes with the user (ON DELETE CASCADE).

Existing data is never touched.
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0040"
down_revision: str | None = "0035"
branch_labels: None = None
depends_on: None = None

DELETE_TABLES = (
    "student_profiles",
    "student_enrollments",
    "student_documents",
    "user_invitations",
    "credential_deliveries",
)


def _x(sql: str) -> None:
    op.execute(sa.text(sql))


_FUNCTION = """
CREATE OR REPLACE FUNCTION purge_orphan_user(p_user_id uuid) RETURNS boolean
LANGUAGE plpgsql SECURITY DEFINER
SET search_path = public, pg_temp
AS $$
DECLARE
  v_rows integer;
BEGIN
  IF app_tenant_id() IS NULL THEN
    RAISE EXCEPTION 'tenant context required' USING ERRCODE = '42501';
  END IF;
  -- Still a member of the current tenant: the caller must remove the membership first.
  IF EXISTS (SELECT 1 FROM tenant_memberships
              WHERE user_id = p_user_id AND tenant_id = app_tenant_id()) THEN
    RETURN false;
  END IF;
  PERFORM set_config('app.purge_user_id', p_user_id::text, true);
  BEGIN
    DELETE FROM users WHERE id = p_user_id;
    GET DIAGNOSTICS v_rows = ROW_COUNT;
  EXCEPTION WHEN foreign_key_violation THEN
    -- another tenant, an instructor assignment, ... still uses this login: keep it
    PERFORM set_config('app.purge_user_id', '', true);
    RETURN false;
  END;
  PERFORM set_config('app.purge_user_id', '', true);
  RETURN v_rows = 1;
END $$
"""

_POLICIES = """
DO $$
BEGIN
  EXECUTE format(
    'CREATE POLICY purge_orphan_select ON users FOR SELECT TO %I '
    'USING (id = nullif(current_setting(''app.purge_user_id'', true), '''')::uuid)',
    current_user);
  EXECUTE format(
    'CREATE POLICY purge_orphan_delete ON users FOR DELETE TO %I '
    'USING (id = nullif(current_setting(''app.purge_user_id'', true), '''')::uuid)',
    current_user);
END $$
"""


def upgrade() -> None:
    for table in DELETE_TABLES:
        _x(f"GRANT DELETE ON {table} TO lms_app")
    _x(_POLICIES)
    _x(_FUNCTION)
    _x("REVOKE ALL ON FUNCTION purge_orphan_user(uuid) FROM PUBLIC")
    _x("GRANT EXECUTE ON FUNCTION purge_orphan_user(uuid) TO lms_app")


def downgrade() -> None:
    _x("DROP FUNCTION IF EXISTS purge_orphan_user(uuid)")
    _x("DROP POLICY IF EXISTS purge_orphan_delete ON users")
    _x("DROP POLICY IF EXISTS purge_orphan_select ON users")
    for table in DELETE_TABLES:
        _x(f"REVOKE DELETE ON {table} FROM lms_app")

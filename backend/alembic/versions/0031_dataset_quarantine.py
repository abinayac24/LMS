"""Persistent, platform-controlled quarantine of tenant copies of revoked dataset packages (additive).

Revises 0022. Adds ONE tenant table, ``dataset_quarantines``: an append-only log (``quarantined`` /
``released``) of institution courses that were made from a package whose approval was revoked or rejected.

* Who writes: only an authenticated platform administrator (INSERT policy requires ``app_is_platform()``
  AND the row's own tenant to be the bound tenant). Institution users, whatever their role, can only READ
  their own rows (SELECT policy on ``app_tenant_id()``); ``lms_app`` has SELECT and INSERT only and a trigger
  refuses UPDATE/DELETE/TRUNCATE for every role.
* What it guarantees (database level, so no API path can bypass it): while a course is quarantined its
  ``status`` can only be ``archived``. ``courses_quarantine_guard`` refuses any UPDATE that moves it to
  draft/published/..., whether it comes from the restore endpoint, the publish endpoint or direct SQL.
  Only a platform-administrator ``released`` row lifts the guard; the course then stays archived until the
  institution restores it explicitly.
* Nothing is deleted or rewritten: courses, content and progress are untouched.

Downgrade drops the trigger, the function and the table (the quarantine history is lost; courses stay as
they are, archived).

NOTE (merge with the Super Admin console): the admin id columns in this migration are plain ``uuid`` with NO
foreign key. The old ``platform_admins`` table was retired by 0025; platform staff now live in the console's
separate ``platform.users`` (different schema, different DB roles), so the database cannot check them. The id
must only ever come from the console's signed internal call, never from a browser.
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0031"
down_revision: str | None = "0030"
branch_labels: None = None
depends_on: None = None

T = "dataset_quarantines"


def _x(sql: str) -> None:
    op.execute(sa.text(sql))


def upgrade() -> None:
    _x(
        f"""
        CREATE TABLE {T} (
          seq bigserial PRIMARY KEY,
          id uuid NOT NULL DEFAULT gen_random_uuid() UNIQUE,
          tenant_id uuid NOT NULL REFERENCES tenants (id),
          course_id uuid NOT NULL,
          dataset_key text NOT NULL,
          package_sha256 text CHECK (package_sha256 IS NULL OR package_sha256 ~ '^[0-9a-f]{{64}}$'),
          action text NOT NULL CHECK (action IN ('quarantined','released')),
          reason text NOT NULL CHECK (length(btrim(reason)) > 0),
          actor_admin_id uuid NOT NULL,
          created_at timestamptz NOT NULL DEFAULT now()
        )
        """
    )
    _x(f"CREATE INDEX ix_{T}_course ON {T} (tenant_id, course_id, seq DESC)")
    _x(f"ALTER TABLE {T} ENABLE ROW LEVEL SECURITY")
    _x(f"ALTER TABLE {T} FORCE ROW LEVEL SECURITY")
    _x(f"CREATE POLICY {T}_read ON {T} FOR SELECT USING (tenant_id = app_tenant_id())")
    _x(
        f"CREATE POLICY {T}_insert ON {T} FOR INSERT "
        "WITH CHECK (app_is_platform() AND tenant_id = app_tenant_id())"
    )
    _x(f"GRANT SELECT, INSERT ON {T} TO lms_app")
    _x(f"GRANT USAGE ON SEQUENCE {T}_seq_seq TO lms_app")
    _x(
        f"CREATE TRIGGER {T}_append_only BEFORE UPDATE OR DELETE ON {T} "
        "FOR EACH ROW EXECUTE FUNCTION dataset_governance_append_only()"
    )
    _x(
        f"CREATE TRIGGER {T}_no_truncate BEFORE TRUNCATE ON {T} "
        "FOR EACH STATEMENT EXECUTE FUNCTION dataset_governance_append_only()"
    )
    _x(
        f"""
        CREATE FUNCTION courses_quarantine_guard() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
          IF NEW.status <> 'archived' AND EXISTS (
            SELECT 1 FROM {T} q
            WHERE q.tenant_id = NEW.tenant_id AND q.course_id = NEW.id AND q.action = 'quarantined'
              AND NOT EXISTS (
                SELECT 1 FROM {T} r
                WHERE r.tenant_id = q.tenant_id AND r.course_id = q.course_id
                  AND r.action = 'released' AND r.seq > q.seq)
          ) THEN
            RAISE EXCEPTION 'course is quarantined: only a platform administrator can release it'
              USING ERRCODE = '23514';
          END IF;
          RETURN NEW;
        END $$
        """
    )
    _x(
        "CREATE TRIGGER trg_courses_quarantine_guard BEFORE UPDATE OF status ON courses "
        "FOR EACH ROW WHEN (NEW.status IS DISTINCT FROM OLD.status) EXECUTE FUNCTION courses_quarantine_guard()"
    )


def downgrade() -> None:
    _x("DROP TRIGGER IF EXISTS trg_courses_quarantine_guard ON courses")
    _x("DROP FUNCTION IF EXISTS courses_quarantine_guard()")
    _x(f"DROP TABLE IF EXISTS {T}")

"""Phase 3B: assignment lifecycle, rubrics, evaluation history, notifications, upload limits.

Revision ID: 0016
Revises: 0015

Changes to ``assignments`` (additive; every existing row stays valid and keeps its status):

* lifecycle: ``status`` now allows draft / scheduled / published / closed / archived, plus
  ``publish_at`` (scheduled publication), ``closed_at`` and ``archived_at``;
* submission limits: ``max_files`` (1-10, default 5), ``max_file_mb`` (1-200, default 25) and an
  optional ``allowed_extensions`` list (NULL = every type the platform accepts).

``assignment_submissions.client_token``: an opaque per-form token; a partial unique index makes a
double click (the same token submitted twice) create ONE attempt.

New tenant tables (forced RLS, composite tenant foreign keys, explicit grants):

* ``assignment_rubric_criteria``: evaluation criteria of an assignment (each with a maximum
  mark; the application keeps their sum equal to the assignment's maximum marks). SELECT, INSERT,
  DELETE (the set is replaced as a whole, only before publication).
* ``assignment_evaluations``: append-only history of every evaluation save/return of a submission
  (revision, marks, rubric scores, feedback, released flag, reason for re-evaluation). SELECT, INSERT.
* ``assignment_events``: append-only change history of an assignment (who did what, status
  before/after, details). SELECT, INSERT.
* ``assignment_notification_log``: de-duplication keys of e-mail notices (a notice is sent once per
  key even when an outbox event is delivered again). SELECT, INSERT, DELETE (a failed send
  releases its key).

Downgrade removes the new tables and columns. Assignments that are scheduled/closed/archived are
returned to ``draft`` / ``published`` so the old status constraint holds.
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0016"
down_revision: str | None = "0015"
branch_labels: None = None
depends_on: None = None


def _x(sql: str) -> None:
    op.execute(sa.text(sql))


def _secure(table: str, grants: str) -> None:
    _x(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
    _x(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
    _x(
        f"CREATE POLICY tenant_isolation ON {table} "
        "USING (tenant_id = app_tenant_id()) WITH CHECK (tenant_id = app_tenant_id())"
    )
    _x(f"REVOKE ALL ON {table} FROM lms_app")
    _x(f"GRANT {grants} ON {table} TO lms_app")


def upgrade() -> None:
    _x("ALTER TABLE assignments DROP CONSTRAINT ck_assignments_status")
    _x(
        "ALTER TABLE assignments ADD CONSTRAINT ck_assignments_status CHECK "
        "(status IN ('draft', 'scheduled', 'published', 'closed', 'archived'))"
    )
    _x("ALTER TABLE assignments ADD COLUMN publish_at timestamptz")
    _x("ALTER TABLE assignments ADD COLUMN closed_at timestamptz")
    _x("ALTER TABLE assignments ADD COLUMN archived_at timestamptz")
    _x("ALTER TABLE assignments ADD COLUMN max_files integer NOT NULL DEFAULT 5")
    _x("ALTER TABLE assignments ADD COLUMN max_file_mb integer NOT NULL DEFAULT 25")
    _x("ALTER TABLE assignments ADD COLUMN allowed_extensions text[]")
    _x(
        "ALTER TABLE assignments ADD CONSTRAINT ck_assignments_max_files "
        "CHECK (max_files BETWEEN 1 AND 10)"
    )
    _x(
        "ALTER TABLE assignments ADD CONSTRAINT ck_assignments_max_file_mb "
        "CHECK (max_file_mb BETWEEN 1 AND 200)"
    )
    _x(
        "ALTER TABLE assignments ADD CONSTRAINT ck_assignments_scheduled "
        "CHECK (status <> 'scheduled' OR publish_at IS NOT NULL)"
    )

    _x("ALTER TABLE assignment_submissions ADD COLUMN client_token text")
    _x(
        "CREATE UNIQUE INDEX uq_assignment_submissions_client_token ON assignment_submissions "
        "(tenant_id, assignment_id, student_id, client_token) WHERE client_token IS NOT NULL"
    )

    _x(
        """
        CREATE TABLE assignment_rubric_criteria (
          id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
          tenant_id uuid NOT NULL REFERENCES tenants (id),
          assignment_id uuid NOT NULL,
          title text NOT NULL,
          description text,
          max_marks numeric(7,2) NOT NULL,
          position integer NOT NULL DEFAULT 1,
          created_at timestamptz NOT NULL DEFAULT now(),
          CONSTRAINT uq_assignment_rubric_criteria_tenant_id_id UNIQUE (tenant_id, id),
          CONSTRAINT ck_assignment_rubric_criteria_marks CHECK (max_marks > 0),
          CONSTRAINT fk_assignment_rubric_criteria_assignment FOREIGN KEY (tenant_id, assignment_id)
            REFERENCES assignments (tenant_id, id) ON DELETE CASCADE
        )
        """
    )
    _x(
        "CREATE INDEX idx_assignment_rubric_criteria_assignment "
        "ON assignment_rubric_criteria (tenant_id, assignment_id, position)"
    )
    _secure("assignment_rubric_criteria", "SELECT, INSERT, DELETE")

    _x(
        """
        CREATE TABLE assignment_evaluations (
          id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
          tenant_id uuid NOT NULL REFERENCES tenants (id),
          submission_id uuid NOT NULL,
          revision integer NOT NULL,
          marks numeric(7,2),
          feedback text,
          scores jsonb NOT NULL DEFAULT '[]'::jsonb,
          released boolean NOT NULL DEFAULT false,
          reason text,
          evaluated_by uuid,
          created_at timestamptz NOT NULL DEFAULT now(),
          CONSTRAINT uq_assignment_evaluations_tenant_id_id UNIQUE (tenant_id, id),
          CONSTRAINT uq_assignment_evaluations_revision UNIQUE (tenant_id, submission_id, revision),
          CONSTRAINT ck_assignment_evaluations_marks CHECK (marks IS NULL OR marks >= 0),
          CONSTRAINT fk_assignment_evaluations_submission FOREIGN KEY (tenant_id, submission_id)
            REFERENCES assignment_submissions (tenant_id, id) ON DELETE CASCADE
        )
        """
    )
    _secure("assignment_evaluations", "SELECT, INSERT")

    _x(
        """
        CREATE TABLE assignment_events (
          id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
          tenant_id uuid NOT NULL REFERENCES tenants (id),
          assignment_id uuid NOT NULL,
          event text NOT NULL,
          from_status text,
          to_status text,
          details jsonb NOT NULL DEFAULT '{}'::jsonb,
          actor_user_id uuid,
          created_at timestamptz NOT NULL DEFAULT now(),
          CONSTRAINT uq_assignment_events_tenant_id_id UNIQUE (tenant_id, id),
          CONSTRAINT fk_assignment_events_assignment FOREIGN KEY (tenant_id, assignment_id)
            REFERENCES assignments (tenant_id, id) ON DELETE CASCADE
        )
        """
    )
    _x(
        "CREATE INDEX idx_assignment_events_assignment "
        "ON assignment_events (tenant_id, assignment_id, created_at)"
    )
    _secure("assignment_events", "SELECT, INSERT")

    _x(
        """
        CREATE TABLE assignment_notification_log (
          tenant_id uuid NOT NULL REFERENCES tenants (id),
          dedupe_key text NOT NULL,
          created_at timestamptz NOT NULL DEFAULT now(),
          PRIMARY KEY (tenant_id, dedupe_key)
        )
        """
    )
    _secure("assignment_notification_log", "SELECT, INSERT, DELETE")


def downgrade() -> None:
    _x("DROP TABLE IF EXISTS assignment_notification_log")
    _x("DROP TABLE IF EXISTS assignment_events")
    _x("DROP TABLE IF EXISTS assignment_evaluations")
    _x("DROP TABLE IF EXISTS assignment_rubric_criteria")
    _x("DROP INDEX IF EXISTS uq_assignment_submissions_client_token")
    _x("ALTER TABLE assignment_submissions DROP COLUMN IF EXISTS client_token")
    _x("UPDATE assignments SET status = 'draft' WHERE status IN ('scheduled', 'archived')")
    _x("UPDATE assignments SET status = 'published' WHERE status = 'closed'")
    for constraint in ("ck_assignments_scheduled", "ck_assignments_max_file_mb", "ck_assignments_max_files"):
        _x(f"ALTER TABLE assignments DROP CONSTRAINT IF EXISTS {constraint}")
    for column in ("allowed_extensions", "max_file_mb", "max_files", "archived_at", "closed_at", "publish_at"):
        _x(f"ALTER TABLE assignments DROP COLUMN IF EXISTS {column}")
    _x("ALTER TABLE assignments DROP CONSTRAINT ck_assignments_status")
    _x(
        "ALTER TABLE assignments ADD CONSTRAINT ck_assignments_status "
        "CHECK (status IN ('draft', 'published'))"
    )

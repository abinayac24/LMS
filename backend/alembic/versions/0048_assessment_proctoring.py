"""Assessments, Phase 4: browser-only proctoring.

Revision ID: 0048
Revises: 0047

* ``assessment_attempts`` gains ``violation_count`` (server-counted), ``last_seen_at`` (heartbeat, to log
  connection gaps) and ``active_session`` (the browser tab that currently owns the attempt).
* ``proctor_events``: the append-only timeline of an attempt. The runtime role can only SELECT and
  INSERT (no UPDATE / DELETE grant), so a log row can never be edited or removed through the app.
  ``counted`` says whether the server counted the event as a violation (the server decides, from the
  assessment's proctoring settings, never the browser).

Existing data is untouched. Forced RLS, composite tenant FK, explicit grants.
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0048"
down_revision: str | None = "0047"
branch_labels: None = None
depends_on: None = None


def _x(sql: str) -> None:
    op.execute(sa.text(sql))


def upgrade() -> None:
    _x("ALTER TABLE assessment_attempts ADD COLUMN violation_count integer NOT NULL DEFAULT 0")
    _x("ALTER TABLE assessment_attempts ADD COLUMN last_seen_at timestamptz")
    _x("ALTER TABLE assessment_attempts ADD COLUMN active_session text")
    _x(
        "ALTER TABLE assessment_attempts ADD CONSTRAINT ck_assessment_attempts_violations "
        "CHECK (violation_count >= 0)"
    )
    _x(
        """
        CREATE TABLE proctor_events (
          id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
          tenant_id uuid NOT NULL REFERENCES tenants (id),
          attempt_id uuid NOT NULL,
          kind text NOT NULL,
          counted boolean NOT NULL DEFAULT false,
          violation_no integer,
          client_at timestamptz,
          created_at timestamptz NOT NULL DEFAULT now(),
          detail jsonb NOT NULL DEFAULT '{}'::jsonb,
          CONSTRAINT uq_proctor_events_tenant_id_id UNIQUE (tenant_id, id),
          CONSTRAINT fk_proctor_events_attempt FOREIGN KEY (tenant_id, attempt_id)
            REFERENCES assessment_attempts (tenant_id, id)
        )
        """
    )
    _x("CREATE INDEX idx_proctor_events_attempt ON proctor_events (tenant_id, attempt_id, created_at)")
    _x("ALTER TABLE proctor_events ENABLE ROW LEVEL SECURITY")
    _x("ALTER TABLE proctor_events FORCE ROW LEVEL SECURITY")
    _x(
        "CREATE POLICY tenant_isolation ON proctor_events "
        "USING (tenant_id = app_tenant_id()) WITH CHECK (tenant_id = app_tenant_id())"
    )
    _x("REVOKE ALL ON proctor_events FROM lms_app")
    _x("GRANT SELECT, INSERT ON proctor_events TO lms_app")


def downgrade() -> None:
    _x("DROP TABLE IF EXISTS proctor_events")
    _x("ALTER TABLE assessment_attempts DROP CONSTRAINT IF EXISTS ck_assessment_attempts_violations")
    for col in ("active_session", "last_seen_at", "violation_count"):
        _x(f"ALTER TABLE assessment_attempts DROP COLUMN IF EXISTS {col}")

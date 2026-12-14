"""Plan requests and reminders (Phase 5).

Revision ID: p0010
Revises: p0009

* `plans.visible_to_institutions`: whether institution admins may see (and ask for) the plan. The
  legacy plan is hidden.
* `plan_requests`: an institution admin's request to renew, upgrade or downgrade. The super admin
  approves (which applies the plan with the existing renewal / plan-change logic) or rejects it.
* `plan_reminders`: which expiry reminder was already e-mailed for which term, so each is sent once
  even when the worker restarts.
"""

import sqlalchemy as sa
from alembic import op

revision: str = "p0010"
down_revision: str | None = "p0009"
branch_labels: None = None
depends_on: None = None


def upgrade() -> None:
    bind = op.get_bind()
    bind.execute(
        sa.text(
            "ALTER TABLE platform.plans"
            " ADD COLUMN visible_to_institutions boolean NOT NULL DEFAULT true"
        )
    )
    # The migrator has no RLS policy on `plans`, so FORCE is lifted for this one seed statement.
    bind.execute(sa.text("ALTER TABLE platform.plans NO FORCE ROW LEVEL SECURITY"))
    bind.execute(
        sa.text(
            "UPDATE platform.plans SET visible_to_institutions = false"
            " WHERE code = 'enterprise_legacy'"
        )
    )
    bind.execute(sa.text("ALTER TABLE platform.plans FORCE ROW LEVEL SECURITY"))
    bind.execute(
        sa.text(
            """
            CREATE TABLE platform.plan_requests (
                id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
                organization_id uuid NOT NULL REFERENCES public.tenants (id) ON DELETE RESTRICT,
                kind text NOT NULL,
                plan_id uuid NOT NULL REFERENCES platform.plans (id) ON DELETE RESTRICT,
                current_plan_id uuid REFERENCES platform.plans (id) ON DELETE RESTRICT,
                note text,
                status text NOT NULL DEFAULT 'pending',
                requested_by_name text NOT NULL,
                requested_by_email text NOT NULL,
                requested_at timestamptz NOT NULL DEFAULT now(),
                decided_by uuid REFERENCES platform.users (id),
                decided_at timestamptz,
                decision_reason text,
                CONSTRAINT ck_plan_requests_kind CHECK (kind IN ('renew', 'change')),
                CONSTRAINT ck_plan_requests_status
                    CHECK (status IN ('pending', 'approved', 'rejected', 'cancelled')),
                CONSTRAINT ck_plan_requests_note CHECK (note IS NULL OR char_length(note) <= 1000),
                CONSTRAINT ck_plan_requests_reason
                    CHECK (decision_reason IS NULL OR char_length(decision_reason) <= 500)
            )
            """
        )
    )
    # One open request per institution: asking again means cancelling the first.
    bind.execute(
        sa.text(
            "CREATE UNIQUE INDEX ux_plan_requests_open ON platform.plan_requests (organization_id)"
            " WHERE status = 'pending'"
        )
    )
    bind.execute(
        sa.text(
            "CREATE INDEX ix_plan_requests_status ON platform.plan_requests (status, requested_at)"
        )
    )
    bind.execute(
        sa.text(
            """
            CREATE TABLE platform.plan_reminders (
                organization_id uuid NOT NULL REFERENCES public.tenants (id) ON DELETE CASCADE,
                term_end timestamptz NOT NULL,
                stage text NOT NULL,
                sent_at timestamptz NOT NULL DEFAULT now(),
                PRIMARY KEY (organization_id, term_end, stage)
            )
            """
        )
    )
    for table in ("plan_requests", "plan_reminders"):
        bind.execute(sa.text(f"ALTER TABLE platform.{table} ENABLE ROW LEVEL SECURITY"))
        bind.execute(sa.text(f"ALTER TABLE platform.{table} FORCE ROW LEVEL SECURITY"))
        bind.execute(
            sa.text(
                f"CREATE POLICY {table}_platform_all ON platform.{table}"
                " TO agnohire_platform USING (true) WITH CHECK (true)"
            )
        )
    bind.execute(
        sa.text("GRANT SELECT, INSERT, UPDATE ON platform.plan_requests TO agnohire_platform")
    )
    bind.execute(sa.text("GRANT SELECT, INSERT ON platform.plan_reminders TO agnohire_platform"))


def downgrade() -> None:
    bind = op.get_bind()
    bind.execute(sa.text("DROP TABLE platform.plan_reminders"))
    bind.execute(sa.text("DROP TABLE platform.plan_requests"))
    bind.execute(sa.text("ALTER TABLE platform.plans DROP COLUMN visible_to_institutions"))

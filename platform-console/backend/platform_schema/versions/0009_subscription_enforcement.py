"""Per-institution enforcement switch (Phase 4).

Revision ID: p0009
Revises: p0008

`subscriptions.enforcement_mode` is `report_only` (the LMS only records what the plan would block)
or
`enforce` (the LMS refuses it). Every existing and new subscription starts as `report_only`, so
nothing is blocked until the Super Admin turns enforcement on for that institution.
"""

import sqlalchemy as sa
from alembic import op

revision: str = "p0009"
down_revision: str | None = "p0008"
branch_labels: None = None
depends_on: None = None


def upgrade() -> None:
    op.get_bind().execute(
        sa.text(
            "ALTER TABLE platform.subscriptions"
            " ADD COLUMN enforcement_mode text NOT NULL DEFAULT 'report_only',"
            " ADD CONSTRAINT ck_subscriptions_enforcement"
            " CHECK (enforcement_mode IN ('report_only', 'enforce'))"
        )
    )


def downgrade() -> None:
    op.get_bind().execute(
        sa.text(
            "ALTER TABLE platform.subscriptions DROP CONSTRAINT ck_subscriptions_enforcement,"
            " DROP COLUMN enforcement_mode"
        )
    )

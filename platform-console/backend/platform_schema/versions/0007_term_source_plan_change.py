"""Allow `plan_change` as a subscription-term source (Phase 2).

Revision ID: p0007
Revises: p0006

Moving an institution to another plan starts a new term on that plan; the ledger records it with its
own source so it can be told apart from a purchase (`initial`) or a renewal.
"""

import sqlalchemy as sa
from alembic import op

revision: str = "p0007"
down_revision: str | None = "p0006"
branch_labels: None = None
depends_on: None = None

_OLD = "('initial', 'renewal', 'extension', 'legacy')"
_NEW = "('initial', 'renewal', 'extension', 'legacy', 'plan_change')"


def _set(values: str) -> None:
    bind = op.get_bind()
    bind.execute(
        sa.text(
            "ALTER TABLE platform.subscription_terms DROP CONSTRAINT ck_subscription_terms_source"
        )
    )
    bind.execute(
        sa.text(
            "ALTER TABLE platform.subscription_terms ADD CONSTRAINT ck_subscription_terms_source"
            f" CHECK (source IN {values})"
        )
    )


def upgrade() -> None:
    _set(_NEW)


def downgrade() -> None:
    bind = op.get_bind()
    bind.execute(sa.text("DELETE FROM platform.subscription_terms WHERE source = 'plan_change'"))
    _set(_OLD)

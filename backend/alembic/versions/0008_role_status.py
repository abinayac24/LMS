"""roles.status: custom roles can be deactivated without deleting them or their assignments.

Additive. Every existing role becomes ``active`` (nothing changes for any user). The authorization
engine ignores the permissions of an inactive role while keeping the user-role assignments, so
re-activating the role restores access exactly as it was. System roles can never be inactive.
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0008"
down_revision: str | None = "0007"
branch_labels: None = None
depends_on: None = None


def _x(sql: str) -> None:
    op.execute(sa.text(sql))


def upgrade() -> None:
    _x("ALTER TABLE roles ADD COLUMN status text NOT NULL DEFAULT 'active'")
    _x("ALTER TABLE roles ADD CONSTRAINT ck_roles_status CHECK (status IN ('active', 'inactive'))")
    _x(
        "ALTER TABLE roles ADD CONSTRAINT ck_roles_system_active "
        "CHECK (NOT is_system OR status = 'active')"
    )


def downgrade() -> None:
    _x("ALTER TABLE roles DROP CONSTRAINT IF EXISTS ck_roles_system_active")
    _x("ALTER TABLE roles DROP CONSTRAINT IF EXISTS ck_roles_status")
    _x("ALTER TABLE roles DROP COLUMN IF EXISTS status")

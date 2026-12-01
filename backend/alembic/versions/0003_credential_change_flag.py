"""Force a password change after an administrator creates or resets an account.

Revision ID: 0003
Revises: 0002
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: None = None
depends_on: None = None


def upgrade() -> None:
    # Existing accounts keep working unchanged (default false). lms_app already has
    # table-level UPDATE on user_credentials, so no grant changes are needed.
    op.execute(
        sa.text(
            "ALTER TABLE user_credentials "
            "ADD COLUMN must_change_password boolean NOT NULL DEFAULT false"
        )
    )
    op.execute(sa.text("ALTER TABLE sessions DROP CONSTRAINT ck_sessions_revoked_reason"))
    op.execute(
        sa.text(
            "ALTER TABLE sessions ADD CONSTRAINT ck_sessions_revoked_reason CHECK ("
            "revoked_at IS NULL OR revoked_reason IN "
            "('rotated', 'logout', 'reuse_detected', 'admin', 'expired', "
            "'password_changed'))"
        )
    )


def downgrade() -> None:
    op.execute(
        sa.text(
            "UPDATE sessions SET revoked_reason = 'admin' WHERE revoked_reason = 'password_changed'"
        )
    )
    op.execute(sa.text("ALTER TABLE sessions DROP CONSTRAINT ck_sessions_revoked_reason"))
    op.execute(
        sa.text(
            "ALTER TABLE sessions ADD CONSTRAINT ck_sessions_revoked_reason CHECK ("
            "revoked_at IS NULL OR revoked_reason IN "
            "('rotated', 'logout', 'reuse_detected', 'admin', 'expired'))"
        )
    )
    op.execute(sa.text("ALTER TABLE user_credentials DROP COLUMN must_change_password"))

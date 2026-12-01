"""platform_settings: platform-wide configuration edited in the app (outgoing email / SMTP).

Additive only. One table, same gate as the other platform tables: ENABLE + FORCE RLS with a policy on
``app_is_platform()``, so tenant requests can never read it (the SMTP password inside is encrypted
as well). Nothing existing is altered.
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0006"
down_revision: str | None = "0005"
branch_labels: None = None
depends_on: None = None


def _x(sql: str) -> None:
    op.execute(sa.text(sql))


def upgrade() -> None:
    _x(
        """
        CREATE TABLE platform_settings (
          key text PRIMARY KEY,
          value jsonb NOT NULL DEFAULT '{}'::jsonb,
          updated_at timestamptz NOT NULL DEFAULT now(),
          updated_by uuid REFERENCES platform_admins (id)
        )
        """
    )
    _x("ALTER TABLE platform_settings ENABLE ROW LEVEL SECURITY")
    _x("ALTER TABLE platform_settings FORCE ROW LEVEL SECURITY")
    _x(
        "CREATE POLICY platform_only ON platform_settings "
        "USING (app_is_platform()) WITH CHECK (app_is_platform())"
    )
    _x("REVOKE ALL ON platform_settings FROM lms_app")
    _x("GRANT SELECT, INSERT, UPDATE ON platform_settings TO lms_app")


def downgrade() -> None:
    _x("DROP TABLE IF EXISTS platform_settings")

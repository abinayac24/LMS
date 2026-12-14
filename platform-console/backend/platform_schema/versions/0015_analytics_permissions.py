"""Usage & Analytics permissions.

Revision ID: p0015
Revises: p0014

Adds `analytics.view` (see the Usage & Analytics screens) and `analytics.export` (CSV / print
report). Owner gets both, auditor gets view. NOT applied automatically: back up and review first.
"""

import sqlalchemy as sa
from alembic import op

revision: str = "p0015"
down_revision: str | None = "p0014"
branch_labels: None = None
depends_on: None = None

CODES = [
    ("analytics.view", "View platform and per-organization usage analytics"),
    ("analytics.export", "Export usage analytics (CSV / report)"),
]
GRANTS = {
    "platform_owner": ["analytics.view", "analytics.export"],
    "platform_auditor": ["analytics.view"],
}


def upgrade() -> None:
    bind = op.get_bind()
    bind.execute(
        sa.text(
            "ALTER TABLE platform.roles NO FORCE ROW LEVEL SECURITY;"
            " ALTER TABLE platform.role_permissions NO FORCE ROW LEVEL SECURITY"
        )
    )
    for code, description in CODES:
        bind.execute(
            sa.text(
                "INSERT INTO platform.permissions (code, description) VALUES (:c, :d)"
                " ON CONFLICT DO NOTHING"
            ),
            {"c": code, "d": description},
        )
    for role_code, codes in GRANTS.items():
        for code in codes:
            bind.execute(
                sa.text(
                    "INSERT INTO platform.role_permissions (role_id, permission_id)"
                    " SELECT r.id, p.id FROM platform.roles r, platform.permissions p"
                    " WHERE r.code = :role AND r.scope = 'platform' AND p.code = :perm"
                    " ON CONFLICT DO NOTHING"
                ),
                {"role": role_code, "perm": code},
            )
    bind.execute(
        sa.text(
            "ALTER TABLE platform.roles FORCE ROW LEVEL SECURITY;"
            " ALTER TABLE platform.role_permissions FORCE ROW LEVEL SECURITY"
        )
    )


def downgrade() -> None:
    bind = op.get_bind()
    bind.execute(
        sa.text(
            "ALTER TABLE platform.roles NO FORCE ROW LEVEL SECURITY;"
            " ALTER TABLE platform.role_permissions NO FORCE ROW LEVEL SECURITY"
        )
    )
    codes = [c for c, _ in CODES]
    bind.execute(
        sa.text(
            "DELETE FROM platform.role_permissions WHERE permission_id IN"
            " (SELECT id FROM platform.permissions WHERE code = ANY(:codes))"
        ),
        {"codes": codes},
    )
    bind.execute(
        sa.text("DELETE FROM platform.permissions WHERE code = ANY(:codes)"), {"codes": codes}
    )
    bind.execute(
        sa.text(
            "ALTER TABLE platform.roles FORCE ROW LEVEL SECURITY;"
            " ALTER TABLE platform.role_permissions FORCE ROW LEVEL SECURITY"
        )
    )

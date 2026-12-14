"""Permission codes for the Plans module (Phase 1).

Revision ID: p0006
Revises: p0005

Adds four codes to the catalogue and grants them to the existing built-in roles only:

* Platform Owner: all four (view, create, update, delete).
* Platform Auditor: `plan.view` (read-only).
* Platform Security Admin: none.

No new built-in role is created: operators build their own roles from these codes in the Roles
screen (custom roles can hold any combination).
"""

import sqlalchemy as sa
from alembic import op

revision: str = "p0006"
down_revision: str | None = "p0005"
branch_labels: None = None
depends_on: None = None

CODES = [
    ("plan.view", "View plans and the feature catalogue"),
    ("plan.create", "Create a plan"),
    ("plan.update", "Edit a plan (name, price, features, limits) and apply it to subscribers"),
    ("plan.delete", "Delete or archive a plan"),
]
GRANTS = {
    "platform_owner": ["plan.view", "plan.create", "plan.update", "plan.delete"],
    "platform_auditor": ["plan.view"],
}


def upgrade() -> None:
    bind = op.get_bind()
    # The migrator is bound by FORCE RLS on these two tables and has no policy: relax for this
    # transaction only and force again before it ends (same pattern as p0001).
    bind.execute(
        sa.text(
            "ALTER TABLE platform.roles NO FORCE ROW LEVEL SECURITY;"
            " ALTER TABLE platform.role_permissions NO FORCE ROW LEVEL SECURITY"
        )
    )
    for code, description in CODES:
        bind.execute(
            sa.text(
                "INSERT INTO platform.permissions (code, description) VALUES (:c, :d) "
                "ON CONFLICT DO NOTHING"
            ),
            {"c": code, "d": description},
        )
    for role_code, codes in GRANTS.items():
        for code in codes:
            bind.execute(
                sa.text(
                    "INSERT INTO platform.role_permissions (role_id, permission_id) "
                    "SELECT r.id, p.id FROM platform.roles r, platform.permissions p "
                    "WHERE r.code = :role AND r.scope = 'platform' AND p.code = :perm "
                    "ON CONFLICT DO NOTHING"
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
            "DELETE FROM platform.role_permissions WHERE permission_id IN "
            "(SELECT id FROM platform.permissions WHERE code = ANY(:codes))"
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

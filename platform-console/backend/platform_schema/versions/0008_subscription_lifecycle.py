"""Subscription lifecycle (Phase 3): platform default grace, stored state, permissions.

Revision ID: p0008
Revises: p0007

* `platform_settings`: key/value numbers the Super Admin edits (today only `default_grace_seconds`,
  seeded to 7 days). A subscription's own `grace_seconds` overrides it.
* `subscriptions.lifecycle_state` / `state_changed_at`: the state the background sweep last saw
  (active | grace | restricted). The state itself is DERIVED from the clock (see
  `app/platform_admin/lifecycle.py`); the stored copy exists so a change is noticed once, audited
  and later used to trigger reminders.
* A renewal that restarts from now is recorded as a `renewal` row whose term_start is now.
* Permissions `subscription.view` and `subscription.manage` for the existing built-in roles
  (Platform Owner: both, Platform Auditor: view). No role is created.
"""

import sqlalchemy as sa
from alembic import op

revision: str = "p0008"
down_revision: str | None = "p0007"
branch_labels: None = None
depends_on: None = None

DEFAULT_GRACE_SECONDS = 7 * 24 * 3600
CODES = [
    ("subscription.view", "View an institution's subscription state and history"),
    (
        "subscription.manage",
        "Renew, extend, set grace for, suspend, cancel or reactivate a subscription",
    ),
]
GRANTS = {
    "platform_owner": ["subscription.view", "subscription.manage"],
    "platform_auditor": ["subscription.view"],
}


def _roles_force(on: bool) -> None:
    word = "FORCE" if on else "NO FORCE"
    op.get_bind().execute(
        sa.text(
            f"ALTER TABLE platform.roles {word} ROW LEVEL SECURITY;"
            f" ALTER TABLE platform.role_permissions {word} ROW LEVEL SECURITY"
        )
    )


def upgrade() -> None:
    bind = op.get_bind()
    bind.execute(
        sa.text(
            """
            CREATE TABLE platform.platform_settings (
                key text PRIMARY KEY,
                value_bigint bigint NOT NULL,
                updated_by uuid REFERENCES platform.users (id),
                updated_at timestamptz NOT NULL DEFAULT now(),
                CONSTRAINT ck_platform_settings_key CHECK (key ~ '^[a-z][a-z0-9_]{1,60}$'),
                CONSTRAINT ck_platform_settings_value CHECK (value_bigint >= 0)
            )
            """
        )
    )
    bind.execute(
        sa.text(
            "INSERT INTO platform.platform_settings (key, value_bigint)"
            " VALUES ('default_grace_seconds', :v)"
        ),
        {"v": DEFAULT_GRACE_SECONDS},
    )
    bind.execute(sa.text("ALTER TABLE platform.platform_settings ENABLE ROW LEVEL SECURITY"))
    bind.execute(sa.text("ALTER TABLE platform.platform_settings FORCE ROW LEVEL SECURITY"))
    bind.execute(
        sa.text(
            "CREATE POLICY platform_settings_platform_all ON platform.platform_settings"
            " TO agnohire_platform USING (true) WITH CHECK (true)"
        )
    )
    bind.execute(
        sa.text("GRANT SELECT, INSERT, UPDATE ON platform.platform_settings TO agnohire_platform")
    )

    bind.execute(
        sa.text(
            "ALTER TABLE platform.subscriptions"
            " ADD COLUMN lifecycle_state text NOT NULL DEFAULT 'active',"
            " ADD COLUMN state_changed_at timestamptz NOT NULL DEFAULT now(),"
            " ADD CONSTRAINT ck_subscriptions_lifecycle"
            " CHECK (lifecycle_state IN ('active', 'grace', 'restricted'))"
        )
    )

    _roles_force(False)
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
    _roles_force(True)


def downgrade() -> None:
    bind = op.get_bind()
    _roles_force(False)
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
    _roles_force(True)
    bind.execute(
        sa.text(
            "ALTER TABLE platform.subscriptions DROP CONSTRAINT ck_subscriptions_lifecycle,"
            " DROP COLUMN state_changed_at, DROP COLUMN lifecycle_state"
        )
    )
    bind.execute(sa.text("DROP TABLE platform.platform_settings"))

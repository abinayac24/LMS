# ruff: noqa: E501  (long SQL strings)
"""License Management: a stable License Key per organization, overrides and an audit ledger.

Revision ID: p0013
Revises: p0012

* `licenses`: ONE row per organization that has (or had) a plan. Created only when the organization
  gets its FIRST plan (never for an organization without one). The row, and so the key, survives
  every upgrade, downgrade and renewal: plan, limits, features and term stay in `subscriptions` /
  `plans`. `status` is the Super Admin's own switch (active / suspended); expiry and grace remain
  derived from the subscription.
* `license_overrides`: a per-license change to ONE limit or ONE module without touching the plan.
  Rows are never edited: an override is revoked (soft) and a new one added.
* `license_events`: append-only history (no UPDATE / DELETE grant, like `payments`).
* `license_key_history`: keys retired by a regeneration.

Platform-only: ENABLE + FORCE RLS, readable and writable by `agnohire_platform` alone.
"""

import sqlalchemy as sa
from alembic import op

revision: str = "p0013"
down_revision: str | None = "p0012"
branch_labels: None = None
depends_on: None = None

CODES = [
    ("license.view", "View licenses, usage and license history"),
    ("license.manage", "Suspend, reactivate, regenerate, override and bind a license"),
    ("license.export", "Export a signed license file"),
]
GRANTS = {
    "platform_owner": ["license.view", "license.manage", "license.export"],
    "platform_auditor": ["license.view"],
}

_TABLES = ("licenses", "license_overrides", "license_events", "license_key_history")


def upgrade() -> None:
    bind = op.get_bind()

    def run(sql: str) -> None:
        bind.execute(sa.text(sql))

    run(
        """
        CREATE TABLE platform.licenses (
            organization_id uuid PRIMARY KEY REFERENCES public.tenants (id) ON DELETE RESTRICT,
            license_key text NOT NULL,
            status text NOT NULL DEFAULT 'active',
            key_version integer NOT NULL DEFAULT 1,
            domain_binding text,
            issued_reason text NOT NULL,
            issued_by uuid REFERENCES platform.users (id),
            issued_at timestamptz NOT NULL DEFAULT now(),
            suspended_at timestamptz,
            suspended_by uuid REFERENCES platform.users (id),
            suspend_reason text,
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            version integer NOT NULL DEFAULT 1,
            CONSTRAINT ck_licenses_status CHECK (status IN ('active', 'suspended')),
            CONSTRAINT ck_licenses_key CHECK (license_key ~ '^AGNO-[A-Z0-9]{2,6}-[A-Z0-9]{4}-[A-Z0-9]{4}$'),
            CONSTRAINT ck_licenses_reason CHECK (issued_reason IN
                ('org_created_with_plan', 'first_plan_assigned', 'backfill')),
            CONSTRAINT ck_licenses_suspension CHECK (
                (status = 'suspended') = (suspended_at IS NOT NULL))
        )
        """
    )
    run("CREATE UNIQUE INDEX ux_licenses_key ON platform.licenses (license_key)")
    run(
        "CREATE UNIQUE INDEX ux_licenses_domain ON platform.licenses (lower(domain_binding))"
        " WHERE domain_binding IS NOT NULL"
    )
    run(
        "CREATE TRIGGER trg_licenses_touch BEFORE UPDATE ON platform.licenses"
        " FOR EACH ROW EXECUTE FUNCTION platform.touch_row()"
    )
    run(
        """
        CREATE TABLE platform.license_overrides (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            organization_id uuid NOT NULL REFERENCES platform.licenses (organization_id) ON DELETE RESTRICT,
            kind text NOT NULL,
            key text NOT NULL,
            mode text NOT NULL,
            value bigint,
            reason text NOT NULL,
            expires_at timestamptz,
            created_by uuid REFERENCES platform.users (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            revoked_at timestamptz,
            revoked_by uuid REFERENCES platform.users (id),
            CONSTRAINT ck_license_overrides_kind CHECK (kind IN ('limit', 'feature')),
            CONSTRAINT ck_license_overrides_mode CHECK (mode IN ('add', 'set', 'unlimited', 'enable')),
            CONSTRAINT ck_license_overrides_shape CHECK (
                (kind = 'limit' AND mode IN ('add', 'set', 'unlimited'))
                OR (kind = 'feature' AND mode = 'enable')),
            CONSTRAINT ck_license_overrides_value CHECK (
                (mode IN ('add', 'set') AND value IS NOT NULL AND value >= 0)
                OR (mode IN ('unlimited', 'enable') AND value IS NULL)),
            CONSTRAINT ck_license_overrides_reason CHECK (btrim(reason) <> '')
        )
        """
    )
    # One live override per (license, kind, key): replace by revoking first.
    run(
        "CREATE UNIQUE INDEX ux_license_overrides_live ON platform.license_overrides"
        " (organization_id, kind, key) WHERE revoked_at IS NULL"
    )
    run(
        """
        CREATE TABLE platform.license_events (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            organization_id uuid NOT NULL REFERENCES platform.licenses (organization_id) ON DELETE RESTRICT,
            event_type text NOT NULL,
            actor_user_id uuid REFERENCES platform.users (id),
            from_plan_code text,
            to_plan_code text,
            before_values jsonb,
            after_values jsonb,
            reason text,
            created_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT ck_license_events_type CHECK (event_type IN (
                'created', 'upgraded', 'downgraded', 'plan_changed', 'renewed', 'extended',
                'grace_changed', 'override_added', 'override_revoked', 'suspended', 'reactivated',
                'key_regenerated', 'domain_bound', 'exported', 'expiry_warning', 'grace_entered',
                'restricted', 'restored'))
        )
        """
    )
    run(
        "CREATE INDEX ix_license_events_org ON platform.license_events (organization_id, created_at DESC)"
    )
    run(
        """
        CREATE TABLE platform.license_key_history (
            license_key text PRIMARY KEY,
            organization_id uuid NOT NULL REFERENCES platform.licenses (organization_id) ON DELETE RESTRICT,
            key_version integer NOT NULL,
            retired_at timestamptz NOT NULL DEFAULT now(),
            retired_by uuid REFERENCES platform.users (id)
        )
        """
    )

    for table in _TABLES:
        run(f"ALTER TABLE platform.{table} ENABLE ROW LEVEL SECURITY")
        run(f"ALTER TABLE platform.{table} FORCE ROW LEVEL SECURITY")
        run(
            f"CREATE POLICY {table}_platform_all ON platform.{table}"
            " TO agnohire_platform USING (true) WITH CHECK (true)"
        )
    run("GRANT SELECT, INSERT, UPDATE ON platform.licenses TO agnohire_platform")
    run("GRANT SELECT, INSERT, UPDATE ON platform.license_overrides TO agnohire_platform")
    run("GRANT SELECT, INSERT ON platform.license_events TO agnohire_platform")
    run("GRANT SELECT, INSERT ON platform.license_key_history TO agnohire_platform")

    # Permission codes (same pattern as p0006).
    run(
        "ALTER TABLE platform.roles NO FORCE ROW LEVEL SECURITY;"
        " ALTER TABLE platform.role_permissions NO FORCE ROW LEVEL SECURITY"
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
    run(
        "ALTER TABLE platform.roles FORCE ROW LEVEL SECURITY;"
        " ALTER TABLE platform.role_permissions FORCE ROW LEVEL SECURITY"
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
    for table in reversed(_TABLES):
        op.execute(sa.text(f"DROP TABLE IF EXISTS platform.{table} CASCADE"))

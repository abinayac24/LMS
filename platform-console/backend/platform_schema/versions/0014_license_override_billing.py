# ruff: noqa: E501  (long SQL strings)
"""License override billing, phase 1: lifecycle status, stacking adds, expiry bookkeeping (p0014).

* `license_overrides.status`: `awaiting_payment` | `active` | `revoked` | `expired`. Rows that were
  revoked or past their end date are back-filled. `revoked_at` is set exactly when a row has ENDED
  (revoked or expired), so every older reader of `revoked_at IS NULL` still means "not ended".
* `invoice_id`, `activation_mode`, `revoke_reason`: filled by the paid-override flow (later phases);
  an override without an invoice behaves exactly as before.
* Several `add` overrides for one limit may now be live together (they stack). `set`, `unlimited` and
  `enable` stay one live row per (license, kind, key).
* One invoice can belong to at most one override.
* `license_events` learns the new event types.
"""

import sqlalchemy as sa
from alembic import op

revision: str = "p0014"
down_revision: str | None = "p0013"
branch_labels: None = None
depends_on: None = None

OLD_EVENTS = (
    "'created', 'upgraded', 'downgraded', 'plan_changed', 'renewed', 'extended',"
    " 'grace_changed', 'override_added', 'override_revoked', 'suspended', 'reactivated',"
    " 'key_regenerated', 'domain_bound', 'exported', 'expiry_warning', 'grace_entered',"
    " 'restricted', 'restored'"
)
NEW_EVENTS = OLD_EVENTS + (
    ", 'override_billed', 'override_activated', 'override_held', 'override_revoked_unpaid', 'override_expired'"
)


def upgrade() -> None:
    bind = op.get_bind()

    def run(sql: str) -> None:
        bind.execute(sa.text(sql))

    run(
        "ALTER TABLE platform.license_overrides"
        " ADD COLUMN status text NOT NULL DEFAULT 'active',"
        " ADD COLUMN invoice_id uuid REFERENCES platform.invoices (id) ON DELETE RESTRICT,"
        " ADD COLUMN activation_mode text,"
        " ADD COLUMN revoke_reason text"
    )
    # Back-fill from what the rows already say.
    run(
        "UPDATE platform.license_overrides SET status = 'expired', revoked_at = expires_at,"
        " revoke_reason = 'expired'"
        " WHERE revoked_at IS NULL AND expires_at IS NOT NULL AND expires_at <= now()"
    )
    run(
        "UPDATE platform.license_overrides SET status = 'revoked' WHERE revoked_at IS NOT NULL AND status = 'active'"
    )

    run(
        "ALTER TABLE platform.license_overrides"
        " ADD CONSTRAINT ck_license_overrides_status"
        " CHECK (status IN ('awaiting_payment', 'active', 'revoked', 'expired')),"
        " ADD CONSTRAINT ck_license_overrides_activation_mode"
        " CHECK (activation_mode IS NULL OR activation_mode IN ('hold_until_paid', 'immediate')),"
        " ADD CONSTRAINT ck_license_overrides_revoke_reason"
        " CHECK (revoke_reason IS NULL OR revoke_reason IN ('replaced', 'manual', 'expired',"
        " 'unpaid_overdue', 'invoice_void', 'payment_reversed')),"
        " ADD CONSTRAINT ck_license_overrides_ended"
        " CHECK ((status IN ('revoked', 'expired')) = (revoked_at IS NOT NULL)),"
        " ADD CONSTRAINT ck_license_overrides_billing"
        " CHECK ((invoice_id IS NULL AND activation_mode IS NULL AND status <> 'awaiting_payment')"
        " OR (invoice_id IS NOT NULL AND activation_mode IS NOT NULL)),"
        " ADD CONSTRAINT ck_license_overrides_awaiting"
        " CHECK (status <> 'awaiting_payment' OR activation_mode = 'hold_until_paid'),"
        " ADD CONSTRAINT ck_license_overrides_paid_kinds"
        " CHECK (invoice_id IS NULL OR mode IN ('add', 'enable'))"
    )

    # Stacking: only the non-`add` modes keep "one live row per limit/module".
    run("DROP INDEX platform.ux_license_overrides_live")
    run(
        "CREATE UNIQUE INDEX ux_license_overrides_live ON platform.license_overrides"
        " (organization_id, kind, key) WHERE status IN ('active', 'awaiting_payment') AND mode <> 'add'"
    )
    run(
        "CREATE UNIQUE INDEX ux_license_overrides_invoice ON platform.license_overrides (invoice_id)"
        " WHERE invoice_id IS NOT NULL"
    )
    run(
        "CREATE INDEX ix_license_overrides_expiry ON platform.license_overrides (expires_at)"
        " WHERE status = 'active' AND expires_at IS NOT NULL"
    )

    run("ALTER TABLE platform.license_events DROP CONSTRAINT ck_license_events_type")
    run(
        "ALTER TABLE platform.license_events ADD CONSTRAINT ck_license_events_type"
        f" CHECK (event_type IN ({NEW_EVENTS}))"
    )


def downgrade() -> None:
    bind = op.get_bind()

    def run(sql: str) -> None:
        bind.execute(sa.text(sql))

    # Events written by the paid flow cannot exist under the old constraint.
    run(
        "DELETE FROM platform.license_events WHERE event_type IN"
        " ('override_billed', 'override_activated', 'override_held', 'override_revoked_unpaid', 'override_expired')"
    )
    run("ALTER TABLE platform.license_events DROP CONSTRAINT ck_license_events_type")
    run(
        "ALTER TABLE platform.license_events ADD CONSTRAINT ck_license_events_type"
        f" CHECK (event_type IN ({OLD_EVENTS}))"
    )
    run("DROP INDEX platform.ix_license_overrides_expiry")
    run("DROP INDEX platform.ux_license_overrides_invoice")
    run("DROP INDEX platform.ux_license_overrides_live")
    # The old index allows one live row per key: keep the newest live `add` of each and end the rest.
    run(
        "UPDATE platform.license_overrides o SET revoked_at = now(), status = 'revoked'"
        " WHERE status IN ('active', 'awaiting_payment') AND mode = 'add' AND EXISTS ("
        " SELECT 1 FROM platform.license_overrides n WHERE n.organization_id = o.organization_id"
        " AND n.kind = o.kind AND n.key = o.key AND n.status IN ('active', 'awaiting_payment')"
        " AND (n.created_at, n.id) > (o.created_at, o.id))"
    )
    run(
        "UPDATE platform.license_overrides SET revoked_at = now(), status = 'revoked'"
        " WHERE status = 'awaiting_payment'"
    )
    run(
        "CREATE UNIQUE INDEX ux_license_overrides_live ON platform.license_overrides"
        " (organization_id, kind, key) WHERE revoked_at IS NULL"
    )
    run(
        "ALTER TABLE platform.license_overrides"
        " DROP CONSTRAINT ck_license_overrides_paid_kinds,"
        " DROP CONSTRAINT ck_license_overrides_awaiting,"
        " DROP CONSTRAINT ck_license_overrides_billing,"
        " DROP CONSTRAINT ck_license_overrides_ended,"
        " DROP CONSTRAINT ck_license_overrides_revoke_reason,"
        " DROP CONSTRAINT ck_license_overrides_activation_mode,"
        " DROP CONSTRAINT ck_license_overrides_status,"
        " DROP COLUMN revoke_reason, DROP COLUMN activation_mode,"
        " DROP COLUMN invoice_id, DROP COLUMN status"
    )

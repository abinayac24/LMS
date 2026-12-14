# ruff: noqa: E501  (long SQL strings)
"""Online payments (Phase 8b-2): the data the Razorpay engine needs.

Revision ID: p0012
Revises: p0011

Nothing here is switched on: the gateway starts disabled and every plan keeps "approval" as its
purchase method, so behaviour is unchanged until a Super Admin turns it on.

* `plans.purchase_method`: how a plan may be bought: `approval` (request, then the Super Admin
  approves), `self_serve` (the institution pays online and the plan activates at once) or `both`.
* `institution_purchase_policy`: an optional per-institution override, including `blocked`.
* `payment_gateway_settings`: ONE row: mode (test/live), key id, the key secret and the webhook secret
  (both encrypted with `core/secret_box.py`, never returned), the global switch and the currencies
  that may be charged.
* `payment_attempts`: an online payment of an issued invoice (Way 1): one Razorpay order each.
* `plan_purchases`: a self-serve purchase (Way 2): a price and tax SNAPSHOT taken when the order is
  created, so a later price edit cannot change what was agreed.
* `webhook_events`: one row per Razorpay event id (a replayed event is a no-op).
* `payments.gateway_payment_id` is UNIQUE, so one Razorpay payment can settle only once.
* `plan_requests.source`: `request` (today) or `self_serve` (written when a purchase settles).

NO card number, CVV or expiry is stored: only the display details Razorpay itself returns for the
receipt (card network and last 4 digits, the UPI id, the bank or the wallet name).
"""

import sqlalchemy as sa
from alembic import op

revision: str = "p0012"
down_revision: str | None = "p0011"
branch_labels: None = None
depends_on: None = None

_TABLES = (
    "institution_purchase_policy",
    "payment_gateway_settings",
    "payment_attempts",
    "plan_purchases",
    "webhook_events",
)


def upgrade() -> None:
    bind = op.get_bind()

    def run(sql: str) -> None:
        bind.execute(sa.text(sql))

    run(
        "ALTER TABLE platform.plans ADD COLUMN purchase_method text NOT NULL DEFAULT 'approval',"
        " ADD CONSTRAINT ck_plans_purchase_method CHECK (purchase_method IN ('approval', 'self_serve', 'both'))"
    )
    run(
        """
        CREATE TABLE platform.institution_purchase_policy (
            organization_id uuid PRIMARY KEY REFERENCES public.tenants (id) ON DELETE RESTRICT,
            purchase_method text NOT NULL,
            updated_by uuid REFERENCES platform.users (id),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT ck_purchase_policy_method CHECK (purchase_method IN ('approval', 'self_serve', 'both', 'blocked'))
        )
        """
    )
    run(
        """
        CREATE TABLE platform.payment_gateway_settings (
            id boolean PRIMARY KEY DEFAULT true,
            provider text NOT NULL DEFAULT 'razorpay',
            mode text NOT NULL DEFAULT 'test',
            enabled boolean NOT NULL DEFAULT false,
            key_id text,
            key_secret_encrypted text,
            webhook_secret_encrypted text,
            currencies text[] NOT NULL DEFAULT '{}',
            block_when_overdue boolean NOT NULL DEFAULT true,
            updated_by uuid REFERENCES platform.users (id),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT ck_gateway_single_row CHECK (id),
            CONSTRAINT ck_gateway_provider CHECK (provider = 'razorpay'),
            CONSTRAINT ck_gateway_mode CHECK (mode IN ('test', 'live')),
            CONSTRAINT ck_gateway_key_id CHECK (key_id IS NULL OR char_length(key_id) BETWEEN 8 AND 100)
        )
        """
    )
    run(
        """
        CREATE TABLE platform.payment_attempts (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            organization_id uuid NOT NULL REFERENCES public.tenants (id) ON DELETE RESTRICT,
            invoice_id uuid NOT NULL REFERENCES platform.invoices (id) ON DELETE RESTRICT,
            status text NOT NULL DEFAULT 'created',
            amount_minor bigint NOT NULL,
            currency text NOT NULL,
            gateway_order_id text NOT NULL,
            gateway_payment_id text,
            method text,
            method_detail text,
            failure_reason text,
            requested_by_email text,
            created_at timestamptz NOT NULL DEFAULT now(),
            expires_at timestamptz NOT NULL,
            paid_at timestamptz,
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT ck_payment_attempts_status CHECK (status IN ('created', 'paid', 'failed', 'expired', 'review')),
            CONSTRAINT ck_payment_attempts_amount CHECK (amount_minor > 0),
            CONSTRAINT ck_payment_attempts_currency CHECK (currency ~ '^[A-Z]{3}$')
        )
        """
    )
    run(
        "CREATE UNIQUE INDEX ux_payment_attempts_order ON platform.payment_attempts (gateway_order_id)"
    )
    run(
        "CREATE UNIQUE INDEX ux_payment_attempts_open ON platform.payment_attempts (invoice_id) WHERE status = 'created'"
    )
    run(
        "CREATE INDEX ix_payment_attempts_org ON platform.payment_attempts (organization_id, created_at DESC)"
    )
    run(
        """
        CREATE TABLE platform.plan_purchases (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            organization_id uuid NOT NULL REFERENCES public.tenants (id) ON DELETE RESTRICT,
            plan_id uuid NOT NULL REFERENCES platform.plans (id) ON DELETE RESTRICT,
            kind text NOT NULL,
            status text NOT NULL DEFAULT 'created',
            currency text NOT NULL,
            subtotal_minor bigint NOT NULL,
            tax_minor bigint NOT NULL,
            total_minor bigint NOT NULL,
            tax_snapshot jsonb NOT NULL DEFAULT '[]'::jsonb,
            description text NOT NULL,
            gateway_order_id text NOT NULL,
            gateway_payment_id text,
            method text,
            method_detail text,
            failure_reason text,
            requested_by_name text,
            requested_by_email text,
            invoice_id uuid REFERENCES platform.invoices (id) ON DELETE RESTRICT,
            request_id uuid REFERENCES platform.plan_requests (id) ON DELETE RESTRICT,
            created_at timestamptz NOT NULL DEFAULT now(),
            expires_at timestamptz NOT NULL,
            paid_at timestamptz,
            settled_at timestamptz,
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT ck_plan_purchases_kind CHECK (kind IN ('change', 'renew')),
            CONSTRAINT ck_plan_purchases_status CHECK (status IN ('created', 'paid', 'settled', 'failed', 'expired', 'review')),
            CONSTRAINT ck_plan_purchases_currency CHECK (currency ~ '^[A-Z]{3}$'),
            CONSTRAINT ck_plan_purchases_amounts CHECK (
                subtotal_minor > 0 AND tax_minor >= 0 AND total_minor = subtotal_minor + tax_minor
            )
        )
        """
    )
    run("CREATE UNIQUE INDEX ux_plan_purchases_order ON platform.plan_purchases (gateway_order_id)")
    # One open self-serve purchase per institution: money received but not yet applied counts as open.
    run(
        "CREATE UNIQUE INDEX ux_plan_purchases_open ON platform.plan_purchases (organization_id)"
        " WHERE status IN ('created', 'paid', 'review')"
    )
    run(
        "CREATE INDEX ix_plan_purchases_org ON platform.plan_purchases (organization_id, created_at DESC)"
    )
    run(
        """
        CREATE TABLE platform.webhook_events (
            event_id text PRIMARY KEY,
            event_type text NOT NULL,
            gateway_order_id text,
            gateway_payment_id text,
            outcome text NOT NULL DEFAULT 'received',
            received_at timestamptz NOT NULL DEFAULT now(),
            processed_at timestamptz,
            CONSTRAINT ck_webhook_events_outcome CHECK (outcome IN ('received', 'settled', 'ignored', 'failed', 'review'))
        )
        """
    )

    run("ALTER TABLE platform.payments ADD COLUMN gateway_payment_id text")
    run(
        "CREATE UNIQUE INDEX ux_payments_gateway_payment ON platform.payments (gateway_payment_id)"
        " WHERE gateway_payment_id IS NOT NULL"
    )
    run(
        "ALTER TABLE platform.plan_requests ADD COLUMN source text NOT NULL DEFAULT 'request',"
        " ADD CONSTRAINT ck_plan_requests_source CHECK (source IN ('request', 'self_serve'))"
    )

    for table in _TABLES:
        run(f"ALTER TABLE platform.{table} ENABLE ROW LEVEL SECURITY")
        run(f"ALTER TABLE platform.{table} FORCE ROW LEVEL SECURITY")
        run(
            f"CREATE POLICY {table}_platform_all ON platform.{table}"
            " TO agnohire_platform USING (true) WITH CHECK (true)"
        )
    run(
        "GRANT SELECT, INSERT, UPDATE, DELETE ON platform.institution_purchase_policy TO agnohire_platform"
    )
    run("GRANT SELECT, INSERT, UPDATE ON platform.payment_gateway_settings TO agnohire_platform")
    run(
        "GRANT SELECT, INSERT, UPDATE ON platform.payment_attempts, platform.plan_purchases,"
        " platform.webhook_events TO agnohire_platform"
    )


def downgrade() -> None:
    bind = op.get_bind()

    def run(sql: str) -> None:
        bind.execute(sa.text(sql))

    run("ALTER TABLE platform.plan_requests DROP CONSTRAINT ck_plan_requests_source")
    run("ALTER TABLE platform.plan_requests DROP COLUMN source")
    run("DROP INDEX platform.ux_payments_gateway_payment")
    run("ALTER TABLE platform.payments DROP COLUMN gateway_payment_id")
    for table in reversed(_TABLES):
        run(f"DROP TABLE platform.{table}")
    run("ALTER TABLE platform.plans DROP CONSTRAINT ck_plans_purchase_method")
    run("ALTER TABLE platform.plans DROP COLUMN purchase_method")

# ruff: noqa: E501  (long SQL strings)
"""Invoices and manual payments (Phase 8a).

Revision ID: p0011
Revises: p0010

* `billing_config`: small key/value settings (invoice prefix, days until due, hold-until-paid default,
  default currency).
* `billing_fields`: free-form lines printed on every invoice (company name, address, tax id, bank
  details, anything added later): a label, a value, a section and an order. Fully dynamic.
* `billing_taxes`: taxes that can be added to an invoice (GST, VAT, ...). None by default: no tax is
  charged until one is configured.
* `invoice_counters`: the last number used per year (INV-2026-0001 restarts each year).
* `invoices`, `invoice_lines`, `invoice_taxes`: an invoice with its lines and tax lines. Lines and taxes
  can only change while the invoice is a draft (a trigger enforces it). The company details are copied
  onto the invoice when it is issued, so later edits never rewrite an issued invoice.
* `payments`: append-only. A mistake is corrected with a reversal row (negative amount), never an
  edit or delete.
* `plan_requests`: new status `awaiting_payment` (approved, plan applied once the invoice is paid)
  and the invoice it waits on.
"""

import sqlalchemy as sa
from alembic import op

revision: str = "p0011"
down_revision: str | None = "p0010"
branch_labels: None = None
depends_on: None = None

_TABLES = (
    "billing_config",
    "billing_fields",
    "billing_taxes",
    "invoice_counters",
    "invoices",
    "invoice_lines",
    "invoice_taxes",
    "payments",
    "invoice_notices",
)


def upgrade() -> None:
    bind = op.get_bind()

    def run(sql: str) -> None:
        bind.execute(sa.text(sql))

    run(
        """
        CREATE TABLE platform.billing_config (
            key text PRIMARY KEY,
            value text NOT NULL,
            updated_at timestamptz NOT NULL DEFAULT now()
        )
        """
    )
    run(
        """
        CREATE TABLE platform.billing_fields (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            section text NOT NULL,
            label text NOT NULL,
            value text NOT NULL,
            sort_order integer NOT NULL DEFAULT 0,
            show_on_invoice boolean NOT NULL DEFAULT true,
            CONSTRAINT ck_billing_fields_section CHECK (section IN ('company', 'payment', 'footer')),
            CONSTRAINT ck_billing_fields_label CHECK (char_length(label) <= 100),
            CONSTRAINT ck_billing_fields_value CHECK (char_length(value) <= 1000)
        )
        """
    )
    run(
        """
        CREATE TABLE platform.billing_taxes (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            name text NOT NULL,
            rate_bp integer NOT NULL,
            is_default boolean NOT NULL DEFAULT true,
            sort_order integer NOT NULL DEFAULT 0,
            CONSTRAINT ck_billing_taxes_name CHECK (char_length(name) BETWEEN 1 AND 60),
            CONSTRAINT ck_billing_taxes_rate CHECK (rate_bp BETWEEN 0 AND 100000)
        )
        """
    )
    run(
        """
        CREATE TABLE platform.invoice_counters (
            year integer PRIMARY KEY,
            last_number integer NOT NULL
        )
        """
    )
    run(
        """
        CREATE TABLE platform.invoices (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            number text,
            organization_id uuid NOT NULL REFERENCES public.tenants (id) ON DELETE RESTRICT,
            plan_id uuid REFERENCES platform.plans (id) ON DELETE RESTRICT,
            request_id uuid REFERENCES platform.plan_requests (id) ON DELETE RESTRICT,
            status text NOT NULL DEFAULT 'draft',
            currency text NOT NULL,
            subtotal_minor bigint NOT NULL DEFAULT 0,
            tax_minor bigint NOT NULL DEFAULT 0,
            total_minor bigint NOT NULL DEFAULT 0,
            bill_to text,
            notes text,
            period_start timestamptz,
            period_end timestamptz,
            issued_at timestamptz,
            due_at timestamptz,
            paid_at timestamptz,
            voided_at timestamptz,
            void_reason text,
            company_snapshot jsonb,
            created_by uuid REFERENCES platform.users (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT ck_invoices_status CHECK (status IN ('draft', 'issued', 'paid', 'void')),
            CONSTRAINT ck_invoices_currency CHECK (currency ~ '^[A-Z]{3}$'),
            CONSTRAINT ck_invoices_amounts CHECK (
                subtotal_minor >= 0 AND tax_minor >= 0 AND total_minor = subtotal_minor + tax_minor
            ),
            CONSTRAINT ck_invoices_number CHECK (
                status IN ('draft', 'void') OR number IS NOT NULL
            ),
            CONSTRAINT ck_invoices_bill_to CHECK (bill_to IS NULL OR char_length(bill_to) <= 1000),
            CONSTRAINT ck_invoices_notes CHECK (notes IS NULL OR char_length(notes) <= 2000)
        )
        """
    )
    run(
        "CREATE UNIQUE INDEX ux_invoices_number ON platform.invoices (number) WHERE number IS NOT NULL"
    )
    run("CREATE INDEX ix_invoices_org ON platform.invoices (organization_id, created_at DESC)")
    run("CREATE INDEX ix_invoices_status ON platform.invoices (status, due_at)")
    run(
        """
        CREATE TABLE platform.invoice_lines (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            invoice_id uuid NOT NULL REFERENCES platform.invoices (id) ON DELETE RESTRICT,
            description text NOT NULL,
            quantity integer NOT NULL DEFAULT 1,
            unit_minor bigint NOT NULL,
            amount_minor bigint NOT NULL,
            sort_order integer NOT NULL DEFAULT 0,
            CONSTRAINT ck_invoice_lines_desc CHECK (char_length(description) BETWEEN 1 AND 300),
            CONSTRAINT ck_invoice_lines_qty CHECK (quantity BETWEEN 1 AND 100000),
            CONSTRAINT ck_invoice_lines_amount CHECK (unit_minor >= 0 AND amount_minor = unit_minor * quantity)
        )
        """
    )
    run("CREATE INDEX ix_invoice_lines_invoice ON platform.invoice_lines (invoice_id)")
    run(
        """
        CREATE TABLE platform.invoice_taxes (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            invoice_id uuid NOT NULL REFERENCES platform.invoices (id) ON DELETE RESTRICT,
            name text NOT NULL,
            rate_bp integer NOT NULL,
            amount_minor bigint NOT NULL,
            sort_order integer NOT NULL DEFAULT 0,
            CONSTRAINT ck_invoice_taxes_rate CHECK (rate_bp BETWEEN 0 AND 100000),
            CONSTRAINT ck_invoice_taxes_amount CHECK (amount_minor >= 0)
        )
        """
    )
    run("CREATE INDEX ix_invoice_taxes_invoice ON platform.invoice_taxes (invoice_id)")
    run(
        """
        CREATE TABLE platform.payments (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            invoice_id uuid NOT NULL REFERENCES platform.invoices (id) ON DELETE RESTRICT,
            amount_minor bigint NOT NULL,
            paid_on date NOT NULL,
            method text NOT NULL,
            reference text,
            note text,
            reverses_payment_id uuid REFERENCES platform.payments (id) ON DELETE RESTRICT,
            recorded_by uuid REFERENCES platform.users (id),
            recorded_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT ck_payments_amount CHECK (amount_minor <> 0),
            CONSTRAINT ck_payments_reversal CHECK (
                (reverses_payment_id IS NULL AND amount_minor > 0)
                OR (reverses_payment_id IS NOT NULL AND amount_minor < 0)
            ),
            CONSTRAINT ck_payments_method CHECK (char_length(method) BETWEEN 1 AND 40),
            CONSTRAINT ck_payments_reference CHECK (reference IS NULL OR char_length(reference) <= 200),
            CONSTRAINT ck_payments_note CHECK (note IS NULL OR char_length(note) <= 1000)
        )
        """
    )
    run(
        "CREATE UNIQUE INDEX ux_payments_reversal ON platform.payments (reverses_payment_id) WHERE reverses_payment_id IS NOT NULL"
    )
    run("CREATE INDEX ix_payments_invoice ON platform.payments (invoice_id, recorded_at)")
    run(
        """
        CREATE TABLE platform.invoice_notices (
            invoice_id uuid NOT NULL REFERENCES platform.invoices (id) ON DELETE RESTRICT,
            kind text NOT NULL,
            sent_at timestamptz NOT NULL DEFAULT now(),
            PRIMARY KEY (invoice_id, kind)
        )
        """
    )

    # Lines and taxes are frozen once the invoice leaves draft.
    run(
        """
        CREATE FUNCTION platform.invoice_children_draft_only() RETURNS trigger
        LANGUAGE plpgsql AS $$
        DECLARE inv uuid; st text;
        BEGIN
            inv := COALESCE(NEW.invoice_id, OLD.invoice_id);
            SELECT status INTO st FROM platform.invoices WHERE id = inv;
            IF st IS DISTINCT FROM 'draft' THEN
                RAISE EXCEPTION 'invoice lines and taxes can only change while the invoice is a draft';
            END IF;
            RETURN COALESCE(NEW, OLD);
        END $$
        """
    )
    for child in ("invoice_lines", "invoice_taxes"):
        run(
            f"CREATE TRIGGER trg_{child}_draft_only BEFORE INSERT OR UPDATE OR DELETE"
            f" ON platform.{child} FOR EACH ROW EXECUTE FUNCTION platform.invoice_children_draft_only()"
        )

    # plan_requests: a request can wait for its invoice to be paid before the plan is applied.
    run("ALTER TABLE platform.plan_requests DROP CONSTRAINT ck_plan_requests_status")
    run(
        "ALTER TABLE platform.plan_requests ADD CONSTRAINT ck_plan_requests_status CHECK"
        " (status IN ('pending', 'awaiting_payment', 'approved', 'rejected', 'cancelled'))"
    )
    run(
        "ALTER TABLE platform.plan_requests ADD COLUMN invoice_id uuid REFERENCES platform.invoices (id)"
    )
    run("DROP INDEX platform.ux_plan_requests_open")
    run(
        "CREATE UNIQUE INDEX ux_plan_requests_open ON platform.plan_requests (organization_id)"
        " WHERE status IN ('pending', 'awaiting_payment')"
    )

    for table in _TABLES:
        run(f"ALTER TABLE platform.{table} ENABLE ROW LEVEL SECURITY")
        run(f"ALTER TABLE platform.{table} FORCE ROW LEVEL SECURITY")
        run(
            f"CREATE POLICY {table}_platform_all ON platform.{table}"
            " TO agnohire_platform USING (true) WITH CHECK (true)"
        )
    run("GRANT SELECT, INSERT, UPDATE ON platform.billing_config TO agnohire_platform")
    run(
        "GRANT SELECT, INSERT, UPDATE, DELETE ON platform.billing_fields, platform.billing_taxes TO agnohire_platform"
    )
    run("GRANT SELECT, INSERT, UPDATE ON platform.invoice_counters TO agnohire_platform")
    run("GRANT SELECT, INSERT, UPDATE ON platform.invoices TO agnohire_platform")
    run(
        "GRANT SELECT, INSERT, UPDATE, DELETE ON platform.invoice_lines, platform.invoice_taxes TO agnohire_platform"
    )
    run("GRANT SELECT, INSERT ON platform.payments, platform.invoice_notices TO agnohire_platform")
    run("GRANT UPDATE (invoice_id) ON platform.plan_requests TO agnohire_platform")


def downgrade() -> None:
    bind = op.get_bind()

    def run(sql: str) -> None:
        bind.execute(sa.text(sql))

    run("DROP INDEX platform.ux_plan_requests_open")
    run("UPDATE platform.plan_requests SET status = 'pending' WHERE status = 'awaiting_payment'")
    run("ALTER TABLE platform.plan_requests DROP COLUMN invoice_id")
    run("ALTER TABLE platform.plan_requests DROP CONSTRAINT ck_plan_requests_status")
    run(
        "ALTER TABLE platform.plan_requests ADD CONSTRAINT ck_plan_requests_status CHECK"
        " (status IN ('pending', 'approved', 'rejected', 'cancelled'))"
    )
    run(
        "CREATE UNIQUE INDEX ux_plan_requests_open ON platform.plan_requests (organization_id)"
        " WHERE status = 'pending'"
    )
    for table in reversed(_TABLES):
        run(f"DROP TABLE platform.{table}")
    run("DROP FUNCTION platform.invoice_children_draft_only()")

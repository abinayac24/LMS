# ruff: noqa: E501
"""organization_profiles: the commercial record of an organization (one row per tenant).

Revision ID: p0002
Revises: p0001

The reference app kept ~40 columns on its `organizations` table. In the LMS an organization is a
`public.tenants` row and its public face (display name, legal name, address, website, locale) lives
in `public.institutions`, which the institution admin on 5173 can also edit. What a tenant must NOT
see or edit is kept here, platform-side only: tax / registration ids, the primary and billing
contacts, the billing address and currency, the logo reference and the date format.

Platform-only: ENABLE + FORCE RLS, readable and writable by `agnohire_platform` alone.
"""

import sqlalchemy as sa
from alembic import op

revision: str = "p0002"
down_revision: str | None = "p0001"
branch_labels: None = None
depends_on: None = None

STATEMENTS = [
    """
    CREATE TABLE platform.organization_profiles (
        organization_id uuid PRIMARY KEY REFERENCES public.tenants (id) ON DELETE RESTRICT,
        date_format text NOT NULL DEFAULT 'YYYY-MM-DD',
        logo_reference text,
        registration_number text,
        tax_id text,
        primary_contact_name text,
        primary_contact_designation text,
        primary_contact_email text,
        primary_contact_phone text,
        primary_contact_alternate_phone text,
        billing_same_as_registered boolean NOT NULL DEFAULT false,
        billing_address_line1 text,
        billing_address_line2 text,
        billing_city text,
        billing_state text,
        billing_postal_code text,
        billing_country text,
        billing_contact_name text,
        billing_contact_email text,
        billing_contact_phone text,
        billing_currency text NOT NULL DEFAULT 'USD',
        created_by uuid REFERENCES platform.users (id),
        updated_by uuid REFERENCES platform.users (id),
        created_at timestamptz NOT NULL DEFAULT now(),
        updated_at timestamptz NOT NULL DEFAULT now(),
        version integer NOT NULL DEFAULT 1,
        CONSTRAINT ck_org_profiles_currency CHECK (billing_currency ~ '^[A-Z]{3}$'),
        CONSTRAINT ck_org_profiles_date_format
            CHECK (date_format IN ('YYYY-MM-DD', 'DD/MM/YYYY', 'MM/DD/YYYY')),
        CONSTRAINT ck_org_profiles_registration CHECK
            (registration_number IS NULL OR btrim(registration_number) <> ''),
        CONSTRAINT ck_org_profiles_tax CHECK (tax_id IS NULL OR btrim(tax_id) <> ''),
        CONSTRAINT ck_org_profiles_primary_email CHECK
            (primary_contact_email IS NULL OR (btrim(primary_contact_email) <> ''
              AND primary_contact_email LIKE '%@%')),
        CONSTRAINT ck_org_profiles_billing_email CHECK
            (billing_contact_email IS NULL OR (btrim(billing_contact_email) <> ''
              AND billing_contact_email LIKE '%@%'))
    )
    """,
    "ALTER TABLE platform.organization_profiles ENABLE ROW LEVEL SECURITY",
    "ALTER TABLE platform.organization_profiles FORCE ROW LEVEL SECURITY",
    "CREATE POLICY organization_profiles_platform_all ON platform.organization_profiles "
    "TO agnohire_platform USING (true) WITH CHECK (true)",
    "CREATE TRIGGER trg_organization_profiles_immutable BEFORE UPDATE ON platform.organization_profiles "
    "FOR EACH ROW EXECUTE FUNCTION platform.prevent_column_change('organization_id')",
    "CREATE TRIGGER trg_organization_profiles_touch BEFORE UPDATE ON platform.organization_profiles "
    "FOR EACH ROW EXECUTE FUNCTION platform.touch_row()",
    "GRANT SELECT, INSERT, UPDATE ON platform.organization_profiles TO agnohire_platform",
]


def upgrade() -> None:
    for stmt in STATEMENTS:
        op.execute(sa.text(stmt))


def downgrade() -> None:
    op.execute(sa.text("DROP TABLE IF EXISTS platform.organization_profiles CASCADE"))

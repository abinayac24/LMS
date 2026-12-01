"""organization profile and billing columns, column-level grant, and customer_profiles table.

Revision ID: 0013
Revises: 0012
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0013"
down_revision: str | None = "0012"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        r"""
        -- ===================== Update organizations check constraints ====================
        ALTER TABLE organizations
            DROP CONSTRAINT ck_organizations_max_workspaces,
            ADD CONSTRAINT ck_organizations_max_workspaces
                CHECK (max_workspaces >= 0 AND max_workspaces <= 1000);

        -- ===================== Add profile & billing columns to organizations =============
        -- Note on billing_currency: Added with default 'USD' to safely backfill any existing
        -- dev/test rows, then the default is dropped so future inserts must supply an ISO code.
        ALTER TABLE organizations
            ADD COLUMN legal_name                   text,
            ADD COLUMN registration_number          text,
            ADD COLUMN tax_id                       text,
            ADD COLUMN registered_address_line1     text,
            ADD COLUMN registered_address_line2     text,
            ADD COLUMN registered_city              text,
            ADD COLUMN registered_state             text,
            ADD COLUMN registered_postal_code       text,
            ADD COLUMN country                      text,
            ADD COLUMN primary_contact_name         text,
            ADD COLUMN primary_contact_designation  text,
            ADD COLUMN primary_contact_email        text,
            ADD COLUMN primary_contact_phone        text,
            ADD COLUMN primary_contact_alternate_phone text,
            ADD COLUMN billing_same_as_registered   boolean NOT NULL DEFAULT false,
            ADD COLUMN billing_address_line1        text,
            ADD COLUMN billing_address_line2        text,
            ADD COLUMN billing_city                 text,
            ADD COLUMN billing_state                text,
            ADD COLUMN billing_postal_code          text,
            ADD COLUMN billing_country              text,
            ADD COLUMN billing_contact_name         text,
            ADD COLUMN billing_contact_email        text,
            ADD COLUMN billing_contact_phone        text,
            ADD COLUMN billing_currency             text NOT NULL DEFAULT 'USD',
            ADD COLUMN date_format                  text NOT NULL DEFAULT 'YYYY-MM-DD',
            ADD COLUMN website                      text,
            ADD COLUMN description                  text,
            ADD COLUMN logo_reference               text;

        -- Remove default for billing_currency: future inserts must supply an ISO 4217 code
        ALTER TABLE organizations ALTER COLUMN billing_currency DROP DEFAULT;

        -- Column value constraints
        ALTER TABLE organizations
            ADD CONSTRAINT ck_organizations_legal_name
                CHECK (legal_name IS NULL OR btrim(legal_name) <> ''),
            ADD CONSTRAINT ck_organizations_reg_number
                CHECK (registration_number IS NULL OR btrim(registration_number) <> ''),
            ADD CONSTRAINT ck_organizations_tax_id
                CHECK (tax_id IS NULL OR btrim(tax_id) <> ''),
            ADD CONSTRAINT ck_organizations_country
                CHECK (country IS NULL OR btrim(country) <> ''),
            ADD CONSTRAINT ck_organizations_primary_email
                CHECK (primary_contact_email IS NULL OR (btrim(primary_contact_email) <> '' AND position('@' in primary_contact_email) > 1)),
            ADD CONSTRAINT ck_organizations_billing_currency
                CHECK (billing_currency ~ '^[A-Z]{3}$'),
            ADD CONSTRAINT ck_organizations_date_format
                CHECK (btrim(date_format) <> '');

        -- Trigger to prevent reducing max_workspaces below active workspace count
        CREATE FUNCTION enforce_organization_max_workspaces_update() RETURNS trigger
        LANGUAGE plpgsql
        SET search_path = pg_catalog, pg_temp
        AS $$
        DECLARE
            current_workspaces integer;
        BEGIN
            IF NEW.max_workspaces < OLD.max_workspaces THEN
                SELECT count(*) INTO current_workspaces
                FROM public.workspaces w
                WHERE w.organization_id = NEW.id AND w.deleted_at IS NULL;

                IF current_workspaces > NEW.max_workspaces THEN
                    RAISE EXCEPTION 'cannot reduce max_workspaces to %: organization already has % active workspaces',
                        NEW.max_workspaces, current_workspaces
                        USING ERRCODE = 'check_violation';
                END IF;
            END IF;
            RETURN NEW;
        END
        $$;

        CREATE TRIGGER trg_organizations_max_workspaces_update
            BEFORE UPDATE OF max_workspaces ON organizations
            FOR EACH ROW EXECUTE FUNCTION enforce_organization_max_workspaces_update();

        -- ===================== Tighten agnohire_app grants on organizations ===============
        -- agnohire_app has SELECT on safe tenant metadata only; NO INSERT, UPDATE, or DELETE.
        -- Sensitive profile, billing, contact, tax and internal max_workspaces are excluded.
        REVOKE SELECT ON organizations FROM agnohire_app;
        GRANT SELECT (
            id, name, code, type, status, provisioning_status,
            timezone, locale, date_format,
            website, description, logo_reference,
            created_at, updated_at, deleted_at, version
        ) ON organizations TO agnohire_app;

        -- agnohire_platform keeps full table-level SELECT, INSERT, UPDATE privileges
        GRANT SELECT, INSERT, UPDATE ON organizations TO agnohire_platform;

        -- ===================== customer_profiles (Module 5 CRM table) =====================
        CREATE TABLE customer_profiles (
            organization_id                 uuid PRIMARY KEY REFERENCES organizations (id) ON DELETE RESTRICT,
            account_manager_id              uuid,
            account_manager_account_type    text NOT NULL DEFAULT 'PLATFORM',
            lead_source                     text,
            internal_notes                  text,
            created_at                      timestamptz NOT NULL DEFAULT now(),
            updated_at                      timestamptz NOT NULL DEFAULT now(),
            version                         integer NOT NULL DEFAULT 1,
            CONSTRAINT ck_customer_profiles_mgr_account_type
                CHECK (account_manager_account_type = 'PLATFORM'),
            CONSTRAINT fk_customer_profiles_account_manager
                FOREIGN KEY (account_manager_id, account_manager_account_type)
                REFERENCES users (id, account_type),
            CONSTRAINT ck_customer_profiles_lead_source
                CHECK (lead_source IS NULL OR btrim(lead_source) <> '')
        );

        CREATE TRIGGER trg_customer_profiles_touch BEFORE UPDATE ON customer_profiles
            FOR EACH ROW EXECUTE FUNCTION touch_row();
        CREATE TRIGGER trg_customer_profiles_immutable BEFORE UPDATE ON customer_profiles
            FOR EACH ROW EXECUTE FUNCTION prevent_column_change('organization_id');

        ALTER TABLE customer_profiles ENABLE ROW LEVEL SECURITY;
        ALTER TABLE customer_profiles FORCE ROW LEVEL SECURITY;

        -- Granted strictly to agnohire_platform (metadata only); no grant to agnohire_app or agnohire_auth
        GRANT SELECT, INSERT, UPDATE ON customer_profiles TO agnohire_platform;
        CREATE POLICY customer_profiles_platform_all ON customer_profiles
            FOR ALL TO agnohire_platform
            USING (true) WITH CHECK (true);
        """
    )


def downgrade() -> None:
    op.execute(
        r"""
        DROP TABLE IF EXISTS customer_profiles;

        DROP TRIGGER IF EXISTS trg_organizations_max_workspaces_update ON organizations;
        DROP FUNCTION IF EXISTS enforce_organization_max_workspaces_update();

        -- Restores table-level SELECT grant to agnohire_app matching original migration 0003
        REVOKE SELECT ON organizations FROM agnohire_app;
        GRANT SELECT ON organizations TO agnohire_app;

        ALTER TABLE organizations
            DROP CONSTRAINT IF EXISTS ck_organizations_legal_name,
            DROP CONSTRAINT IF EXISTS ck_organizations_reg_number,
            DROP CONSTRAINT IF EXISTS ck_organizations_tax_id,
            DROP CONSTRAINT IF EXISTS ck_organizations_country,
            DROP CONSTRAINT IF EXISTS ck_organizations_primary_email,
            DROP CONSTRAINT IF EXISTS ck_organizations_billing_currency,
            DROP CONSTRAINT IF EXISTS ck_organizations_date_format,
            DROP COLUMN IF EXISTS legal_name,
            DROP COLUMN IF EXISTS registration_number,
            DROP COLUMN IF EXISTS tax_id,
            DROP COLUMN IF EXISTS registered_address_line1,
            DROP COLUMN IF EXISTS registered_address_line2,
            DROP COLUMN IF EXISTS registered_city,
            DROP COLUMN IF EXISTS registered_state,
            DROP COLUMN IF EXISTS registered_postal_code,
            DROP COLUMN IF EXISTS country,
            DROP COLUMN IF EXISTS primary_contact_name,
            DROP COLUMN IF EXISTS primary_contact_designation,
            DROP COLUMN IF EXISTS primary_contact_email,
            DROP COLUMN IF EXISTS primary_contact_phone,
            DROP COLUMN IF EXISTS primary_contact_alternate_phone,
            DROP COLUMN IF EXISTS billing_same_as_registered,
            DROP COLUMN IF EXISTS billing_address_line1,
            DROP COLUMN IF EXISTS billing_address_line2,
            DROP COLUMN IF EXISTS billing_city,
            DROP COLUMN IF EXISTS billing_state,
            DROP COLUMN IF EXISTS billing_postal_code,
            DROP COLUMN IF EXISTS billing_country,
            DROP COLUMN IF EXISTS billing_contact_name,
            DROP COLUMN IF EXISTS billing_contact_email,
            DROP COLUMN IF EXISTS billing_contact_phone,
            DROP COLUMN IF EXISTS billing_currency,
            DROP COLUMN IF EXISTS date_format,
            DROP COLUMN IF EXISTS website,
            DROP COLUMN IF EXISTS description,
            DROP COLUMN IF EXISTS logo_reference;

        -- Restores ck_organizations_max_workspaces exactly as defined in migration 0003
        ALTER TABLE organizations
            DROP CONSTRAINT ck_organizations_max_workspaces,
            ADD CONSTRAINT ck_organizations_max_workspaces CHECK (max_workspaces >= 0);
        """
    )


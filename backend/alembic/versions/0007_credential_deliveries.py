"""credential_deliveries: short-lived, encrypted hand-off of generated student passwords.

Additive only. Student accounts are created with a random temporary password. The ARQ worker (not
the web request) emails it later, so the password has to wait somewhere. It waits here, encrypted
with the application key, never in a job payload or a log:

* ``secret_enc`` is wiped (set to NULL) as soon as the email is accepted, and when the row expires
  or is cancelled. Only the Argon2id hash stays on the user for the long term.
* One pending delivery per user (partial unique index) makes retries and double submits safe.
* Tenant table: ENABLE + FORCE row-level security, tenant policy, no DELETE grant.
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0007"
down_revision: str | None = "0006"
branch_labels: None = None
depends_on: None = None


def _x(sql: str) -> None:
    op.execute(sa.text(sql))


def upgrade() -> None:
    _x(
        """
        CREATE TABLE credential_deliveries (
          id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
          tenant_id uuid NOT NULL REFERENCES tenants (id),
          user_id uuid NOT NULL REFERENCES users (id),
          import_job_id uuid,
          email text NOT NULL,
          full_name text NOT NULL,
          secret_enc text,
          status text NOT NULL DEFAULT 'pending',
          attempts integer NOT NULL DEFAULT 0,
          last_error text,
          available_at timestamptz NOT NULL DEFAULT now(),
          expires_at timestamptz NOT NULL,
          sent_at timestamptz,
          created_at timestamptz NOT NULL DEFAULT now(),
          updated_at timestamptz NOT NULL DEFAULT now(),
          CONSTRAINT uq_credential_deliveries_tenant_id_id UNIQUE (tenant_id, id),
          CONSTRAINT fk_credential_deliveries_import_job
            FOREIGN KEY (tenant_id, import_job_id) REFERENCES import_jobs (tenant_id, id),
          CONSTRAINT ck_credential_deliveries_status
            CHECK (status IN ('pending', 'sent', 'failed', 'expired', 'cancelled')),
          CONSTRAINT ck_credential_deliveries_secret
            CHECK (status = 'pending' OR secret_enc IS NULL)
        )
        """
    )
    _x(
        "CREATE UNIQUE INDEX uq_credential_deliveries_pending "
        "ON credential_deliveries (tenant_id, user_id) WHERE status = 'pending'"
    )
    _x(
        "CREATE INDEX ix_credential_deliveries_due "
        "ON credential_deliveries (tenant_id, status, available_at)"
    )
    _x(
        "CREATE INDEX ix_credential_deliveries_job ON credential_deliveries (tenant_id, import_job_id)"
    )
    _x(
        "CREATE TRIGGER trg_credential_deliveries_updated_at BEFORE UPDATE ON credential_deliveries "
        "FOR EACH ROW EXECUTE FUNCTION set_updated_at()"
    )
    _x("ALTER TABLE credential_deliveries ENABLE ROW LEVEL SECURITY")
    _x("ALTER TABLE credential_deliveries FORCE ROW LEVEL SECURITY")
    _x(
        "CREATE POLICY tenant_isolation ON credential_deliveries "
        "USING (tenant_id = app_tenant_id()) WITH CHECK (tenant_id = app_tenant_id())"
    )
    _x("REVOKE ALL ON credential_deliveries FROM lms_app")
    _x("GRANT SELECT, INSERT, UPDATE ON credential_deliveries TO lms_app")


def downgrade() -> None:
    _x("DROP TABLE IF EXISTS credential_deliveries")

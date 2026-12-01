"""Sprint 4: institution settings, richer audit rows, outbox, idempotency keys.

Revision ID: 0004d
Revises: 0004c

Additive only; every new table is tenant-scoped with ENABLE + FORCE row level security, an
explicit ``lms_app`` grant and an ``updated_at`` trigger where it has that column.

* ``institution_settings``: one row per (tenant, key); the keys and their allowed values live in
  code (``modules/institution/settings.py``), the table only stores overrides.
* ``audit_events``: nullable ``before_state`` / ``after_state`` / ``reason`` / ``outcome``.
  The table is append-only (no UPDATE even for the owner), so existing rows keep ``outcome``
  NULL; readers treat NULL as ``denied`` for ``*_denied`` actions and ``success`` otherwise.
* ``outbox_events``: domain events written in the same transaction as the change, dispatched by
  the worker one tenant at a time (the worker binds the tenant explicitly).
* ``idempotency_keys``: replay protection for create requests, per (tenant, user, key).
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0004d"
down_revision: str | None = "0004c"
branch_labels: None = None
depends_on: None = None


def _x(sql: str) -> None:
    op.execute(sa.text(sql))


def _rls(table: str, grants: str) -> None:
    _x(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
    _x(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
    _x(
        f"CREATE POLICY tenant_isolation ON {table} "
        "USING (tenant_id = app_tenant_id()) WITH CHECK (tenant_id = app_tenant_id())"
    )
    _x(f"REVOKE ALL ON {table} FROM lms_app")
    _x(f"GRANT {grants} ON {table} TO lms_app")


def upgrade() -> None:
    # ------------------------------------------------------- institution_settings
    _x(
        """
        CREATE TABLE institution_settings (
          tenant_id uuid NOT NULL REFERENCES tenants (id),
          key text NOT NULL,
          value jsonb NOT NULL,
          created_by uuid, updated_by uuid,
          version integer NOT NULL DEFAULT 1,
          created_at timestamptz NOT NULL DEFAULT now(),
          updated_at timestamptz NOT NULL DEFAULT now(),
          PRIMARY KEY (tenant_id, key),
          CONSTRAINT ck_institution_settings_key CHECK (key ~ '^[a-z][a-z0-9_.]{1,79}$')
        )
        """
    )
    _x(
        "CREATE TRIGGER trg_institution_settings_updated_at BEFORE UPDATE ON institution_settings "
        "FOR EACH ROW EXECUTE FUNCTION set_updated_at()"
    )
    _rls("institution_settings", "SELECT, INSERT, UPDATE")

    # --------------------------------------------------------------- audit_events
    _x(
        """
        ALTER TABLE audit_events
          ADD COLUMN before_state jsonb,
          ADD COLUMN after_state jsonb,
          ADD COLUMN reason text,
          ADD COLUMN outcome text
        """
    )
    _x(
        "ALTER TABLE audit_events ADD CONSTRAINT ck_audit_events_outcome "
        "CHECK (outcome IS NULL OR outcome IN ('success', 'denied', 'failed'))"
    )
    _x(
        "CREATE INDEX ix_audit_events_tenant_outcome ON audit_events (tenant_id, occurred_at DESC) "
        "WHERE outcome = 'denied'"
    )

    # --------------------------------------------------------------- outbox_events
    _x(
        """
        CREATE TABLE outbox_events (
          id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
          tenant_id uuid NOT NULL REFERENCES tenants (id),
          event_type text NOT NULL,
          entity_type text,
          entity_id uuid,
          actor_user_id uuid,
          payload jsonb NOT NULL DEFAULT '{}'::jsonb,
          status text NOT NULL DEFAULT 'pending',
          attempts integer NOT NULL DEFAULT 0,
          available_at timestamptz NOT NULL DEFAULT now(),
          processed_at timestamptz,
          last_error text,
          created_at timestamptz NOT NULL DEFAULT now(),
          updated_at timestamptz NOT NULL DEFAULT now(),
          CONSTRAINT uq_outbox_events_tenant_id_id UNIQUE (tenant_id, id),
          CONSTRAINT ck_outbox_events_status CHECK (status IN ('pending', 'processed', 'failed'))
        )
        """
    )
    _x(
        "CREATE INDEX ix_outbox_events_pending ON outbox_events (tenant_id, available_at) "
        "WHERE status = 'pending'"
    )
    _x(
        "CREATE TRIGGER trg_outbox_events_updated_at BEFORE UPDATE ON outbox_events "
        "FOR EACH ROW EXECUTE FUNCTION set_updated_at()"
    )
    _rls("outbox_events", "SELECT, INSERT, UPDATE")

    # ------------------------------------------------------------ idempotency_keys
    _x(
        """
        CREATE TABLE idempotency_keys (
          tenant_id uuid NOT NULL REFERENCES tenants (id),
          user_id uuid NOT NULL,
          key text NOT NULL,
          method text NOT NULL,
          path text NOT NULL,
          request_hash text NOT NULL,
          status_code integer NOT NULL,
          response jsonb NOT NULL,
          created_at timestamptz NOT NULL DEFAULT now(),
          PRIMARY KEY (tenant_id, user_id, key),
          CONSTRAINT ck_idempotency_keys_key CHECK (char_length(key) BETWEEN 1 AND 128)
        )
        """
    )
    _x("CREATE INDEX ix_idempotency_keys_created ON idempotency_keys (tenant_id, created_at)")
    _rls("idempotency_keys", "SELECT, INSERT, DELETE")


def downgrade() -> None:
    for stmt in (
        "DROP TABLE IF EXISTS idempotency_keys",
        "DROP TABLE IF EXISTS outbox_events",
        "DROP INDEX IF EXISTS ix_audit_events_tenant_outcome",
        "ALTER TABLE audit_events DROP CONSTRAINT IF EXISTS ck_audit_events_outcome",
        "ALTER TABLE audit_events DROP COLUMN before_state, DROP COLUMN after_state, "
        "DROP COLUMN reason, DROP COLUMN outcome",
        "DROP TABLE IF EXISTS institution_settings",
    ):
        _x(stmt)

"""Tenant-context helper functions and generic trigger functions.

Revision ID: 0001
Revises:
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # The roles are created by infra/db/bootstrap_roles.sh (ADR-0016), never by migrations.
    op.execute(
        """
        DO $$
        BEGIN
            IF (SELECT count(*) FROM pg_roles
                WHERE rolname IN ('agnohire_migrator', 'agnohire_app', 'agnohire_platform')) <> 3 THEN
                RAISE EXCEPTION
                    'database roles missing: run infra/db/bootstrap_roles.sh as the superuser first';
            END IF;
        END $$;
        """
    )

    # --- Tenant context readers -------------------------------------------------------------
    # The context is three transaction-local settings (set with set_config(..., true)).
    # Unset or empty => NULL => comparisons are never true => RLS returns no rows (fail closed).
    # A malformed value raises (22P02), which is also fail closed.
    for fn, setting in (
        ("app_organization_id", "app.organization_id"),
        ("app_workspace_id", "app.workspace_id"),
        ("app_user_id", "app.user_id"),
    ):
        op.execute(
            f"""
            CREATE FUNCTION {fn}() RETURNS uuid
            LANGUAGE sql STABLE PARALLEL SAFE
            SET search_path = pg_catalog, pg_temp
            AS $$ SELECT NULLIF(current_setting('{setting}', true), '')::uuid $$;
            """
        )
        op.execute(f"REVOKE ALL ON FUNCTION {fn}() FROM PUBLIC")
        op.execute(
            f"GRANT EXECUTE ON FUNCTION {fn}() TO agnohire_app, agnohire_platform"
        )

    # --- Generic trigger functions ----------------------------------------------------------
    # Rejects UPDATEs that change any listed column (used for ids, tenant keys and codes).
    op.execute(
        """
        CREATE FUNCTION prevent_column_change() RETURNS trigger
        LANGUAGE plpgsql
        SET search_path = pg_catalog, pg_temp
        AS $$
        DECLARE
            col text;
        BEGIN
            FOREACH col IN ARRAY TG_ARGV LOOP
                IF to_jsonb(NEW) -> col IS DISTINCT FROM to_jsonb(OLD) -> col THEN
                    RAISE EXCEPTION 'column "%" of table "%" is immutable', col, TG_TABLE_NAME
                        USING ERRCODE = 'restrict_violation';
                END IF;
            END LOOP;
            RETURN NEW;
        END
        $$;
        """
    )

    # Optimistic-locking version and updated_at are maintained by the database.
    op.execute(
        """
        CREATE FUNCTION touch_row() RETURNS trigger
        LANGUAGE plpgsql
        SET search_path = pg_catalog, pg_temp
        AS $$
        BEGIN
            NEW.version := OLD.version + 1;
            NEW.updated_at := now();
            RETURN NEW;
        END
        $$;
        """
    )


def downgrade() -> None:
    op.execute("DROP FUNCTION IF EXISTS touch_row()")
    op.execute("DROP FUNCTION IF EXISTS prevent_column_change()")
    op.execute("DROP FUNCTION IF EXISTS app_user_id()")
    op.execute("DROP FUNCTION IF EXISTS app_workspace_id()")
    op.execute("DROP FUNCTION IF EXISTS app_organization_id()")

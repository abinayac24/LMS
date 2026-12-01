"""users: global identity (no authentication logic, no credentials).

Policies that depend on the membership tables are added in 0004; until then RLS is enabled and
forced with no app policy, so the app role sees nothing (fail closed).

Revision ID: 0002
Revises: 0001
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        r"""
        CREATE TABLE users (
            id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            email       text NOT NULL,
            full_name   text NOT NULL,
            status      text NOT NULL DEFAULT 'ACTIVE',
            created_at  timestamptz NOT NULL DEFAULT now(),
            updated_at  timestamptz NOT NULL DEFAULT now(),
            created_by  uuid REFERENCES users (id),
            updated_by  uuid REFERENCES users (id),
            deleted_at  timestamptz,
            version     integer NOT NULL DEFAULT 1,
            CONSTRAINT ck_users_email CHECK (email = lower(btrim(email)) AND email ~ '^[^@\s]+@[^@\s]+$'),
            CONSTRAINT ck_users_full_name CHECK (btrim(full_name) <> ''),
            CONSTRAINT ck_users_status CHECK (status IN ('INVITED', 'ACTIVE', 'SUSPENDED', 'DEACTIVATED'))
        );
        CREATE UNIQUE INDEX uq_users_email_active ON users (email) WHERE deleted_at IS NULL;

        CREATE TRIGGER trg_users_touch BEFORE UPDATE ON users
            FOR EACH ROW EXECUTE FUNCTION touch_row();
        CREATE TRIGGER trg_users_immutable BEFORE UPDATE ON users
            FOR EACH ROW EXECUTE FUNCTION prevent_column_change('id');

        ALTER TABLE users ENABLE ROW LEVEL SECURITY;
        ALTER TABLE users FORCE ROW LEVEL SECURITY;

        -- App role: read only (which rows: policy in 0004). Users are created by the platform path.
        GRANT SELECT ON users TO agnohire_app;

        -- Platform role: explicit column allow-list (ADR-0018). Future sensitive columns
        -- (credentials, PII) get NO grant here unless a migration adds one deliberately.
        GRANT SELECT (id, email, full_name, status, created_at, updated_at, created_by,
                      updated_by, deleted_at, version) ON users TO agnohire_platform;
        GRANT INSERT (email, full_name, status, created_by, updated_by) ON users TO agnohire_platform;
        GRANT UPDATE (full_name, status, updated_by, deleted_at) ON users TO agnohire_platform;

        CREATE POLICY users_platform_select ON users FOR SELECT TO agnohire_platform USING (true);
        CREATE POLICY users_platform_insert ON users FOR INSERT TO agnohire_platform WITH CHECK (true);
        CREATE POLICY users_platform_update ON users FOR UPDATE TO agnohire_platform
            USING (true) WITH CHECK (true);
        """
    )


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS users")

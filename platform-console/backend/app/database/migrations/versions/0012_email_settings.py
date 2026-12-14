"""Email delivery settings (Notification Management, ADR-0041).

1. `notification.view_settings` and `notification.update_settings` join the catalog and are granted
   to the `platform_owner` system role ONLY (the security admin and auditor do not get them; a
   custom role can be given them within the escalation rules).
2. `email_settings`: ONE row (the singleton check) holding the SMTP host, port, connection
   security, optional login and sender address. The password is stored only as an authenticated
   encryption token (`password_encrypted`, Fernet, key from the server environment); no API ever
   returns it. Only `agnohire_platform` can touch the table: the app and auth roles hold no
   privilege on it, so tenant code can neither read a mail credential nor change where mail goes.
   Rows are changed, never silently replaced: `version` and `updated_at` are maintained by the
   database like every other mutable table.

Revision ID: 0012
Revises: 0011
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0012"
down_revision: str | None = "0011"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

NEW_PERMISSIONS: list[tuple[str, str]] = [
    ("notification.view_settings", "View email delivery settings"),
    (
        "notification.update_settings",
        "Change email delivery settings and send a test email",
    ),
]
GRANTED_TO_OWNER_ONLY = "platform_owner"


def _run(sql: str, **params: object):  # type: ignore[no-untyped-def]
    return op.get_bind().execute(sa.text(sql), params)


def upgrade() -> None:
    # Seed as the migrator: both tables are NO FORCE for this transaction only (see 0009, 0011).
    op.execute(
        "ALTER TABLE roles NO FORCE ROW LEVEL SECURITY;"
        " ALTER TABLE role_permissions NO FORCE ROW LEVEL SECURITY"
    )
    for code, description in NEW_PERMISSIONS:
        _run(
            "INSERT INTO permissions (code, description) VALUES (:code, :d)",
            code=code,
            d=description,
        )
        result = _run(
            "INSERT INTO role_permissions (role_id, permission_id)"
            " SELECT r.id, p.id FROM roles r, permissions p"
            " WHERE r.scope = 'platform' AND r.is_system AND r.deleted_at IS NULL"
            " AND r.code = :role AND p.code = :code",
            role=GRANTED_TO_OWNER_ONLY,
            code=code,
        )
        if result.rowcount != 1:
            raise RuntimeError(
                f"seed mismatch for {code}: linked {result.rowcount} roles"
            )
    op.execute(
        "ALTER TABLE roles FORCE ROW LEVEL SECURITY;"
        " ALTER TABLE role_permissions FORCE ROW LEVEL SECURITY"
    )

    op.execute(
        r"""
        CREATE TABLE email_settings (
            id                 boolean PRIMARY KEY DEFAULT true,
            host               text NOT NULL,
            port               integer NOT NULL,
            security           text NOT NULL,
            username           text,
            password_encrypted text,
            mail_from          text NOT NULL,
            version            integer NOT NULL DEFAULT 1,
            created_at         timestamptz NOT NULL DEFAULT now(),
            updated_at         timestamptz NOT NULL DEFAULT now(),
            created_by         uuid REFERENCES users (id),
            updated_by         uuid REFERENCES users (id),
            CONSTRAINT ck_email_settings_singleton CHECK (id),
            CONSTRAINT ck_email_settings_host
                CHECK (char_length(host) BETWEEN 1 AND 253 AND host ~ '^[A-Za-z0-9._-]+$'),
            CONSTRAINT ck_email_settings_port CHECK (port BETWEEN 1 AND 65535),
            CONSTRAINT ck_email_settings_security CHECK (security IN ('none', 'starttls', 'ssl')),
            CONSTRAINT ck_email_settings_username CHECK (char_length(username) BETWEEN 1 AND 255),
            CONSTRAINT ck_email_settings_password
                CHECK (char_length(password_encrypted) BETWEEN 1 AND 4096),
            -- A login needs both halves: a username without a password (or the reverse) is a
            -- half-configured account the sender could never use.
            CONSTRAINT ck_email_settings_login_pair
                CHECK ((username IS NULL) = (password_encrypted IS NULL)),
            CONSTRAINT ck_email_settings_mail_from
                CHECK (char_length(mail_from) BETWEEN 3 AND 254 AND mail_from ~ '^[^@\s]+@[^@\s]+$')
        );
        CREATE TRIGGER trg_email_settings_touch BEFORE UPDATE ON email_settings
            FOR EACH ROW EXECUTE FUNCTION touch_row();
        CREATE TRIGGER trg_email_settings_immutable BEFORE UPDATE ON email_settings
            FOR EACH ROW EXECUTE FUNCTION prevent_column_change('id', 'created_at', 'created_by');

        ALTER TABLE email_settings ENABLE ROW LEVEL SECURITY;
        ALTER TABLE email_settings FORCE ROW LEVEL SECURITY;
        -- Platform administration only. No grant at all for agnohire_app or agnohire_auth.
        GRANT SELECT, INSERT, UPDATE, DELETE ON email_settings TO agnohire_platform;
        CREATE POLICY email_settings_platform_all ON email_settings FOR ALL TO agnohire_platform
            USING (true) WITH CHECK (true);
        """
    )


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS email_settings")
    op.execute("ALTER TABLE role_permissions NO FORCE ROW LEVEL SECURITY")
    for code, _description in NEW_PERMISSIONS:
        _run(
            "DELETE FROM role_permissions WHERE permission_id IN"
            " (SELECT id FROM permissions WHERE code = :code)",
            code=code,
        )
        _run("DELETE FROM permissions WHERE code = :code", code=code)
    op.execute("ALTER TABLE role_permissions FORCE ROW LEVEL SECURITY")

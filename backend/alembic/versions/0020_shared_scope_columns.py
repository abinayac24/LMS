"""Shared RBAC, step 1: additive scope columns (platform 5172 and institution 5173 share tables).

Revision ID: 0020
Revises: 0019

Purely additive; every existing row keeps its meaning (``scope = 'tenant'``).

* ``permissions.audience`` ('tenant' | 'platform') + ``UNIQUE (id, audience)``: lets a composite FK
  in ``role_permissions`` prove that a permission belongs to the same side as its role.
* ``roles.scope`` ('tenant' | 'platform') + ``UNIQUE (id, scope)``: same purpose, other end of the FK.
* ``role_permissions.scope``: the side of the link (mirrors the role and the permission).
* ``tenants.provisioning_status``: pending / provisioning / ready / failed (existing rows: ready).
* ``platform_admins``: ``must_change_password``, ``version`` and the ``invited`` status.

Step 2 (0021) loosens ``tenant_id`` and rewrites the policies; step 3 (0022) adds the new tables.
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0020"
down_revision: str | None = "0019"
branch_labels: None = None
depends_on: None = None


def _x(sql: str) -> None:
    op.execute(sa.text(sql))


def upgrade() -> None:
    _x("ALTER TABLE permissions ADD COLUMN audience text NOT NULL DEFAULT 'tenant'")
    _x(
        "ALTER TABLE permissions ADD CONSTRAINT ck_permissions_audience "
        "CHECK (audience IN ('tenant', 'platform'))"
    )
    _x("ALTER TABLE permissions ADD CONSTRAINT uq_permissions_id_audience UNIQUE (id, audience)")

    _x("ALTER TABLE roles ADD COLUMN scope text NOT NULL DEFAULT 'tenant'")
    _x("ALTER TABLE roles ADD CONSTRAINT ck_roles_scope CHECK (scope IN ('tenant', 'platform'))")
    _x("ALTER TABLE roles ADD CONSTRAINT uq_roles_id_scope UNIQUE (id, scope)")

    _x("ALTER TABLE role_permissions ADD COLUMN scope text NOT NULL DEFAULT 'tenant'")
    _x(
        "ALTER TABLE role_permissions ADD CONSTRAINT ck_role_permissions_scope "
        "CHECK (scope IN ('tenant', 'platform'))"
    )

    _x("ALTER TABLE tenants ADD COLUMN provisioning_status text NOT NULL DEFAULT 'ready'")
    _x(
        "ALTER TABLE tenants ADD CONSTRAINT ck_tenants_provisioning_status "
        "CHECK (provisioning_status IN ('pending', 'provisioning', 'ready', 'failed'))"
    )

    _x("ALTER TABLE platform_admins ADD COLUMN must_change_password boolean NOT NULL DEFAULT false")
    _x("ALTER TABLE platform_admins ADD COLUMN version integer NOT NULL DEFAULT 1")
    _x("ALTER TABLE platform_admins DROP CONSTRAINT ck_platform_admins_status")
    _x(
        "ALTER TABLE platform_admins ADD CONSTRAINT ck_platform_admins_status "
        "CHECK (status IN ('invited', 'active', 'disabled'))"
    )


def downgrade() -> None:
    _x("UPDATE platform_admins SET status = 'disabled' WHERE status = 'invited'")
    _x("ALTER TABLE platform_admins DROP CONSTRAINT ck_platform_admins_status")
    _x(
        "ALTER TABLE platform_admins ADD CONSTRAINT ck_platform_admins_status "
        "CHECK (status IN ('active', 'disabled'))"
    )
    _x("ALTER TABLE platform_admins DROP COLUMN IF EXISTS version")
    _x("ALTER TABLE platform_admins DROP COLUMN IF EXISTS must_change_password")
    _x("ALTER TABLE tenants DROP CONSTRAINT IF EXISTS ck_tenants_provisioning_status")
    _x("ALTER TABLE tenants DROP COLUMN IF EXISTS provisioning_status")
    _x("ALTER TABLE role_permissions DROP CONSTRAINT IF EXISTS ck_role_permissions_scope")
    _x("ALTER TABLE role_permissions DROP COLUMN IF EXISTS scope")
    _x("ALTER TABLE roles DROP CONSTRAINT IF EXISTS uq_roles_id_scope")
    _x("ALTER TABLE roles DROP CONSTRAINT IF EXISTS ck_roles_scope")
    _x("ALTER TABLE roles DROP COLUMN IF EXISTS scope")
    _x("ALTER TABLE permissions DROP CONSTRAINT IF EXISTS uq_permissions_id_audience")
    _x("ALTER TABLE permissions DROP CONSTRAINT IF EXISTS ck_permissions_audience")
    _x("ALTER TABLE permissions DROP COLUMN IF EXISTS audience")

"""role_assignments, role templates, and the seeded permission catalog.

Authorization is permission-based and configurable, never tied to role names (spec section 4).
Everything below is DATA: the permission catalog, the platform system roles, and the role
templates that organizations and workspaces instantiate into their own `roles` rows. Adding a
resource or a template later is a new migration with new rows, not a code change.

Seeding runs as the migrator, which FORCE ROW LEVEL SECURITY would also bind, so the two existing
tables that receive seed rows (roles, role_permissions) are switched to NO FORCE for the duration
of this migration's transaction and forced again before it commits. Nothing else can observe the
window: the ALTERs hold an exclusive lock until commit.

Role assignment shape (consumed by the Step 3 engine):
  - scope platform | organization | workspace, with the same scope matrix and composite keys as
    `roles`; the three composite foreign keys to `roles` make the database refuse an assignment
    whose role belongs to another scope, organization or workspace.
  - resource_ids: ABAC allow-list per resource type, e.g. {"subject": ["<uuid>", ...]}: the
    assignment's permissions apply only to those resources ("manage this subject, not all").
  - role_permissions.conditions: per-permission ABAC conditions (format defined by the engine in
    Step 3; every seeded row starts with {}).

Revision ID: 0009
Revises: 0008
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0009"
down_revision: str | None = "0008"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_FULL = ("view", "view_all", "create", "update", "update_all", "delete", "manage")
RESOURCE_VERBS: dict[str, tuple[str, ...]] = {
    "organization": (*_FULL, "configure", "export"),
    "workspace": (*_FULL, "configure", "export"),
    "institution": (*_FULL, "configure"),
    "user": (*_FULL, "export"),
    "membership": _FULL,
    "invitation": ("view", "view_all", "create", "update", "delete", "manage"),
    "role": _FULL,
    "role_assignment": ("view", "view_all", "create", "update", "delete", "manage"),
    "session": ("view", "view_all", "delete", "delete_all", "manage"),
    "audit_event": ("view", "view_all", "export"),
}
CATALOG: list[str] = [
    f"{res}.{verb}" for res, verbs in RESOURCE_VERBS.items() for verb in verbs
]


def _all_of(*resources: str) -> list[str]:
    return [c for c in CATALOG if c.split(".")[0] in resources]


# Platform system roles: real rows (platform scope has no organization to instantiate into).
# (code, name, permission codes)
PLATFORM_ROLES: list[tuple[str, str, list[str]]] = [
    ("platform_owner", "Platform Owner", list(CATALOG)),
    (
        "platform_security_admin",
        "Platform Security Admin",
        [
            *_all_of("audit_event", "session", "invitation"),
            "user.view",
            "user.view_all",
            "role.view",
            "role.view_all",
            "role_assignment.view",
            "role_assignment.view_all",
            "organization.view_all",
            "workspace.view_all",
        ],
    ),
    (
        "platform_auditor",
        "Platform Auditor",
        [
            "audit_event.view",
            "audit_event.view_all",
            "audit_event.export",
            "organization.view_all",
            "workspace.view_all",
            "institution.view_all",
            "user.view_all",
        ],
    ),
]

# Templates copied into per-organization / per-workspace `roles` rows. Organization membership
# grants no workspace DATA access, so the organization template reads workspace registry rows only.
# (scope, code, name, description, permission codes)
ROLE_TEMPLATES: list[tuple[str, str, str, str, list[str]]] = [
    (
        "organization",
        "organization_admin",
        "Organization Admin",
        "Manages the organization profile, its administrators and its workspace registry.",
        [
            "organization.view",
            "organization.update",
            "organization.configure",
            "workspace.view_all",
            "institution.view_all",
            "user.view_all",
            "membership.view_all",
            "membership.create",
            "membership.update",
            "membership.delete",
            "invitation.view_all",
            "invitation.create",
            "invitation.update",
            "invitation.delete",
            "role.view_all",
            "role.create",
            "role.update",
            "role.delete",
            "role_assignment.view_all",
            "role_assignment.create",
            "role_assignment.update",
            "role_assignment.delete",
            "audit_event.view_all",
        ],
    ),
    (
        "workspace",
        "workspace_admin",
        "Workspace Admin",
        "Administers one workspace: members, roles, invitations and configuration.",
        [
            "workspace.view",
            "workspace.update",
            "workspace.configure",
            "institution.view_all",
            "institution.create",
            "institution.update_all",
            "institution.configure",
            "user.view_all",
            "user.create",
            "membership.view_all",
            "membership.create",
            "membership.update_all",
            "membership.delete",
            "invitation.view_all",
            "invitation.create",
            "invitation.update",
            "invitation.delete",
            "role.view_all",
            "role.create",
            "role.update_all",
            "role.delete",
            "role_assignment.view_all",
            "role_assignment.create",
            "role_assignment.update",
            "role_assignment.delete",
            "session.view_all",
            "audit_event.view_all",
            "audit_event.export",
        ],
    ),
    (
        "workspace",
        "workspace_member",
        "Workspace Member",
        "Baseline access to the workspace the person belongs to.",
        ["workspace.view", "institution.view", "user.view"],
    ),
]


def _run(sql: str, **params: object):  # type: ignore[no-untyped-def]
    return op.get_bind().execute(sa.text(sql), params)


def _sql_list(values: Sequence[str]) -> str:
    """A SQL literal list of constants from this file (never user input)."""
    return ", ".join("'" + v.replace("'", "''") + "'" for v in values)


def _insert_permission_links(sql: str, codes: list[str], **params: object) -> None:
    """Run an INSERT ... SELECT that links `codes`; fail loudly if any code is not in the catalog."""
    statement = sa.text(sql).bindparams(sa.bindparam("codes", expanding=True))
    result = op.get_bind().execute(statement, {"codes": codes, **params})
    if result.rowcount != len(codes):
        raise RuntimeError(
            f"seed mismatch: expected {len(codes)} permission links, got {result.rowcount}"
        )


def upgrade() -> None:
    op.execute(
        r"""
        -- The three composite foreign keys below (role_assignments, invitations) need these.
        ALTER TABLE roles
            ADD CONSTRAINT uq_roles_id_scope UNIQUE (id, scope),
            ADD CONSTRAINT uq_roles_id_organization UNIQUE (id, organization_id),
            ADD CONSTRAINT uq_roles_id_workspace UNIQUE (id, workspace_id);

        ALTER TABLE role_permissions
            ADD COLUMN conditions jsonb NOT NULL DEFAULT '{}'::jsonb,
            ADD CONSTRAINT ck_role_permissions_conditions
                CHECK (jsonb_typeof(conditions) = 'object');

        -- =============================== role_assignments ====================================
        CREATE TABLE role_assignments (
            id                uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            user_id           uuid NOT NULL,
            user_account_type text NOT NULL,
            role_id           uuid NOT NULL,
            scope             text NOT NULL,
            organization_id   uuid REFERENCES organizations (id),
            workspace_id      uuid,
            resource_ids      jsonb NOT NULL DEFAULT '{}'::jsonb,
            status            text NOT NULL DEFAULT 'ACTIVE',
            expires_at        timestamptz,
            created_at        timestamptz NOT NULL DEFAULT now(),
            updated_at        timestamptz NOT NULL DEFAULT now(),
            created_by        uuid REFERENCES users (id),
            updated_by        uuid REFERENCES users (id),
            deleted_at        timestamptz,
            version           integer NOT NULL DEFAULT 1,
            -- A platform role needs a platform account, any other role a tenant account.
            CONSTRAINT fk_role_assignments_user_type
                FOREIGN KEY (user_id, user_account_type) REFERENCES users (id, account_type),
            CONSTRAINT fk_role_assignments_workspace_organization
                FOREIGN KEY (workspace_id, organization_id)
                REFERENCES workspaces (id, organization_id),
            -- The role must have the same scope / organization / workspace as the assignment.
            -- MATCH SIMPLE skips a key with a NULL column, which is exactly right here: platform
            -- roles have no organization, organization roles have no workspace.
            CONSTRAINT fk_role_assignments_role_scope
                FOREIGN KEY (role_id, scope) REFERENCES roles (id, scope),
            CONSTRAINT fk_role_assignments_role_organization
                FOREIGN KEY (role_id, organization_id) REFERENCES roles (id, organization_id),
            CONSTRAINT fk_role_assignments_role_workspace
                FOREIGN KEY (role_id, workspace_id) REFERENCES roles (id, workspace_id),
            CONSTRAINT ck_role_assignments_scope_matrix CHECK (
                (scope = 'platform' AND organization_id IS NULL AND workspace_id IS NULL)
                OR (scope = 'organization' AND organization_id IS NOT NULL AND workspace_id IS NULL)
                OR (scope = 'workspace' AND organization_id IS NOT NULL AND workspace_id IS NOT NULL)),
            CONSTRAINT ck_role_assignments_account_scope
                CHECK ((scope = 'platform') = (user_account_type = 'PLATFORM')),
            CONSTRAINT ck_role_assignments_status CHECK (status IN ('ACTIVE', 'SUSPENDED', 'REVOKED')),
            CONSTRAINT ck_role_assignments_resource_ids CHECK (jsonb_typeof(resource_ids) = 'object')
        );
        CREATE INDEX ix_role_assignments_user_id ON role_assignments (user_id);
        CREATE INDEX ix_role_assignments_role_id ON role_assignments (role_id);
        CREATE INDEX ix_role_assignments_organization_id ON role_assignments (organization_id);
        CREATE INDEX ix_role_assignments_workspace_id ON role_assignments (workspace_id);
        CREATE UNIQUE INDEX uq_role_assignments_active
            ON role_assignments (user_id, role_id) WHERE deleted_at IS NULL;

        CREATE TRIGGER trg_role_assignments_touch BEFORE UPDATE ON role_assignments
            FOR EACH ROW EXECUTE FUNCTION touch_row();
        CREATE TRIGGER trg_role_assignments_immutable BEFORE UPDATE ON role_assignments
            FOR EACH ROW EXECUTE FUNCTION prevent_column_change(
                'id', 'user_id', 'user_account_type', 'role_id', 'scope', 'organization_id',
                'workspace_id');

        ALTER TABLE role_assignments ENABLE ROW LEVEL SECURITY;
        ALTER TABLE role_assignments FORCE ROW LEVEL SECURITY;
        GRANT SELECT, INSERT, UPDATE ON role_assignments TO agnohire_app;
        GRANT SELECT, INSERT, UPDATE ON role_assignments TO agnohire_platform;
        -- Workspace context: that workspace's assignments. Writes also require the assignee to be
        -- an ACTIVE member of the workspace, so an assignment never outlives or precedes membership.
        CREATE POLICY ra_app_workspace ON role_assignments FOR ALL TO agnohire_app
            USING (scope = 'workspace' AND workspace_id = app_workspace_id()
                   AND organization_id = app_organization_id())
            WITH CHECK (
                scope = 'workspace' AND workspace_id = app_workspace_id()
                AND organization_id = app_organization_id()
                AND EXISTS (
                    SELECT 1 FROM workspace_memberships wm
                    WHERE wm.workspace_id = role_assignments.workspace_id
                      AND wm.organization_id = role_assignments.organization_id
                      AND wm.user_id = role_assignments.user_id
                      AND wm.status = 'ACTIVE' AND wm.deleted_at IS NULL));
        -- A user reads their OWN assignments in a user-only context, so the middleware can learn
        -- which organizations/workspaces/platform roles to look at before a context is chosen.
        -- Own rows only, SELECT only. No organization-context branch (org admins manage
        -- organization-scope assignments in Phase 5, with their own reviewed policy).
        CREATE POLICY ra_app_self_select ON role_assignments FOR SELECT TO agnohire_app
            USING (user_id = app_user_id());
        CREATE POLICY ra_platform_all ON role_assignments FOR ALL TO agnohire_platform
            USING (true) WITH CHECK (true);

        -- ====================== role templates (global catalog, no tenant data) ==============
        CREATE TABLE role_templates (
            id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            scope       text NOT NULL,
            code        text NOT NULL,
            name        text NOT NULL,
            description text NOT NULL DEFAULT '',
            created_at  timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT uq_role_templates_scope_code UNIQUE (scope, code),
            CONSTRAINT ck_role_templates_scope CHECK (scope IN ('organization', 'workspace')),
            CONSTRAINT ck_role_templates_code CHECK (code ~ '^[a-z][a-z0-9_]{1,63}$'),
            CONSTRAINT ck_role_templates_name CHECK (btrim(name) <> '')
        );
        CREATE TABLE role_template_permissions (
            template_id   uuid NOT NULL REFERENCES role_templates (id),
            permission_id uuid NOT NULL REFERENCES permissions (id),
            conditions    jsonb NOT NULL DEFAULT '{}'::jsonb,
            PRIMARY KEY (template_id, permission_id),
            CONSTRAINT ck_role_template_permissions_conditions
                CHECK (jsonb_typeof(conditions) = 'object')
        );
        CREATE INDEX ix_role_template_permissions_permission_id
            ON role_template_permissions (permission_id);
        """
    )

    # --------------------------------- seed data (as the migrator) ----------------------------
    op.execute(
        "ALTER TABLE roles NO FORCE ROW LEVEL SECURITY;"
        " ALTER TABLE role_permissions NO FORCE ROW LEVEL SECURITY"
    )
    for code in CATALOG:
        resource, verb = code.split(".")
        _run(
            "INSERT INTO permissions (code, description) VALUES (:code, :description)",
            code=code,
            description=f"{verb.replace('_', ' ')} {resource.replace('_', ' ')}".capitalize(),
        )
    for code, name, permission_codes in PLATFORM_ROLES:
        _run(
            "INSERT INTO roles (scope, code, name, is_system) VALUES ('platform', :code, :name, true)",
            code=code,
            name=name,
        )
        _insert_permission_links(
            "INSERT INTO role_permissions (role_id, permission_id)"
            " SELECT r.id, p.id FROM roles r, permissions p"
            " WHERE r.scope = 'platform' AND r.code = :role AND p.code IN :codes",
            permission_codes,
            role=code,
        )
    op.execute(
        "ALTER TABLE roles FORCE ROW LEVEL SECURITY;"
        " ALTER TABLE role_permissions FORCE ROW LEVEL SECURITY"
    )

    for scope, code, name, description, permission_codes in ROLE_TEMPLATES:
        _run(
            "INSERT INTO role_templates (scope, code, name, description)"
            " VALUES (:scope, :code, :name, :description)",
            scope=scope,
            code=code,
            name=name,
            description=description,
        )
        _insert_permission_links(
            "INSERT INTO role_template_permissions (template_id, permission_id)"
            " SELECT t.id, p.id FROM role_templates t, permissions p"
            " WHERE t.scope = :scope AND t.code = :template AND p.code IN :codes",
            permission_codes,
            scope=scope,
            template=code,
        )

    # Templates are a global catalog: readable by any real context, writable by no runtime role.
    op.execute(
        """
        ALTER TABLE role_templates ENABLE ROW LEVEL SECURITY;
        ALTER TABLE role_templates FORCE ROW LEVEL SECURITY;
        ALTER TABLE role_template_permissions ENABLE ROW LEVEL SECURITY;
        ALTER TABLE role_template_permissions FORCE ROW LEVEL SECURITY;
        GRANT SELECT ON role_templates, role_template_permissions
            TO agnohire_app, agnohire_platform;
        -- Like platform roles: some context must exist, so "no context" still returns no rows.
        CREATE POLICY rt_app_select ON role_templates FOR SELECT TO agnohire_app
            USING (app_organization_id() IS NOT NULL OR app_user_id() IS NOT NULL);
        CREATE POLICY rtp_app_select ON role_template_permissions FOR SELECT TO agnohire_app
            USING (app_organization_id() IS NOT NULL OR app_user_id() IS NOT NULL);
        CREATE POLICY rt_platform_select ON role_templates FOR SELECT TO agnohire_platform
            USING (true);
        CREATE POLICY rtp_platform_select ON role_template_permissions FOR SELECT
            TO agnohire_platform USING (true);
        """
    )


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS role_template_permissions")
    op.execute("DROP TABLE IF EXISTS role_templates")
    op.execute("DROP TABLE IF EXISTS role_assignments")

    op.execute(
        "ALTER TABLE roles NO FORCE ROW LEVEL SECURITY;"
        " ALTER TABLE role_permissions NO FORCE ROW LEVEL SECURITY"
    )
    platform_codes = _sql_list([code for code, _name, _perms in PLATFORM_ROLES])
    _run(
        "DELETE FROM role_permissions WHERE role_id IN"
        f" (SELECT id FROM roles WHERE scope = 'platform' AND code IN ({platform_codes}))"
    )
    _run(
        f"DELETE FROM roles WHERE scope = 'platform' AND is_system AND code IN ({platform_codes})"
    )
    _run(f"DELETE FROM permissions WHERE code IN ({_sql_list(CATALOG)})")
    op.execute(
        "ALTER TABLE roles FORCE ROW LEVEL SECURITY;"
        " ALTER TABLE role_permissions FORCE ROW LEVEL SECURITY"
    )

    op.execute(
        """
        ALTER TABLE role_permissions
            DROP CONSTRAINT ck_role_permissions_conditions,
            DROP COLUMN conditions;
        ALTER TABLE roles
            DROP CONSTRAINT uq_roles_id_workspace,
            DROP CONSTRAINT uq_roles_id_organization,
            DROP CONSTRAINT uq_roles_id_scope;
        """
    )

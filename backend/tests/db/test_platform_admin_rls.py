"""Migration 0011: platform session administration, hidden custom platform roles, and immutable
system roles (ADR-0036, ADR-0037).

Each test runs in ONE superuser transaction that is always rolled back: fixture rows are inserted
as the superuser, then `SET LOCAL ROLE` switches to the runtime role under test. RLS policies and
column privileges are evaluated for the current role exactly as on that role's own connection, and
the uncommitted fixture rows never reach other tests.
"""

import uuid
from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any

import psycopg
import pytest

from scripts import seed_test_tenants as s
from tests.db.helpers import RESTRICT_VIOLATION, RLS_OR_PRIVILEGE, expect_pg_error, run

SYSTEM_PLATFORM_ROLES = {"platform_owner", "platform_security_admin", "platform_auditor"}
RAW_USER_AGENT = "Mozilla/5.0 (X11; Linux x86_64; rv:133.0) Gecko/20100101 Firefox/133.0"

# Exactly what migration 0011 grants the platform role on auth_sessions (ADR-0036).
PLATFORM_SESSION_SELECT = {
    "id",
    "user_id",
    "audience",
    "created_at",
    "last_used_at",
    "expires_at",
    "revoked_at",
    "revoked_reason",
    "user_agent",
}
PLATFORM_SESSION_UPDATE = {"revoked_at", "revoked_reason"}


@dataclass(frozen=True)
class World:
    platform_user: uuid.UUID
    platform_session: uuid.UUID
    second_platform_session: uuid.UUID
    # A 'platform'-audience row owned by a TENANT account: impossible through login (ADR-0024),
    # inserted here only to prove the policy also checks the account type.
    tenant_user_platform_session: uuid.UUID
    custom_role: uuid.UUID


def as_role(
    conn: "psycopg.Connection[Any]",
    role: str,
    *,
    organization_id: uuid.UUID | None = None,
    workspace_id: uuid.UUID | None = None,
    user_id: uuid.UUID | None = None,
) -> None:
    """Switch this transaction to a runtime role (and, for the app role, a tenant context)."""
    assert role in ("agnohire_app", "agnohire_platform")
    run(conn, f"SET LOCAL ROLE {role}")
    run(
        conn,
        "SELECT set_config('app.organization_id', %s, true),"
        " set_config('app.workspace_id', %s, true), set_config('app.user_id', %s, true)",
        tuple(str(v) if v else "" for v in (organization_id, workspace_id, user_id)),
    )


def back_to_superuser(conn: "psycopg.Connection[Any]") -> None:
    run(conn, "RESET ROLE")


def role_id(conn: "psycopg.Connection[Any]", code: str) -> uuid.UUID:
    row = run(
        conn, "SELECT id FROM roles WHERE scope = 'platform' AND code = %s", (code,)
    ).fetchone()
    assert row is not None, code
    return uuid.UUID(str(row[0]))


def permission_id(conn: "psycopg.Connection[Any]", code: str) -> uuid.UUID:
    row = run(conn, "SELECT id FROM permissions WHERE code = %s", (code,)).fetchone()
    assert row is not None, code
    return uuid.UUID(str(row[0]))


def system_platform_codes(conn: "psycopg.Connection[Any]") -> set[str]:
    rows = run(conn, "SELECT code FROM roles WHERE scope = 'platform' AND is_system").fetchall()
    return {row[0] for row in rows}


def ids(cursor: "psycopg.Cursor[Any]") -> set[uuid.UUID]:
    return {uuid.UUID(str(row[0])) for row in cursor.fetchall()}


@pytest.fixture
def world(admin: "psycopg.Connection[Any]") -> Iterator[World]:
    user, session, second, odd, role = (uuid.uuid4() for _ in range(5))
    run(
        admin,
        "INSERT INTO users (id, email, full_name, status, account_type)"
        " VALUES (%s, %s, 'Platform Person', 'ACTIVE', 'PLATFORM')",
        (user, f"p-{user.hex[:8]}@example.test"),
    )
    run(
        admin,
        "INSERT INTO auth_sessions (id, user_id, audience, expires_at, ip_address, user_agent)"
        " VALUES (%s, %s, 'platform', now() + interval '1 day', '203.0.113.4', %s),"
        " (%s, %s, 'platform', now() + interval '1 day', '203.0.113.5', %s),"
        " (%s, %s, 'platform', now() + interval '1 day', NULL, NULL)",
        (session, user, RAW_USER_AGENT, second, user, RAW_USER_AGENT, odd, s.USER_A1),
    )
    run(
        admin,
        "INSERT INTO roles (id, scope, code, name, is_system)"
        " VALUES (%s, 'platform', %s, 'Custom Support Desk', false)",
        (role, f"custom_{role.hex[:8]}"),
    )
    run(
        admin,
        "INSERT INTO role_permissions (role_id, permission_id) VALUES (%s, %s)",
        (role, permission_id(admin, "user.view_all")),
    )
    yield World(user, session, second, odd, role)


# ------------------------------------ sessions ----------------------------------------------


def test_platform_role_column_grants_on_auth_sessions_are_exactly_the_listed_ones(
    admin: "psycopg.Connection[Any]",
) -> None:
    def granted(privilege: str) -> set[str]:
        return {
            row[0]
            for row in run(
                admin,
                "SELECT column_name FROM information_schema.column_privileges"
                " WHERE grantee = 'agnohire_platform' AND table_name = 'auth_sessions'"
                " AND privilege_type = %s",
                (privilege,),
            ).fetchall()
        }

    assert granted("SELECT") == PLATFORM_SESSION_SELECT
    assert granted("UPDATE") == PLATFORM_SESSION_UPDATE
    assert "ip_address" not in granted("SELECT") and "amr" not in granted("SELECT")
    assert granted("INSERT") == set() and granted("DELETE") == set()


def test_platform_role_sees_only_platform_sessions_of_platform_accounts(
    admin: "psycopg.Connection[Any]", world: World
) -> None:
    as_role(admin, "agnohire_platform")
    visible = ids(run(admin, "SELECT id FROM auth_sessions"))
    assert visible == {world.platform_session, world.second_platform_session}
    # Seeded tenant sessions and the odd tenant-account 'platform' row stay invisible.
    assert s.SESSION_A1 not in visible and s.SESSION_B1 not in visible
    assert world.tenant_user_platform_session not in visible


@pytest.mark.parametrize(
    "statement",
    [
        "SELECT ip_address FROM auth_sessions",
        "SELECT amr FROM auth_sessions",
        "SELECT * FROM auth_sessions",
        "SELECT count(*) FROM refresh_tokens",
        "SELECT count(*) FROM user_credentials",
        "UPDATE auth_sessions SET last_used_at = now()",
        "INSERT INTO auth_sessions (user_id, audience, expires_at)"
        " SELECT id, 'platform', now() FROM users LIMIT 1",
        "DELETE FROM auth_sessions",
    ],
)
def test_platform_role_cannot_read_ip_amr_refresh_tokens_or_write_other_columns(
    admin: "psycopg.Connection[Any]", world: World, statement: str
) -> None:
    as_role(admin, "agnohire_platform")
    expect_pg_error(admin, statement, (), RLS_OR_PRIVILEGE)


@pytest.mark.parametrize(
    "reason", ["user_revoked", "logout", "reuse_detected", "password_changed", "expired"]
)
def test_platform_role_may_revoke_only_with_admin_revoked(
    admin: "psycopg.Connection[Any]", world: World, reason: str
) -> None:
    as_role(admin, "agnohire_platform")
    expect_pg_error(
        admin,
        "UPDATE auth_sessions SET revoked_at = now(), revoked_reason = %s WHERE id = %s",
        (reason, world.platform_session),
        RLS_OR_PRIVILEGE,
    )


def test_platform_role_revokes_a_platform_session_and_cannot_revive_it(
    admin: "psycopg.Connection[Any]", world: World
) -> None:
    as_role(admin, "agnohire_platform")
    revoke = "UPDATE auth_sessions SET revoked_at = now(), revoked_reason = 'admin_revoked'"
    assert run(admin, revoke + " WHERE id = %s", (world.platform_session,)).rowcount == 1
    # A revoked row is outside the UPDATE policy's USING, so it cannot be touched again.
    revive = "UPDATE auth_sessions SET revoked_at = NULL, revoked_reason = NULL WHERE id = %s"
    assert run(admin, revive, (world.platform_session,)).rowcount == 0
    # Tenant sessions match nothing: they are invisible, not merely refused.
    assert run(admin, revoke + " WHERE id = %s", (s.SESSION_A1,)).rowcount == 0
    assert (
        run(admin, revoke + " WHERE id = %s", (world.tenant_user_platform_session,)).rowcount == 0
    )

    back_to_superuser(admin)
    states = dict(
        run(
            admin,
            "SELECT id, revoked_reason FROM auth_sessions WHERE id = ANY(%s)",
            ([world.platform_session, s.SESSION_A1, world.tenant_user_platform_session],),
        ).fetchall()
    )
    assert states == {
        world.platform_session: "admin_revoked",
        s.SESSION_A1: None,
        world.tenant_user_platform_session: None,
    }


# ---------------------------- custom platform roles vs tenants ------------------------------


@pytest.mark.parametrize(
    "context",
    [
        {"organization_id": s.ORG_A, "workspace_id": s.WS_A1, "user_id": s.USER_A1},
        {"organization_id": s.ORG_A},
        {"user_id": s.USER_A1},
    ],
    ids=["workspace", "organization", "user-only"],
)
def test_tenants_see_system_platform_roles_but_never_custom_ones(
    admin: "psycopg.Connection[Any]", world: World, context: dict[str, uuid.UUID]
) -> None:
    system_codes = system_platform_codes(admin)
    assert system_codes >= SYSTEM_PLATFORM_ROLES  # (the DB seed adds one more system role)
    as_role(admin, "agnohire_app", **context)
    codes = {
        row[0] for row in run(admin, "SELECT code FROM roles WHERE scope = 'platform'").fetchall()
    }
    assert codes == system_codes
    hidden = run(
        admin, "SELECT count(*) FROM role_permissions WHERE role_id = %s", (world.custom_role,)
    ).fetchone()
    assert hidden == (0,)


def test_a_holder_resolves_their_own_custom_platform_role_but_nobody_else_sees_it(
    admin: "psycopg.Connection[Any]", world: World
) -> None:
    """The platform actor and grant loader read through the app role in a user-only context, so
    a holder must see the custom role they hold (and its permissions); another platform account
    must not."""
    run(
        admin,
        "INSERT INTO role_assignments (user_id, user_account_type, role_id, scope)"
        " VALUES (%s, 'PLATFORM', %s, 'platform')",
        (world.platform_user, world.custom_role),
    )
    bystander = uuid.uuid4()
    run(
        admin,
        "INSERT INTO users (id, email, full_name, status, account_type)"
        " VALUES (%s, %s, 'Bystander', 'ACTIVE', 'PLATFORM')",
        (bystander, f"b-{bystander.hex[:8]}@example.test"),
    )
    own_grants = (
        "SELECT p.code FROM role_assignments ra JOIN roles r ON r.id = ra.role_id"
        " JOIN role_permissions rp ON rp.role_id = r.id"
        " JOIN permissions p ON p.id = rp.permission_id WHERE ra.user_id = %s"
    )
    custom_visible = "SELECT count(*) FROM roles WHERE id = %s"
    custom_links = "SELECT count(*) FROM role_permissions WHERE role_id = %s"

    as_role(admin, "agnohire_app", user_id=world.platform_user)
    assert {row[0] for row in run(admin, own_grants, (world.platform_user,)).fetchall()} == {
        "user.view_all"
    }
    assert run(admin, custom_visible, (world.custom_role,)).fetchone() == (1,)

    back_to_superuser(admin)
    as_role(admin, "agnohire_app", user_id=bystander)
    assert run(admin, custom_visible, (world.custom_role,)).fetchone() == (0,)
    assert run(admin, custom_links, (world.custom_role,)).fetchone() == (0,)
    # Nor can the bystander read the holder's assignment to discover it.
    assert run(admin, own_grants, (world.platform_user,)).fetchall() == []


def test_the_platform_role_still_sees_custom_platform_roles(
    admin: "psycopg.Connection[Any]", world: World
) -> None:
    as_role(admin, "agnohire_platform")
    assert world.custom_role in ids(run(admin, "SELECT id FROM roles WHERE scope = 'platform'"))


# ---------------------------------- system roles are immutable ------------------------------


def system_role_state(conn: "psycopg.Connection[Any]") -> list[tuple[Any, ...]]:
    """Every system role with its name, deletion state and permission set (as the superuser)."""
    return run(
        conn,
        "SELECT r.code, r.name, r.deleted_at, r.version,"
        " array_agg(p.code ORDER BY p.code) FROM roles r"
        " JOIN role_permissions rp ON rp.role_id = r.id JOIN permissions p ON p.id = rp.permission_id"
        " WHERE r.is_system GROUP BY r.code, r.name, r.deleted_at, r.version ORDER BY r.code",
    ).fetchall()


SYSTEM_ROLE_WRITES_PLATFORM: list[tuple[str, str]] = [
    ("UPDATE roles SET name = 'Hijacked' WHERE code = 'platform_owner'", RESTRICT_VIOLATION),
    ("UPDATE roles SET deleted_at = now() WHERE code = 'platform_auditor'", RESTRICT_VIOLATION),
    ("UPDATE roles SET description = 'x' WHERE is_system", RESTRICT_VIOLATION),
    ("DELETE FROM roles WHERE code = 'platform_auditor'", RLS_OR_PRIVILEGE),  # no DELETE grant
    (
        "INSERT INTO roles (scope, code, name, is_system) VALUES ('platform', 'evil', 'Evil', true)",
        RESTRICT_VIOLATION,
    ),
    (
        "INSERT INTO role_permissions (role_id, permission_id)"
        " SELECT r.id, p.id FROM roles r, permissions p"
        " WHERE r.code = 'platform_auditor' AND p.code = 'role.create'",
        RESTRICT_VIOLATION,
    ),
    (
        "DELETE FROM role_permissions WHERE role_id ="
        " (SELECT id FROM roles WHERE scope = 'platform' AND code = 'platform_auditor')",
        RESTRICT_VIOLATION,
    ),
    (
        "UPDATE role_permissions SET conditions = '{\"owner_only\": true}'::jsonb",
        RLS_OR_PRIVILEGE,  # no UPDATE grant on role_permissions at all
    ),
]


@pytest.mark.parametrize(("statement", "sqlstate"), SYSTEM_ROLE_WRITES_PLATFORM)
def test_the_platform_role_cannot_change_system_roles_or_their_permissions(
    admin: "psycopg.Connection[Any]", statement: str, sqlstate: str
) -> None:
    before = system_role_state(admin)
    as_role(admin, "agnohire_platform")
    expect_pg_error(admin, statement, (), sqlstate)
    back_to_superuser(admin)
    assert system_role_state(admin) == before


def test_the_platform_role_cannot_promote_a_custom_role_to_system(
    admin: "psycopg.Connection[Any]", world: World
) -> None:
    as_role(admin, "agnohire_platform")
    expect_pg_error(
        admin,
        "UPDATE roles SET is_system = true WHERE id = %s",
        (world.custom_role,),
        RESTRICT_VIOLATION,
    )


SYSTEM_ROLE_WRITES_APP = [
    "UPDATE roles SET name = 'Hijacked' WHERE scope = 'platform'",
    "UPDATE roles SET deleted_at = now() WHERE scope = 'platform'",
    "DELETE FROM roles WHERE scope = 'platform'",
    "INSERT INTO roles (scope, code, name, is_system) VALUES ('platform', 'evil', 'Evil', true)",
    "INSERT INTO role_permissions (role_id, permission_id)"
    " SELECT r.id, p.id FROM roles r, permissions p"
    " WHERE r.code = 'platform_auditor' AND p.code = 'role.create'",
    "DELETE FROM role_permissions WHERE role_id IN (SELECT id FROM roles WHERE is_system)",
]


@pytest.mark.parametrize("statement", SYSTEM_ROLE_WRITES_APP)
def test_the_app_role_cannot_change_system_roles_or_their_permissions(
    admin: "psycopg.Connection[Any]", statement: str
) -> None:
    before = system_role_state(admin)
    as_role(admin, "agnohire_app", organization_id=s.ORG_A, workspace_id=s.WS_A1, user_id=s.USER_A1)
    # The app role is refused by privilege, policy or trigger; or its UPDATE/DELETE policies
    # simply match no system row. Either way nothing may change.
    try:
        with admin.transaction():
            affected = run(admin, statement).rowcount
    except psycopg.Error as error:
        assert error.sqlstate in (RLS_OR_PRIVILEGE, RESTRICT_VIOLATION), error
    else:
        assert affected == 0, statement
    back_to_superuser(admin)
    assert system_role_state(admin) == before


def test_the_platform_role_can_still_manage_custom_platform_roles(
    admin: "psycopg.Connection[Any]", world: World
) -> None:
    as_role(admin, "agnohire_platform")
    assert (
        run(
            admin,
            "UPDATE roles SET name = 'Renamed', description = 'Desk staff' WHERE id = %s",
            (world.custom_role,),
        ).rowcount
        == 1
    )
    run(
        admin,
        "INSERT INTO role_permissions (role_id, permission_id)"
        " SELECT %s, id FROM permissions WHERE code = 'session.view_all'",
        (world.custom_role,),
    )
    removed = run(
        admin,
        "DELETE FROM role_permissions WHERE role_id = %s AND permission_id ="
        " (SELECT id FROM permissions WHERE code = 'user.view_all')",
        (world.custom_role,),
    )
    assert removed.rowcount == 1
    new_role = run(
        admin,
        "INSERT INTO roles (scope, code, name) VALUES ('platform', %s, 'Another') RETURNING id",
        (f"custom_{uuid.uuid4().hex[:8]}",),
    ).fetchone()
    assert new_role is not None


def test_description_is_limited_to_500_characters(
    admin: "psycopg.Connection[Any]", world: World
) -> None:
    as_role(admin, "agnohire_platform")
    run(admin, "UPDATE roles SET description = %s WHERE id = %s", ("x" * 500, world.custom_role))
    expect_pg_error(
        admin,
        "UPDATE roles SET description = %s WHERE id = %s",
        ("x" * 501, world.custom_role),
        "23514",
    )


# ------------------------- the exempt writers: superuser fixtures, migrator -----------------


def test_superuser_fixtures_can_still_soft_delete_and_restore_system_roles(
    admin: "psycopg.Connection[Any]",
) -> None:
    """The slice B fixtures (test_platform_actor, auth conftest) toggle deleted_at as superuser."""
    toggle = "UPDATE roles SET deleted_at = {value} WHERE scope = 'platform' AND code = %s"
    assert run(admin, toggle.format(value="now()"), ("platform_auditor",)).rowcount == 1
    assert run(admin, toggle.format(value="NULL"), ("platform_auditor",)).rowcount == 1


def test_the_migrator_can_still_seed_system_roles(
    db_migrator: "psycopg.Connection[Any]",
) -> None:
    """A future seeding migration: NO FORCE for the transaction (as 0009/0011 do), then write."""
    run(db_migrator, "ALTER TABLE roles NO FORCE ROW LEVEL SECURITY")
    run(db_migrator, "ALTER TABLE role_permissions NO FORCE ROW LEVEL SECURITY")
    expected = len(system_platform_codes(db_migrator))
    assert expected >= len(SYSTEM_PLATFORM_ROLES)
    renamed = run(db_migrator, "UPDATE roles SET name = name WHERE is_system")
    assert renamed.rowcount == expected
    auditor = role_id(db_migrator, "platform_auditor")
    run(
        db_migrator,
        "INSERT INTO role_permissions (role_id, permission_id)"
        " SELECT %s, id FROM permissions WHERE code = 'role.view_all'",
        (auditor,),
    )
    removed = run(
        db_migrator,
        "DELETE FROM role_permissions WHERE role_id = %s AND permission_id ="
        " (SELECT id FROM permissions WHERE code = 'role.view_all')",
        (auditor,),
    )
    assert removed.rowcount == 1

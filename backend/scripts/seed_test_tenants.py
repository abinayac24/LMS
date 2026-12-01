"""Seed three test tenants. FOR TEST/LOCAL FIXTURES ONLY, never for production.

    Organization A: Workspace A1, Workspace A2        Organization B: Workspace B1

Runs on a superuser connection on purpose: FORCE ROW LEVEL SECURITY also binds the table owner,
so seeding across tenants needs a role that bypasses RLS. That is exactly why the application and
platform roles must never be superusers. The CLI refuses to run unless AGNOHIRE_ENVIRONMENT is
"local" or "test".

CLI: AGNOHIRE_ENVIRONMENT=local python scripts/seed_test_tenants.py <superuser-conninfo>
"""

import hashlib
import os
import sys
import uuid
from typing import Any

import psycopg

_NAMESPACE = uuid.UUID("6f1c2a54-0000-4000-8000-00000000a9a0")
ALLOWED_ENVIRONMENTS = {"local", "test"}


def seed_id(name: str) -> uuid.UUID:
    """Deterministic id for a fixture name, so tests can refer to rows without lookups."""
    return uuid.uuid5(_NAMESPACE, name)


ORG_A, ORG_B = seed_id("org-a"), seed_id("org-b")
WS_A1, WS_A2, WS_B1 = seed_id("ws-a1"), seed_id("ws-a2"), seed_id("ws-b1")
INST_A1, INST_A2, INST_B1 = seed_id("inst-a1"), seed_id("inst-a2"), seed_id("inst-b1")
USER_A1, USER_A2, USER_B1 = seed_id("user-a1"), seed_id("user-a2"), seed_id("user-b1")
USER_ORG_A = seed_id("user-org-a")  # organization member of A with NO workspace membership
USER_MULTI = seed_id("user-multi")  # member of A1 and A2
ROLE_PLATFORM, ROLE_ORG_A = seed_id("role-platform"), seed_id("role-org-a")
ROLE_A1, ROLE_A2, ROLE_B1 = seed_id("role-a1"), seed_id("role-a2"), seed_id("role-b1")
PERM_VIEW, PERM_EDIT = seed_id("perm-view"), seed_id("perm-edit")

WORKSPACES = ((WS_A1, ORG_A, "A1"), (WS_A2, ORG_A, "A2"), (WS_B1, ORG_B, "B1"))


def sha256_hex(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


# Phase 2 fixtures. Raw values are test constants (the database only ever stores their hashes).
SEED_PASSWORD_HASH = "seed-fixture-hash-not-a-real-password-hash"  # noqa: S105
SESSION_A1, SESSION_A1_REVOKED, SESSION_B1 = (
    seed_id("session-a1"),
    seed_id("session-a1-revoked"),
    seed_id("session-b1"),
)
REFRESH_A1_CURRENT_ID, REFRESH_A1_USED_ID, REFRESH_B1_ID = (
    seed_id("refresh-a1-current"),
    seed_id("refresh-a1-used"),
    seed_id("refresh-b1"),
)
REFRESH_RAW = {
    "a1_current": "seed-refresh-a1-current",
    "a1_used": "seed-refresh-a1-used",
    "b1": "seed-refresh-b1",
}
ASSIGN_A1, ASSIGN_A2, ASSIGN_B1 = seed_id("assign-a1"), seed_id("assign-a2"), seed_id("assign-b1")
ASSIGN_ORG_A = seed_id("assign-org-a")
ASSIGN_MULTI_A1, ASSIGN_MULTI_A2 = seed_id("assign-multi-a1"), seed_id("assign-multi-a2")

# Invitations: one per interesting state. Emails are the (locked) invitee emails.
INV_WS_A1, INV_WS_A1_EXPIRED = seed_id("inv-ws-a1"), seed_id("inv-ws-a1-expired")
INV_WS_A2_REVOKED, INV_WS_A2_ACCEPTED = seed_id("inv-ws-a2-revoked"), seed_id("inv-ws-a2-accepted")
INV_ORG_A, INV_PLATFORM = seed_id("inv-org-a"), seed_id("inv-platform")
# Pending workspace invitation addressed to an EXISTING user (USER_ORG_A has no A1 membership).
INV_WS_A1_EXISTING = seed_id("inv-ws-a1-existing")
EMAIL_USER_ORG_A = "org-a-admin@example.test"
INVITE_EMAIL = {
    INV_WS_A1_EXISTING: EMAIL_USER_ORG_A,
    INV_WS_A1: "invitee-a1@example.test",
    INV_WS_A1_EXPIRED: "expired-a1@example.test",
    INV_WS_A2_REVOKED: "revoked-a2@example.test",
    INV_WS_A2_ACCEPTED: "a2-admin@example.test",  # accepted by USER_A2
    INV_ORG_A: "org-invitee@example.test",
    INV_PLATFORM: "platform-invitee@example.test",
}
INVITE_RAW_TOKEN = {inv: f"seed-invitation-token-{inv}" for inv in INVITE_EMAIL}


def seed(conn: "psycopg.Connection[Any]") -> None:
    """Insert the fixtures. The caller owns the transaction (commit/rollback)."""
    with conn.cursor() as cur:
        cur.executemany(
            "INSERT INTO users (id, email, full_name) VALUES (%s, %s, %s)",
            [
                (USER_A1, "a1-admin@example.test", "A1 Admin"),
                (USER_A2, "a2-admin@example.test", "A2 Admin"),
                (USER_B1, "b1-admin@example.test", "B1 Admin"),
                (USER_ORG_A, EMAIL_USER_ORG_A, "Org A Admin"),
                (USER_MULTI, "multi@example.test", "Multi Workspace User"),
            ],
        )
        cur.executemany(
            "INSERT INTO organizations (id, name, code, type, max_workspaces, billing_currency)"
            " VALUES (%s, %s, %s, 'EDUCATION_GROUP', 5, 'USD')",
            [(ORG_A, "Organization A", "ORG-A"), (ORG_B, "Organization B", "ORG-B")],
        )
        cur.executemany(
            "INSERT INTO workspaces (id, organization_id, name, code) VALUES (%s, %s, %s, %s)",
            [(ws, org, f"Workspace {code}", code) for ws, org, code in WORKSPACES],
        )
        cur.executemany(
            "INSERT INTO institutions"
            " (id, organization_id, workspace_id, name, code, institution_type, is_primary)"
            " VALUES (%s, %s, %s, %s, 'MAIN', 'COLLEGE', true)",
            [
                (INST_A1, ORG_A, WS_A1, "Institution A1"),
                (INST_A2, ORG_A, WS_A2, "Institution A2"),
                (INST_B1, ORG_B, WS_B1, "Institution B1"),
            ],
        )
        cur.executemany(
            "INSERT INTO organization_memberships (organization_id, user_id) VALUES (%s, %s)",
            [(ORG_A, USER_ORG_A), (ORG_B, USER_B1)],
        )
        cur.executemany(
            "INSERT INTO workspace_memberships (organization_id, workspace_id, user_id)"
            " VALUES (%s, %s, %s)",
            [
                (ORG_A, WS_A1, USER_A1),
                (ORG_A, WS_A2, USER_A2),
                (ORG_B, WS_B1, USER_B1),
                (ORG_A, WS_A1, USER_MULTI),
                (ORG_A, WS_A2, USER_MULTI),
            ],
        )
        cur.executemany(
            "INSERT INTO permissions (id, code, description) VALUES (%s, %s, %s)",
            [(PERM_VIEW, "courses.view", "View courses"), (PERM_EDIT, "courses.edit", "Edit")],
        )
        cur.executemany(
            "INSERT INTO roles (id, scope, organization_id, workspace_id, code, name, is_system)"
            " VALUES (%s, %s, %s, %s, %s, %s, %s)",
            [
                (ROLE_PLATFORM, "platform", None, None, "platform_admin", "Platform Admin", True),
                (ROLE_ORG_A, "organization", ORG_A, None, "org_admin", "Org Admin", False),
                (ROLE_A1, "workspace", ORG_A, WS_A1, "teacher", "Teacher", False),
                (ROLE_A2, "workspace", ORG_A, WS_A2, "teacher", "Teacher", False),
                (ROLE_B1, "workspace", ORG_B, WS_B1, "teacher", "Teacher", False),
            ],
        )
        cur.executemany(
            "INSERT INTO role_permissions (role_id, permission_id) VALUES (%s, %s)",
            [
                (ROLE_PLATFORM, PERM_EDIT),
                (ROLE_ORG_A, PERM_VIEW),
                (ROLE_A1, PERM_VIEW),
                (ROLE_A2, PERM_VIEW),
                (ROLE_B1, PERM_VIEW),
            ],
        )
        cur.executemany(
            "INSERT INTO audit_events (actor_user_id, organization_id, workspace_id, action,"
            " resource_type) VALUES (%s, %s, %s, %s, %s)",
            [
                (USER_A1, ORG_A, WS_A1, "institution.update", "institution"),
                (USER_A2, ORG_A, WS_A2, "institution.update", "institution"),
                (USER_B1, ORG_B, WS_B1, "institution.update", "institution"),
                (USER_ORG_A, ORG_A, None, "organization.update", "organization"),
                (None, None, None, "platform.maintenance", "platform"),
            ],
        )
        _seed_identity(cur)


def _seed_identity(cur: "psycopg.Cursor[Any]") -> None:
    """Phase 2 rows: credentials, sessions, refresh tokens, role assignments, invitations.

    Deliberately no PLATFORM user here: tests that need one create it inside a rolled-back
    transaction, so Phase 1 expectations about the users table stay unchanged.
    """
    all_users = (USER_A1, USER_A2, USER_B1, USER_ORG_A, USER_MULTI)
    cur.executemany(
        "INSERT INTO user_credentials (user_id, password_hash) VALUES (%s, %s)",
        [(user, SEED_PASSWORD_HASH) for user in all_users],
    )
    cur.executemany(
        "INSERT INTO auth_sessions (id, user_id, audience, expires_at, revoked_at, revoked_reason)"
        " VALUES (%s, %s, 'tenant', now() + interval '14 days', %s, %s)",
        [
            (SESSION_A1, USER_A1, None, None),
            (SESSION_B1, USER_B1, None, None),
            (SESSION_A1_REVOKED, USER_A1, "2000-01-01T00:00:00Z", "logout"),
        ],
    )
    # A1 rotated once: the used token points at its replacement (reuse-detection fixture).
    cur.execute(
        "INSERT INTO refresh_tokens (id, session_id, user_id, token_hash, expires_at)"
        " VALUES (%s, %s, %s, %s, now() + interval '14 days')",
        (REFRESH_A1_CURRENT_ID, SESSION_A1, USER_A1, sha256_hex(REFRESH_RAW["a1_current"])),
    )
    cur.execute(
        "INSERT INTO refresh_tokens (id, session_id, user_id, token_hash, expires_at, used_at,"
        " replaced_by) VALUES (%s, %s, %s, %s, now() + interval '14 days', now(), %s)",
        (
            REFRESH_A1_USED_ID,
            SESSION_A1,
            USER_A1,
            sha256_hex(REFRESH_RAW["a1_used"]),
            REFRESH_A1_CURRENT_ID,
        ),
    )
    cur.execute(
        "INSERT INTO refresh_tokens (id, session_id, user_id, token_hash, expires_at)"
        " VALUES (%s, %s, %s, %s, now() + interval '14 days')",
        (REFRESH_B1_ID, SESSION_B1, USER_B1, sha256_hex(REFRESH_RAW["b1"])),
    )
    cur.executemany(
        "INSERT INTO role_assignments (id, user_id, user_account_type, role_id, scope,"
        " organization_id, workspace_id) VALUES (%s, %s, 'TENANT', %s, %s, %s, %s)",
        [
            (ASSIGN_A1, USER_A1, ROLE_A1, "workspace", ORG_A, WS_A1),
            (ASSIGN_A2, USER_A2, ROLE_A2, "workspace", ORG_A, WS_A2),
            (ASSIGN_B1, USER_B1, ROLE_B1, "workspace", ORG_B, WS_B1),
            (ASSIGN_ORG_A, USER_ORG_A, ROLE_ORG_A, "organization", ORG_A, None),
            (ASSIGN_MULTI_A1, USER_MULTI, ROLE_A1, "workspace", ORG_A, WS_A1),
            (ASSIGN_MULTI_A2, USER_MULTI, ROLE_A2, "workspace", ORG_A, WS_A2),
        ],
    )
    invitation_sql = (
        "INSERT INTO invitations (id, scope, organization_id, workspace_id, email, role_id,"
        " token_hash, expires_at, status, accepted_by, accepted_at, revoked_at)"
        " VALUES (%s, %s, %s, %s, %s, %s, %s, {expires}, %s, %s, {accepted_at}, {revoked_at})"
    )
    future, past = "now() + interval '72 hours'", "now() - interval '1 day'"
    rows: list[tuple[uuid.UUID, str, uuid.UUID | None, uuid.UUID | None, uuid.UUID, str, str]] = [
        (INV_WS_A1, "workspace", ORG_A, WS_A1, ROLE_A1, "PENDING", future),
        (INV_WS_A1_EXISTING, "workspace", ORG_A, WS_A1, ROLE_A1, "PENDING", future),
        (INV_WS_A1_EXPIRED, "workspace", ORG_A, WS_A1, ROLE_A1, "PENDING", past),
        (INV_WS_A2_REVOKED, "workspace", ORG_A, WS_A2, ROLE_A2, "REVOKED", future),
        (INV_WS_A2_ACCEPTED, "workspace", ORG_A, WS_A2, ROLE_A2, "ACCEPTED", future),
        (INV_ORG_A, "organization", ORG_A, None, ROLE_ORG_A, "PENDING", future),
        (INV_PLATFORM, "platform", None, None, ROLE_PLATFORM, "PENDING", future),
    ]
    for inv, scope, org, ws, role, status, expires in rows:
        sql = invitation_sql.format(
            expires=expires,
            accepted_at="now()" if status == "ACCEPTED" else "NULL",
            revoked_at="now()" if status == "REVOKED" else "NULL",
        )
        cur.execute(
            sql,  # built from constants above, never user input
            (
                inv,
                scope,
                org,
                ws,
                INVITE_EMAIL[inv],
                role,
                sha256_hex(INVITE_RAW_TOKEN[inv]),
                status,
                USER_A2 if status == "ACCEPTED" else None,
            ),
        )


def main(argv: list[str]) -> int:
    environment = os.environ.get("AGNOHIRE_ENVIRONMENT", "")
    if environment not in ALLOWED_ENVIRONMENTS:
        print(
            f"Refusing to seed: AGNOHIRE_ENVIRONMENT={environment!r} "
            f"(allowed: {sorted(ALLOWED_ENVIRONMENTS)}). Test fixtures only.",
            file=sys.stderr,
        )
        return 2
    if len(argv) != 2:
        print("usage: seed_test_tenants.py <superuser-conninfo>", file=sys.stderr)
        return 2
    with psycopg.connect(argv[1]) as conn:
        seed(conn)
    print("seeded tenants A1, A2 (organization A) and B1 (organization B)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))

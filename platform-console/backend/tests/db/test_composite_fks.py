"""Composite foreign keys make cross-workspace / cross-organization links impossible.

Run as the superuser on purpose: superusers bypass RLS but NOT constraints, so a failure here
proves the foreign key itself (not a policy) rejects the row.
"""

import uuid
from typing import Any

import psycopg
import pytest

from scripts import seed_test_tenants as s
from tests.db.helpers import CHECK_VIOLATION, FK_VIOLATION, expect_pg_error

# Each case: a workspace of org A paired with org B (or a missing parent).
BAD_ROWS: list[tuple[str, str, tuple[Any, ...]]] = [
    (
        "institution: workspace A1 with organization B",
        "INSERT INTO institutions (organization_id, workspace_id, name, code, institution_type)"
        " VALUES (%s, %s, 'X', 'XX', 'COLLEGE')",
        (s.ORG_B, s.WS_A1),
    ),
    (
        "workspace_membership: workspace A1 with organization B",
        "INSERT INTO workspace_memberships (organization_id, workspace_id, user_id)"
        " VALUES (%s, %s, %s)",
        (s.ORG_B, s.WS_A1, s.USER_B1),
    ),
    (
        "audit_event: workspace A1 with organization B",
        "INSERT INTO audit_events (organization_id, workspace_id, action, resource_type)"
        " VALUES (%s, %s, 'x', 'x')",
        (s.ORG_B, s.WS_A1),
    ),
    (
        "workspace-scope role: workspace A1 with organization B",
        "INSERT INTO roles (scope, organization_id, workspace_id, code, name)"
        " VALUES ('workspace', %s, %s, 'rogue', 'Rogue')",
        (s.ORG_B, s.WS_A1),
    ),
    (
        "workspace under an organization that does not exist",
        "INSERT INTO workspaces (organization_id, name, code) VALUES (%s, 'W', 'WW')",
        (uuid.uuid4(),),
    ),
    (
        "institution under a workspace that does not exist",
        "INSERT INTO institutions (organization_id, workspace_id, name, code, institution_type)"
        " VALUES (%s, %s, 'X', 'XX', 'COLLEGE')",
        (s.ORG_A, uuid.uuid4()),
    ),
]


@pytest.mark.parametrize(("label", "statement", "params"), BAD_ROWS, ids=[b[0] for b in BAD_ROWS])
def test_mismatched_parent_is_rejected(
    admin: "psycopg.Connection[Any]", label: str, statement: str, params: tuple[Any, ...]
) -> None:
    expect_pg_error(admin, statement, params, FK_VIOLATION)


def test_matching_parent_is_accepted_and_schema_allows_several_institutions(
    admin: "psycopg.Connection[Any]",
) -> None:
    # Control: the same statements succeed with a consistent (workspace, organization) pair.
    # The schema allows several institutions per workspace (ADR-0002); the app limits it later.
    for code in ("SECOND", "THIRD"):
        admin.execute(
            "INSERT INTO institutions (organization_id, workspace_id, name, code,"
            " institution_type, is_primary) VALUES (%s, %s, 'More', %s, 'COLLEGE', true)",
            (s.ORG_A, s.WS_A1, code),
        )
    count = admin.execute(
        "SELECT count(*) FROM institutions WHERE workspace_id = %s", (s.WS_A1,)
    ).fetchone()
    assert count is not None and count[0] == 3


@pytest.mark.parametrize(
    "statement",
    [
        # platform role must not carry tenant keys
        "INSERT INTO roles (scope, organization_id, code, name) VALUES ('platform', %s, 'p', 'P')",
        # workspace role must carry both
        "INSERT INTO roles (scope, organization_id, code, name) VALUES ('workspace', %s, 'w', 'W')",
        # organization role must not carry a workspace
        "INSERT INTO roles (scope, organization_id, workspace_id, code, name)"
        " VALUES ('organization', %s, '" + str(s.WS_A1) + "', 'o', 'O')",
    ],
)
def test_role_scope_matrix_is_enforced(admin: "psycopg.Connection[Any]", statement: str) -> None:
    expect_pg_error(admin, statement, (s.ORG_A,), CHECK_VIOLATION, FK_VIOLATION)

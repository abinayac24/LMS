"""organization_id / workspace_id (and codes) cannot change after creation."""

import uuid
from typing import Any

import psycopg
import pytest
from sqlalchemy import Engine

from app.tenancy.context import TenantContext
from scripts import seed_test_tenants as s
from tests.db.helpers import (
    RESTRICT_VIOLATION,
    RLS_OR_PRIVILEGE,
    expect_error,
    expect_pg_error,
    tenant_tx,
)

CASES: list[tuple[str, tuple[Any, ...]]] = [
    ("UPDATE workspaces SET organization_id = %s WHERE id = %s", (s.ORG_B, s.WS_A1)),
    ("UPDATE institutions SET organization_id = %s WHERE id = %s", (s.ORG_B, s.INST_A1)),
    ("UPDATE institutions SET workspace_id = %s WHERE id = %s", (s.WS_A2, s.INST_A1)),
    (
        "UPDATE workspace_memberships SET workspace_id = %s WHERE user_id = %s AND workspace_id = %s",
        (s.WS_A2, s.USER_A1, s.WS_A1),
    ),
    (
        "UPDATE workspace_memberships SET organization_id = %s WHERE user_id = %s",
        (s.ORG_B, s.USER_A1),
    ),
    (
        "UPDATE workspace_memberships SET user_id = %s WHERE user_id = %s",
        (s.USER_A2, s.USER_A1),
    ),
    (
        "UPDATE organization_memberships SET organization_id = %s WHERE user_id = %s",
        (s.ORG_B, s.USER_ORG_A),
    ),
    ("UPDATE roles SET workspace_id = %s WHERE id = %s", (s.WS_A2, s.ROLE_A1)),
    ("UPDATE roles SET scope = 'organization' WHERE id = %s", (s.ROLE_A1,)),
    ("UPDATE organizations SET code = 'RENAMED' WHERE id = %s", (s.ORG_A,)),
    ("UPDATE workspaces SET code = 'RENAMED' WHERE id = %s", (s.WS_A1,)),
    ("UPDATE users SET id = %s WHERE id = %s", (uuid.uuid4(), s.USER_A1)),
]


@pytest.mark.parametrize(("statement", "params"), CASES, ids=[c[0][:60] for c in CASES])
def test_immutable_columns_reject_update(
    admin: "psycopg.Connection[Any]", statement: str, params: tuple[Any, ...]
) -> None:
    expect_pg_error(admin, statement, params, RESTRICT_VIOLATION)


def test_app_role_cannot_move_rows_between_tenants(app_engine: Engine) -> None:
    with tenant_tx(TenantContext(s.ORG_A, s.WS_A1), app_engine) as session:
        for column, value in (("workspace_id", s.WS_A2), ("organization_id", s.ORG_B)):
            expect_error(
                session,
                f"UPDATE institutions SET {column} = :v WHERE id = :id",
                RESTRICT_VIOLATION,
                RLS_OR_PRIVILEGE,
                v=value,
                id=s.INST_A1,
            )


def test_version_and_updated_at_are_maintained_by_the_database(
    admin: "psycopg.Connection[Any]",
) -> None:
    before = admin.execute(
        "SELECT version, updated_at FROM institutions WHERE id = %s", (s.INST_A1,)
    ).fetchone()
    assert before is not None and before[0] == 1
    # The client cannot choose the version: the trigger always increments it by one.
    admin.execute(
        "UPDATE institutions SET name = 'Renamed', version = 99 WHERE id = %s", (s.INST_A1,)
    )
    admin.execute("UPDATE institutions SET name = 'Renamed again' WHERE id = %s", (s.INST_A1,))
    after = admin.execute(
        "SELECT version, updated_at FROM institutions WHERE id = %s", (s.INST_A1,)
    ).fetchone()
    assert after is not None and after[0] == 3
    assert after[1] >= before[1]

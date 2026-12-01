"""A1, A2 (same organization) and B1 (another organization) cannot touch each other's data."""

import uuid
from dataclasses import dataclass

import pytest
from sqlalchemy import Engine

from app.tenancy.context import TenantContext
from scripts import seed_test_tenants as s
from tests.db.helpers import (
    RESTRICT_VIOLATION,
    RLS_OR_PRIVILEGE,
    expect_error,
    rowcount,
    rows,
    scalar,
    tenant_tx,
)


@dataclass(frozen=True)
class Tenant:
    key: str
    org: uuid.UUID
    ws: uuid.UUID
    institution: uuid.UUID
    role: uuid.UUID

    @property
    def ctx(self) -> TenantContext:
        return TenantContext(self.org, self.ws)


TENANTS = {
    "A1": Tenant("A1", s.ORG_A, s.WS_A1, s.INST_A1, s.ROLE_A1),
    "A2": Tenant("A2", s.ORG_A, s.WS_A2, s.INST_A2, s.ROLE_A2),
    "B1": Tenant("B1", s.ORG_B, s.WS_B1, s.INST_B1, s.ROLE_B1),
}
# Every ordered (attacker, victim) pair: A1<->A2 (same org), A1/A2<->B1 (cross org).
PAIRS = [(a, v) for a in TENANTS for v in TENANTS if a != v]
PAIR_IDS = [f"{a}-vs-{v}" for a, v in PAIRS]


@pytest.mark.parametrize("key", TENANTS)
def test_reads_return_only_own_workspace(app_engine: Engine, key: str) -> None:
    me = TENANTS[key]
    with tenant_tx(me.ctx, app_engine) as session:
        for table in ("institutions", "workspace_memberships", "audit_events"):
            seen = {r[0] for r in rows(session, f"SELECT DISTINCT workspace_id FROM {table}")}
            assert seen == {me.ws}, table
        roles_seen = {
            r[0]
            for r in rows(
                session, "SELECT DISTINCT workspace_id FROM roles WHERE scope = 'workspace'"
            )
        }
        assert roles_seen == {me.ws}
        assert {r[0] for r in rows(session, "SELECT id FROM workspaces")} == {me.ws}


@pytest.mark.parametrize(("attacker", "victim"), PAIRS, ids=PAIR_IDS)
def test_cannot_read_other_workspace(app_engine: Engine, attacker: str, victim: str) -> None:
    v = TENANTS[victim]
    with tenant_tx(TENANTS[attacker].ctx, app_engine) as session:
        probes = {
            "SELECT count(*) FROM institutions WHERE id = :id": v.institution,
            "SELECT count(*) FROM institutions WHERE workspace_id = :id": v.ws,
            "SELECT count(*) FROM workspace_memberships WHERE workspace_id = :id": v.ws,
            "SELECT count(*) FROM audit_events WHERE workspace_id = :id": v.ws,
            "SELECT count(*) FROM roles WHERE id = :id": v.role,
            "SELECT count(*) FROM role_permissions WHERE role_id = :id": v.role,
            "SELECT count(*) FROM workspaces WHERE id = :id": v.ws,
        }
        for statement, value in probes.items():
            assert scalar(session, statement, id=value) == 0, statement


@pytest.mark.parametrize(("attacker", "victim"), PAIRS, ids=PAIR_IDS)
def test_cannot_write_other_workspace(app_engine: Engine, attacker: str, victim: str) -> None:
    me, v = TENANTS[attacker], TENANTS[victim]
    with tenant_tx(me.ctx, app_engine) as session:
        # UPDATE: the victim row is invisible, so nothing matches.
        assert (
            rowcount(
                session, "UPDATE institutions SET name = 'hacked' WHERE id = :id", id=v.institution
            )
            == 0
        )

        # INSERT into the victim workspace is rejected by the policy's WITH CHECK.
        expect_error(
            session,
            "INSERT INTO institutions (organization_id, workspace_id, name, code, institution_type)"
            " VALUES (:org, :ws, 'Evil', 'EVIL', 'COLLEGE')",
            RLS_OR_PRIVILEGE,
            org=v.org,
            ws=v.ws,
        )
        expect_error(
            session,
            "INSERT INTO workspace_memberships (organization_id, workspace_id, user_id)"
            " VALUES (:org, :ws, :usr)",
            RLS_OR_PRIVILEGE,
            org=v.org,
            ws=v.ws,
            usr=s.USER_A1,
        )
        expect_error(
            session,
            "INSERT INTO audit_events (organization_id, workspace_id, action, resource_type)"
            " VALUES (:org, :ws, 'x', 'x')",
            RLS_OR_PRIVILEGE,
            org=v.org,
            ws=v.ws,
        )
        # DELETE is not granted at all.
        expect_error(
            session, "DELETE FROM institutions WHERE id = :id", RLS_OR_PRIVILEGE, id=v.institution
        )
        # Moving one of my own rows into the victim workspace is blocked (trigger or policy).
        expect_error(
            session,
            "UPDATE institutions SET workspace_id = :ws WHERE id = :id",
            RESTRICT_VIOLATION,
            RLS_OR_PRIVILEGE,
            ws=v.ws,
            id=me.institution,
        )
        if me.org != v.org:
            # Right workspace, wrong organization pair is also rejected.
            expect_error(
                session,
                "INSERT INTO institutions"
                " (organization_id, workspace_id, name, code, institution_type)"
                " VALUES (:org, :ws, 'Evil', 'EVIL2', 'COLLEGE')",
                RLS_OR_PRIVILEGE,
                org=v.org,
                ws=me.ws,
            )


@pytest.mark.parametrize(("attacker", "victim"), PAIRS, ids=PAIR_IDS)
def test_cannot_attach_permissions_to_other_workspace_role(
    app_engine: Engine, attacker: str, victim: str
) -> None:
    with tenant_tx(TENANTS[attacker].ctx, app_engine) as session:
        expect_error(
            session,
            "INSERT INTO role_permissions (role_id, permission_id) VALUES (:role, :perm)",
            RLS_OR_PRIVILEGE,
            role=TENANTS[victim].role,
            perm=s.PERM_EDIT,
        )
        # Deleting the victim's role_permissions row affects nothing (invisible).
        assert (
            rowcount(
                session,
                "DELETE FROM role_permissions WHERE role_id = :role",
                role=TENANTS[victim].role,
            )
            == 0
        )

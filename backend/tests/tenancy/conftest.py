# ruff: noqa: F811
# (pytest injects a fixture by parameter name, so re-imported fixtures look "redefined" to ruff.)
"""Fixtures for the tenant-context suite.

It reuses the auth suite's throwaway migrated + seeded database and the real app wired to it through
the restricted roles (app, auth, platform); only the `db_admin` superuser connection used to
arrange and restore state bypasses RLS. Test-only routes (mounted on the test app, never in the
product) expose the dependency's behaviour; the one product route is `/workspaces/{id}/access`.
"""

import uuid
from collections.abc import Callable, Iterator
from typing import Annotated, Any, cast

import psycopg
import pytest
from fastapi import APIRouter, Depends, FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel
from sqlalchemy import text

from app.authorization.dependencies import authorize, require_permission
from app.authorization.policy import Resource
from app.tenancy.dependencies import WorkspaceAccess, WorkspaceAccessDep
from scripts import seed_test_tenants as s
from tests.auth.conftest import (  # noqa: F401 - fixtures used by this suite
    api,
    auth_admin_url,
    auth_db,
    db_admin,
    password_hash,
    reset_auth_state,
    test_redis_url,
)
from tests.auth.helpers import PASSWORD, login

EMAILS = {
    s.USER_A1: "a1-admin@example.test",
    s.USER_A2: "a2-admin@example.test",
    s.USER_B1: "b1-admin@example.test",
    s.USER_MULTI: "multi@example.test",
    s.USER_ORG_A: s.EMAIL_USER_ORG_A,
}
ORG_OF = {s.WS_A1: s.ORG_A, s.WS_A2: s.ORG_A, s.WS_B1: s.ORG_B}

ACCESS = "/api/v1/workspaces/{}/access"
PING = "/_test/ws/{}/ping"
ECHO = "/_test/ws/{}/echo"
OTHER = "/_test/ws/{}/with/{}"
GATE_VIEW = "/_test/ws/{}/gate/view"
GATE_EDIT = "/_test/ws/{}/gate/edit"
RECORD = "/_test/ws/{}/record/{}"

DENIED = (403, "WORKSPACE_ACCESS_DENIED", "Workspace access denied")

# Records "loaded from the database" by the record-level test route: id -> its OWN ids and state.
RECORDS: dict[uuid.UUID, Resource] = {}


class EchoBody(BaseModel):
    user_id: str | None = None
    organization_id: str | None = None
    workspace_id: str | None = None


_CONTEXT = text(
    "SELECT current_setting('app.user_id', true) AS user_id,"
    " current_setting('app.organization_id', true) AS organization_id,"
    " current_setting('app.workspace_id', true) AS workspace_id"
)


def _echo(access: WorkspaceAccess) -> dict[str, Any]:
    with access.session() as session:
        row = session.execute(_CONTEXT).one()
        names = [
            r.name for r in session.execute(text("SELECT name FROM institutions ORDER BY name"))
        ]
    return {
        "user_id": row.user_id,
        "organization_id": row.organization_id,
        "workspace_id": row.workspace_id,
        "institutions": names,
    }


def build_test_router() -> APIRouter:
    router = APIRouter(prefix="/_test/ws/{workspace_id}")

    @router.get("/ping")
    def ping(access: WorkspaceAccessDep) -> dict[str, str]:
        return {"workspace_id": str(access.workspace_id)}

    # `user_id`, `organization_id` and `workspace_id` below are deliberately DECLARED and unused:
    # they are the attack surface the override tests aim at.
    @router.get("/echo")
    def echo(
        access: WorkspaceAccessDep,
        user_id: str | None = None,
        organization_id: str | None = None,
    ) -> dict[str, Any]:
        return _echo(access)

    @router.post("/echo")
    def echo_post(access: WorkspaceAccessDep, body: EchoBody) -> dict[str, Any]:
        return _echo(access)

    @router.get("/with/{other_workspace_id}")
    def with_other(access: WorkspaceAccessDep, other_workspace_id: str) -> dict[str, Any]:
        return _echo(access)

    @router.get("/gate/view")
    def gate_view(
        access: Annotated[WorkspaceAccess, Depends(require_permission("courses.view"))],
    ) -> dict[str, Any]:
        return {"grants": len(access.grants or ())}

    @router.get("/gate/edit")
    def gate_edit(
        access: Annotated[WorkspaceAccess, Depends(require_permission("courses.edit"))],
    ) -> dict[str, Any]:
        return {"grants": len(access.grants or ())}

    @router.get("/record/{record_id}")
    def record(access: WorkspaceAccessDep, record_id: uuid.UUID) -> dict[str, str]:
        resource = RECORDS.get(record_id)
        if resource is None:
            return {"status": "missing"}
        authorize(access, "courses.view", resource)
        return {"status": "ok"}

    return router


@pytest.fixture
def tenant_api(api: TestClient) -> TestClient:
    """The real app plus the test-only routes above."""
    RECORDS.clear()
    cast(FastAPI, api.app).include_router(build_test_router())
    return api


@pytest.fixture
def token_for(api: TestClient) -> Callable[[uuid.UUID], str]:
    """A tenant access token for a seeded user (one login per user per test)."""
    cache: dict[uuid.UUID, str] = {}

    def token(user_id: uuid.UUID) -> str:
        if user_id not in cache:
            response = login(api, EMAILS[user_id], PASSWORD)
            assert response.status_code == 200, response.text
            cache[user_id] = str(response.json()["data"]["access_token"])
        return cache[user_id]

    return token


@pytest.fixture(autouse=True)
def restore_tenancy(db_admin: "psycopg.Connection[Any]") -> Iterator[None]:
    """Whatever a test changes in the seeded tenancy rows is put back afterwards."""
    yield
    db_admin.execute("UPDATE workspaces SET status = 'ACTIVE', deleted_at = NULL")
    db_admin.execute("UPDATE organizations SET status = 'ACTIVE', deleted_at = NULL")
    db_admin.execute("UPDATE workspace_memberships SET status = 'ACTIVE', deleted_at = NULL")
    db_admin.execute(
        "UPDATE role_assignments SET status = 'ACTIVE', expires_at = NULL, deleted_at = NULL, resource_ids = '{}'::jsonb WHERE scope <> 'platform'"
    )
    db_admin.execute("UPDATE role_permissions SET conditions = '{}'::jsonb")
    db_admin.execute(
        "DELETE FROM role_permissions WHERE role_id = ANY(%s) AND permission_id = %s",
        ([s.ROLE_A1, s.ROLE_A2, s.ROLE_B1], s.PERM_EDIT),
    )

# ruff: noqa: F811
# (pytest injects a fixture by parameter name, so re-imported fixtures look "redefined" to ruff.)
"""Fixtures for the Phase 3 platform-administration suite.

It reuses the auth suite's throwaway migrated + seeded database and the real app wired to it through
the restricted roles; `db_admin` (superuser) arranges and restores state. Custom platform roles are
created through a factory that removes them again, because the database outlives each test.
"""

import uuid
from collections.abc import Callable, Iterator
from typing import Annotated, Any, cast

import psycopg
import pytest
from fastapi import APIRouter, Depends, FastAPI
from fastapi.testclient import TestClient

from app.authorization.dependencies import require_platform_permission
from app.platform_admin.actor import PlatformActor
from tests.auth.conftest import (  # noqa: F401 - fixtures used by this suite
    api,
    auth_admin_url,
    auth_db,
    db_admin,
    password_hash,
    reset_auth_state,
    test_redis_url,
)

READ_ROUTE = "/_test/platform/read"
WRITE_ROUTE = "/_test/platform/write"
READ_CODE = "role.view_all"
WRITE_CODE = "role_assignment.create"

RoleFactory = Callable[..., tuple[uuid.UUID, str]]


@pytest.fixture
def gated_api(api: TestClient) -> TestClient:
    """The real app plus a read route and a write route behind `require_platform_permission`."""
    router = APIRouter()

    @router.get(READ_ROUTE)
    def read(
        actor: Annotated[PlatformActor, Depends(require_platform_permission(READ_CODE))],
    ) -> dict[str, str]:
        return {"user_id": str(actor.user_id)}

    @router.post(WRITE_ROUTE)
    def write(
        actor: Annotated[PlatformActor, Depends(require_platform_permission(WRITE_CODE))],
    ) -> dict[str, str]:
        return {"user_id": str(actor.user_id)}

    cast(FastAPI, api.app).include_router(router)
    return api


@pytest.fixture
def make_role(db_admin: "psycopg.Connection[Any]") -> Iterator[RoleFactory]:
    """Create a custom platform role holding exactly `permissions`; all are removed afterwards."""
    created: list[uuid.UUID] = []

    def factory(*permissions: str) -> tuple[uuid.UUID, str]:
        role_id, code = uuid.uuid4(), f"test_{uuid.uuid4().hex[:10]}"
        db_admin.execute(
            "INSERT INTO roles (id, scope, code, name, is_system)"
            " VALUES (%s, 'platform', %s, 'Test role', false)",
            (role_id, code),
        )
        for permission in permissions:
            row = db_admin.execute(
                "INSERT INTO role_permissions (role_id, permission_id)"
                " SELECT %s, id FROM permissions WHERE code = %s RETURNING role_id",
                (role_id, permission),
            ).fetchone()
            assert row is not None, f"unknown permission {permission}"
        created.append(role_id)
        return role_id, code

    yield factory
    for role_id in created:
        # Invitations that named the role (an invite test) must go before the role can.
        db_admin.execute("DELETE FROM invitations WHERE role_id = %s", (role_id,))
        db_admin.execute("DELETE FROM role_assignments WHERE role_id = %s", (role_id,))
        db_admin.execute("DELETE FROM role_permissions WHERE role_id = %s", (role_id,))
        db_admin.execute("DELETE FROM roles WHERE id = %s", (role_id,))

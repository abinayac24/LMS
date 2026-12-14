"""Step 3 against a real database and real HTTP: grants are loaded live, per request.

Revoked, suspended, expired or deleted assignments grant nothing; changing a role's permissions
takes effect on the next request with the SAME token; a denial is one uniform 403; every role
change is audited without personal data.
"""

import uuid
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from typing import Annotated, Any, cast

import psycopg
import pytest
from fastapi import APIRouter, Depends, FastAPI
from fastapi.testclient import TestClient

from app.authorization.assignments import change_platform_assignment, grant_platform_role
from app.authorization.dependencies import require_platform_permission
from app.authorization.grants import load_platform_grants, load_tenant_grants
from app.authorization.policy import Resource, Subject, evaluate
from app.core.exceptions import AppError
from app.platform_admin.actor import PlatformActor
from app.tenancy.context import TenantContext
from scripts import seed_test_tenants as s
from tests.auth.helpers import error_shape, get, new_request_id
from tests.auth.test_platform_actor import assign, make_platform_user, platform_token

PLATFORM_ME = "/api/v1/platform/auth/me"
GUARDED = "/_test/guarded"
PERMISSION_DENIED = (403, "PERMISSION_DENIED", "You do not have permission to do this")
ACCESS_DENIED = (403, "PLATFORM_ACCESS_DENIED", "Platform access denied")


@pytest.fixture
def guarded(api: TestClient) -> TestClient:
    """The real app plus one route gated by `require_platform_permission`."""
    router = APIRouter()

    @router.get(GUARDED)
    def route(
        actor: Annotated[
            PlatformActor, Depends(require_platform_permission("role_assignment.create"))
        ],
    ) -> dict[str, str]:
        return {"user_id": str(actor.user_id)}

    cast(FastAPI, api.app).include_router(router)
    return api


@pytest.fixture
def empty_role(db_admin: "psycopg.Connection[Any]") -> Iterator[str]:
    """A platform role with NO permissions, removed afterwards."""
    code = f"test_empty_{uuid.uuid4().hex[:8]}"
    db_admin.execute(
        "INSERT INTO roles (scope, code, name, is_system) VALUES ('platform', %s, 'Empty', false)",
        (code,),
    )
    try:
        yield code
    finally:
        db_admin.execute(
            "DELETE FROM role_assignments WHERE role_id IN"
            " (SELECT id FROM roles WHERE scope = 'platform' AND code = %s)",
            (code,),
        )
        db_admin.execute(
            "DELETE FROM role_permissions WHERE role_id IN"
            " (SELECT id FROM roles WHERE scope = 'platform' AND code = %s)",
            (code,),
        )
        db_admin.execute("DELETE FROM roles WHERE scope = 'platform' AND code = %s", (code,))


def catalog_size(conn: "psycopg.Connection[Any]") -> int:
    row = conn.execute(
        "SELECT count(*) FROM role_permissions rp JOIN roles r ON r.id = rp.role_id"
        " WHERE r.scope = 'platform' AND r.code = 'platform_owner'"
    ).fetchone()
    assert row is not None
    return int(row[0])


# ------------------------------------ the route gate over HTTP --------------------------------


def test_the_owner_passes_a_permission_gate(
    guarded: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    email, user_id = make_platform_user(db_admin, password_hash, "platform_owner")
    response = get(guarded, GUARDED, platform_token(guarded, email))
    assert response.status_code == 200
    assert response.json()["user_id"] == str(user_id)


def test_a_role_without_the_permission_gets_one_uniform_403(
    guarded: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    # The seeded auditor is a real Super Admin, but its role lacks role_assignment.create.
    email, _ = make_platform_user(db_admin, password_hash, "platform_auditor")
    response = get(guarded, GUARDED, platform_token(guarded, email))
    assert error_shape(response) == PERMISSION_DENIED
    # The message never names the missing permission.
    assert "role_assignment" not in response.text


def test_a_tenant_token_never_reaches_a_permission_gate(guarded: TestClient) -> None:
    from tests.auth.helpers import EMAIL_A1, login

    response = login(guarded, EMAIL_A1)
    token = str(response.json()["data"]["access_token"])
    assert get(guarded, GUARDED, token).status_code == 401


def test_no_token_is_unauthenticated(guarded: TestClient) -> None:
    assert get(guarded, GUARDED).status_code == 401


def test_permissions_changes_take_effect_on_the_next_request_with_the_same_token(
    guarded: TestClient,
    db_admin: "psycopg.Connection[Any]",
    password_hash: str,
    empty_role: str,
) -> None:
    email, _ = make_platform_user(db_admin, password_hash, empty_role)
    token = platform_token(guarded, email)
    assert error_shape(get(guarded, GUARDED, token)) == PERMISSION_DENIED

    link = (
        "INSERT INTO role_permissions (role_id, permission_id)"
        " SELECT r.id, p.id FROM roles r, permissions p"
        " WHERE r.scope = 'platform' AND r.code = %s AND p.code = 'role_assignment.create'"
    )
    db_admin.execute(link, (empty_role,))
    assert get(guarded, GUARDED, token).status_code == 200

    db_admin.execute(
        "DELETE FROM role_permissions WHERE role_id IN"
        " (SELECT id FROM roles WHERE scope = 'platform' AND code = %s)",
        (empty_role,),
    )
    assert error_shape(get(guarded, GUARDED, token)) == PERMISSION_DENIED


@pytest.mark.parametrize(
    "change",
    [
        "UPDATE role_assignments SET status = 'REVOKED' WHERE id = %s",
        "UPDATE role_assignments SET status = 'SUSPENDED' WHERE id = %s",
        "UPDATE role_assignments SET expires_at = now() - interval '1 minute' WHERE id = %s",
        "UPDATE role_assignments SET deleted_at = now() WHERE id = %s",
    ],
)
def test_a_revoked_suspended_expired_or_deleted_assignment_grants_nothing(
    guarded: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str, change: str
) -> None:
    email, user_id = make_platform_user(db_admin, password_hash)
    assignment_id = assign(db_admin, user_id, "platform_owner")
    token = platform_token(guarded, email)
    assert get(guarded, GUARDED, token).status_code == 200
    assert load_platform_grants(user_id) != []

    db_admin.execute(change, (assignment_id,))
    assert load_platform_grants(user_id) == []
    assert error_shape(get(guarded, GUARDED, token)) == ACCESS_DENIED


def test_a_deleted_role_grants_nothing(
    guarded: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    email, user_id = make_platform_user(db_admin, password_hash, "platform_owner")
    token = platform_token(guarded, email)
    db_admin.execute(
        "UPDATE roles SET deleted_at = now() WHERE scope='platform' AND code='platform_owner'"
    )
    try:
        assert load_platform_grants(user_id) == []
        assert get(guarded, GUARDED, token).status_code == 403
    finally:
        db_admin.execute("UPDATE roles SET deleted_at = NULL WHERE scope = 'platform'")


def test_me_reports_the_current_permissions(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    owner, _ = make_platform_user(db_admin, password_hash, "platform_owner")
    auditor, _ = make_platform_user(db_admin, password_hash, "platform_auditor")
    owner_perms = get(api, PLATFORM_ME, platform_token(api, owner)).json()["data"]["permissions"]
    auditor_perms = get(api, PLATFORM_ME, platform_token(api, auditor)).json()["data"][
        "permissions"
    ]
    assert len(owner_perms) == catalog_size(db_admin)
    assert owner_perms == sorted(owner_perms)
    assert "audit_event.view" in auditor_perms
    assert "role_assignment.create" not in auditor_perms
    assert set(auditor_perms) < set(owner_perms)


def test_a_role_with_no_permissions_is_a_super_admin_with_an_empty_list(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str, empty_role: str
) -> None:
    email, _ = make_platform_user(db_admin, password_hash, empty_role)
    data = get(api, PLATFORM_ME, platform_token(api, email)).json()["data"]
    assert data["permissions"] == []


# --------------------------------------- tenant grants ----------------------------------------


@pytest.fixture
def tenant_state(api: TestClient) -> TestClient:
    """The engines are wired to the test database by `api`; the loader needs nothing else."""
    return api


def ws_ctx(user: uuid.UUID, org: uuid.UUID, ws: uuid.UUID) -> TenantContext:
    return TenantContext(organization_id=org, workspace_id=ws, user_id=user)


def test_tenant_grants_are_loaded_for_the_users_own_workspace_only(
    tenant_state: TestClient,
) -> None:
    grants = load_tenant_grants(ws_ctx(s.USER_A1, s.ORG_A, s.WS_A1))
    assert [(g.permission, g.scope, g.workspace_id) for g in grants] == [
        ("courses.view", "workspace", s.WS_A1)
    ]
    # Same user, a sibling workspace of the same organization where they hold no assignment.
    assert load_tenant_grants(ws_ctx(s.USER_A1, s.ORG_A, s.WS_A2)) == []
    # Another organization's workspace.
    assert load_tenant_grants(ws_ctx(s.USER_A1, s.ORG_B, s.WS_B1)) == []


def test_one_users_assignment_never_counts_for_another(tenant_state: TestClient) -> None:
    assert load_tenant_grants(ws_ctx(s.USER_A2, s.ORG_A, s.WS_A1)) == []
    assert load_tenant_grants(ws_ctx(s.USER_B1, s.ORG_A, s.WS_A1)) == []


def test_organization_scope_grants_load_in_an_organization_context(
    tenant_state: TestClient,
) -> None:
    grants = load_tenant_grants(TenantContext(organization_id=s.ORG_A, user_id=s.USER_ORG_A))
    assert [(g.permission, g.scope, g.organization_id) for g in grants] == [
        ("courses.view", "organization", s.ORG_A)
    ]
    assert load_tenant_grants(TenantContext(organization_id=s.ORG_B, user_id=s.USER_ORG_A)) == []


def test_a_tenant_grant_is_evaluated_against_the_resources_own_ids(
    tenant_state: TestClient,
) -> None:
    grants = load_tenant_grants(ws_ctx(s.USER_A1, s.ORG_A, s.WS_A1))
    me = Subject(s.USER_A1)
    here = Resource(type="courses", organization_id=s.ORG_A, workspace_id=s.WS_A1)
    sibling = Resource(type="courses", organization_id=s.ORG_A, workspace_id=s.WS_A2)
    other_org = Resource(type="courses", organization_id=s.ORG_B, workspace_id=s.WS_B1)
    assert evaluate(me, "courses.view", here, grants).allowed
    assert not evaluate(me, "courses.view", sibling, grants).allowed
    assert not evaluate(me, "courses.view", other_org, grants).allowed
    assert not evaluate(me, "courses.edit", here, grants).allowed


@pytest.mark.parametrize(
    "change",
    [
        "UPDATE role_assignments SET status = 'REVOKED' WHERE id = %s",
        "UPDATE role_assignments SET status = 'SUSPENDED' WHERE id = %s",
        "UPDATE role_assignments SET expires_at = now() - interval '1 minute' WHERE id = %s",
        "UPDATE role_assignments SET deleted_at = now() WHERE id = %s",
    ],
)
def test_revoked_or_expired_tenant_assignments_grant_nothing(
    tenant_state: TestClient, db_admin: "psycopg.Connection[Any]", change: str
) -> None:
    assert load_tenant_grants(ws_ctx(s.USER_A1, s.ORG_A, s.WS_A1)) != []
    original = db_admin.execute(
        "SELECT status, expires_at, deleted_at FROM role_assignments WHERE id = %s", (s.ASSIGN_A1,)
    ).fetchone()
    assert original is not None
    db_admin.execute(change, (s.ASSIGN_A1,))
    try:
        assert load_tenant_grants(ws_ctx(s.USER_A1, s.ORG_A, s.WS_A1)) == []
    finally:
        db_admin.execute(
            "UPDATE role_assignments SET status = %s, expires_at = %s, deleted_at = %s"
            " WHERE id = %s",
            (*original, s.ASSIGN_A1),
        )
    assert load_tenant_grants(ws_ctx(s.USER_A1, s.ORG_A, s.WS_A1)) != []


def test_a_tenant_assignment_expiring_in_the_future_still_grants(
    tenant_state: TestClient, db_admin: "psycopg.Connection[Any]"
) -> None:
    db_admin.execute(
        "UPDATE role_assignments SET expires_at = %s WHERE id = %s",
        (datetime.now(UTC) + timedelta(hours=1), s.ASSIGN_A1),
    )
    try:
        assert load_tenant_grants(ws_ctx(s.USER_A1, s.ORG_A, s.WS_A1)) != []
    finally:
        db_admin.execute(
            "UPDATE role_assignments SET expires_at = NULL WHERE id = %s", (s.ASSIGN_A1,)
        )


def test_a_tenant_grant_lookup_needs_a_user_and_an_organization() -> None:
    with pytest.raises(ValueError):
        load_tenant_grants(TenantContext(user_id=s.USER_A1))


def test_resource_ids_and_conditions_come_through_the_loader(
    tenant_state: TestClient, db_admin: "psycopg.Connection[Any]"
) -> None:
    subject_id = uuid.uuid4()
    db_admin.execute(
        "UPDATE role_assignments SET resource_ids = %s::jsonb WHERE id = %s",
        (f'{{"courses": ["{subject_id}"]}}', s.ASSIGN_A1),
    )
    db_admin.execute(
        'UPDATE role_permissions SET conditions = \'{"status_in": ["PUBLISHED"]}\'::jsonb'
        " WHERE role_id = %s AND permission_id = %s",
        (s.ROLE_A1, s.PERM_VIEW),
    )
    try:
        grants = load_tenant_grants(ws_ctx(s.USER_A1, s.ORG_A, s.WS_A1))
        me = Subject(s.USER_A1)

        def course(rid: uuid.UUID, status: str) -> Resource:
            return Resource(
                type="courses",
                id=rid,
                organization_id=s.ORG_A,
                workspace_id=s.WS_A1,
                status=status,
            )

        assert evaluate(me, "courses.view", course(subject_id, "PUBLISHED"), grants).allowed
        assert not evaluate(me, "courses.view", course(uuid.uuid4(), "PUBLISHED"), grants).allowed
        assert not evaluate(me, "courses.view", course(subject_id, "DRAFT"), grants).allowed
    finally:
        db_admin.execute(
            "UPDATE role_assignments SET resource_ids = '{}'::jsonb WHERE id = %s", (s.ASSIGN_A1,)
        )
        db_admin.execute(
            "UPDATE role_permissions SET conditions = '{}'::jsonb WHERE role_id = %s"
            " AND permission_id = %s",
            (s.ROLE_A1, s.PERM_VIEW),
        )


def test_malformed_stored_allow_lists_only_narrow_access(
    tenant_state: TestClient, db_admin: "psycopg.Connection[Any]"
) -> None:
    db_admin.execute(
        'UPDATE role_assignments SET resource_ids = \'{"courses": "everything"}\'::jsonb'
        " WHERE id = %s",
        (s.ASSIGN_A1,),
    )
    try:
        grants = load_tenant_grants(ws_ctx(s.USER_A1, s.ORG_A, s.WS_A1))
        resource = Resource(
            type="courses", id=uuid.uuid4(), organization_id=s.ORG_A, workspace_id=s.WS_A1
        )
        assert not evaluate(Subject(s.USER_A1), "courses.view", resource, grants).allowed
    finally:
        db_admin.execute(
            "UPDATE role_assignments SET resource_ids = '{}'::jsonb WHERE id = %s", (s.ASSIGN_A1,)
        )


# ----------------------------------- assignment changes + audit -------------------------------


def actor_for(user_id: uuid.UUID) -> PlatformActor:
    return PlatformActor(user_id=user_id, session_id=uuid.uuid4(), role_codes=("platform_owner",))


def role_id_of(conn: "psycopg.Connection[Any]", code: str) -> uuid.UUID:
    row = conn.execute(
        "SELECT id FROM roles WHERE scope = 'platform' AND code = %s", (code,)
    ).fetchone()
    assert row is not None, code
    return uuid.UUID(str(row[0]))


def audit_rows(conn: "psycopg.Connection[Any]", request_id: str) -> list[tuple[Any, ...]]:
    return conn.execute(
        "SELECT action, resource_type, resource_id, actor_user_id, before_values, after_values"
        " FROM audit_events WHERE request_id = %s ORDER BY occurred_at, id",
        (request_id,),
    ).fetchall()


def test_granting_a_role_takes_effect_immediately_and_is_audited(
    guarded: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    _, owner_id = make_platform_user(db_admin, password_hash, "platform_owner")
    email, target_id = make_platform_user(db_admin, password_hash)
    token = platform_token(guarded, email)
    assert error_shape(get(guarded, GUARDED, token)) == ACCESS_DENIED

    request_id = new_request_id("grant")
    assignment_id = grant_platform_role(
        actor_for(owner_id),
        target_user_id=target_id,
        role_id=role_id_of(db_admin, "platform_owner"),
        request_id=request_id,
    )
    assert get(guarded, GUARDED, token).status_code == 200
    rows = audit_rows(db_admin, request_id)
    assert [(r[0], r[1], r[2], r[3]) for r in rows] == [
        ("role_assignment.created", "role_assignment", assignment_id, owner_id)
    ]
    assert rows[0][5] == {"scope": "platform", "status": "ACTIVE"}
    assert email not in str(rows)


@pytest.mark.parametrize(
    ("change", "status"),
    [("suspend", "SUSPENDED"), ("revoke", "REVOKED")],
)
def test_suspending_or_revoking_cuts_access_at_once_and_is_audited(
    guarded: TestClient,
    db_admin: "psycopg.Connection[Any]",
    password_hash: str,
    change: str,
    status: str,
) -> None:
    _, owner_id = make_platform_user(db_admin, password_hash, "platform_owner")
    email, target_id = make_platform_user(db_admin, password_hash)
    assignment_id = assign(db_admin, target_id, "platform_owner")
    token = platform_token(guarded, email)
    assert get(guarded, GUARDED, token).status_code == 200

    request_id = new_request_id(change)
    change_platform_assignment(
        actor_for(owner_id), assignment_id=assignment_id, change=change, request_id=request_id
    )
    assert error_shape(get(guarded, GUARDED, token)) == ACCESS_DENIED
    rows = audit_rows(db_admin, request_id)
    assert [(r[0], r[4], r[5]) for r in rows] == [
        (
            f"role_assignment.{status.lower()}",
            {"status": "ACTIVE"},
            {"scope": "platform", "status": status},
        )
    ]


def test_restoring_a_suspended_assignment_grants_access_again(
    guarded: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    _, owner_id = make_platform_user(db_admin, password_hash, "platform_owner")
    email, target_id = make_platform_user(db_admin, password_hash)
    assignment_id = assign(db_admin, target_id, "platform_owner")
    token = platform_token(guarded, email)
    owner = actor_for(owner_id)
    change_platform_assignment(owner, assignment_id=assignment_id, change="suspend")
    assert get(guarded, GUARDED, token).status_code == 403
    change_platform_assignment(owner, assignment_id=assignment_id, change="restore")
    assert get(guarded, GUARDED, token).status_code == 200


def test_a_revoked_assignment_cannot_be_brought_back(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    _, owner_id = make_platform_user(db_admin, password_hash, "platform_owner")
    _, target_id = make_platform_user(db_admin, password_hash)
    assignment_id = assign(db_admin, target_id, "platform_owner")
    owner = actor_for(owner_id)
    change_platform_assignment(owner, assignment_id=assignment_id, change="revoke")
    for change in ("restore", "suspend", "revoke"):
        with pytest.raises(AppError) as info:
            change_platform_assignment(owner, assignment_id=assignment_id, change=change)
        assert info.value.code == "ASSIGNMENT_REVOKED"


def test_nobody_changes_their_own_assignment(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    _, owner_id = make_platform_user(db_admin, password_hash)
    own = assign(db_admin, owner_id, "platform_owner")
    owner = actor_for(owner_id)
    with pytest.raises(AppError) as granted:
        grant_platform_role(
            owner, target_user_id=owner_id, role_id=role_id_of(db_admin, "platform_auditor")
        )
    assert granted.value.code == "CANNOT_CHANGE_OWN_ASSIGNMENT"
    with pytest.raises(AppError) as changed:
        change_platform_assignment(owner, assignment_id=own, change="revoke")
    assert changed.value.code == "CANNOT_CHANGE_OWN_ASSIGNMENT"
    status = db_admin.execute(
        "SELECT status FROM role_assignments WHERE id = %s", (own,)
    ).fetchone()
    assert status == ("ACTIVE",)


def test_granting_rejects_unknown_roles_unknown_users_tenant_users_and_duplicates(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    _, owner_id = make_platform_user(db_admin, password_hash, "platform_owner")
    _, target_id = make_platform_user(db_admin, password_hash)
    owner = actor_for(owner_id)

    def code_of(**kwargs: Any) -> str:
        with pytest.raises(AppError) as info:
            grant_platform_role(owner, **kwargs)
        return info.value.code

    auditor = role_id_of(db_admin, "platform_auditor")
    assert code_of(target_user_id=target_id, role_id=uuid.uuid4()) == "ROLE_NOT_FOUND"
    assert code_of(target_user_id=uuid.uuid4(), role_id=auditor) == "USER_NOT_FOUND"
    # A tenant account can never hold a platform role (and the service says it does not exist).
    assert code_of(target_user_id=s.USER_A1, role_id=auditor) == "USER_NOT_FOUND"
    grant_platform_role(owner, target_user_id=target_id, role_id=auditor)
    assert code_of(target_user_id=target_id, role_id=auditor) == "ROLE_ALREADY_ASSIGNED"


def test_changing_an_unknown_assignment_is_not_found(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    _, owner_id = make_platform_user(db_admin, password_hash, "platform_owner")
    with pytest.raises(AppError) as info:
        change_platform_assignment(actor_for(owner_id), assignment_id=uuid.uuid4(), change="revoke")
    assert info.value.code == "ROLE_ASSIGNMENT_NOT_FOUND"
    with pytest.raises(ValueError):
        change_platform_assignment(
            actor_for(owner_id), assignment_id=uuid.uuid4(), change="promote"
        )


def test_a_tenant_assignment_is_out_of_reach_of_the_platform_service(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    _, owner_id = make_platform_user(db_admin, password_hash, "platform_owner")
    with pytest.raises(AppError) as info:
        change_platform_assignment(actor_for(owner_id), assignment_id=s.ASSIGN_A1, change="revoke")
    assert info.value.code == "ROLE_ASSIGNMENT_NOT_FOUND"


# ------------------------- deny by default, and the seeded role mapping -----------------------


def test_a_permission_code_that_is_not_in_the_catalog_denies_even_the_owner(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    router = APIRouter()

    @router.get("/_test/unknown")
    def unknown(
        actor: Annotated[
            PlatformActor, Depends(require_platform_permission("nonexistent.permission"))
        ],
    ) -> dict[str, str]:
        return {"user_id": str(actor.user_id)}

    cast(FastAPI, api.app).include_router(router)
    email, _ = make_platform_user(db_admin, password_hash, "platform_owner")
    token = platform_token(api, email)
    assert error_shape(get(api, "/_test/unknown", token)) == PERMISSION_DENIED


def _verbs(resource: str, *verbs: str) -> set[str]:
    return {f"{resource}.{verb}" for verb in verbs}


EXPECTED_ROLE_PERMISSIONS: dict[str, set[str]] = {
    "platform_security_admin": (
        _verbs("audit_event", "view", "view_all", "export")
        | _verbs("session", "view", "view_all", "delete", "delete_all", "manage")
        | _verbs("invitation", "view", "view_all", "create", "update", "delete", "manage")
        | {
            "user.view",
            "user.view_all",
            "role.view",
            "role.view_all",
            "role_assignment.view",
            "role_assignment.view_all",
            "organization.view_all",
            "workspace.view_all",
            "dashboard.view",  # migration 0011
            "customer.view",  # migration 0014
            "customer.view_all",  # migration 0014
        }
    ),
    "platform_auditor": {
        "audit_event.view",
        "audit_event.view_all",
        "audit_event.export",
        "organization.view_all",
        "workspace.view_all",
        "institution.view_all",
        "user.view_all",
        "dashboard.view",  # migration 0011
        "customer.view",  # migration 0014
        "customer.view_all",  # migration 0014
    },
}


def role_permissions(conn: "psycopg.Connection[Any]", role_code: str) -> set[str]:
    rows = conn.execute(
        "SELECT p.code FROM role_permissions rp JOIN roles r ON r.id = rp.role_id"
        " JOIN permissions p ON p.id = rp.permission_id"
        " WHERE r.scope = 'platform' AND r.code = %s",
        (role_code,),
    ).fetchall()
    return {row[0] for row in rows}


@pytest.mark.parametrize("role_code", sorted(EXPECTED_ROLE_PERMISSIONS))
def test_a_seeded_platform_role_holds_exactly_its_documented_permissions(
    api: TestClient, db_admin: "psycopg.Connection[Any]", role_code: str
) -> None:
    assert role_permissions(db_admin, role_code) == EXPECTED_ROLE_PERMISSIONS[role_code]


def test_the_owner_holds_every_permission_in_the_catalog_and_nothing_else(
    api: TestClient, db_admin: "psycopg.Connection[Any]"
) -> None:
    catalog = {
        row[0]
        for row in db_admin.execute(
            r"SELECT code FROM permissions WHERE code ~ '^[a-z_]+\.[a-z_]+$'"
            " AND code NOT IN ('courses.view', 'courses.edit')"
        ).fetchall()
    }
    owner = role_permissions(db_admin, "platform_owner")
    assert owner == catalog
    # 68 from 0009, dashboard.view from 0011, two email-settings permissions from 0012, five customer
    # permissions from 0014. This database is built by the reference chain (`app/database/migrations`);
    # the plan permissions belong to the live console's own `platform_schema` chain (p0006), which
    # this harness does not build.
    assert len(owner) == 76
    assert {"notification.view_settings", "notification.update_settings"} <= owner
    # Security admin and auditor are strictly narrower, and no role gains a permission the
    # catalog does not define.
    for role_code, expected in EXPECTED_ROLE_PERMISSIONS.items():
        assert expected < owner, role_code


def test_each_platform_role_gets_exactly_those_permissions_from_me(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    for role_code, expected in EXPECTED_ROLE_PERMISSIONS.items():
        email, _ = make_platform_user(db_admin, password_hash, role_code)
        data = get(api, PLATFORM_ME, platform_token(api, email)).json()["data"]
        assert set(data["permissions"]) == expected, role_code

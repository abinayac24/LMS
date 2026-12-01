"""No privilege-escalation path (ADR-0039). Every rule is stated and tested by permissions.

Service-level tests drive `grant_platform_role` / `change_platform_assignment` the way a route will
(the actor is whoever passed the route's permission gate); one HTTP test covers inviting. Fixtures
create their own accounts and custom roles, so nothing here depends on a role's name beyond using
the seeded roles as ready-made "weak" and "strong" examples.
"""

import json
import uuid
from typing import Any

import psycopg
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.authorization.assignments import change_platform_assignment, grant_platform_role
from app.authorization.escalation import (
    MANAGEMENT_PERMISSIONS,
    count_full_authority,
    held_permissions,
    missing_permissions,
    preserves_full_authority,
)
from app.core.exceptions import AppError
from app.database.platform import platform_session
from app.platform_admin.actor import PlatformActor
from tests.auth.helpers import error_shape, new_request_id
from tests.auth.test_platform_actor import assign, make_platform_user, platform_token
from tests.platform_admin.conftest import RoleFactory

ESCALATION = (403, "ESCALATION_DENIED", "This would exceed your own permissions")
INVITATIONS = "/api/v1/platform/invitations"


def actor_for(user_id: uuid.UUID) -> PlatformActor:
    return PlatformActor(user_id=user_id, session_id=uuid.uuid4(), role_codes=())


def role_id_of(conn: "psycopg.Connection[Any]", code: str) -> uuid.UUID:
    row = conn.execute(
        "SELECT id FROM roles WHERE scope = 'platform' AND code = %s", (code,)
    ).fetchone()
    assert row is not None, code
    return uuid.UUID(str(row[0]))


def status_of(conn: "psycopg.Connection[Any]", assignment_id: uuid.UUID) -> str:
    row = conn.execute(
        "SELECT status FROM role_assignments WHERE id = %s", (assignment_id,)
    ).fetchone()
    assert row is not None
    return str(row[0])


def assignment_count(conn: "psycopg.Connection[Any]", user_id: uuid.UUID) -> int:
    row = conn.execute(
        "SELECT count(*) FROM role_assignments WHERE user_id = %s", (user_id,)
    ).fetchone()
    assert row is not None
    return int(row[0])


def admin_with(
    conn: "psycopg.Connection[Any]", password_hash: str, make_role: RoleFactory, *perms: str
) -> tuple[uuid.UUID, uuid.UUID]:
    """A platform account holding a custom role of exactly `perms`: (user id, assignment id)."""
    _, code = make_role(*perms)
    _, user_id = make_platform_user(conn, password_hash)
    return user_id, assign(conn, user_id, code)


def code_of(call: Any, *args: Any, **kwargs: Any) -> str:
    with pytest.raises(AppError) as info:
        call(*args, **kwargs)
    return info.value.code


# ------------------------------------------ pure parts -----------------------------------------


def test_missing_permissions_is_a_sorted_set_difference() -> None:
    assert missing_permissions({"a.x", "b.y"}, ["b.y", "c.z", "a.w"]) == ["a.w", "c.z"]
    assert missing_permissions({"a.x"}, []) == []
    assert missing_permissions(set(), ["a.x"]) == ["a.x"]


def test_the_management_permissions_are_real_catalog_codes(
    api: TestClient, db_admin: "psycopg.Connection[Any]"
) -> None:
    rows = db_admin.execute("SELECT code FROM permissions").fetchall()
    assert {row[0] for row in rows} >= MANAGEMENT_PERMISSIONS


# ------------------------------------- rule 1: hold what you grant -----------------------------


def test_nobody_can_grant_a_role_with_permissions_they_do_not_hold(
    api: TestClient,
    db_admin: "psycopg.Connection[Any]",
    password_hash: str,
    make_role: RoleFactory,
) -> None:
    actor_id, _ = admin_with(db_admin, password_hash, make_role, "role_assignment.create")
    _, target_id = make_platform_user(db_admin, password_hash)
    stronger, _ = make_role("role_assignment.create", "role.delete")
    same, _ = make_role("role_assignment.create")
    request_id = new_request_id("esc")

    with pytest.raises(AppError) as info:
        grant_platform_role(
            actor_for(actor_id), target_user_id=target_id, role_id=stronger, request_id=request_id
        )
    assert (info.value.status_code, info.value.code, info.value.message) == ESCALATION
    # The message never names a permission, and nothing was created or audited.
    assert "role.delete" not in info.value.message
    assert assignment_count(db_admin, target_id) == 0
    audited = db_admin.execute(
        "SELECT count(*) FROM audit_events WHERE request_id = %s", (request_id,)
    ).fetchone()
    assert audited == (0,)

    # A role whose permissions the actor DOES hold is fine.
    grant_platform_role(actor_for(actor_id), target_user_id=target_id, role_id=same)
    assert assignment_count(db_admin, target_id) == 1


def test_a_conditional_grant_does_not_count_as_holding_the_permission(
    api: TestClient,
    db_admin: "psycopg.Connection[Any]",
    password_hash: str,
    make_role: RoleFactory,
) -> None:
    role_id, code = make_role("role_assignment.create", "role.delete")
    db_admin.execute(
        "UPDATE role_permissions SET conditions = %s::jsonb WHERE role_id = %s AND permission_id ="
        " (SELECT id FROM permissions WHERE code = 'role.delete')",
        (json.dumps({"status_in": ["DRAFT"]}), role_id),
    )
    actor_id = make_platform_user(db_admin, password_hash)[1]
    assign(db_admin, actor_id, code)
    assert "role.delete" not in held_permissions(actor_id)
    assert "role_assignment.create" in held_permissions(actor_id)

    _, target_id = make_platform_user(db_admin, password_hash)
    wants_delete, _ = make_role("role.delete")
    assert (
        code_of(
            grant_platform_role, actor_for(actor_id), target_user_id=target_id, role_id=wants_delete
        )
        == "ESCALATION_DENIED"
    )


def test_an_allow_list_limited_assignment_does_not_count_as_holding(
    api: TestClient,
    db_admin: "psycopg.Connection[Any]",
    password_hash: str,
    make_role: RoleFactory,
) -> None:
    _, code = make_role("role_assignment.create", "role.delete")
    actor_id = make_platform_user(db_admin, password_hash)[1]
    assignment = assign(db_admin, actor_id, code)
    assert "role.delete" in held_permissions(actor_id)
    db_admin.execute(
        "UPDATE role_assignments SET resource_ids = %s::jsonb WHERE id = %s",
        (json.dumps({"role": [str(uuid.uuid4())]}), assignment),
    )
    assert held_permissions(actor_id) == frozenset()


def test_a_suspended_assignment_holds_nothing(
    api: TestClient,
    db_admin: "psycopg.Connection[Any]",
    password_hash: str,
    make_role: RoleFactory,
) -> None:
    actor_id, assignment = admin_with(db_admin, password_hash, make_role, "role_assignment.create")
    assert held_permissions(actor_id) == {"role_assignment.create"}
    db_admin.execute(
        "UPDATE role_assignments SET status = 'SUSPENDED' WHERE id = %s", (assignment,)
    )
    assert held_permissions(actor_id) == frozenset()


def test_restoring_an_assignment_requires_holding_its_role_too(
    api: TestClient,
    db_admin: "psycopg.Connection[Any]",
    password_hash: str,
    make_role: RoleFactory,
) -> None:
    actor_id, _ = admin_with(db_admin, password_hash, make_role, "role_assignment.update")
    # A target whose powerful assignment is suspended has no live permissions, so the actor
    # outranks them; but restoring would hand the powerful role out again.
    _, target_id = make_platform_user(db_admin, password_hash)
    powerful = assign(db_admin, target_id, "platform_owner")
    db_admin.execute("UPDATE role_assignments SET status = 'SUSPENDED' WHERE id = %s", (powerful,))

    assert (
        code_of(
            change_platform_assignment,
            actor_for(actor_id),
            assignment_id=powerful,
            change="restore",
        )
        == "ESCALATION_DENIED"
    )
    assert status_of(db_admin, powerful) == "SUSPENDED"


# ---------------------------------- rule 2: no acting on a stronger account --------------------


def test_a_lesser_admin_cannot_change_a_stronger_accounts_assignments(
    api: TestClient,
    db_admin: "psycopg.Connection[Any]",
    password_hash: str,
    make_role: RoleFactory,
) -> None:
    actor_id, _ = admin_with(
        db_admin, password_hash, make_role, "role_assignment.update", "role_assignment.delete"
    )
    _, owner_id = make_platform_user(db_admin, password_hash)
    owner_assignment = assign(db_admin, owner_id, "platform_owner")
    for change in ("suspend", "revoke"):
        assert (
            code_of(
                change_platform_assignment,
                actor_for(actor_id),
                assignment_id=owner_assignment,
                change=change,
            )
            == "ESCALATION_DENIED"
        ), change
    assert status_of(db_admin, owner_assignment) == "ACTIVE"


def test_nobody_grants_anything_to_a_stronger_account(
    api: TestClient,
    db_admin: "psycopg.Connection[Any]",
    password_hash: str,
    make_role: RoleFactory,
) -> None:
    actor_id, _ = admin_with(db_admin, password_hash, make_role, "role_assignment.create")
    _, owner_id = make_platform_user(db_admin, password_hash, "platform_owner")
    weak, _ = make_role("role_assignment.create")
    assert (
        code_of(grant_platform_role, actor_for(actor_id), target_user_id=owner_id, role_id=weak)
        == "ESCALATION_DENIED"
    )


def test_an_admin_can_change_a_weaker_accounts_assignment(
    api: TestClient,
    db_admin: "psycopg.Connection[Any]",
    password_hash: str,
    make_role: RoleFactory,
) -> None:
    actor_id, _ = admin_with(
        db_admin,
        password_hash,
        make_role,
        "role_assignment.update",
        "role_assignment.delete",
        "role_assignment.create",
    )
    _, weak_code = make_role("role_assignment.update")
    _, target_id = make_platform_user(db_admin, password_hash)
    assignment = assign(db_admin, target_id, weak_code)
    actor = actor_for(actor_id)
    change_platform_assignment(actor, assignment_id=assignment, change="suspend")
    assert status_of(db_admin, assignment) == "SUSPENDED"
    change_platform_assignment(actor, assignment_id=assignment, change="restore")
    assert status_of(db_admin, assignment) == "ACTIVE"
    change_platform_assignment(actor, assignment_id=assignment, change="revoke")
    assert status_of(db_admin, assignment) == "REVOKED"


def test_the_owner_can_do_all_of_it(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    _, owner_id = make_platform_user(db_admin, password_hash, "platform_owner")
    _, target_id = make_platform_user(db_admin, password_hash)
    auditor = role_id_of(db_admin, "platform_auditor")
    assignment = grant_platform_role(actor_for(owner_id), target_user_id=target_id, role_id=auditor)
    change_platform_assignment(actor_for(owner_id), assignment_id=assignment, change="revoke")
    assert status_of(db_admin, assignment) == "REVOKED"


# ------------------------------------- self change stays refused -------------------------------


def test_nobody_changes_their_own_assignments_even_with_every_permission(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    _, owner_id = make_platform_user(db_admin, password_hash, "platform_owner")
    own = assign(db_admin, owner_id, "platform_auditor")
    auditor = role_id_of(db_admin, "platform_security_admin")
    assert (
        code_of(grant_platform_role, actor_for(owner_id), target_user_id=owner_id, role_id=auditor)
        == "CANNOT_CHANGE_OWN_ASSIGNMENT"
    )
    for change in ("suspend", "revoke", "restore"):
        assert (
            code_of(
                change_platform_assignment, actor_for(owner_id), assignment_id=own, change=change
            )
            == "CANNOT_CHANGE_OWN_ASSIGNMENT"
        )
    assert status_of(db_admin, own) == "ACTIVE"


# ------------------------------- rule 3: full authority survives -------------------------------


def only_holders(conn: "psycopg.Connection[Any]", *keep: uuid.UUID) -> None:
    """Suspend every other platform account (the auth fixtures restore them for the next test)."""
    conn.execute(
        "UPDATE users SET status = 'SUSPENDED' WHERE account_type = 'PLATFORM' AND NOT (id = ANY(%s))",
        (list(keep),),
    )


def test_a_change_that_removes_the_last_full_authority_is_refused_and_rolled_back(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    _, holder = make_platform_user(db_admin, password_hash)
    assignment = assign(db_admin, holder, "platform_owner")
    only_holders(db_admin, holder)

    with (
        pytest.raises(AppError) as info,
        platform_session() as session,
        preserves_full_authority(session),
    ):
        session.execute(
            text("UPDATE role_assignments SET status = 'REVOKED' WHERE id = :id"),
            {"id": assignment},
        )
    assert (info.value.status_code, info.value.code) == (409, "LAST_FULL_AUTHORITY")
    assert status_of(db_admin, assignment) == "ACTIVE"  # the whole transaction was undone


def test_a_change_is_allowed_while_another_account_keeps_full_authority(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    _, first = make_platform_user(db_admin, password_hash)
    first_assignment = assign(db_admin, first, "platform_owner")
    _, second = make_platform_user(db_admin, password_hash, "platform_owner")
    only_holders(db_admin, first, second)

    with platform_session() as session, preserves_full_authority(session):
        assert count_full_authority(session) == 2
        session.execute(
            text("UPDATE role_assignments SET status = 'REVOKED' WHERE id = :id"),
            {"id": first_assignment},
        )
    assert status_of(db_admin, first_assignment) == "REVOKED"
    with platform_session() as session:
        assert count_full_authority(session) == 1


def test_an_installation_with_no_full_authority_is_not_blocked(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    _, someone = make_platform_user(db_admin, password_hash)
    weak = assign(db_admin, someone, "platform_auditor")
    only_holders(db_admin, someone)
    with platform_session() as session, preserves_full_authority(session):
        assert count_full_authority(session) == 0
        session.execute(
            text("UPDATE role_assignments SET status = 'REVOKED' WHERE id = :id"),
            {"id": weak},
        )
    assert status_of(db_admin, weak) == "REVOKED"


def test_only_an_unconditional_live_complete_holder_counts_as_full_authority(
    api: TestClient,
    db_admin: "psycopg.Connection[Any]",
    password_hash: str,
    make_role: RoleFactory,
) -> None:
    _, almost = make_role(*sorted(MANAGEMENT_PERMISSIONS - {"role.delete"}))
    _, complete = make_role(*sorted(MANAGEMENT_PERMISSIONS))
    _, user_a = make_platform_user(db_admin, password_hash)
    assign(db_admin, user_a, almost)
    _, user_b = make_platform_user(db_admin, password_hash)
    assignment_b = assign(db_admin, user_b, complete)
    only_holders(db_admin, user_a, user_b)
    with platform_session() as session:
        assert count_full_authority(session) == 1  # only B holds all of them

    db_admin.execute(
        "UPDATE role_assignments SET expires_at = now() - interval '1 minute' WHERE id = %s",
        (assignment_b,),
    )
    with platform_session() as session:
        assert count_full_authority(session) == 0  # an expired assignment does not count
    db_admin.execute("UPDATE role_assignments SET expires_at = NULL WHERE id = %s", (assignment_b,))
    db_admin.execute(
        "UPDATE role_permissions SET conditions = %s::jsonb WHERE role_id = %s AND permission_id ="
        " (SELECT id FROM permissions WHERE code = 'role.delete')",
        (json.dumps({"status_in": ["X"]}), role_id_of(db_admin, complete)),
    )
    with platform_session() as session:
        assert count_full_authority(session) == 0  # a conditional grant does not count


# ------------------------------------- inviting into a platform role ---------------------------


def invite(api: TestClient, token: str, role_id: uuid.UUID, email: str) -> Any:
    api.cookies.clear()
    return api.post(
        INVITATIONS,
        headers={"Authorization": f"Bearer {token}", "Idempotency-Key": uuid.uuid4().hex},
        json={"scope": "platform", "email": email, "role_id": str(role_id)},
    )


def test_inviting_into_a_platform_role_requires_holding_its_permissions(
    api: TestClient,
    db_admin: "psycopg.Connection[Any]",
    password_hash: str,
    make_role: RoleFactory,
) -> None:
    _, actor_code = make_role("invitation.create", "invitation.view_all")
    email, actor_id = make_platform_user(db_admin, password_hash)
    assign(db_admin, actor_id, actor_code)
    token = platform_token(api, email)

    owner_role = role_id_of(db_admin, "platform_owner")
    refused = invite(api, token, owner_role, f"new-{uuid.uuid4().hex[:8]}@example.test")
    assert error_shape(refused) == ESCALATION
    assert "platform_owner" not in refused.text

    same_perms, _ = make_role("invitation.create")
    allowed = invite(api, token, same_perms, f"new-{uuid.uuid4().hex[:8]}@example.test")
    assert allowed.status_code == 201, allowed.text


def test_the_refusal_does_not_depend_on_the_address(
    api: TestClient,
    db_admin: "psycopg.Connection[Any]",
    password_hash: str,
    make_role: RoleFactory,
) -> None:
    """An existing account and a new address get the same escalation answer."""
    _, actor_code = make_role("invitation.create")
    email, actor_id = make_platform_user(db_admin, password_hash)
    assign(db_admin, actor_id, actor_code)
    token = platform_token(api, email)
    owner_role = role_id_of(db_admin, "platform_owner")
    existing_email, _ = make_platform_user(db_admin, password_hash)
    shapes = {
        error_shape(invite(api, token, owner_role, address))
        for address in (existing_email, f"fresh-{uuid.uuid4().hex[:8]}@example.test")
    }
    assert shapes == {ESCALATION}

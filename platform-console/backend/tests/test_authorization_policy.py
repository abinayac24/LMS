"""The pure authorization decision (no database, no HTTP)."""

import uuid
from datetime import UTC, datetime, timedelta

import pytest

from app.authorization.policy import (
    Grant,
    Resource,
    Subject,
    check_conditions,
    evaluate,
    split_code,
)

ME = Subject(uuid.uuid4())
OTHER = uuid.uuid4()
ORG, ORG2 = uuid.uuid4(), uuid.uuid4()
WS, WS2 = uuid.uuid4(), uuid.uuid4()
SUBJECT_1, SUBJECT_2 = uuid.uuid4(), uuid.uuid4()


def allowed(action: str, resource: Resource, *grants: Grant) -> bool:
    return evaluate(ME, action, resource, grants).allowed


def reason(action: str, resource: Resource, *grants: Grant) -> str:
    return evaluate(ME, action, resource, grants).reason


def ws_grant(code: str, **kwargs: object) -> Grant:
    return Grant(permission=code, scope="workspace", organization_id=ORG, workspace_id=WS, **kwargs)  # type: ignore[arg-type]


def ws_resource(rtype: str, **kwargs: object) -> Resource:
    return Resource(type=rtype, organization_id=ORG, workspace_id=WS, **kwargs)  # type: ignore[arg-type]


# ------------------------------------------ the basics ----------------------------------------


def test_no_grants_denies() -> None:
    assert evaluate(ME, "institution.view_all", ws_resource("institution"), []).reason == (
        "no_permission"
    )


def test_a_matching_grant_allows() -> None:
    assert allowed(
        "institution.view_all", ws_resource("institution"), ws_grant("institution.view_all")
    )


def test_a_different_permission_does_not_allow() -> None:
    assert not allowed(
        "institution.create", ws_resource("institution"), ws_grant("institution.view_all")
    )


def test_manage_implies_nothing_else() -> None:
    for verb in ("view", "view_all", "create", "update", "delete"):
        assert not allowed(
            f"institution.{verb}", ws_resource("institution"), ws_grant("institution.manage")
        )


def test_the_all_form_satisfies_the_plain_verb_but_not_the_reverse() -> None:
    resource = ws_resource("institution")
    assert allowed("institution.update", resource, ws_grant("institution.update_all"))
    assert not allowed("institution.update_all", resource, ws_grant("institution.update"))
    # `create` has no `_all` form, so nothing stands in for it.
    assert not allowed("institution.create", resource, ws_grant("institution.create_all"))


def test_a_grant_for_one_resource_type_cannot_be_spent_on_another() -> None:
    assert reason("user.view", ws_resource("institution"), ws_grant("user.view")) == (
        "resource_type_mismatch"
    )
    assert not allowed("user.view", ws_resource("institution"), ws_grant("institution.view"))


def test_a_malformed_action_is_an_error_not_an_allow() -> None:
    for bad in ("", "view", "a.b.c", ".view", "user."):
        with pytest.raises(ValueError):
            split_code(bad)
    with pytest.raises(ValueError):
        evaluate(ME, "nonsense", ws_resource("x"), [])


# ----------------------------------------------- scope ----------------------------------------


def test_a_platform_grant_applies_everywhere() -> None:
    grant = Grant(permission="organization.view_all", scope="platform")
    assert allowed("organization.view_all", Resource(type="organization"), grant)
    assert allowed(
        "organization.view_all", Resource(type="organization", organization_id=ORG), grant
    )


def test_an_organization_grant_stops_at_its_organization() -> None:
    grant = Grant(permission="workspace.view_all", scope="organization", organization_id=ORG)
    assert allowed("workspace.view_all", Resource(type="workspace", organization_id=ORG), grant)
    assert reason(
        "workspace.view_all", Resource(type="workspace", organization_id=ORG2), grant
    ) == ("out_of_scope")


def test_a_resource_that_states_no_organization_never_matches_a_tenant_grant() -> None:
    grant = Grant(permission="workspace.view_all", scope="organization", organization_id=ORG)
    assert not allowed("workspace.view_all", Resource(type="workspace"), grant)
    assert not allowed(
        "institution.view_all", Resource(type="institution"), ws_grant("institution.view_all")
    )


def test_a_workspace_grant_needs_both_ids_to_match() -> None:
    grant = ws_grant("institution.view_all")
    assert allowed("institution.view_all", ws_resource("institution"), grant)
    # Same organization, sibling workspace: the same-organization IDOR case.
    sibling = Resource(type="institution", organization_id=ORG, workspace_id=WS2)
    assert reason("institution.view_all", sibling, grant) == "out_of_scope"
    # Right workspace id, wrong organization.
    foreign = Resource(type="institution", organization_id=ORG2, workspace_id=WS)
    assert reason("institution.view_all", foreign, grant) == "out_of_scope"
    # An organization-level resource (no workspace) is not reachable through a workspace grant.
    assert not allowed(
        "institution.view_all", Resource(type="institution", organization_id=ORG), grant
    )


def test_an_organization_grant_matches_by_organization_only() -> None:
    # The policy matches an organization-scope grant by organization. That organization
    # membership opens no workspace DATA is enforced elsewhere: the seeded organization role
    # template carries no workspace-data permissions, and database RLS gives an organization-only
    # context no workspace rows. This test pins the policy's own behaviour.
    org_grant = Grant(permission="institution.view_all", scope="organization", organization_id=ORG)
    assert allowed("institution.view_all", ws_resource("institution"), org_grant)
    assert not allowed(
        "institution.view_all",
        Resource(type="institution", organization_id=ORG2, workspace_id=WS),
        org_grant,
    )


# -------------------------------------- "this subject, not all" -------------------------------


def teacher_grant() -> Grant:
    return ws_grant("subject.update", resource_ids={"subject": (str(SUBJECT_1),)})


def test_a_teacher_manages_the_named_subject_and_not_the_others() -> None:
    grant = teacher_grant()
    assert allowed("subject.update", ws_resource("subject", id=SUBJECT_1), grant)
    assert reason("subject.update", ws_resource("subject", id=SUBJECT_2), grant) == (
        "resource_not_allowed"
    )


def test_a_restricted_grant_cannot_prove_a_collection_or_a_create() -> None:
    assert not allowed("subject.update", ws_resource("subject"), teacher_grant())


def test_an_allow_list_for_another_type_does_not_restrict_this_type() -> None:
    grant = ws_grant("institution.view_all", resource_ids={"subject": (str(SUBJECT_1),)})
    assert allowed("institution.view_all", ws_resource("institution", id=uuid.uuid4()), grant)


def test_an_empty_allow_list_matches_nothing() -> None:
    grant = ws_grant("subject.update", resource_ids={"subject": ()})
    assert not allowed("subject.update", ws_resource("subject", id=SUBJECT_1), grant)


# --------------------------------------------- ownership --------------------------------------


def test_plain_verbs_cover_own_records_only_when_the_record_has_an_owner() -> None:
    grant = ws_grant("submission.update")
    assert allowed("submission.update", ws_resource("submission", owner_id=ME.user_id), grant)
    assert reason("submission.update", ws_resource("submission", owner_id=OTHER), grant) == (
        "not_owner"
    )
    # A record with no owner concept has no ownership limit.
    assert allowed("submission.update", ws_resource("submission"), grant)


def test_the_all_form_ignores_ownership() -> None:
    assert allowed(
        "submission.update",
        ws_resource("submission", owner_id=OTHER),
        ws_grant("submission.update_all"),
    )


def test_a_non_owned_verb_ignores_ownership() -> None:
    assert allowed(
        "submission.approve",
        ws_resource("submission", owner_id=OTHER),
        ws_grant("submission.approve"),
    )


# ------------------------------------------- conditions ----------------------------------------


def test_status_in_condition() -> None:
    grant = ws_grant("submission.approve", conditions={"status_in": ["SUBMITTED"]})
    assert allowed("submission.approve", ws_resource("submission", status="SUBMITTED"), grant)
    assert reason("submission.approve", ws_resource("submission", status="DRAFT"), grant) == (
        "condition_failed"
    )
    assert not allowed("submission.approve", ws_resource("submission"), grant)


def test_owner_only_condition_applies_even_to_an_all_grant() -> None:
    grant = ws_grant("submission.update_all", conditions={"owner_only": True})
    assert allowed("submission.update", ws_resource("submission", owner_id=ME.user_id), grant)
    assert not allowed("submission.update", ws_resource("submission", owner_id=OTHER), grant)
    assert not allowed("submission.update", ws_resource("submission"), grant)


@pytest.mark.parametrize(
    "conditions",
    [
        {"unknown_key": True},
        {"status_in": "SUBMITTED"},
        {"status_in": [1, 2]},
        {"owner_only": "yes"},
        {"owner_only": False},
        {"malformed": True},
    ],
)
def test_unknown_or_malformed_conditions_deny(conditions: dict[str, object]) -> None:
    grant = ws_grant("submission.approve", conditions=conditions)
    resource = ws_resource("submission", status="SUBMITTED", owner_id=ME.user_id)
    assert not allowed("submission.approve", resource, grant)
    assert not check_conditions(conditions, ME, resource)


def test_empty_conditions_pass() -> None:
    assert check_conditions({}, ME, ws_resource("submission"))


# ----------------------------------------------- expiry ----------------------------------------


def test_an_expired_grant_is_refused_even_if_the_loader_passed_it_along() -> None:
    expired = ws_grant("institution.view_all", expires_at=datetime.now(UTC) - timedelta(seconds=1))
    live = ws_grant("institution.view_all", expires_at=datetime.now(UTC) + timedelta(hours=1))
    assert reason("institution.view_all", ws_resource("institution"), expired) == "grant_expired"
    assert allowed("institution.view_all", ws_resource("institution"), live)


def test_one_passing_grant_is_enough_and_a_failing_one_does_not_block_it() -> None:
    narrow = ws_grant("subject.update", resource_ids={"subject": (str(SUBJECT_1),)})
    broad = ws_grant("subject.update_all")
    assert allowed("subject.update", ws_resource("subject", id=SUBJECT_2), narrow, broad)

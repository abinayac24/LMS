import pytest
from app.authz.engine import expand_legacy
from app.authz.permissions import LEGACY_IMPLIES, P, is_known_permission
from app.authz.system_roles import SYSTEM_ROLES
from app.authz.types import Grant
from app.modules.institution import validators as v


@pytest.mark.parametrize("name", ["Asia/Kolkata", "UTC", "America/Argentina/Buenos_Aires"])
def test_valid_timezones(name: str) -> None:
    assert v.timezone_name(name) == name


@pytest.mark.parametrize("name", ["Mars/Olympus", "../etc/passwd", "", "Asia/", "a b"])
def test_invalid_timezones(name: str) -> None:
    with pytest.raises(ValueError):
        v.timezone_name(name)


def test_https_phone_email_country_locale() -> None:
    assert v.https_url("https://college.edu/path") == "https://college.edu/path"
    for bad in ("http://college.edu", "college.edu", "ftp://x.y", "https://"):
        with pytest.raises(ValueError):
            v.https_url(bad)
    assert v.phone_number("+91 (44) 1234-5678") == "+91 (44) 1234-5678"
    for bad in ("123", "phone", "+1234567890123456"):
        with pytest.raises(ValueError):
            v.phone_number(bad)
    assert v.email_address(" A@B.CO ") == "a@b.co"
    with pytest.raises(ValueError):
        v.email_address("a@b")
    assert v.country_code("in") == "IN"
    with pytest.raises(ValueError):
        v.country_code("IND")
    assert v.locale_tag("en-IN") == "en-IN"
    with pytest.raises(ValueError):
        v.locale_tag("English")


def test_legacy_keys_expand_with_the_same_scope_and_never_add_set_primary() -> None:
    campus = "11111111-1111-1111-1111-111111111111"
    import uuid

    scope = uuid.UUID(campus)
    expanded = expand_legacy([Grant(P.INSTITUTION_STRUCTURE_MANAGE, "campus", scope)])
    keys = {g.permission for g in expanded}
    assert {P.CAMPUS_UPDATE, P.DEPARTMENT_CREATE, P.DEPARTMENT_DEACTIVATE} <= keys
    assert P.CAMPUS_SET_PRIMARY not in keys
    assert all(g.scope_type == "campus" and g.scope_id == scope for g in expanded)
    assert expand_legacy(expanded) == expanded  # idempotent


def test_catalogue_and_role_mapping_are_consistent() -> None:
    for implied in LEGACY_IMPLIES.values():
        assert all(is_known_permission(k) for k in implied)
    for role in SYSTEM_ROLES:
        assert all(is_known_permission(k) for k in role.permissions), role.key
    by_key = {r.key: set(r.permissions) for r in SYSTEM_ROLES}
    # only institution-wide roles may choose the primary campus
    holders = {k for k, perms in by_key.items() if P.CAMPUS_SET_PRIMARY in perms}
    assert holders == {"institution_admin", "academic_admin"}
    # the auditor stays read-only: view keys yes, mutations no
    auditor = by_key["auditor"]
    assert {P.CAMPUS_VIEW, P.DEPARTMENT_VIEW, P.INSTITUTION_VIEW} <= auditor
    assert (
        not {P.CAMPUS_CREATE, P.CAMPUS_UPDATE, P.DEPARTMENT_UPDATE, P.INSTITUTION_UPDATE} & auditor
    )


def test_sprint2_permissions_are_mapped_conservatively() -> None:
    by_key = {r.key: set(r.permissions) for r in SYSTEM_ROLES}
    year_admin = {k for k, perms in by_key.items() if P.ACADEMIC_YEAR_CLOSE in perms}
    assert year_admin == {"institution_admin", "academic_admin"}
    catalogue_managers = {k for k, perms in by_key.items() if P.QUALIFICATION_MANAGE in perms}
    assert catalogue_managers == {"institution_admin", "academic_admin"}
    assert {P.PROGRAM_VIEW, P.ACADEMIC_YEAR_VIEW, P.SEMESTER_VIEW, P.QUALIFICATION_VIEW} <= by_key[
        "auditor"
    ]
    assert not {P.PROGRAM_UPDATE, P.ACADEMIC_YEAR_ACTIVATE, P.SEMESTER_UPDATE} & by_key["auditor"]
    assert P.PROGRAM_UPDATE in by_key["department_head"]
    assert P.PROGRAM_DEACTIVATE not in by_key["department_head"]

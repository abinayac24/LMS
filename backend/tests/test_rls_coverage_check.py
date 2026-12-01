"""Pure unit tests for the RLS coverage check (the DB-backed tests are in tests/db)."""

from scripts.check_rls_coverage import (
    RoleAttrs,
    TableRls,
    find_role_violations,
    find_violations,
    to_conninfo,
)


def test_no_tables_passes() -> None:
    assert find_violations([]) == []


def test_fully_protected_table_passes() -> None:
    assert find_violations([TableRls("public", "courses", True, True, 2)]) == []


def test_missing_rls_policy_and_force_are_all_reported() -> None:
    problems = find_violations([TableRls("public", "courses", False, False, 0)])
    assert len(problems) == 3


def test_enabled_but_not_forced_fails() -> None:
    problems = find_violations([TableRls("public", "courses", True, False, 1)])
    assert problems == ["public.courses: RLS is not forced (FORCE ROW LEVEL SECURITY)"]


def test_tables_without_tenant_columns_are_covered_by_default() -> None:
    # Fail closed: a table is only skipped if it is on the explicit exempt list.
    plain = TableRls("public", "notes", False, False, 0, tenant_scoped=False)
    assert len(find_violations([plain])) == 3


def test_exempt_tables_are_skipped() -> None:
    catalog = TableRls("public", "permissions", False, False, 0, tenant_scoped=False)
    version = TableRls("public", "alembic_version", False, False, 0, tenant_scoped=False)
    assert find_violations([catalog, version]) == []


def test_exempt_table_with_tenant_columns_fails() -> None:
    bad = TableRls("public", "permissions", False, False, 0, tenant_scoped=True)
    assert find_violations([bad]) == [
        "public.permissions: exempt from RLS but has a workspace_id/organization_id column"
    ]


def test_same_name_in_another_schema_is_not_exempt() -> None:
    other = TableRls("other", "permissions", False, False, 0, tenant_scoped=False)
    assert len(find_violations([other])) == 3


def _clean_roles() -> list[RoleAttrs]:
    return [
        RoleAttrs("agnohire_app", False, False),
        RoleAttrs("agnohire_platform", False, False),
        RoleAttrs("agnohire_auth", False, False),
    ]


def test_roles_ok() -> None:
    assert find_role_violations(_clean_roles()) == []


def test_superuser_bypassrls_and_missing_roles_are_reported() -> None:
    roles = [RoleAttrs("agnohire_app", True, False)]
    problems = find_role_violations(roles)
    assert "role agnohire_app: is a superuser (bypasses RLS)" in problems
    assert any("agnohire_platform: does not exist" in p for p in problems)
    assert any("agnohire_auth: does not exist" in p for p in problems)
    bypass = find_role_violations(
        [
            RoleAttrs("agnohire_app", False, True),
            RoleAttrs("agnohire_platform", False, False),
            RoleAttrs("agnohire_auth", False, False),
        ]
    )
    assert bypass == ["role agnohire_app: has BYPASSRLS"]


def test_auth_role_privileges_are_checked_like_the_others() -> None:
    roles = [r for r in _clean_roles() if r.name != "agnohire_auth"]
    roles.append(RoleAttrs("agnohire_auth", True, True))
    problems = find_role_violations(roles)
    assert "role agnohire_auth: is a superuser (bypasses RLS)" in problems
    assert "role agnohire_auth: has BYPASSRLS" in problems


def test_conninfo_conversion() -> None:
    assert to_conninfo("postgresql+psycopg://u:p@h/db") == "postgresql://u:p@h/db"

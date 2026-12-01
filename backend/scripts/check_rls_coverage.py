"""Fail the build if tenant isolation is not enforced by the database.

Rules (spec sections 3.6 and 13; ADR-0016/0017):
  1. EVERY table must have RLS enabled AND forced and at least one policy, except tables on the
     explicit EXEMPT_TABLES list below. This fails closed: a new table is covered by default.
  2. A table with a workspace_id or organization_id column can never be exempt.
  3. The application and platform roles must exist, must not be superusers and must not have
     BYPASSRLS (a superuser or BYPASSRLS role silently ignores every policy).

Usage: AGNOHIRE_DATABASE_URL=... python scripts/check_rls_coverage.py
"""

import os
import sys
from dataclasses import dataclass

import psycopg

# Tables that legitimately have no RLS. Keep this list tiny and justified.
EXEMPT_TABLES: dict[str, str] = {
    "alembic_version": "migration bookkeeping; no tenant data",
    "permissions": "global permission catalog; no tenant columns",
}

CHECKED_ROLES = ("agnohire_app", "agnohire_platform", "agnohire_auth")

TABLES_QUERY = """
SELECT n.nspname, c.relname, c.relrowsecurity, c.relforcerowsecurity,
       (SELECT count(*) FROM pg_policy p WHERE p.polrelid = c.oid) AS policy_count,
       EXISTS (SELECT 1 FROM pg_attribute a
               WHERE a.attrelid = c.oid
                 AND a.attname IN ('workspace_id', 'organization_id')
                 AND a.attnum > 0 AND NOT a.attisdropped) AS tenant_scoped
FROM pg_class c
JOIN pg_namespace n ON n.oid = c.relnamespace
WHERE c.relkind IN ('r', 'p')
  AND n.nspname NOT IN ('pg_catalog', 'information_schema', 'pg_toast')
ORDER BY n.nspname, c.relname
"""

ROLES_QUERY = """
SELECT rolname, rolsuper, rolbypassrls FROM pg_roles WHERE rolname = ANY(%s)
"""


@dataclass(frozen=True)
class TableRls:
    schema: str
    table: str
    rls_enabled: bool
    rls_forced: bool
    policy_count: int
    tenant_scoped: bool = True


@dataclass(frozen=True)
class RoleAttrs:
    name: str
    superuser: bool
    bypass_rls: bool


def find_violations(tables: list[TableRls]) -> list[str]:
    problems: list[str] = []
    for t in tables:
        name = f"{t.schema}.{t.table}"
        if t.schema == "public" and t.table in EXEMPT_TABLES:
            if t.tenant_scoped:
                problems.append(
                    f"{name}: exempt from RLS but has a workspace_id/organization_id column"
                )
            continue
        if not t.rls_enabled:
            problems.append(f"{name}: RLS is not enabled")
        if not t.rls_forced:
            problems.append(f"{name}: RLS is not forced (FORCE ROW LEVEL SECURITY)")
        if t.policy_count == 0:
            problems.append(f"{name}: no RLS policy defined")
    return problems


def find_role_violations(roles: list[RoleAttrs]) -> list[str]:
    problems: list[str] = []
    found = {role.name for role in roles}
    for missing in sorted(set(CHECKED_ROLES) - found):
        problems.append(f"role {missing}: does not exist (run infra/db/bootstrap_roles.sh)")
    for role in roles:
        if role.superuser:
            problems.append(f"role {role.name}: is a superuser (bypasses RLS)")
        if role.bypass_rls:
            problems.append(f"role {role.name}: has BYPASSRLS")
    return problems


def fetch_tables(conninfo: str) -> list[TableRls]:
    with psycopg.connect(conninfo) as conn, conn.cursor() as cur:
        cur.execute(TABLES_QUERY)  # constant query, no user input
        return [
            TableRls(s, t, bool(en), bool(fo), int(pc), bool(ts))
            for s, t, en, fo, pc, ts in cur.fetchall()
        ]


def fetch_roles(conninfo: str) -> list[RoleAttrs]:
    with psycopg.connect(conninfo) as conn, conn.cursor() as cur:
        cur.execute(ROLES_QUERY, (list(CHECKED_ROLES),))
        return [RoleAttrs(n, bool(su), bool(bp)) for n, su, bp in cur.fetchall()]


def to_conninfo(url: str) -> str:
    # SQLAlchemy URLs use postgresql+psycopg://; libpq wants postgresql://
    return url.replace("postgresql+psycopg://", "postgresql://", 1)


def main() -> int:
    url = os.environ.get("AGNOHIRE_DATABASE_URL")
    if not url:
        print("AGNOHIRE_DATABASE_URL is not set", file=sys.stderr)
        return 2
    conninfo = to_conninfo(url)
    tables = fetch_tables(conninfo)
    problems = find_violations(tables) + find_role_violations(fetch_roles(conninfo))
    if problems:
        print("RLS coverage check FAILED:")
        for problem in problems:
            print(f"  - {problem}")
        return 1
    print(f"RLS coverage check passed ({len(tables)} table(s) and {len(CHECKED_ROLES)} roles).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Architectural tripwire: No automated organization creation in dev database.

NOTE: This scan is a development tripwire against accidental fixtures, demo data,
startup hooks, or migrations inserting records into the `organizations` table.
It is an operational discipline check, not a cryptographic security boundary.

Rules enforced:
1. No migration, app lifecycle code, router, or script outside the allow-list
   contains an SQL insert into the `organizations` table.
2. The core service function `create_organization` exists in `platform_admin/organizations.py`
   and AST inspection verifies it is called ONLY from `app/api/v1/platform_organizations.py`.
"""

import ast
import re
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
APP = BACKEND / "app"
SCRIPTS = BACKEND / "scripts"

# Allow-list of files permitted to contain SQL inserts into `organizations`:
# - The platform administration service (invoked by Super Admin via platform API)
# - The non-production test tenant seeding script (has its own environment guard)
ALLOW_LISTED_INSERT_FILES = {
    "app/platform_admin/organizations.py",
    "scripts/seed_test_tenants.py",
}

_INSERT_ORG_REGEX = re.compile(
    r"\binsert\s+into\s+(?:public\.)?organizations\b",
    re.IGNORECASE,
)


def test_no_unapproved_sql_inserts_into_organizations() -> None:
    """Scans all migrations, app code, and scripts for direct inserts into organizations."""
    violations: list[str] = []

    for root_dir in (APP, SCRIPTS):
        for ext in ("*.py", "*.sql"):
            for path in sorted(root_dir.rglob(ext)):
                rel_posix = path.relative_to(BACKEND).as_posix()
                if rel_posix in ALLOW_LISTED_INSERT_FILES:
                    continue

                text = path.read_text(encoding="utf-8")
                normalized = " ".join(text.split())
                if _INSERT_ORG_REGEX.search(normalized):
                    violations.append(rel_posix)

    assert violations == [], (
        f"Automated inserts into 'organizations' found in: {violations}. "
        "Organizations may only be created via the user-initiated platform API."
    )


def test_create_organization_call_graph_ast() -> None:
    """Enforces that `create_organization` is called ONLY from the platform API router."""
    service_file = APP / "platform_admin" / "organizations.py"
    assert service_file.exists(), (
        "Service file app/platform_admin/organizations.py is missing or moved"
    )

    service_tree = ast.parse(service_file.read_text(encoding="utf-8"))
    function_names = {
        node.name
        for node in ast.walk(service_tree)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    }
    assert "create_organization" in function_names, (
        "create_organization was renamed or moved from app/platform_admin/organizations.py"
    )

    allowed_caller = "app/api/v1/platform_organizations.py"
    callers: set[str] = set()

    for path in sorted(APP.rglob("*.py")):
        rel_posix = path.relative_to(BACKEND).as_posix()
        if rel_posix == "app/platform_admin/organizations.py":
            continue

        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                func = node.func
                called_name = None
                if isinstance(func, ast.Name):
                    called_name = func.id
                elif isinstance(func, ast.Attribute):
                    called_name = func.attr

                if called_name == "create_organization":
                    callers.add(rel_posix)

    assert callers == {allowed_caller}, (
        f"create_organization must be called ONLY by '{allowed_caller}'. Found: {callers}"
    )

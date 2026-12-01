"""Authorization is permission-based: application code never mentions a seeded role by name.

The list of names is read from migration 0009 itself, so it cannot go stale. Migrations, scripts
(the bootstrap command legitimately defaults to the first platform role) and tests are exempt.
"""

import importlib.util
import re
from pathlib import Path
from types import ModuleType

BACKEND = Path(__file__).resolve().parents[1]
APP = BACKEND / "app"
MIGRATION = APP / "database" / "migrations" / "versions" / "0009_rbac_assignments_catalog.py"


def load_migration() -> ModuleType:
    spec = importlib.util.spec_from_file_location("migration_0009", MIGRATION)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def seeded_role_codes() -> set[str]:
    migration = load_migration()
    platform = {code for code, _name, _perms in migration.PLATFORM_ROLES}
    templates = {code for _scope, code, _name, _description, _perms in migration.ROLE_TEMPLATES}
    return platform | templates


def test_the_scan_knows_the_seeded_roles() -> None:
    codes = seeded_role_codes()
    assert {"platform_owner", "platform_auditor", "workspace_admin"} <= codes
    assert len(codes) == 6


def test_no_application_module_mentions_a_seeded_role_code() -> None:
    patterns = {code: re.compile(rf"\b{re.escape(code)}\b") for code in seeded_role_codes()}
    hits: dict[str, list[str]] = {}
    for path in sorted(APP.rglob("*.py")):
        if "migrations" in path.parts:
            continue
        text = path.read_text(encoding="utf-8")
        found = [code for code, pattern in patterns.items() if pattern.search(text)]
        if found:
            hits[path.relative_to(APP).as_posix()] = found
    assert hits == {}, "application code must authorize by permission, never by role name"


def test_the_scan_would_catch_a_mention() -> None:
    patterns = [re.compile(rf"\b{re.escape(code)}\b") for code in seeded_role_codes()]
    sample = 'if actor.role == "platform_owner":\n    allow()\n'
    assert any(p.search(sample) for p in patterns)
    assert not any(p.search("platform_owner_extra_not_a_code") for p in patterns)

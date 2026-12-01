"""Architecture pins for the tenant trust boundary (like tests/test_context_setters.py)."""

import re
from pathlib import Path

APP = Path(__file__).resolve().parents[2] / "app"

# A TenantContext(...) call whose arguments mention workspace_id. Only the dependency that has
# PROVEN a workspace may build one from a request.
_WORKSPACE_CONTEXT = re.compile(r"TenantContext\([^)]*workspace_id", re.DOTALL)


def modules_matching(pattern: re.Pattern[str]) -> set[str]:
    return {
        path.relative_to(APP).as_posix()
        for path in APP.rglob("*.py")
        if "migrations" not in path.parts and pattern.search(path.read_text(encoding="utf-8"))
    }


def test_only_the_workspace_dependency_builds_a_workspace_bearing_context() -> None:
    assert modules_matching(_WORKSPACE_CONTEXT) == {"tenancy/dependencies.py"}


def test_route_modules_never_build_a_tenant_context() -> None:
    routes = {
        path.relative_to(APP).as_posix()
        for path in (APP / "api").rglob("*.py")
        if "TenantContext(" in path.read_text(encoding="utf-8")
    }
    # Only the self-service endpoints that act as the caller alone (user-only context).
    assert routes == {"api/v1/auth.py"}
    auth_py = (APP / "api/v1/auth.py").read_text(encoding="utf-8")
    assert not _WORKSPACE_CONTEXT.search(auth_py)

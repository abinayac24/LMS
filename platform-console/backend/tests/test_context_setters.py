"""Only the trusted session modules may write the tenant/auth context settings.

The database trusts whatever app.user_id / app.organization_id / app.workspace_id it is given
(ADR-0017), so the only protection against a request overriding them is that no other code path
can set them, and that request input never reaches SQL. This pins the first half: any module that
calls set_config or names an app.* context setting must be on this short, reviewed list.
Step 4 adds HTTP-level tests that headers, query strings, bodies and path ids cannot change the
context either.
"""

from pathlib import Path

APP_DIR = Path(__file__).resolve().parents[1] / "app"

# Reviewed writers of context settings. Adding to this list is a deliberate security decision.
ALLOWED_WRITERS = {
    Path("tenancy/session.py"),
    Path("database/auth.py"),  # the auth keys (ADR-0023); never raw request input
}

CONTEXT_MARKERS = (
    "set_config(",
    "SET LOCAL",
    "app.user_id",
    "app.workspace_id",
    "app.organization_id",
)


def test_only_reviewed_modules_write_context_settings() -> None:
    offenders = []
    for path in APP_DIR.rglob("*.py"):
        relative = path.relative_to(APP_DIR)
        if relative.parts[:2] == ("database", "migrations"):
            continue  # migrations define the functions that READ the settings
        text = path.read_text(encoding="utf-8")
        if any(marker in text for marker in CONTEXT_MARKERS) and relative not in ALLOWED_WRITERS:
            offenders.append(str(relative))
    assert offenders == []

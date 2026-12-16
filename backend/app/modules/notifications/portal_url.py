"""Where a student signs in: ONE rule, used by every sender (invitation worker, notifications).

The address is stored per institution in the shared database (``tenants.settings["studentPortalUrl"]``,
a base such as ``http://host:5174``), so every machine that runs a worker against the same database
builds the same link and none depends on its own ``.env``. The ``.env`` template is only the
fallback. The institution slug is always added HERE, so a template that forgot ``{slug}`` can no
longer send a student to the default institution.
"""

from __future__ import annotations

from typing import Any

from app.core.config import Settings

SETTINGS_KEY = "studentPortalUrl"


def _base(value: str) -> str:
    """Strip the placeholder, a trailing ``/login`` and slashes: ``http://h:5174/login/{slug}`` -> ``http://h:5174``."""
    text = value.strip().replace("{slug}", "").rstrip("/")
    if text.endswith("/login"):
        text = text[: -len("/login")]
    return text.rstrip("/")


def student_portal_base(settings: Settings, tenant_settings: dict[str, Any] | None) -> str:
    own = (tenant_settings or {}).get(SETTINGS_KEY)
    if isinstance(own, str) and own.strip():
        return _base(own)
    return _base(settings.student_login_url_template)


def student_login_url(settings: Settings, tenant_settings: dict[str, Any] | None, slug: str) -> str:
    """The institution's own student sign-in page, e.g. ``http://host:5174/login/<slug>``."""
    return f"{student_portal_base(settings, tenant_settings)}/login/{slug}"

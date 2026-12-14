"""Unit tests of the route -> plan-feature table (no database)."""

import pytest
from app.core.config import Settings
from app.entitlements.catalog import FEATURE_BY_SEGMENT, UNGATED, features_for
from app.main import create_app

from tests.test_security_units import operation_paths


@pytest.mark.parametrize(
    ("method", "path", "expected"),
    [
        ("GET", "/api/v1/campuses", ("core",)),
        ("GET", "/api/v1/programs/abc", ("academic_structure",)),
        ("POST", "/api/v1/students", ("people_management",)),
        ("GET", "/api/v1/placement-officers", ("placement",)),
        ("GET", "/api/v1/courses", ("lms_courses",)),
        ("POST", "/api/v1/courses/1/files", ("lms_courses", "rich_media")),
        ("GET", "/api/v1/learn/courses", ("lms_courses", "student_portal")),
        ("GET", "/api/v1/files/1/content", ("rich_media",)),
        ("GET", "/api/v1/students/export", ("people_management", "bulk_tools")),
        ("POST", "/api/v1/imports/students", ("bulk_tools",)),
        ("GET", "/api/v1/institution/settings", ("core",)),
        ("GET", "/api/v1/institution/email-settings", ("email_settings",)),
        ("GET", "/api/v1/institution/audit", ()),
        # roles: reading is always open, changing needs custom roles
        ("GET", "/api/v1/roles", ()),
        ("POST", "/api/v1/roles", ("custom_roles",)),
        ("PATCH", "/api/v1/roles/1", ("custom_roles",)),
        # never tied to a plan
        ("GET", "/api/v1/auth/me", ()),
        ("GET", "/api/v1/health", ()),
        ("GET", "/api/v1/notifications", ()),
        ("GET", "/api/v1/internal/console/stats", ()),
        ("GET", "/api/v1/not-a-route", ()),
        ("GET", "/", ()),
    ],
)
def test_features_for(method: str, path: str, expected: tuple[str, ...]) -> None:
    assert features_for(method, path) == expected


def test_every_api_path_segment_is_decided() -> None:
    """A new route family must be listed (gated) or explicitly ungated: no silent gaps."""
    app = create_app(
        Settings(  # type: ignore[call-arg]
            env="test",
            database_url="postgresql+asyncpg://u:p@h/db",
            redis_url="redis://h/0",
            jwt_access_secret="a" * 40,
            jwt_refresh_secret="b" * 40,
        )
    )
    segments = {
        path.removeprefix("/api/v1").split("/")[1]
        for path in operation_paths(app)
        if path.startswith("/api/v1/")
    }
    undecided = segments - set(FEATURE_BY_SEGMENT) - UNGATED
    assert not undecided, f"decide a plan feature (or UNGATED) for: {sorted(undecided)}"

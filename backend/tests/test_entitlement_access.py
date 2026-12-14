"""Plan enforcement rules (Phase 4), as pure functions: no database."""

from datetime import UTC, datetime, timedelta
from typing import Any

from app.entitlements import access
from app.entitlements.profile import build_block

END = datetime(2030, 1, 1, tzinfo=UTC)
ACTIVE = END - timedelta(days=1)
RESTRICTED = END + timedelta(days=30)


def snap(mode: str = "enforce", **features: dict[str, Any]) -> dict[str, Any]:
    base: dict[str, dict[str, Any]] = {
        "core": {"included": True, "staff": "hidden", "student": "hidden"},
        "academic_structure": {"included": True, "staff": "view_only", "student": "view_only"},
        "people_management": {"included": True, "staff": "hidden", "student": "full"},
        "bulk_tools": {"included": True, "staff": "view_only", "student": "view_only"},
        "rich_media": {"included": False, "staff": "full", "student": "full"},
        "lms_courses": {"included": True, "staff": "full", "student": "view_only"},
        "student_portal": {"included": True, "staff": "full", "student": "full"},
    }
    base.update(features)
    return {
        "plan_code": "p",
        "plan_name": "Plan",
        "subscription_status": "active",
        "features": base,
        "limits": {},
        "term_end": END.isoformat(),
        "grace_seconds": 100,
        "export_when_restricted": True,
        "mode": mode,
        "version": 1,
    }


def decide(
    method: str, path: str, user: str = "staff", now: datetime = RESTRICTED
) -> access.Refusal | None:
    return access.decide(snap(), method, f"/api/v1{path}", user, now)


def test_report_only_and_no_plan_refuse_nothing() -> None:
    assert access.decide(None, "POST", "/api/v1/programs", "staff", RESTRICTED) is None
    assert (
        access.decide(snap("report_only"), "POST", "/api/v1/programs", "staff", RESTRICTED) is None
    )


def test_a_feature_not_in_the_plan_is_unavailable_even_while_active() -> None:
    refusal = decide("GET", "/files/abc/content", now=ACTIVE)
    assert refusal is not None and refusal.code == access.CODE_UNAVAILABLE
    assert "not included" in refusal.message


def test_active_and_grace_allow_everything_included() -> None:
    assert decide("POST", "/programs", now=ACTIVE) is None
    assert decide("POST", "/programs", now=END + timedelta(seconds=99)) is None  # still in grace


def test_restricted_follows_the_after_grace_setting() -> None:
    assert decide("GET", "/programs") is None  # view only: reads work
    write = decide("POST", "/programs")
    assert write is not None and write.code == access.CODE_READ_ONLY
    hidden = decide("GET", "/students")
    assert hidden is not None and hidden.code == access.CODE_UNAVAILABLE
    assert decide("POST", "/courses") is None  # staff keep full access to courses


def test_core_is_never_hidden() -> None:
    assert decide("GET", "/campuses") is None
    refusal = decide("POST", "/campuses")
    assert refusal is not None and refusal.code == access.CODE_READ_ONLY


def test_students_use_their_own_setting_and_never_hear_about_the_plan() -> None:
    refusal = decide("POST", "/learn/lessons/1/complete", user="student")
    assert refusal is not None and refusal.code == access.CODE_READ_ONLY
    assert refusal.message == access.STUDENT_READ_ONLY
    assert decide("GET", "/learn/courses", user="student") is None
    gone = decide("GET", "/files/abc/content", user="student", now=ACTIVE)
    assert gone is not None and gone.message == access.STUDENT_UNAVAILABLE
    for message in (access.STUDENT_READ_ONLY, access.STUDENT_UNAVAILABLE):
        assert "plan" not in message.lower() and "institution" not in message.lower()


def test_post_that_only_reads_is_not_a_write() -> None:
    assert decide("POST", "/learn/files/abc/access", user="student") is None


def test_export_after_grace_follows_the_plan_switch() -> None:
    assert decide("GET", "/programs/export") is None  # switch on, bulk tools view-only
    off = snap()
    off["export_when_restricted"] = False
    refusal = access.decide(off, "GET", "/api/v1/programs/export", "staff", RESTRICTED)
    assert refusal is not None and refusal.code == access.CODE_READ_ONLY
    # not restricted: the switch does not matter
    assert access.decide(off, "GET", "/api/v1/programs/export", "staff", ACTIVE) is None


def test_export_needs_bulk_tools_in_the_plan() -> None:
    no_bulk = snap(bulk_tools={"included": False, "staff": "full", "student": "full"})
    refusal = access.decide(no_bulk, "GET", "/api/v1/programs/export", "staff", ACTIVE)
    assert refusal is not None and refusal.feature == "bulk_tools"


def test_suspended_behaves_like_restricted() -> None:
    suspended = snap()
    suspended["subscription_status"] = "suspended"
    assert access.decide(suspended, "POST", "/api/v1/programs", "staff", ACTIVE) is not None


def test_ungated_routes_always_work() -> None:
    for path in ("/auth/me", "/auth/refresh", "/auth/change-password", "/notifications"):
        assert decide("POST", path) is None, path


def test_feature_access_map_lists_only_what_is_not_full() -> None:
    staff = access.feature_access_map(snap(), "staff", RESTRICTED)
    assert staff["academic_structure"] == "view_only" and staff["people_management"] == "hidden"
    assert staff["core"] == "view_only" and "lms_courses" not in staff
    assert staff["rich_media"] == "hidden"
    assert access.feature_access_map(snap("report_only"), "staff", RESTRICTED) == {}
    assert access.feature_access_map(None, "staff", RESTRICTED) == {}


def test_a_students_profile_block_carries_nothing_about_the_plan() -> None:
    block = build_block(snap(), "student")
    assert block is not None and set(block) == {"featureAccess"}
    staff = build_block(snap(), "staff")
    assert staff is not None and staff["planName"] == "Plan" and "state" in staff


# ---------------------------------------------------------------- license suspension (staff read-only)
def suspended() -> dict[str, Any]:
    out = snap(rich_media={"included": True, "staff": "full", "student": "full"})
    out["license"] = {"status": "suspended", "key_version": 1}
    return out


def decide_suspended(
    method: str, path: str, user: str = "staff", now: datetime = ACTIVE
) -> access.Refusal | None:
    return access.decide(suspended(), method, f"/api/v1{path}", user, now)


def test_a_suspended_license_blocks_every_staff_write_even_on_ungated_routes() -> None:
    for method, path in (
        ("POST", "/programs"),
        ("PATCH", "/campuses/abc"),
        ("DELETE", "/courses/abc"),
        ("PATCH", "/institution/settings"),  # a plan never gates this
        ("POST", "/roles"),
        ("PUT", "/institution/email-settings"),
    ):
        refusal = decide_suspended(method, path)
        assert refusal is not None and refusal.code == access.CODE_SUSPENDED, (method, path)


def test_a_suspended_license_keeps_staff_reads_and_sign_in_working() -> None:
    assert decide_suspended("GET", "/programs") is None
    assert decide_suspended("GET", "/institution/settings") is None
    assert (
        decide_suspended("POST", "/files/abc/access") is None
    )  # a signed URL for viewing is a read
    for path in ("/auth/me", "/auth/refresh", "/auth/change-password", "/notifications/read"):
        assert decide_suspended("POST", path) is None, path


def test_a_suspended_license_never_affects_students() -> None:
    assert decide_suspended("POST", "/learn/lessons/abc/complete", "student") is None
    assert decide_suspended("GET", "/learn/courses", "student") is None


def test_a_suspended_license_does_nothing_without_enforcement_and_is_checked_first() -> None:
    soft = suspended()
    soft["mode"] = "report_only"
    assert access.decide(soft, "POST", "/api/v1/programs", "staff", ACTIVE) is None
    assert access.is_suspended(suspended()) and not access.is_suspended(snap())
    assert not access.is_suspended(None)


def test_only_staff_profiles_say_the_license_is_suspended() -> None:
    staff = build_block(suspended(), "staff")
    assert staff is not None and staff["licenseSuspended"] is True
    student = build_block(suspended(), "student")
    assert student is not None and set(student) == {"featureAccess"}

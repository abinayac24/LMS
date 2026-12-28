"""Which plan feature a request belongs to.

One small table maps the first path segment of an API route to the feature(s) a plan must include
for it. Keeping this in ONE place means a new route family forces one decision (a test fails until the
segment is listed here or explicitly marked ungated), and enforcement (a later phase) never needs a
per-route edit.

Feature keys are the console's catalogue (``platform.features``). An unknown key is treated as allowed.
"""

API_PREFIX = "/api/v1"

# first segment -> features. The gate is only attached to the institution, people, LMS and
# notification-settings routers; segments of other routers (auth, health, internal, inbox ...) are
# listed in UNGATED so a new segment cannot slip through unnoticed.
FEATURE_BY_SEGMENT: dict[str, tuple[str, ...]] = {
    # core
    "campuses": ("core",),
    "departments": ("core",),
    "role-assignments": ("core",),
    "permissions": ("core",),
    # academic structure
    "qualifications": ("academic_structure",),
    "programs": ("academic_structure",),
    "academic-years": ("academic_structure",),
    "semesters": ("academic_structure",),
    "batches": ("academic_structure",),
    "sections": ("academic_structure",),
    "calendar-events": ("academic_structure",),
    # people
    "users": ("people_management",),
    "faculty": ("people_management",),
    "trainers": ("people_management",),
    "department-heads": ("people_management",),
    "students": ("people_management",),
    "enrollments": ("people_management",),
    "student-documents": ("people_management",),
    "faculty-assignments": ("people_management",),
    "trainer-assignments": ("people_management",),
    "placement-officers": ("placement",),
    "imports": ("bulk_tools",),
    # learning
    "course-categories": ("lms_courses",),
    "courses": ("lms_courses",),
    "coursework": ("lms_courses",),
    # Assessments are part of the course product (report-only gate, like the rest).
    "assessments": ("lms_courses",),
    "question-banks": ("lms_courses",),
    "question-imports": ("lms_courses",),
    "question-drafts": ("lms_courses",),
    "assessment-calendar": ("lms_courses",),
    "questions": ("lms_courses",),
    "import-packages": ("lms_courses",),
    "learn": ("lms_courses", "student_portal"),
    "files": ("rich_media",),
    "me": ("student_portal",),
}

# Segments that are deliberately not tied to a plan feature.
UNGATED: frozenset[str] = frozenset(
    {
        "auth",
        "health",
        "internal",
        "notifications",
        "institution",  # settings, profile, audit, email-settings: see features_for
        "roles",  # reads are always open; writes need custom_roles: see features_for
    }
)

WRITE_METHODS = frozenset({"POST", "PUT", "PATCH", "DELETE"})


def features_for(method: str, path: str) -> tuple[str, ...]:
    """The features the request needs, or () when it is not tied to the plan."""
    if path.startswith(API_PREFIX):
        path = path[len(API_PREFIX) :]
    parts = [p for p in path.split("/") if p]
    if not parts:
        return ()
    head = parts[0]
    if head == "institution":
        if len(parts) > 1 and parts[1] == "email-settings":
            return ("email_settings",)
        if len(parts) > 1 and parts[1] == "audit":
            return ()  # advanced audit is not separated from the basic history yet
        return ("core",)
    if head == "roles":
        return ("custom_roles",) if method.upper() in WRITE_METHODS else ()
    needed = list(FEATURE_BY_SEGMENT.get(head, ()))
    if not needed:
        return ()
    # Uploads and media of a course need rich media.
    if head == "courses" and "files" in parts[1:]:
        needed.append("rich_media")
    # CSV export of any list needs the bulk tools.
    if parts[-1] == "export":
        needed.append("bulk_tools")
    return tuple(needed)

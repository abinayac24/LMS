"""Platform-owned permission catalogue (single source of truth).

Keys follow ``domain.resource.action``. ``scoped=True`` marks permissions that act on
*resources inside the institution hierarchy* (students, courses, ...): holding the
permission is necessary but not sufficient - the caller must also hold a scope (tenant-wide,
or campus/department/course/... assignment) that covers the specific resource (ABAC).
Unscoped permissions (dashboard, own profile, tenant-level settings) need only the role grant.

The catalogue is extended by later phases; ``seed_reference`` upserts it into ``permissions``.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class PermissionDef:
    key: str
    description: str
    scoped: bool = False

    @property
    def domain(self) -> str:
        return self.key.split(".", 1)[0]


class P:
    """Permission key constants (use these, never string literals, in routes)."""

    DASHBOARD_VIEW = "dashboard.view"
    SELF_PROFILE_MANAGE = "self.profile.manage"

    INSTITUTION_PROFILE_READ = "institution.profile.read"
    INSTITUTION_PROFILE_UPDATE = "institution.profile.update"
    INSTITUTION_EMAIL_MANAGE = "institution.email.manage"
    INSTITUTION_STRUCTURE_READ = "institution.structure.read"
    INSTITUTION_STRUCTURE_MANAGE = "institution.structure.manage"
    INSTITUTION_CALENDAR_READ = "institution.calendar.read"
    INSTITUTION_CALENDAR_MANAGE = "institution.calendar.manage"

    # Granular institution-management keys (spec section 6). The coarse keys above remain
    # valid for one release: see LEGACY_IMPLIES.
    INSTITUTION_VIEW = "institution.view"
    INSTITUTION_UPDATE = "institution.update"
    CAMPUS_VIEW = "campus.view"
    CAMPUS_CREATE = "campus.create"
    CAMPUS_UPDATE = "campus.update"
    CAMPUS_ACTIVATE = "campus.activate"
    CAMPUS_DEACTIVATE = "campus.deactivate"
    CAMPUS_SET_PRIMARY = "campus.set_primary"
    DEPARTMENT_VIEW = "department.view"
    DEPARTMENT_CREATE = "department.create"
    DEPARTMENT_UPDATE = "department.update"
    DEPARTMENT_ACTIVATE = "department.activate"
    DEPARTMENT_DEACTIVATE = "department.deactivate"
    PROGRAM_VIEW = "program.view"
    PROGRAM_CREATE = "program.create"
    PROGRAM_UPDATE = "program.update"
    PROGRAM_ACTIVATE = "program.activate"
    PROGRAM_DEACTIVATE = "program.deactivate"
    QUALIFICATION_VIEW = "qualification.view"
    QUALIFICATION_MANAGE = "qualification.manage"
    ACADEMIC_YEAR_VIEW = "academic_year.view"
    ACADEMIC_YEAR_CREATE = "academic_year.create"
    ACADEMIC_YEAR_UPDATE = "academic_year.update"
    ACADEMIC_YEAR_ACTIVATE = "academic_year.activate"
    ACADEMIC_YEAR_CLOSE = "academic_year.close"
    SEMESTER_VIEW = "semester.view"
    SEMESTER_CREATE = "semester.create"
    SEMESTER_UPDATE = "semester.update"
    SEMESTER_CLOSE = "semester.close"
    BATCH_VIEW = "batch.view"
    BATCH_CREATE = "batch.create"
    BATCH_UPDATE = "batch.update"
    BATCH_CLOSE = "batch.close"  # closing and reopening
    SECTION_VIEW = "section.view"
    SECTION_CREATE = "section.create"
    SECTION_UPDATE = "section.update"
    SECTION_ACTIVATE = "section.activate"
    SECTION_DEACTIVATE = "section.deactivate"
    SETTINGS_VIEW = "settings.view"
    SETTINGS_UPDATE = "settings.update"
    PLAN_VIEW = "plan.view"
    PLAN_REQUEST = "plan.request"
    PLAN_PURCHASE = "plan.purchase"
    EXPORT_DATA = (
        "data.export"  # CSV export of institution lists (still limited to the caller's scope)
    )

    PEOPLE_USER_READ = "people.user.read"
    PEOPLE_USER_MANAGE = "people.user.manage"
    PEOPLE_STUDENT_READ = "people.student.read"
    PEOPLE_STUDENT_MANAGE = "people.student.manage"
    PEOPLE_STUDENT_DELETE = "people.student.delete"
    PEOPLE_FACULTY_READ = "people.faculty.read"
    PEOPLE_FACULTY_MANAGE = "people.faculty.manage"
    PEOPLE_TRAINER_READ = "people.trainer.read"
    PEOPLE_TRAINER_MANAGE = "people.trainer.manage"
    PEOPLE_PLACEMENT_OFFICER_READ = "people.placement_officer.read"
    PEOPLE_PLACEMENT_OFFICER_MANAGE = "people.placement_officer.manage"
    PEOPLE_DEPARTMENT_HEAD_READ = "people.department_head.read"
    PEOPLE_DEPARTMENT_HEAD_MANAGE = "people.department_head.manage"
    PEOPLE_ENROLLMENT_READ = "people.enrollment.read"
    PEOPLE_ENROLLMENT_MANAGE = "people.enrollment.manage"
    PEOPLE_IMPORT_MANAGE = "people.import.manage"

    ACCESS_ROLE_READ = "access.role.read"
    ACCESS_ROLE_MANAGE = "access.role.manage"

    LMS_COURSE_READ = "lms.course.read"
    LMS_COURSE_MANAGE = "lms.course.manage"
    LMS_LEARNING_ACCESS = "lms.learning.access"

    # Granular course permissions (Sprint 1A)
    COURSE_VIEW = "course.view"
    COURSE_CREATE = "course.create"
    COURSE_UPDATE = "course.update"
    COURSE_CONTENT_MANAGE = "course.content.manage"
    COURSE_PUBLISH = "course.publish"
    COURSE_ARCHIVE = "course.archive"
    COURSE_DELETE = "course.delete"
    COURSE_ASSIGN = "course.assign"
    COURSE_INSTRUCTOR_MANAGE = "course.instructor.manage"
    COURSE_CATEGORY_MANAGE = "course.category.manage"

    ASSESSMENT_READ = "assessment.read"
    ASSESSMENT_MANAGE = "assessment.manage"
    ASSESSMENT_ATTEMPT = "assessment.attempt"
    PERFORMANCE_READ = "performance.read"
    AUDIT_READ = "audit.read"


PERMISSIONS: tuple[PermissionDef, ...] = (
    PermissionDef(P.DASHBOARD_VIEW, "View the role dashboard"),
    PermissionDef(P.SELF_PROFILE_MANAGE, "Manage own profile and preferences"),
    PermissionDef(P.INSTITUTION_PROFILE_READ, "Read institution profile"),
    PermissionDef(P.INSTITUTION_PROFILE_UPDATE, "Update institution profile"),
    PermissionDef(P.INSTITUTION_EMAIL_MANAGE, "Manage outgoing email (SMTP) settings"),
    PermissionDef(P.INSTITUTION_STRUCTURE_READ, "Read campuses, departments, programs", True),
    PermissionDef(P.INSTITUTION_STRUCTURE_MANAGE, "Manage academic structure", True),
    PermissionDef(P.INSTITUTION_CALENDAR_READ, "Read the academic calendar"),
    PermissionDef(P.INSTITUTION_CALENDAR_MANAGE, "Manage the academic calendar"),
    PermissionDef(P.INSTITUTION_VIEW, "View the institution profile"),
    PermissionDef(P.INSTITUTION_UPDATE, "Update the institution profile"),
    PermissionDef(P.CAMPUS_VIEW, "View campuses", True),
    PermissionDef(P.CAMPUS_CREATE, "Create campuses", True),
    PermissionDef(P.CAMPUS_UPDATE, "Edit campuses", True),
    PermissionDef(P.CAMPUS_ACTIVATE, "Activate campuses", True),
    PermissionDef(P.CAMPUS_DEACTIVATE, "Deactivate campuses", True),
    PermissionDef(P.CAMPUS_SET_PRIMARY, "Choose the primary campus", True),
    PermissionDef(P.DEPARTMENT_VIEW, "View departments", True),
    PermissionDef(P.DEPARTMENT_CREATE, "Create departments", True),
    PermissionDef(P.DEPARTMENT_UPDATE, "Edit departments", True),
    PermissionDef(P.DEPARTMENT_ACTIVATE, "Activate departments", True),
    PermissionDef(P.DEPARTMENT_DEACTIVATE, "Deactivate departments", True),
    PermissionDef(P.PROGRAM_VIEW, "View programs", True),
    PermissionDef(P.PROGRAM_CREATE, "Create programs", True),
    PermissionDef(P.PROGRAM_UPDATE, "Edit programs and their campus availability", True),
    PermissionDef(P.PROGRAM_ACTIVATE, "Activate programs", True),
    PermissionDef(P.PROGRAM_DEACTIVATE, "Deactivate programs", True),
    PermissionDef(P.QUALIFICATION_VIEW, "View the qualification catalogue"),
    PermissionDef(P.QUALIFICATION_MANAGE, "Add and edit institution-specific qualifications"),
    PermissionDef(P.ACADEMIC_YEAR_VIEW, "View academic years"),
    PermissionDef(P.ACADEMIC_YEAR_CREATE, "Create academic years"),
    PermissionDef(P.ACADEMIC_YEAR_UPDATE, "Edit academic years and schedule them"),
    PermissionDef(P.ACADEMIC_YEAR_ACTIVATE, "Activate, reopen and set the current academic year"),
    PermissionDef(P.ACADEMIC_YEAR_CLOSE, "Close academic years"),
    PermissionDef(P.SEMESTER_VIEW, "View semesters"),
    PermissionDef(P.SEMESTER_CREATE, "Create semesters"),
    PermissionDef(P.SEMESTER_UPDATE, "Edit semesters and schedule or activate them"),
    PermissionDef(P.SEMESTER_CLOSE, "Close and reopen semesters"),
    PermissionDef(P.BATCH_VIEW, "View batches", True),
    PermissionDef(P.BATCH_CREATE, "Create batches", True),
    PermissionDef(P.BATCH_UPDATE, "Edit batches", True),
    PermissionDef(P.BATCH_CLOSE, "Close and reopen batches", True),
    PermissionDef(P.SECTION_VIEW, "View sections", True),
    PermissionDef(P.SECTION_CREATE, "Create sections", True),
    PermissionDef(P.SECTION_UPDATE, "Edit sections", True),
    PermissionDef(P.SECTION_ACTIVATE, "Activate sections", True),
    PermissionDef(P.SECTION_DEACTIVATE, "Deactivate sections", True),
    PermissionDef(P.SETTINGS_VIEW, "View institution settings"),
    PermissionDef(P.SETTINGS_UPDATE, "Change institution settings"),
    PermissionDef(P.PLAN_VIEW, "View the institution's plan, usage and the plans on offer"),
    PermissionDef(P.PLAN_REQUEST, "Ask the provider to renew or change the institution's plan"),
    PermissionDef(P.PLAN_PURCHASE, "Pay the institution's invoices and buy plans online"),
    PermissionDef(P.EXPORT_DATA, "Export institution lists as CSV"),
    PermissionDef(P.PEOPLE_USER_READ, "Read staff users"),
    PermissionDef(P.PEOPLE_USER_MANAGE, "Create and manage staff users"),
    PermissionDef(P.PEOPLE_STUDENT_READ, "Read students", True),
    PermissionDef(P.PEOPLE_STUDENT_MANAGE, "Create and manage students", True),
    PermissionDef(P.PEOPLE_STUDENT_DELETE, "Permanently delete students and their records"),
    PermissionDef(P.PEOPLE_FACULTY_READ, "Read faculty", True),
    PermissionDef(P.PEOPLE_FACULTY_MANAGE, "Create and manage faculty", True),
    PermissionDef(P.PEOPLE_TRAINER_READ, "Read trainers"),
    PermissionDef(P.PEOPLE_TRAINER_MANAGE, "Create and manage trainers and their assignments"),
    PermissionDef(P.PEOPLE_PLACEMENT_OFFICER_READ, "Read placement officers"),
    PermissionDef(P.PEOPLE_PLACEMENT_OFFICER_MANAGE, "Assign and revoke placement officers"),
    PermissionDef(P.PEOPLE_DEPARTMENT_HEAD_READ, "Read department heads"),
    PermissionDef(P.PEOPLE_DEPARTMENT_HEAD_MANAGE, "Assign and revoke department heads"),
    PermissionDef(P.PEOPLE_ENROLLMENT_READ, "Read student enrollments", True),
    PermissionDef(P.PEOPLE_ENROLLMENT_MANAGE, "Enroll, transfer and withdraw students", True),
    PermissionDef(P.PEOPLE_IMPORT_MANAGE, "Bulk import people"),
    PermissionDef(P.ACCESS_ROLE_READ, "Read roles and assignments"),
    PermissionDef(P.ACCESS_ROLE_MANAGE, "Manage roles and assignments"),
    PermissionDef(P.LMS_COURSE_READ, "Read courses", True),
    PermissionDef(P.LMS_COURSE_MANAGE, "Create and manage courses", True),
    PermissionDef(P.COURSE_VIEW, "View courses", True),
    PermissionDef(P.COURSE_CREATE, "Create courses", True),
    PermissionDef(P.COURSE_UPDATE, "Edit courses", True),
    PermissionDef(P.COURSE_CONTENT_MANAGE, "Manage course content", True),
    PermissionDef(P.COURSE_PUBLISH, "Publish and unpublish courses", True),
    PermissionDef(P.COURSE_ARCHIVE, "Archive and restore courses", True),
    PermissionDef(P.COURSE_DELETE, "Delete draft courses", True),
    PermissionDef(P.COURSE_ASSIGN, "Assign courses to programs and cohorts", True),
    PermissionDef(P.COURSE_INSTRUCTOR_MANAGE, "Assign and manage course instructors", True),
    PermissionDef(P.COURSE_CATEGORY_MANAGE, "Manage course categories"),
    PermissionDef(P.LMS_LEARNING_ACCESS, "Access own learning workspace"),
    PermissionDef(P.ASSESSMENT_READ, "Read assessments", True),
    PermissionDef(P.ASSESSMENT_MANAGE, "Create and manage assessments", True),
    PermissionDef(P.ASSESSMENT_ATTEMPT, "Take assessments (student)"),
    PermissionDef(P.PERFORMANCE_READ, "Read performance analytics", True),
    PermissionDef(P.AUDIT_READ, "Read audit logs"),
)

# Compatibility for one release: holding a coarse key also grants these granular keys (same
# scope), so custom roles built on the old catalogue keep working. ``campus.set_primary`` is
# new and is never implied.
LEGACY_IMPLIES: dict[str, tuple[str, ...]] = {
    P.INSTITUTION_PROFILE_READ: (P.INSTITUTION_VIEW,),
    P.INSTITUTION_PROFILE_UPDATE: (P.INSTITUTION_UPDATE,),
    P.INSTITUTION_STRUCTURE_READ: (
        P.CAMPUS_VIEW,
        P.DEPARTMENT_VIEW,
        P.PROGRAM_VIEW,
        P.QUALIFICATION_VIEW,
        P.ACADEMIC_YEAR_VIEW,
        P.SEMESTER_VIEW,
        P.BATCH_VIEW,
        P.SECTION_VIEW,
    ),
    P.INSTITUTION_STRUCTURE_MANAGE: (
        P.CAMPUS_CREATE,
        P.CAMPUS_UPDATE,
        P.CAMPUS_ACTIVATE,
        P.CAMPUS_DEACTIVATE,
        P.DEPARTMENT_CREATE,
        P.DEPARTMENT_UPDATE,
        P.DEPARTMENT_ACTIVATE,
        P.DEPARTMENT_DEACTIVATE,
        P.PROGRAM_CREATE,
        P.PROGRAM_UPDATE,
        P.PROGRAM_ACTIVATE,
        P.PROGRAM_DEACTIVATE,
        P.QUALIFICATION_MANAGE,
        P.ACADEMIC_YEAR_CREATE,
        P.ACADEMIC_YEAR_UPDATE,
        P.ACADEMIC_YEAR_ACTIVATE,
        P.ACADEMIC_YEAR_CLOSE,
        P.SEMESTER_CREATE,
        P.SEMESTER_UPDATE,
        P.SEMESTER_CLOSE,
        P.BATCH_CREATE,
        P.BATCH_UPDATE,
        P.BATCH_CLOSE,
        P.SECTION_CREATE,
        P.SECTION_UPDATE,
        P.SECTION_ACTIVATE,
        P.SECTION_DEACTIVATE,
    ),
}

PERMISSION_INDEX: dict[str, PermissionDef] = {p.key: p for p in PERMISSIONS}
assert len(PERMISSION_INDEX) == len(PERMISSIONS), "duplicate permission key"


def is_known_permission(key: str) -> bool:
    return key in PERMISSION_INDEX


def is_scoped_permission(key: str) -> bool:
    definition = PERMISSION_INDEX.get(key)
    return bool(definition and definition.scoped)

"""System role templates cloned into every tenant (``provision_system_roles``).

Design rules (enforced by tests):

* Ordinary staff never receive tenant-wide power automatically. Roles with
  ``assignable_scope == "assigned"`` can only be granted on specific nodes of the hierarchy
  (``allowed_scope_types``): Faculty on sections, Department Head on a department, ...
* The Auditor holds only ``*.read`` permissions: read-only by construction.
* Permissions marked *scoped* in the catalogue are additionally narrowed by the assignment's
  scope (ABAC); see ``app/authz/engine.py``.
"""

from dataclasses import dataclass
from typing import Literal

from app.authz.permissions import PERMISSIONS, P


@dataclass(frozen=True)
class SystemRole:
    key: str
    name: str
    description: str
    permissions: tuple[str, ...]
    assignable_scope: Literal["tenant", "assigned"]
    user_type: Literal["staff", "student"]
    # Scope types an assignment may use. ("tenant",) = institution-wide only.
    allowed_scope_types: tuple[str, ...] = ("tenant",)


_BASE = (P.DASHBOARD_VIEW, P.SELF_PROFILE_MANAGE, P.INSTITUTION_CALENDAR_READ)
_STRUCTURE_VIEW = (
    P.CAMPUS_VIEW,
    P.DEPARTMENT_VIEW,
    P.PROGRAM_VIEW,
    P.QUALIFICATION_VIEW,
    P.ACADEMIC_YEAR_VIEW,
    P.SEMESTER_VIEW,
    P.BATCH_VIEW,
    P.SECTION_VIEW,
)
_BATCH_SECTION_MANAGE = (
    P.BATCH_CREATE,
    P.BATCH_UPDATE,
    P.BATCH_CLOSE,
    P.SECTION_CREATE,
    P.SECTION_UPDATE,
    P.SECTION_ACTIVATE,
    P.SECTION_DEACTIVATE,
)
_PROGRAM_MANAGE = (
    P.PROGRAM_CREATE,
    P.PROGRAM_UPDATE,
    P.PROGRAM_ACTIVATE,
    P.PROGRAM_DEACTIVATE,
)
_YEAR_SEMESTER_MANAGE = (
    P.ACADEMIC_YEAR_CREATE,
    P.ACADEMIC_YEAR_UPDATE,
    P.ACADEMIC_YEAR_ACTIVATE,
    P.ACADEMIC_YEAR_CLOSE,
    P.SEMESTER_CREATE,
    P.SEMESTER_UPDATE,
    P.SEMESTER_CLOSE,
)
_DEPARTMENT_MANAGE = (
    P.DEPARTMENT_CREATE,
    P.DEPARTMENT_UPDATE,
    P.DEPARTMENT_ACTIVATE,
    P.DEPARTMENT_DEACTIVATE,
)
_CAMPUS_MANAGE = (
    P.CAMPUS_CREATE,
    P.CAMPUS_UPDATE,
    P.CAMPUS_ACTIVATE,
    P.CAMPUS_DEACTIVATE,
    P.CAMPUS_SET_PRIMARY,
)
_COURSE_MANAGE = (
    P.COURSE_VIEW,
    P.COURSE_CREATE,
    P.COURSE_UPDATE,
    P.COURSE_CONTENT_MANAGE,
    P.COURSE_PUBLISH,
    P.COURSE_ARCHIVE,
    P.COURSE_DELETE,
    P.COURSE_ASSIGN,
    P.COURSE_INSTRUCTOR_MANAGE,
    P.COURSE_CATEGORY_MANAGE,
)

INSTITUTION_ADMIN = SystemRole(
    key="institution_admin",
    name="Institution Admin",
    description="Full access to the institution (tenant-wide).",
    permissions=tuple(p.key for p in PERMISSIONS),
    assignable_scope="tenant",
    user_type="staff",
)

ACADEMIC_ADMIN = SystemRole(
    key="academic_admin",
    name="Academic Admin",
    description="Institution-wide academic operations: structure, students, faculty, enrollment.",
    permissions=(
        *_BASE,
        P.INSTITUTION_PROFILE_READ,
        P.INSTITUTION_STRUCTURE_READ,
        *_STRUCTURE_VIEW,
        P.INSTITUTION_STRUCTURE_MANAGE,
        P.INSTITUTION_VIEW,
        *_CAMPUS_MANAGE,
        *_DEPARTMENT_MANAGE,
        *_PROGRAM_MANAGE,
        *_BATCH_SECTION_MANAGE,
        P.SETTINGS_VIEW,
        P.EXPORT_DATA,
        P.QUALIFICATION_MANAGE,
        *_YEAR_SEMESTER_MANAGE,
        P.INSTITUTION_CALENDAR_MANAGE,
        P.PEOPLE_STUDENT_READ,
        P.PEOPLE_STUDENT_MANAGE,
        P.PEOPLE_FACULTY_READ,
        P.PEOPLE_FACULTY_MANAGE,
        P.PEOPLE_ENROLLMENT_READ,
        P.PEOPLE_ENROLLMENT_MANAGE,
        P.PEOPLE_DEPARTMENT_HEAD_READ,
        P.PEOPLE_DEPARTMENT_HEAD_MANAGE,
        P.PEOPLE_IMPORT_MANAGE,
        P.LMS_COURSE_READ,
        P.LMS_COURSE_MANAGE,
        *_COURSE_MANAGE,
        P.ASSESSMENT_READ,
        P.PERFORMANCE_READ,
    ),
    assignable_scope="tenant",
    user_type="staff",
)

CAMPUS_ADMIN = SystemRole(
    key="campus_admin",
    name="Campus Admin",
    description="Manages everything within the assigned campus only.",
    permissions=(
        *_BASE,
        P.INSTITUTION_STRUCTURE_READ,
        *_STRUCTURE_VIEW,
        P.INSTITUTION_STRUCTURE_MANAGE,
        P.CAMPUS_UPDATE,
        *_DEPARTMENT_MANAGE,
        *_PROGRAM_MANAGE,
        *_BATCH_SECTION_MANAGE,
        P.PEOPLE_STUDENT_READ,
        P.PEOPLE_STUDENT_MANAGE,
        P.PEOPLE_FACULTY_READ,
        P.PEOPLE_FACULTY_MANAGE,
        P.PEOPLE_ENROLLMENT_READ,
        P.PEOPLE_ENROLLMENT_MANAGE,
        P.LMS_COURSE_READ,
        P.COURSE_VIEW,
        P.PERFORMANCE_READ,
    ),
    assignable_scope="assigned",
    user_type="staff",
    allowed_scope_types=("campus",),
)

DEPARTMENT_HEAD = SystemRole(
    key="department_head",
    name="Department Head",
    description="Oversees the assigned department: programs, students, faculty.",
    permissions=(
        *_BASE,
        P.INSTITUTION_STRUCTURE_READ,
        *_STRUCTURE_VIEW,
        P.INSTITUTION_STRUCTURE_MANAGE,
        P.DEPARTMENT_UPDATE,
        P.PROGRAM_CREATE,
        P.PROGRAM_UPDATE,
        P.BATCH_CREATE,
        P.BATCH_UPDATE,
        P.SECTION_CREATE,
        P.SECTION_UPDATE,
        P.PEOPLE_STUDENT_READ,
        P.PEOPLE_FACULTY_READ,
        P.PEOPLE_FACULTY_MANAGE,
        P.PEOPLE_ENROLLMENT_READ,
        P.LMS_COURSE_READ,
        P.LMS_COURSE_MANAGE,
        P.COURSE_VIEW,
        P.COURSE_CREATE,
        P.COURSE_UPDATE,
        P.COURSE_CONTENT_MANAGE,
        P.COURSE_ARCHIVE,
        P.COURSE_ASSIGN,
        P.COURSE_INSTRUCTOR_MANAGE,
        P.PERFORMANCE_READ,
    ),
    assignable_scope="assigned",
    user_type="staff",
    allowed_scope_types=("department",),
)

FACULTY = SystemRole(
    key="faculty",
    name="Faculty",
    description="Access limited to assigned sections/courses and their students.",
    permissions=(
        *_BASE,
        P.INSTITUTION_STRUCTURE_READ,
        *_STRUCTURE_VIEW,
        P.LMS_COURSE_READ,
        P.LMS_COURSE_MANAGE,
        P.COURSE_VIEW,
        P.COURSE_UPDATE,
        P.COURSE_CONTENT_MANAGE,
        P.PEOPLE_STUDENT_READ,
        P.ASSESSMENT_READ,
        P.ASSESSMENT_MANAGE,
        P.PERFORMANCE_READ,
    ),
    assignable_scope="assigned",
    user_type="staff",
    allowed_scope_types=("section", "course"),
)

COURSE_INSTRUCTOR = SystemRole(
    key="course_instructor",
    name="Course Instructor",
    description="Edits the content of the specific courses they are assigned to (draft authoring only).",
    permissions=(P.COURSE_VIEW, P.COURSE_UPDATE, P.COURSE_CONTENT_MANAGE),
    assignable_scope="assigned",
    user_type="staff",
    allowed_scope_types=("course",),
)

TRAINER = SystemRole(
    key="trainer",
    name="Trainer",
    description="Access limited to assigned training batches/sections.",
    permissions=(
        *_BASE,
        P.INSTITUTION_STRUCTURE_READ,
        *_STRUCTURE_VIEW,
        P.PEOPLE_STUDENT_READ,
        P.ASSESSMENT_READ,
        P.PERFORMANCE_READ,
    ),
    assignable_scope="assigned",
    user_type="staff",
    allowed_scope_types=("batch", "section", "training_program"),
)

TRAINING_HEAD = SystemRole(
    key="training_head",
    name="Training Head",
    description="Institution-wide training operations.",
    permissions=(
        *_BASE,
        P.INSTITUTION_STRUCTURE_READ,
        *_STRUCTURE_VIEW,
        P.PEOPLE_STUDENT_READ,
        P.PEOPLE_TRAINER_READ,
        P.PEOPLE_TRAINER_MANAGE,
        P.ASSESSMENT_READ,
        P.PERFORMANCE_READ,
    ),
    assignable_scope="tenant",
    user_type="staff",
)

ASSESSMENT_ADMIN = SystemRole(
    key="assessment_admin",
    name="Assessment Admin",
    description="Institution-wide assessment management.",
    permissions=(
        *_BASE,
        P.INSTITUTION_STRUCTURE_READ,
        *_STRUCTURE_VIEW,
        P.PEOPLE_STUDENT_READ,
        P.ASSESSMENT_READ,
        P.ASSESSMENT_MANAGE,
        P.PERFORMANCE_READ,
    ),
    assignable_scope="tenant",
    user_type="staff",
)

PLACEMENT_OFFICER = SystemRole(
    key="placement_officer",
    name="Placement Officer",
    description="Institution-wide placement operations.",
    permissions=(
        *_BASE,
        P.INSTITUTION_STRUCTURE_READ,
        *_STRUCTURE_VIEW,
        P.PEOPLE_STUDENT_READ,
        P.PEOPLE_PLACEMENT_OFFICER_READ,
        P.PERFORMANCE_READ,
    ),
    assignable_scope="tenant",
    user_type="staff",
)

PLACEMENT_COORDINATOR = SystemRole(
    key="placement_coordinator",
    name="Placement Coordinator",
    description="Access limited to assigned placement drives.",
    permissions=(*_BASE,),
    assignable_scope="assigned",
    user_type="staff",
    allowed_scope_types=("placement_drive",),
)

STUDENT_COORDINATOR = SystemRole(
    key="student_coordinator",
    name="Student Coordinator",
    description="Access limited to assigned batches.",
    permissions=(
        *_BASE,
        P.INSTITUTION_STRUCTURE_READ,
        *_STRUCTURE_VIEW,
        P.PEOPLE_STUDENT_READ,
        P.PEOPLE_ENROLLMENT_READ,
    ),
    assignable_scope="assigned",
    user_type="staff",
    allowed_scope_types=("batch",),
)

AUDITOR = SystemRole(
    key="auditor",
    name="Auditor",
    description="Read-only access for audit and review. Cannot modify any record.",
    permissions=tuple(
        p.key
        for p in PERMISSIONS
        if (p.key.endswith((".read", ".view")) or p.key == P.DASHBOARD_VIEW)
        and p.key
        not in (
            P.PLAN_VIEW,
            P.PLAN_PURCHASE,
        )  # the plan and its billing are for the institution admin only
    ),
    assignable_scope="tenant",
    user_type="staff",
)

STAFF = SystemRole(
    key="staff",
    name="Staff Member",
    description="Baseline for every staff account: dashboard, own profile, calendar. No data access.",
    permissions=(*_BASE,),
    assignable_scope="tenant",
    user_type="staff",
)

STUDENT = SystemRole(
    key="student",
    name="Student",
    description="Own learning workspace and own records.",
    permissions=(
        P.DASHBOARD_VIEW,
        P.SELF_PROFILE_MANAGE,
        P.LMS_LEARNING_ACCESS,
        P.ASSESSMENT_ATTEMPT,
        P.INSTITUTION_CALENDAR_READ,
    ),
    assignable_scope="tenant",
    user_type="student",
)

SYSTEM_ROLES: tuple[SystemRole, ...] = (
    INSTITUTION_ADMIN,
    ACADEMIC_ADMIN,
    CAMPUS_ADMIN,
    DEPARTMENT_HEAD,
    FACULTY,
    COURSE_INSTRUCTOR,
    TRAINER,
    TRAINING_HEAD,
    ASSESSMENT_ADMIN,
    PLACEMENT_OFFICER,
    PLACEMENT_COORDINATOR,
    STUDENT_COORDINATOR,
    AUDITOR,
    STAFF,
    STUDENT,
)
SYSTEM_ROLE_INDEX: dict[str, SystemRole] = {r.key: r for r in SYSTEM_ROLES}


# The ONLY roles created for a new institution. They are technical identities, not customer data:
# 'institution_admin' (the first administrator the platform provisions), 'staff' (baseline
# for staff accounts: dashboard, own profile, calendar, no institution data) and 'student'.
# Every other template above is created lazily the first time a feature that needs it is used
# (e.g. assigning faculty to a section) and is hidden from the Roles page: customers build their
# own roles. Nothing else is ever created automatically.
CORE_ROLE_KEYS: tuple[str, ...] = ("institution_admin", "staff", "student")
# Shown (read-only) on the Roles page; all other system roles stay internal.
VISIBLE_SYSTEM_ROLE_KEYS: frozenset[str] = frozenset({"institution_admin"})

"""DEVELOPMENT-ONLY demo data: tenant ``demo`` with a small institution and people.

    python -m app.scripts.seed_demo

Refuses to run unless ENV is ``development`` or ``test``. Idempotent (safe to re-run).

Demo institution: Main Campus > CSE > B.Tech CS > batch 2025 > sections A and B, academic
year 2025-26. People: an Institution Admin, a Campus Admin (Main Campus only), a Faculty
member assigned to section A only (never tenant-wide), and two students (one per section) -
so role scoping can be seen working in the UI.
"""

import asyncio
import sys
import uuid
from datetime import date
from typing import Any

from sqlalchemy import delete, insert, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.db.tenant_context import bind_tenant
from app.modules.identity.models import Role, User, UserRole
from app.modules.institution.models import (
    AcademicYear,
    Batch,
    CalendarEvent,
    Campus,
    Department,
    Program,
    ProgramCampus,
    Qualification,
    Section,
    Semester,
)
from app.modules.institution.service import ensure_default_qualifications, ensure_institution
from app.modules.people.models import (
    FacultyAssignment,
    FacultyProfile,
    StudentEnrollment,
    StudentProfile,
)
from app.modules.tenants.models import Tenant
from app.modules.tenants.provisioning import (
    create_member,
    create_tenant,
    provision_system_roles,
    upsert_permissions,
)
from app.scripts._db import owner_engine, owner_session_factory

DEMO_SLUG = "demo"
DEMO_DOMAIN = "demo.lms.localhost"
DEMO_PASSWORD = "Demo@12345"  # noqa: S105 - development-only credential
LEGACY_PLACEHOLDER_DEPARTMENT = uuid.uuid5(uuid.NAMESPACE_URL, "agnohire-lms/demo/department")


async def ensure_person(
    session: AsyncSession,
    tenant_id: uuid.UUID,
    *,
    email: str,
    name: str,
    role: str,
    scope_type: str = "tenant",
    scope_id: uuid.UUID | None = None,
) -> uuid.UUID:
    existing = await session.scalar(select(User.id).where(User.email == email))
    if existing is not None:
        return existing
    member = await create_member(
        session,
        tenant_id,
        email=email,
        full_name=name,
        password=DEMO_PASSWORD,
        role_key=role,
        scope_type=scope_type,
        scope_id=scope_id,
    )
    return member.user_id


async def seed(session: AsyncSession, tenant_id: uuid.UUID) -> None:
    await provision_system_roles(session, tenant_id, all_roles=True)  # demo data only
    await ensure_default_qualifications(session, tenant_id)  # demo data only, never for customers

    async def get_or_create(model: Any, where: list[Any], **values: Any) -> uuid.UUID:
        found = await session.scalar(select(model.id).where(*where))
        if found is not None:
            return uuid.UUID(str(found))
        new_id = uuid.uuid4()
        await session.execute(insert(model).values(id=new_id, tenant_id=tenant_id, **values))
        return new_id

    institution = await ensure_institution(session, tenant_id)
    btech = await session.scalar(select(Qualification.id).where(Qualification.code == "BTECH"))
    campus = await get_or_create(
        Campus,
        [Campus.code == "MAIN"],
        institution_id=institution.id,
        timezone=institution.timezone,
        is_primary=True,
        code="MAIN",
        name="Main Campus",
        city="Bengaluru",
        address="1 University Road",
    )
    dept = await get_or_create(
        Department,
        [Department.code == "CSE"],
        campus_id=campus,
        code="CSE",
        name="Computer Science & Engineering",
    )
    program = await get_or_create(
        Program,
        [Program.code == "BTECH-CS"],
        department_id=dept,
        qualification_id=btech,
        default_campus_id=campus,
        code="BTECH-CS",
        name="B.Tech Computer Science",
        degree_level="undergraduate",
        duration_semesters=8,
    )
    await session.execute(
        pg_insert(ProgramCampus)
        .values(tenant_id=tenant_id, program_id=program, campus_id=campus)
        .on_conflict_do_nothing()
    )
    year = await session.scalar(select(AcademicYear.id).where(AcademicYear.label == "2025-26"))
    if year is None:
        has_current = await session.scalar(select(AcademicYear.id).where(AcademicYear.is_current))
        year = await get_or_create(
            AcademicYear,
            [AcademicYear.label == "2025-26"],
            institution_id=institution.id,
            code="2025-26",
            status="active",
            label="2025-26",
            start_date=date(2025, 6, 1),
            end_date=date(2026, 5, 31),
            is_current=has_current is None,
        )
    await get_or_create(
        Semester,
        [Semester.academic_year_id == year, Semester.number == 1],
        academic_year_id=year,
        number=1,
        code="S1",
        status="active",
        name="Semester 1",
        start_date=date(2025, 6, 1),
        end_date=date(2025, 11, 30),
    )
    await get_or_create(
        Semester,
        [Semester.academic_year_id == year, Semester.number == 2],
        academic_year_id=year,
        number=2,
        code="S2",
        status="active",
        name="Semester 2",
        start_date=date(2025, 12, 15),
        end_date=date(2026, 5, 31),
    )
    batch = await get_or_create(
        Batch,
        [Batch.program_id == program, Batch.name == "2025"],
        program_id=program,
        campus_id=campus,
        academic_year_id=year,
        batch_code="BTCS-2025",
        name="2025",
        admission_year=2025,
        expected_graduation_year=2029,
    )
    section_a = await get_or_create(
        Section,
        [Section.batch_id == batch, Section.name == "A"],
        batch_id=batch,
        code="A",
        name="A",
        capacity=60,
    )
    section_b = await get_or_create(
        Section,
        [Section.batch_id == batch, Section.name == "B"],
        batch_id=batch,
        code="B",
        name="B",
        capacity=60,
    )
    await get_or_create(
        CalendarEvent,
        [CalendarEvent.title == "Orientation Week"],
        title="Orientation Week",
        event_type="event",
        start_date=date(2025, 6, 2),
        end_date=date(2025, 6, 6),
    )

    await ensure_person(
        session, tenant_id, email="admin@demo.edu", name="Demo Admin", role="institution_admin"
    )
    await ensure_person(
        session,
        tenant_id,
        email="campusadmin@demo.edu",
        name="Demo Campus Admin",
        role="campus_admin",
        scope_type="campus",
        scope_id=campus,
    )
    faculty_user = await ensure_person(
        session,
        tenant_id,
        email="faculty@demo.edu",
        name="Demo Faculty",
        role="faculty",
        scope_type="section",
        scope_id=section_a,
    )
    student_user = await ensure_person(
        session, tenant_id, email="student@demo.edu", name="Demo Student", role="student"
    )
    student2_user = await ensure_person(
        session, tenant_id, email="student2@demo.edu", name="Demo Student Two", role="student"
    )

    # Earlier demo data gave faculty a placeholder department scope; replace it with the real section.
    faculty_role = await session.scalar(select(Role.id).where(Role.key == "faculty"))
    await session.execute(
        delete(UserRole).where(
            UserRole.user_id == faculty_user,
            UserRole.role_id == faculty_role,
            UserRole.scope_type == "department",
            UserRole.scope_id == LEGACY_PLACEHOLDER_DEPARTMENT,
        )
    )
    has_section_grant = await session.scalar(
        select(UserRole.id).where(
            UserRole.user_id == faculty_user,
            UserRole.scope_type == "section",
            UserRole.scope_id == section_a,
        )
    )
    if has_section_grant is None:
        await session.execute(
            insert(UserRole).values(
                id=uuid.uuid4(),
                tenant_id=tenant_id,
                user_id=faculty_user,
                role_id=faculty_role,
                scope_type="section",
                scope_id=section_a,
            )
        )

    faculty = await get_or_create(
        FacultyProfile,
        [FacultyProfile.user_id == faculty_user],
        user_id=faculty_user,
        employee_no="EMP-001",
        department_id=dept,
        designation="Assistant Professor",
    )
    await get_or_create(
        FacultyAssignment,
        [
            FacultyAssignment.faculty_id == faculty,
            FacultyAssignment.section_id == section_a,
            FacultyAssignment.subject_label == "Data Structures",
        ],
        faculty_id=faculty,
        section_id=section_a,
        subject_label="Data Structures",
        assignment_role="instructor",
    )

    for user_id, number, section in (
        (student_user, "2025CS001", section_a),
        (student2_user, "2025CS002", section_b),
    ):
        student = await get_or_create(
            StudentProfile,
            [StudentProfile.user_id == user_id],
            user_id=user_id,
            enrollment_no=number,
            status="active",
        )
        await get_or_create(
            StudentEnrollment,
            [StudentEnrollment.student_id == student, StudentEnrollment.status == "active"],
            student_id=student,
            program_id=program,
            academic_year_id=year,
            batch_id=batch,
            section_id=section,
            status="active",
            started_on=date(2025, 6, 2),
        )


async def main() -> None:
    settings = get_settings()
    if settings.env not in ("development", "test"):
        print(f"seed_demo refused: ENV={settings.env!r}. Demo data is development-only.")
        sys.exit(1)

    engine = owner_engine(settings)
    try:
        async with owner_session_factory(engine)() as session:
            await upsert_permissions(session)
            tenant_id = await session.scalar(select(Tenant.id).where(Tenant.slug == DEMO_SLUG))
            if tenant_id is None:
                tenant_id = await create_tenant(
                    session,
                    name="Demo University",
                    slug=DEMO_SLUG,
                    domain=DEMO_DOMAIN,
                    branding={"primaryColor": "#3B6CF6"},
                )
            await session.commit()
            await bind_tenant(session, tenant_id)
            await seed(session, tenant_id)
            await session.commit()
    finally:
        await engine.dispose()

    print("seed_demo: tenant 'demo' ready (host demo.lms.localhost or X-Tenant-Slug: demo)")
    for email, role in (
        ("admin@demo.edu", "institution_admin"),
        ("campusadmin@demo.edu", "campus_admin (Main Campus)"),
        ("faculty@demo.edu", "faculty (section A only)"),
        ("student@demo.edu", "student (section A)"),
        ("student2@demo.edu", "student (section B)"),
    ):
        print(f"  {role:<28} {email:<24} password: {DEMO_PASSWORD}")


if __name__ == "__main__":
    asyncio.run(main())

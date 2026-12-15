"""Bulk import of students and faculty from CSV (dry run first).

Students: every valid row is created (in committed chunks), invalid rows are reported, rows that
already exist are skipped; each student gets an individual random password and a queued invitation
email (sent later by the ARQ worker, see ``people/invitations.py``). Faculty: all-or-nothing.

Safety rules: tenant-wide ``people.import.manage`` *and* institution-wide manage rights on the
imported entity are required (a scoped administrator can never import outside their scope);
every row is validated against the tenant's own program/batch/section/department codes; a
commit creates everything in one transaction or nothing at all.
"""

import asyncio
import csv
import io
import uuid
from datetime import date
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends
from pydantic import StringConstraints
from sqlalchemy import exists, func, insert, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import aliased

from app.authz.context import AuthContext
from app.authz.dependencies import require_permission
from app.authz.permissions import P
from app.core.errors import (
    BusinessRuleError,
    ConflictError,
    ForbiddenError,
    NotFoundError,
    ValidationFailedError,
)
from app.core.responses import Envelope, ok
from app.core.schemas import CamelModel, StrictRequest
from app.modules.auth.passwords import generate_password, hash_password
from app.modules.crud.toolkit import ListParams, audit, list_params, paginate
from app.modules.identity.models import User
from app.modules.institution.models import AcademicYear, Batch, Campus, Department, Program, Section
from app.modules.people.access import CredentialsToSend, create_account, email_credentials
from app.modules.people.invitations import delivery_counts, queue_delivery, reissue
from app.modules.people.models import (
    CredentialDelivery,
    FacultyProfile,
    ImportJob,
    StudentEnrollment,
    StudentProfile,
)

router = APIRouter(prefix="/imports", tags=["imports"])

MAX_ROWS = 1000
CHUNK = 50  # students created (and committed) per transaction
MAX_CSV_CHARS = 1_000_000
GENDERS = {"female", "male", "other", "undisclosed"}

COLUMNS: dict[str, dict[str, list[str]]] = {
    "students": {
        "required": ["email", "full_name", "enrollment_no", "campus", "program_code", "batch_name"],
        "optional": [
            "section_name",
            "academic_year",
            "phone",
            "gender",
            "date_of_birth",
            "guardian_name",
            "guardian_phone",
            "address",
        ],
    },
    "faculty": {
        "required": ["email", "full_name", "employee_no", "department_code"],
        "optional": ["designation", "qualifications", "phone"],
    },
}
EXAMPLES = {
    "students": "email,full_name,enrollment_no,campus,program_code,batch_name,section_name,academic_year\n"
    "asha@example.edu,Asha Rao,2025CS001,Main Campus,BTECH-CS,2025,A,2025-26",
    "faculty": "email,full_name,employee_no,department_code,designation\n"
    "ravi@example.edu,Ravi Kumar,EMP-101,CSE,Assistant Professor",
}


class ImportRequest(StrictRequest):
    csv: Annotated[str, StringConstraints(min_length=1, max_length=MAX_CSV_CHARS)]
    dry_run: bool = True


class RowResult(CamelModel):
    row: int
    # valid / error (validation), skipped (already exists), created / failed (after a commit)
    status: Literal["valid", "error", "skipped", "created", "failed"]
    errors: list[str] = []
    preview: dict[str, Any] = {}


class CreatedRow(CamelModel):
    row: int
    email: str
    full_name: str
    temporary_password: str | None = None  # faculty only; students never get one in a response
    email_sent: bool = False
    invitation_status: str | None = None  # students: queued (the worker sends the email)


class ImportResult(CamelModel):
    job_id: uuid.UUID
    import_type: str
    dry_run: bool
    status: str
    total_rows: int
    valid_rows: int
    error_rows: int
    rows: list[RowResult]
    created: list[CreatedRow] | None = None
    skipped_rows: int = 0
    failed_rows: int = 0
    accounts_created: int = 0
    invitations_queued: int = 0


class ImportJobOut(CamelModel):
    id: uuid.UUID
    import_type: str
    status: str
    total_rows: int
    valid_rows: int
    error_rows: int
    created_by: uuid.UUID | None = None
    created_at: Any
    summary: dict[str, Any] = {}


class FailedInvitation(CamelModel):
    email: str
    full_name: str
    status: str
    error: str | None = None


class ImportJobDetail(ImportJobOut):
    # Account creation (above) and email delivery are tracked separately.
    deliveries: dict[str, int] = {}
    failed_invitations: list[FailedInvitation] = []


HEADER_ALIASES = {
    "student_name": "full_name",
    "name": "full_name",
    "enrollment_no.": "enrollment_no",
    "enrollment_number": "enrollment_no",
    "enrolment_no": "enrollment_no",
    "email_address": "email",
    "campus_name": "campus",
    "campus_code": "campus",
    "program": "program_code",
    "batch": "batch_name",
    "section": "section_name",
}


def _header(raw: str | None) -> str:
    name = (raw or "").strip().lower().replace(" ", "_")
    return HEADER_ALIASES.get(name, name)


def _parse(csv_text: str, import_type: str) -> list[dict[str, str]]:
    spec = COLUMNS[import_type]
    reader = csv.DictReader(io.StringIO(csv_text.lstrip("﻿")))
    if not reader.fieldnames:
        raise ValidationFailedError("The CSV has no header row")
    headers = [_header(h) for h in reader.fieldnames]
    missing = [c for c in spec["required"] if c not in headers]
    if missing:
        raise ValidationFailedError(
            "Missing required columns", details=[{"field": "csv", "message": ", ".join(missing)}]
        )
    unknown = [h for h in headers if h and h not in spec["required"] + spec["optional"]]
    if unknown:
        raise ValidationFailedError(
            "Unknown columns", details=[{"field": "csv", "message": ", ".join(unknown)}]
        )
    reader.fieldnames = headers
    rows: list[dict[str, str]] = []
    for raw in reader:
        rows.append({k: (v or "").strip() for k, v in raw.items() if k})
        if len(rows) > MAX_ROWS:
            raise ValidationFailedError(f"Too many rows (maximum {MAX_ROWS} per import)")
    if not rows:
        raise ValidationFailedError("The CSV has no data rows")
    return rows


def _email_ok(value: str) -> bool:
    return (
        "@" in value and not value.startswith("@") and not value.endswith("@") and len(value) <= 254
    )


# ------------------------------------------------------------- validation
async def _validate_students(ctx: AuthContext, rows: list[dict[str, str]]) -> list[RowResult]:
    db = ctx.db
    active_programs = list(
        (await db.execute(select(Program).where(Program.status == "active"))).scalars()
    )
    programs = {p.code.upper(): p for p in active_programs}
    programs_by_name = {p.name.strip().upper(): p for p in active_programs}
    years = {
        y.label: y
        for y in (
            await db.execute(select(AcademicYear).where(AcademicYear.status != "closed"))
        ).scalars()
    }
    current_year = next((y for y in years.values() if y.is_current), None)
    batches = {
        (b.program_id, b.name): b
        for b in (await db.execute(select(Batch).where(Batch.status == "active"))).scalars()
    }
    sections = {
        (s.batch_id, s.name): s
        for s in (await db.execute(select(Section).where(Section.status == "active"))).scalars()
    }
    active_campuses = list(
        (await db.execute(select(Campus).where(Campus.status == "active"))).scalars()
    )
    campuses_by_key: dict[str, list[Campus]] = {}
    for c in active_campuses:  # matched by code or by name, case-insensitively
        for key in {c.code.strip().upper(), c.name.strip().upper()}:
            campuses_by_key.setdefault(key, []).append(c)
    all_campus_keys = {
        k.strip().upper()
        for c in (await db.execute(select(Campus))).scalars()
        for k in (c.code, c.name)
    }
    taken_numbers = set((await db.execute(select(StudentProfile.enrollment_no))).scalars())
    taken_emails = {str(e).lower() for e in (await db.execute(select(User.email))).scalars()}
    load: dict[uuid.UUID, int] = {}
    for sid, count in (
        await db.execute(
            select(StudentEnrollment.section_id, func.count())
            .where(StudentEnrollment.status == "active", StudentEnrollment.section_id.isnot(None))
            .group_by(StudentEnrollment.section_id)
        )
    ).all():
        load[sid] = count

    seen_emails: set[str] = set()
    seen_numbers: set[str] = set()
    results: list[RowResult] = []
    for i, r in enumerate(rows, start=2):  # row 1 is the header
        errors: list[str] = []
        skips: list[str] = []  # records that already exist: skipped, not failed
        email = r.get("email", "").lower()
        if not _email_ok(email):
            errors.append("Invalid email")
        elif email in taken_emails or email in seen_emails:
            skips.append(
                "Email already exists" if email in taken_emails else "Duplicate email in file"
            )
        if not r.get("full_name") or len(r["full_name"]) < 2:
            errors.append("Full name is required")
        number = r.get("enrollment_no", "")
        if not number:
            errors.append("Enrollment number is required")
        elif number in taken_numbers or number in seen_numbers:
            skips.append(
                "Enrollment number already exists"
                if number in taken_numbers
                else "Duplicate enrollment number in file"
            )
        campus = None
        campus_text = r.get("campus", "").strip()
        if not campus_text:
            errors.append("Campus is required")
        else:
            matches = campuses_by_key.get(campus_text.upper(), [])
            if len(matches) == 1:
                campus = matches[0]
            elif len(matches) > 1:
                errors.append(f"Campus '{campus_text}' matches more than one campus; use its code")
            elif campus_text.upper() in all_campus_keys:
                errors.append(f"Campus '{campus_text}' is not active")
            else:
                errors.append(f"Unknown campus '{campus_text}'")
        wanted = r.get("program_code", "").strip().upper()
        program = programs.get(wanted) or programs_by_name.get(wanted)
        batch = section = year = None
        if program is None:
            errors.append(f"Unknown or inactive program code '{r.get('program_code', '')}'")
        else:
            batch = batches.get((program.id, r.get("batch_name", "")))
            if batch is None:
                errors.append(f"Batch '{r.get('batch_name', '')}' not found in {program.code}")
        if batch is not None and r.get("section_name"):
            section = sections.get((batch.id, r["section_name"]))
            if section is None:
                errors.append(f"Section '{r['section_name']}' not found in the batch")
            elif section.capacity is not None and load.get(section.id, 0) >= section.capacity:
                errors.append(f"Section {section.name} is full")
        if r.get("academic_year"):
            year = years.get(r["academic_year"])
            if year is None:
                errors.append(f"Unknown academic year '{r['academic_year']}'")
        else:
            year = current_year
            if year is None and batch is not None:
                year = years.get(
                    next((y.label for y in years.values() if y.id == batch.academic_year_id), "")
                )
            if year is None:
                errors.append("No academic year given and none is current")
        if r.get("gender") and r["gender"].lower() not in GENDERS:
            errors.append("Gender must be female, male, other or undisclosed")
        if r.get("date_of_birth"):
            try:
                date.fromisoformat(r["date_of_birth"])
            except ValueError:
                errors.append("Date of birth must be YYYY-MM-DD")
        if not errors and not skips:
            seen_emails.add(email)
            seen_numbers.add(number)
            if section is not None:
                load[section.id] = load.get(section.id, 0) + 1
        results.append(
            RowResult(
                row=i,
                status="skipped" if skips else "error" if errors else "valid",
                errors=skips + errors,
                preview={
                    "email": email,
                    "fullName": r.get("full_name"),
                    "enrollmentNo": number,
                    "campus": campus.name if campus else None,
                    "program": program.code if program else None,
                    "batch": batch.name if batch else None,
                    "section": section.name if section else None,
                    "_ids": {
                        "campus": str(campus.id) if campus else None,
                        "program": str(program.id) if program else None,
                        "batch": str(batch.id) if batch else None,
                        "section": str(section.id) if section else None,
                        "year": str(year.id) if year else None,
                    },
                },
            )
        )
    return results


async def _validate_faculty(ctx: AuthContext, rows: list[dict[str, str]]) -> list[RowResult]:
    db = ctx.db
    departments = {
        d.code.upper(): d
        for d in (
            await db.execute(select(Department).where(Department.status == "active"))
        ).scalars()
    }
    taken_numbers = set((await db.execute(select(FacultyProfile.employee_no))).scalars())
    taken_emails = {str(e).lower() for e in (await db.execute(select(User.email))).scalars()}
    seen_emails: set[str] = set()
    seen_numbers: set[str] = set()
    results: list[RowResult] = []
    for i, r in enumerate(rows, start=2):
        errors: list[str] = []
        email = r.get("email", "").lower()
        if not _email_ok(email):
            errors.append("Invalid email")
        elif email in taken_emails or email in seen_emails:
            errors.append(
                "Email already exists" if email in taken_emails else "Duplicate email in file"
            )
        if not r.get("full_name") or len(r["full_name"]) < 2:
            errors.append("Full name is required")
        number = r.get("employee_no", "")
        if not number:
            errors.append("Employee number is required")
        elif number in taken_numbers or number in seen_numbers:
            errors.append(
                "Employee number already exists"
                if number in taken_numbers
                else "Duplicate employee number in file"
            )
        department = departments.get(r.get("department_code", "").upper())
        if department is None:
            errors.append(f"Unknown or inactive department code '{r.get('department_code', '')}'")
        if not errors:
            seen_emails.add(email)
            seen_numbers.add(number)
        results.append(
            RowResult(
                row=i,
                status="error" if errors else "valid",
                errors=errors,
                preview={
                    "email": email,
                    "fullName": r.get("full_name"),
                    "employeeNo": number,
                    "department": department.code if department else None,
                    "_ids": {"department": str(department.id) if department else None},
                },
            )
        )
    return results


# ---------------------------------------------------------------- commit
async def _create_student_row(
    ctx: AuthContext,
    r: dict[str, str],
    res: RowResult,
    pw_hash: str,
    password: str,
    job_id: uuid.UUID,
) -> None:
    """One student: account + profile + enrollment + queued invitation. Does not commit."""
    ids = res.preview["_ids"]
    account = await create_account(
        ctx,
        email=res.preview["email"],
        full_name=r["full_name"],
        phone=r.get("phone") or None,
        user_type="student",
        password=None,
        password_hash=pw_hash,
    )
    student_id = uuid.uuid4()
    await ctx.db.execute(
        insert(StudentProfile).values(
            id=student_id,
            tenant_id=ctx.tenant_id,
            user_id=account.user_id,
            enrollment_no=r["enrollment_no"],
            campus_id=uuid.UUID(ids["campus"]),
            date_of_birth=date.fromisoformat(r["date_of_birth"])
            if r.get("date_of_birth")
            else None,
            gender=r["gender"].lower() if r.get("gender") else None,
            guardian_name=r.get("guardian_name") or None,
            guardian_phone=r.get("guardian_phone") or None,
            address=r.get("address") or None,
            status="active",
        )
    )
    await ctx.db.execute(
        insert(StudentEnrollment).values(
            id=uuid.uuid4(),
            tenant_id=ctx.tenant_id,
            student_id=student_id,
            program_id=uuid.UUID(ids["program"]),
            batch_id=uuid.UUID(ids["batch"]),
            section_id=uuid.UUID(ids["section"]) if ids["section"] else None,
            academic_year_id=uuid.UUID(ids["year"]),
            status="active",
            started_on=date.today(),
        )
    )
    # The plaintext password goes only into the encrypted, short-lived delivery row.
    await queue_delivery(
        ctx,
        user_id=account.user_id,
        email=res.preview["email"],
        full_name=r["full_name"],
        password=password,
        import_job_id=job_id,
    )


async def _commit_students(
    ctx: AuthContext,
    rows: list[dict[str, str]],
    results: list[RowResult],
    job_id: uuid.UUID,
) -> list[CreatedRow]:
    """Create every valid student, in committed chunks of ``CHUNK``. Rows are independent: one that
    fails (e.g. a duplicate created concurrently) is reported as failed and never blocks the rest.
    Each student gets an individual random password; emails are sent later by the ARQ worker."""
    todo = [(r, res) for r, res in zip(rows, results, strict=True) if res.status == "valid"]
    created: list[CreatedRow] = []

    async def one(r: dict[str, str], res: RowResult, password: str, pw_hash: str) -> None:
        await _create_student_row(ctx, r, res, pw_hash, password, job_id)

    def done(r: dict[str, str], res: RowResult) -> None:
        res.status = "created"
        created.append(
            CreatedRow(
                row=res.row,
                email=res.preview["email"],
                full_name=r["full_name"],
                invitation_status="queued",
            )
        )

    for start in range(0, len(todo), CHUNK):
        chunk = todo[start : start + CHUNK]
        passwords = [generate_password() for _ in chunk]
        hashes = await asyncio.gather(*(hash_password(p) for p in passwords))
        try:
            for (r, res), pw, h in zip(chunk, passwords, hashes, strict=True):
                await one(r, res, pw, h)
            await ctx.db.commit()
            for r, res in chunk:
                done(r, res)
        except (ConflictError, IntegrityError):
            # create_account already rolled the chunk back: redo it row by row.
            await ctx.db.rollback()
            for (r, res), pw, h in zip(chunk, passwords, hashes, strict=True):
                try:
                    await one(r, res, pw, h)
                    await ctx.db.commit()
                    done(r, res)
                except (ConflictError, IntegrityError):
                    await ctx.db.rollback()
                    res.status = "failed"
                    res.errors = ["Could not be created (it may already exist)"]
    return created


async def _commit_faculty(
    ctx: AuthContext, rows: list[dict[str, str]], results: list[RowResult]
) -> list[CreatedRow]:
    passwords = [generate_password() for _ in rows]
    hashes = await asyncio.gather(*(hash_password(p) for p in passwords))
    created: list[CreatedRow] = []
    for r, res, pw, pw_hash in zip(rows, results, passwords, hashes, strict=True):
        account = await create_account(
            ctx,
            email=res.preview["email"],
            full_name=r["full_name"],
            phone=r.get("phone") or None,
            user_type="staff",
            password=None,
            password_hash=pw_hash,
        )
        await ctx.db.execute(
            insert(FacultyProfile).values(
                id=uuid.uuid4(),
                tenant_id=ctx.tenant_id,
                user_id=account.user_id,
                employee_no=r["employee_no"],
                department_id=uuid.UUID(res.preview["_ids"]["department"]),
                designation=r.get("designation") or None,
                qualifications=r.get("qualifications") or None,
            )
        )
        created.append(
            CreatedRow(
                row=res.row,
                email=res.preview["email"],
                full_name=r["full_name"],
                temporary_password=pw,
            )
        )
    return created


def _strip_ids(results: list[RowResult]) -> list[RowResult]:
    for r in results:
        r.preview = {k: v for k, v in r.preview.items() if k != "_ids"}
    return results


@router.get("/{import_type}/template", summary="CSV columns and an example")
async def template(
    import_type: Literal["students", "faculty"],
    ctx: AuthContext = Depends(require_permission(P.PEOPLE_IMPORT_MANAGE)),
) -> dict[str, Any]:
    spec = COLUMNS[import_type]
    example = EXAMPLES[import_type]
    campuses: list[dict[str, str]] = []
    if import_type == "students":
        rows = (
            await ctx.db.execute(select(Campus).where(Campus.status == "active").order_by(Campus.name))
        ).scalars()
        campuses = [{"code": c.code, "name": c.name} for c in rows]
        if campuses:  # the example uses one of THIS institution's campuses, never an invented one
            example = example.replace("Main Campus", campuses[0]["name"])
    return ok(
        {
            "required": spec["required"],
            "optional": spec["optional"],
            "example": example,
            "maxRows": MAX_ROWS,
            "campuses": campuses,
        }
    )


@router.get("", response_model=Envelope[list[ImportJobOut]], summary="Import history")
async def history(
    ctx: AuthContext = Depends(require_permission(P.PEOPLE_IMPORT_MANAGE)),
    params: ListParams = Depends(list_params),
) -> dict[str, Any]:
    stmt = select(ImportJob).order_by(ImportJob.created_at.desc())
    rows, meta = await paginate(ctx.db, stmt, params)
    return ok([ImportJobOut.model_validate(r[0], from_attributes=True) for r in rows], meta)


async def _run_faculty(
    ctx: AuthContext, body: ImportRequest, rows: list[dict[str, str]], results: list[RowResult]
) -> dict[str, Any]:
    """Faculty keep the original all-or-nothing import."""
    invalid = [r for r in results if r.status == "error"]
    created: list[CreatedRow] | None = None
    status = "validated"

    if not body.dry_run:
        if invalid:
            status = "rejected"
        else:
            try:
                created = await _commit_faculty(ctx, rows, results)
                status = "committed"
            except (ConflictError, ValidationFailedError):
                await ctx.db.rollback()
                created, status = None, "rejected"
                raise
    job_id = uuid.uuid4()
    summary = {"errors": [{"row": r.row, "errors": r.errors} for r in invalid[:100]]}
    await ctx.db.execute(
        insert(ImportJob).values(
            id=job_id,
            tenant_id=ctx.tenant_id,
            import_type="faculty",
            status=status,
            total_rows=len(results),
            valid_rows=len(results) - len(invalid),
            error_rows=len(invalid),
            summary=summary,
            created_by=ctx.user_id,
        )
    )
    await audit(
        ctx,
        f"people.import.{'committed' if status == 'committed' else 'validated' if body.dry_run else 'rejected'}",
        "import",
        job_id,
        {"type": "faculty", "rows": len(results), "errors": len(invalid)},
    )
    await ctx.db.commit()

    if created:
        sent = await email_credentials(
            ctx,
            [
                CredentialsToSend(c.email.lower(), c.full_name, c.temporary_password or "")
                for c in created
            ],
        )
        for row, delivered in zip(created, sent, strict=True):
            row.email_sent = delivered
            if delivered:
                row.temporary_password = None

    shown = [*invalid, *[r for r in results if r.status == "valid"][:50]]
    shown.sort(key=lambda r: r.row)
    return ok(
        ImportResult(
            job_id=job_id,
            import_type="faculty",
            dry_run=body.dry_run,
            status=status,
            total_rows=len(results),
            valid_rows=len(results) - len(invalid),
            error_rows=len(invalid),
            rows=_strip_ids(shown),
            created=created,
        )
    )


async def _run_students(
    ctx: AuthContext, body: ImportRequest, rows: list[dict[str, str]], results: list[RowResult]
) -> dict[str, Any]:
    """Students: valid rows are created, invalid rows are reported, existing records are skipped.
    Each created student gets an individual random password and a queued invitation email."""
    valid = [r for r in results if r.status == "valid"]
    invalid = [r for r in results if r.status == "error"]
    skipped = [r for r in results if r.status == "skipped"]
    job_id = uuid.uuid4()
    created: list[CreatedRow] | None = None

    if body.dry_run:
        status = "validated"
    elif not valid:
        status = "rejected"
    else:
        status = "committed"

    def summary_for(created_n: int, failed_n: int) -> dict[str, Any]:
        return {
            "created": created_n,
            "skipped": len(skipped),
            "failed": len(invalid) + failed_n,
            "invitationsQueued": created_n,
            "errors": [{"row": r.row, "errors": r.errors} for r in [*invalid, *skipped][:100]],
        }

    await ctx.db.execute(
        insert(ImportJob).values(
            id=job_id,
            tenant_id=ctx.tenant_id,
            import_type="students",
            status=status,
            total_rows=len(results),
            valid_rows=len(valid),
            error_rows=len(invalid),
            summary=summary_for(0, 0),
            created_by=ctx.user_id,
        )
    )
    await ctx.db.commit()  # the job must exist before deliveries can reference it

    failed_n = 0
    if status == "committed":
        created = await _commit_students(ctx, rows, results, job_id)
        failed_n = sum(1 for r in results if r.status == "failed")
        await ctx.db.execute(
            update(ImportJob)
            .where(ImportJob.id == job_id)
            .values(summary=summary_for(len(created), failed_n))
        )
    if status == "committed":
        action = "people.import.committed"
    elif body.dry_run:
        action = "people.import.validated"
    else:
        action = "people.import.rejected"
    await audit(
        ctx,
        action,
        "import",
        job_id,
        {
            "type": "students",
            "rows": len(results),
            "created": len(created or []),
            "skipped": len(skipped),
            "failed": len(invalid) + failed_n,
        },
    )
    await ctx.db.commit()

    failed = [r for r in results if r.status == "failed"]
    shown = [
        *invalid,
        *skipped,
        *failed,
        *[r for r in results if r.status in ("valid", "created")][:50],
    ]
    shown.sort(key=lambda r: r.row)
    return ok(
        ImportResult(
            job_id=job_id,
            import_type="students",
            dry_run=body.dry_run,
            status=status,
            total_rows=len(results),
            valid_rows=len(valid),
            error_rows=len(invalid) + failed_n,
            rows=_strip_ids(shown),
            created=created,
            skipped_rows=len(skipped),
            failed_rows=len(invalid) + failed_n,
            accounts_created=len(created or []),
            invitations_queued=len(created or []),
        )
    )


@router.post(
    "/{import_type}",
    response_model=Envelope[ImportResult],
    summary="Validate or commit a CSV import",
)
async def run_import(
    import_type: Literal["students", "faculty"],
    body: ImportRequest,
    ctx: AuthContext = Depends(require_permission(P.PEOPLE_IMPORT_MANAGE)),
) -> dict[str, Any]:
    manage = P.PEOPLE_STUDENT_MANAGE if import_type == "students" else P.PEOPLE_FACULTY_MANAGE
    if not (await ctx.authz.scope_filter(manage)).unrestricted:
        raise ForbiddenError("Bulk import requires institution-wide access to this entity")

    rows = _parse(body.csv, import_type)
    if import_type == "students":
        return await _run_students(ctx, body, rows, await _validate_students(ctx, rows))
    return await _run_faculty(ctx, body, rows, await _validate_faculty(ctx, rows))


async def _job(ctx: AuthContext, job_id: uuid.UUID) -> ImportJob:
    job = await ctx.db.scalar(select(ImportJob).where(ImportJob.id == job_id))
    if job is None:
        raise NotFoundError("Import not found")
    return job


@router.get(
    "/{job_id}",
    response_model=Envelope[ImportJobDetail],
    summary="Import status and email delivery",
)
async def job_detail(
    job_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission(P.PEOPLE_IMPORT_MANAGE)),
) -> dict[str, Any]:
    """Account creation (the job's summary) and invitation email delivery are reported apart."""
    job = await _job(ctx, job_id)
    out = ImportJobDetail.model_validate(job, from_attributes=True)
    out.deliveries = await delivery_counts(ctx, job_id)
    # A failure is unresolved only while the student has no newer live delivery: once a retry
    # (reissue) is pending or sent, the old failed row is history, not a problem to report.
    # (Same notion of "live" as retry_invitations below. `deliveries` keeps counting every row.)
    live = aliased(CredentialDelivery)
    superseded = exists().where(
        live.user_id == CredentialDelivery.user_id, live.status.in_(("pending", "sent"))
    )
    bad = (
        await ctx.db.execute(
            select(CredentialDelivery)
            .where(
                CredentialDelivery.import_job_id == job_id,
                CredentialDelivery.status.in_(("failed", "expired")),
                ~superseded,
            )
            .order_by(CredentialDelivery.created_at)
            .limit(100)
        )
    ).scalars()
    out.failed_invitations = [
        FailedInvitation(email=d.email, full_name=d.full_name, status=d.status, error=d.last_error)
        for d in bad
    ]
    return ok(out)


RETRY_LIMIT = 200  # per call: every retry hashes a new password


@router.post(
    "/{job_id}/retry-invitations",
    status_code=202,
    summary="Queue new invitations for students whose email failed or expired",
)
async def retry_invitations(
    job_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission(P.PEOPLE_IMPORT_MANAGE)),
) -> dict[str, Any]:
    """Each retried student gets a NEW temporary password (the old one is gone) and the old one
    stops working. Students who already chose their own password are skipped. Safe to repeat:
    a student with a pending or sent invitation is never queued twice."""
    if not (await ctx.authz.scope_filter(P.PEOPLE_STUDENT_MANAGE)).unrestricted:
        raise ForbiddenError("Retrying invitations requires institution-wide access")
    await _job(ctx, job_id)
    candidates = list(
        (
            await ctx.db.execute(
                select(CredentialDelivery.user_id)
                .where(
                    CredentialDelivery.import_job_id == job_id,
                    CredentialDelivery.status.in_(("failed", "expired")),
                )
                .distinct()
            )
        ).scalars()
    )
    live = set(
        (
            await ctx.db.execute(
                select(CredentialDelivery.user_id).where(
                    CredentialDelivery.user_id.in_(candidates or [uuid.uuid4()]),
                    CredentialDelivery.status.in_(("pending", "sent")),
                )
            )
        ).scalars()
    )
    todo = [u for u in candidates if u not in live]
    queued = skipped = 0
    for user_id in todo[:RETRY_LIMIT]:
        try:
            await reissue(ctx, user_id=user_id, import_job_id=job_id)
            queued += 1
        except BusinessRuleError:  # already activated
            skipped += 1
    await audit(
        ctx,
        "people.import.invitations_retried",
        "import",
        job_id,
        {"queued": queued, "skipped": skipped},
    )
    await ctx.db.commit()
    return ok({"queued": queued, "skipped": skipped, "remaining": max(len(todo) - RETRY_LIMIT, 0)})

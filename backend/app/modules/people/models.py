"""People models (mirror ``alembic/versions/0002_institution_people.py``)."""

import uuid
from datetime import date, datetime
from typing import Any

from sqlalchemy import Date, DateTime, ForeignKey, Integer, Text, text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


def _tenant() -> Mapped[uuid.UUID]:
    return mapped_column(UUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False)


def _uuid(nullable: bool = False) -> Mapped[uuid.UUID]:
    return mapped_column(UUID(as_uuid=True), nullable=nullable)


class StudentProfile(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "student_profiles"
    tenant_id: Mapped[uuid.UUID] = _tenant()
    user_id: Mapped[uuid.UUID] = _uuid()
    enrollment_no: Mapped[str] = mapped_column(Text, nullable=False)
    campus_id: Mapped[uuid.UUID | None] = _uuid(True)  # NULL only for students created before 0026
    date_of_birth: Mapped[date | None] = mapped_column(Date)
    gender: Mapped[str | None] = mapped_column(Text)
    guardian_name: Mapped[str | None] = mapped_column(Text)
    guardian_phone: Mapped[str | None] = mapped_column(Text)
    address: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default="active")


class StudentEnrollment(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "student_enrollments"
    tenant_id: Mapped[uuid.UUID] = _tenant()
    student_id: Mapped[uuid.UUID] = _uuid()
    program_id: Mapped[uuid.UUID] = _uuid()
    academic_year_id: Mapped[uuid.UUID] = _uuid()
    batch_id: Mapped[uuid.UUID] = _uuid()
    section_id: Mapped[uuid.UUID | None] = _uuid(True)
    semester_id: Mapped[uuid.UUID | None] = _uuid(True)
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default="draft")
    started_on: Mapped[date | None] = mapped_column(Date)
    ended_on: Mapped[date | None] = mapped_column(Date)


class StudentDocument(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "student_documents"
    tenant_id: Mapped[uuid.UUID] = _tenant()
    student_id: Mapped[uuid.UUID] = _uuid()
    doc_type: Mapped[str] = mapped_column(Text, nullable=False, server_default="other")
    title: Mapped[str] = mapped_column(Text, nullable=False)
    reference: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default="pending")
    verified_by: Mapped[uuid.UUID | None] = _uuid(True)
    notes: Mapped[str | None] = mapped_column(Text)


class FacultyProfile(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "faculty_profiles"
    tenant_id: Mapped[uuid.UUID] = _tenant()
    user_id: Mapped[uuid.UUID] = _uuid()
    employee_no: Mapped[str] = mapped_column(Text, nullable=False)
    department_id: Mapped[uuid.UUID] = _uuid()
    designation: Mapped[str | None] = mapped_column(Text)
    qualifications: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default="active")


class TrainerProfile(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "trainer_profiles"
    tenant_id: Mapped[uuid.UUID] = _tenant()
    user_id: Mapped[uuid.UUID] = _uuid()
    employee_no: Mapped[str] = mapped_column(Text, nullable=False)
    specialization: Mapped[str | None] = mapped_column(Text)
    trainer_type: Mapped[str] = mapped_column(Text, nullable=False, server_default="internal")
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default="active")


class StaffProfile(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "staff_profiles"
    tenant_id: Mapped[uuid.UUID] = _tenant()
    user_id: Mapped[uuid.UUID] = _uuid()
    employee_no: Mapped[str | None] = mapped_column(Text)
    designation: Mapped[str | None] = mapped_column(Text)
    department_id: Mapped[uuid.UUID | None] = _uuid(True)


class FacultyAssignment(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "faculty_assignments"
    tenant_id: Mapped[uuid.UUID] = _tenant()
    faculty_id: Mapped[uuid.UUID] = _uuid()
    section_id: Mapped[uuid.UUID] = _uuid()
    subject_label: Mapped[str] = mapped_column(Text, nullable=False, server_default="")
    assignment_role: Mapped[str] = mapped_column(Text, nullable=False, server_default="instructor")


class TrainerAssignment(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "trainer_assignments"
    tenant_id: Mapped[uuid.UUID] = _tenant()
    trainer_id: Mapped[uuid.UUID] = _uuid()
    batch_id: Mapped[uuid.UUID | None] = _uuid(True)
    section_id: Mapped[uuid.UUID | None] = _uuid(True)
    focus_label: Mapped[str] = mapped_column(Text, nullable=False, server_default="")


class ImportJob(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "import_jobs"
    tenant_id: Mapped[uuid.UUID] = _tenant()
    import_type: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(Text, nullable=False)
    total_rows: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    valid_rows: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    error_rows: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    summary: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    created_by: Mapped[uuid.UUID | None] = _uuid(True)


class CredentialDelivery(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Encrypted, short-lived hand-off of a generated password to the email worker.

    secret_enc exists only while status == 'pending' (enforced by a CHECK) and is wiped when the
    email is accepted, expires or is cancelled.
    """

    __tablename__ = "credential_deliveries"
    tenant_id: Mapped[uuid.UUID] = _tenant()
    user_id: Mapped[uuid.UUID] = _uuid()
    import_job_id: Mapped[uuid.UUID | None] = _uuid(True)
    email: Mapped[str] = mapped_column(Text, nullable=False)
    full_name: Mapped[str] = mapped_column(Text, nullable=False)
    secret_enc: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default="pending")
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    last_error: Mapped[str | None] = mapped_column(Text)
    available_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

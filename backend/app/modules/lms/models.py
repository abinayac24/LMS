"""LMS course management models (mirror ``alembic/versions/0010_lms_courses.py``).

CourseCategory, Course, and CourseInstructor. Every table is tenant-scoped with forced RLS.
"""

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import BigInteger, Boolean, DateTime, ForeignKey, Integer, Numeric, Text, text
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.modules.institution.models import ActorMixin, _tenant, _uuid


class CourseCategory(UUIDPrimaryKeyMixin, TimestampMixin, ActorMixin, Base):
    """Hierarchical course categories within an institution."""

    __tablename__ = "course_categories"

    tenant_id: Mapped[uuid.UUID] = _tenant()
    name: Mapped[str] = mapped_column(Text, nullable=False)
    code: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    parent_id: Mapped[uuid.UUID | None] = _uuid(nullable=True)


class Course(UUIDPrimaryKeyMixin, TimestampMixin, ActorMixin, Base):
    """Core course entity within an institution."""

    __tablename__ = "courses"

    tenant_id: Mapped[uuid.UUID] = _tenant()
    title: Mapped[str] = mapped_column(Text, nullable=False)
    code: Mapped[str] = mapped_column(Text, nullable=False)
    summary: Mapped[str | None] = mapped_column(Text)
    description: Mapped[str | None] = mapped_column(Text)
    category_id: Mapped[uuid.UUID | None] = _uuid(nullable=True)
    department_id: Mapped[uuid.UUID | None] = _uuid(nullable=True)
    campus_id: Mapped[uuid.UUID | None] = _uuid(nullable=True)
    learning_objectives: Mapped[list[Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'[]'::jsonb")
    )
    duration: Mapped[str | None] = mapped_column(Text)
    thumbnail_url: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default="draft")


class CourseInstructor(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Instructor assignment linking a user/faculty to a course."""

    __tablename__ = "course_instructors"

    tenant_id: Mapped[uuid.UUID] = _tenant()
    course_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("courses.id", ondelete="CASCADE"), nullable=False
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    is_primary: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    assigned_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )
    created_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))


# ----------------------------------------------------------------------------- Sprint 1B
# Mirror of ``alembic/versions/0011_lms_structure.py``. Parent links are composite FKs in the
# database; here they are plain columns because the services always validate parents explicitly.


class CourseModule(UUIDPrimaryKeyMixin, TimestampMixin, ActorMixin, Base):
    __tablename__ = "course_modules"

    tenant_id: Mapped[uuid.UUID] = _tenant()
    course_id: Mapped[uuid.UUID] = _uuid()
    title: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    is_published: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")
    available_from: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    available_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class CourseSection(UUIDPrimaryKeyMixin, TimestampMixin, ActorMixin, Base):
    __tablename__ = "course_sections"

    tenant_id: Mapped[uuid.UUID] = _tenant()
    course_id: Mapped[uuid.UUID] = _uuid()
    module_id: Mapped[uuid.UUID] = _uuid()
    title: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    is_published: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")


class CourseLesson(UUIDPrimaryKeyMixin, TimestampMixin, ActorMixin, Base):
    __tablename__ = "course_lessons"

    tenant_id: Mapped[uuid.UUID] = _tenant()
    course_id: Mapped[uuid.UUID] = _uuid()
    module_id: Mapped[uuid.UUID] = _uuid()
    section_id: Mapped[uuid.UUID | None] = _uuid(nullable=True)
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    is_published: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")
    is_required: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")
    available_from: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    available_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    published_revision_id: Mapped[uuid.UUID | None] = _uuid(nullable=True)
    draft_revision_id: Mapped[uuid.UUID | None] = _uuid(nullable=True)


class CourseLessonRevision(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "course_lesson_revisions"

    tenant_id: Mapped[uuid.UUID] = _tenant()
    lesson_id: Mapped[uuid.UUID] = _uuid()
    revision_number: Mapped[int] = mapped_column(Integer, nullable=False)
    state: Mapped[str] = mapped_column(Text, nullable=False, server_default="draft")
    title: Mapped[str] = mapped_column(Text, nullable=False)
    lesson_type: Mapped[str] = mapped_column(Text, nullable=False)
    body_markdown: Mapped[str] = mapped_column(Text, nullable=False, server_default="")
    duration_minutes: Mapped[int | None] = mapped_column(Integer)
    change_note: Mapped[str | None] = mapped_column(Text)
    restored_from_revision_id: Mapped[uuid.UUID | None] = _uuid(nullable=True)
    created_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    updated_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    published_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    version: Mapped[int] = mapped_column(Integer, nullable=False, server_default="1")


class CourseLessonResource(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "course_lesson_resources"

    tenant_id: Mapped[uuid.UUID] = _tenant()
    revision_id: Mapped[uuid.UUID] = _uuid()
    kind: Mapped[str] = mapped_column(Text, nullable=False)
    file_id: Mapped[uuid.UUID | None] = _uuid(nullable=True)
    url: Mapped[str | None] = mapped_column(Text)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    is_primary: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")
    is_downloadable: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")
    position: Mapped[int] = mapped_column(Integer, nullable=False, server_default="1")


# ----------------------------------------------------------------------------- Sprint 1C
# Mirror of ``alembic/versions/0012_lms_files.py``.


class ContentFile(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Metadata of an uploaded learning resource; the bytes live in object storage."""

    __tablename__ = "content_files"

    tenant_id: Mapped[uuid.UUID] = _tenant()
    course_id: Mapped[uuid.UUID] = _uuid()
    storage_backend: Mapped[str] = mapped_column(Text, nullable=False, server_default="local")
    storage_key: Mapped[str] = mapped_column(Text, nullable=False)
    original_filename: Mapped[str] = mapped_column(Text, nullable=False)
    extension: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(Text, nullable=False)
    content_type: Mapped[str] = mapped_column(Text, nullable=False)
    declared_size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    size_bytes: Mapped[int | None] = mapped_column(BigInteger)
    sha256: Mapped[str | None] = mapped_column(Text)
    part_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    part_count: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default="pending")
    created_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    updated_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    version: Mapped[int] = mapped_column(Integer, nullable=False, server_default="1")
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class ContentFilePart(Base):
    __tablename__ = "content_file_parts"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("tenants.id"), primary_key=True
    )
    file_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    part_number: Mapped[int] = mapped_column(Integer, primary_key=True)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    sha256: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )


class CourseAssignment(UUIDPrimaryKeyMixin, Base):
    """A course offered to one batch OR one section (mirrors ``0013``)."""

    __tablename__ = "course_assignments"
    tenant_id: Mapped[uuid.UUID] = _tenant()
    course_id: Mapped[uuid.UUID] = _uuid()
    batch_id: Mapped[uuid.UUID | None] = _uuid(nullable=True)
    section_id: Mapped[uuid.UUID | None] = _uuid(nullable=True)
    created_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )


class StudentLessonActivity(UUIDPrimaryKeyMixin, Base):
    """When a student last opened a lesson (mirrors ``0014``); never implies completion."""

    __tablename__ = "student_lesson_activity"
    tenant_id: Mapped[uuid.UUID] = _tenant()
    student_id: Mapped[uuid.UUID] = _uuid()
    lesson_id: Mapped[uuid.UUID] = _uuid()
    last_accessed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )


class LessonProgress(UUIDPrimaryKeyMixin, Base):
    """A student marked a lesson complete (mirrors ``0013``); undo deletes the row."""

    __tablename__ = "lesson_progress"
    tenant_id: Mapped[uuid.UUID] = _tenant()
    lesson_id: Mapped[uuid.UUID] = _uuid()
    student_id: Mapped[uuid.UUID] = _uuid()
    completed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )


class Assignment(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Staff-authored coursework of one course (mirrors ``0015``); audience = the course audience."""

    __tablename__ = "assignments"
    tenant_id: Mapped[uuid.UUID] = _tenant()
    course_id: Mapped[uuid.UUID] = _uuid()
    title: Mapped[str] = mapped_column(Text, nullable=False)
    instructions: Mapped[str] = mapped_column(Text, nullable=False, server_default="")
    max_marks: Mapped[Decimal] = mapped_column(Numeric(7, 2), nullable=False)
    due_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    allow_text: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")
    allow_file: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")
    allow_late: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")
    allow_resubmission: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="false"
    )
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default="draft")
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    updated_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    version: Mapped[int] = mapped_column(Integer, nullable=False, server_default="1")
    publish_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    max_files: Mapped[int] = mapped_column(Integer, nullable=False, server_default="5")
    max_file_mb: Mapped[int] = mapped_column(Integer, nullable=False, server_default="25")
    allowed_extensions: Mapped[list[str] | None] = mapped_column(ARRAY(Text))


class AssignmentResource(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "assignment_resources"
    tenant_id: Mapped[uuid.UUID] = _tenant()
    assignment_id: Mapped[uuid.UUID] = _uuid()
    file_id: Mapped[uuid.UUID] = _uuid()
    position: Mapped[int] = mapped_column(Integer, nullable=False, server_default="1")


class AssignmentSubmission(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """One attempt of a student; the evaluation of that attempt is stored on the same row."""

    __tablename__ = "assignment_submissions"
    tenant_id: Mapped[uuid.UUID] = _tenant()
    assignment_id: Mapped[uuid.UUID] = _uuid()
    student_id: Mapped[uuid.UUID] = _uuid()
    attempt_no: Mapped[int] = mapped_column(Integer, nullable=False)
    text_response: Mapped[str | None] = mapped_column(Text)
    is_late: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default="submitted")
    submitted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )
    marks: Mapped[Decimal | None] = mapped_column(Numeric(7, 2))
    feedback: Mapped[str | None] = mapped_column(Text)
    reviewed_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    evaluated_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    evaluated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    client_token: Mapped[str | None] = mapped_column(Text)


class AssignmentSubmissionFile(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "assignment_submission_files"
    tenant_id: Mapped[uuid.UUID] = _tenant()
    submission_id: Mapped[uuid.UUID] = _uuid()
    file_id: Mapped[uuid.UUID] = _uuid()
    position: Mapped[int] = mapped_column(Integer, nullable=False, server_default="1")


class AssignmentRubricCriterion(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "assignment_rubric_criteria"
    tenant_id: Mapped[uuid.UUID] = _tenant()
    assignment_id: Mapped[uuid.UUID] = _uuid()
    title: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    max_marks: Mapped[Decimal] = mapped_column(Numeric(7, 2), nullable=False)
    position: Mapped[int] = mapped_column(Integer, nullable=False, server_default="1")


class AssignmentEvaluation(UUIDPrimaryKeyMixin, Base):
    """Append-only: one row per evaluation save/return of a submission."""

    __tablename__ = "assignment_evaluations"
    tenant_id: Mapped[uuid.UUID] = _tenant()
    submission_id: Mapped[uuid.UUID] = _uuid()
    revision: Mapped[int] = mapped_column(Integer, nullable=False)
    marks: Mapped[Decimal | None] = mapped_column(Numeric(7, 2))
    feedback: Mapped[str | None] = mapped_column(Text)
    scores: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONB, nullable=False, server_default=text("'[]'::jsonb")
    )
    released: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")
    reason: Mapped[str | None] = mapped_column(Text)
    evaluated_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )


class AssignmentEvent(UUIDPrimaryKeyMixin, Base):
    """Append-only change history of an assignment."""

    __tablename__ = "assignment_events"
    tenant_id: Mapped[uuid.UUID] = _tenant()
    assignment_id: Mapped[uuid.UUID] = _uuid()
    event: Mapped[str] = mapped_column(Text, nullable=False)
    from_status: Mapped[str | None] = mapped_column(Text)
    to_status: Mapped[str | None] = mapped_column(Text)
    details: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    actor_user_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )


class AssignmentNotificationLog(Base):
    __tablename__ = "assignment_notification_log"
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("tenants.id"), primary_key=True
    )
    dedupe_key: Mapped[str] = mapped_column(Text, primary_key=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )


class ContentImport(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """An uploaded import package (ZIP) and its processing lifecycle. Independent of courses and of
    ``content_files``; mirrors ``alembic/versions/0018_import_packages.py``."""

    __tablename__ = "content_imports"

    tenant_id: Mapped[uuid.UUID] = _tenant()
    kind: Mapped[str] = mapped_column(Text, nullable=False, server_default="course_package")
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default="uploading")
    storage_backend: Mapped[str] = mapped_column(Text, nullable=False, server_default="local")
    storage_key: Mapped[str] = mapped_column(Text, nullable=False)
    original_filename: Mapped[str] = mapped_column(Text, nullable=False)
    size_bytes: Mapped[int | None] = mapped_column(BigInteger)
    sha256: Mapped[str | None] = mapped_column(Text)
    error_code: Mapped[str | None] = mapped_column(Text)
    error_message: Mapped[str | None] = mapped_column(Text)
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    updated_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    version: Mapped[int] = mapped_column(Integer, nullable=False, server_default="1")
    uploaded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    report: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    manifest_sha256: Mapped[str | None] = mapped_column(Text)

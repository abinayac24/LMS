"""ORM mirror of ``alembic/versions/0045_assessments_question_bank.py``."""

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import BigInteger, Boolean, DateTime, Integer, Numeric, Text, text
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.modules.institution.models import ActorMixin, _tenant, _uuid


class QuestionBank(UUIDPrimaryKeyMixin, TimestampMixin, ActorMixin, Base):
    __tablename__ = "question_banks"

    tenant_id: Mapped[uuid.UUID] = _tenant()
    name: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    course_id: Mapped[uuid.UUID | None] = _uuid(nullable=True)
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default="active")


class Question(UUIDPrimaryKeyMixin, TimestampMixin, ActorMixin, Base):
    __tablename__ = "questions"

    tenant_id: Mapped[uuid.UUID] = _tenant()
    bank_id: Mapped[uuid.UUID] = _uuid()
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default="active")
    current_version_no: Mapped[int] = mapped_column(Integer, nullable=False, server_default="1")


class QuestionVersion(UUIDPrimaryKeyMixin, Base):
    """Immutable content of one revision of a question. Holds NO answer data."""

    __tablename__ = "question_versions"

    tenant_id: Mapped[uuid.UUID] = _tenant()
    question_id: Mapped[uuid.UUID] = _uuid()
    version_no: Mapped[int] = mapped_column(Integer, nullable=False)
    qtype: Mapped[str] = mapped_column(Text, nullable=False)
    stem: Mapped[str] = mapped_column(Text, nullable=False)
    passage: Mapped[str | None] = mapped_column(Text)
    difficulty: Mapped[str] = mapped_column(Text, nullable=False, server_default="medium")
    topic: Mapped[str | None] = mapped_column(Text)
    tags: Mapped[list[str]] = mapped_column(
        ARRAY(Text), nullable=False, server_default=text("'{}'")
    )
    marks: Mapped[Decimal] = mapped_column(Numeric(7, 2), nullable=False, server_default="1")
    created_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("now()"), nullable=False
    )


class QuestionOption(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "question_options"

    tenant_id: Mapped[uuid.UUID] = _tenant()
    question_version_id: Mapped[uuid.UUID] = _uuid()
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)


class QuestionKey(Base):
    """The answer key and explanation. Learner-facing code must never import or select this."""

    __tablename__ = "question_keys"

    question_version_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    tenant_id: Mapped[uuid.UUID] = _tenant()
    key: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    explanation: Mapped[str | None] = mapped_column(Text)


class Assessment(UUIDPrimaryKeyMixin, TimestampMixin, ActorMixin, Base):
    """Settings and lifecycle of one assessment (mirrors ``0046``). ``course_id`` NULL = standalone."""

    __tablename__ = "assessments"

    tenant_id: Mapped[uuid.UUID] = _tenant()
    title: Mapped[str] = mapped_column(Text, nullable=False)
    instructions: Mapped[str | None] = mapped_column(Text)
    atype: Mapped[str] = mapped_column(Text, nullable=False)
    course_id: Mapped[uuid.UUID | None] = _uuid(nullable=True)
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default="draft")
    open_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    close_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    duration_minutes: Mapped[int | None] = mapped_column(Integer)
    max_attempts: Mapped[int] = mapped_column(Integer, nullable=False, server_default="1")
    pass_percent: Mapped[Decimal | None] = mapped_column(Numeric(5, 2))
    negative_marking: Mapped[Decimal] = mapped_column(
        Numeric(4, 3), nullable=False, server_default="0"
    )
    calculator: Mapped[str] = mapped_column(Text, nullable=False, server_default="off")
    shuffle_questions: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")
    shuffle_options: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")
    review_policy: Mapped[str] = mapped_column(Text, nullable=False, server_default="score_only")
    # May the student return to an earlier section while it still has time (timed assessments)?
    allow_back_sections: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="false"
    )
    proctoring: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class AssessmentAudience(UUIDPrimaryKeyMixin, Base):
    """One batch OR one section the assessment is offered to (mirrors ``course_assignments``)."""

    __tablename__ = "assessment_audiences"

    tenant_id: Mapped[uuid.UUID] = _tenant()
    assessment_id: Mapped[uuid.UUID] = _uuid()
    batch_id: Mapped[uuid.UUID | None] = _uuid(nullable=True)
    section_id: Mapped[uuid.UUID | None] = _uuid(nullable=True)
    created_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )


class AssessmentSection(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "assessment_sections"

    tenant_id: Mapped[uuid.UUID] = _tenant()
    assessment_id: Mapped[uuid.UUID] = _uuid()
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    instructions: Mapped[str | None] = mapped_column(Text)
    time_limit_minutes: Mapped[int | None] = mapped_column(Integer)
    # May the student return to earlier questions (only matters with per-question times)?
    allow_back_questions: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="false"
    )


class AssessmentItem(UUIDPrimaryKeyMixin, Base):
    """A fixed question (version pinned at publish) or a pool of N questions from a bank."""

    __tablename__ = "assessment_items"

    tenant_id: Mapped[uuid.UUID] = _tenant()
    assessment_id: Mapped[uuid.UUID] = _uuid()
    section_id: Mapped[uuid.UUID] = _uuid()
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    kind: Mapped[str] = mapped_column(Text, nullable=False)
    question_id: Mapped[uuid.UUID | None] = _uuid(nullable=True)
    question_version_id: Mapped[uuid.UUID | None] = _uuid(nullable=True)
    marks: Mapped[Decimal | None] = mapped_column(Numeric(7, 2))
    bank_id: Mapped[uuid.UUID | None] = _uuid(nullable=True)
    pick_count: Mapped[int | None] = mapped_column(Integer)
    pool_difficulty: Mapped[str | None] = mapped_column(Text)
    pool_tags: Mapped[list[str]] = mapped_column(
        ARRAY(Text), nullable=False, server_default=text("'{}'")
    )
    pool_qtype: Mapped[str | None] = mapped_column(Text)
    pinned_version_ids: Mapped[list[uuid.UUID] | None] = mapped_column(ARRAY(UUID(as_uuid=True)))
    # Optional limit per question (a pool: for EACH picked question).
    time_limit_seconds: Mapped[int | None] = mapped_column(Integer)


class AssessmentAttempt(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """One student's attempt (mirrors ``0047``). ``paper`` is the frozen paper and holds NO key."""

    __tablename__ = "assessment_attempts"

    tenant_id: Mapped[uuid.UUID] = _tenant()
    assessment_id: Mapped[uuid.UUID] = _uuid()
    student_id: Mapped[uuid.UUID] = _uuid()
    attempt_no: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default="in_progress")
    paper: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )
    deadline_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    submit_reason: Mapped[str | None] = mapped_column(Text)
    score: Mapped[Decimal | None] = mapped_column(Numeric(9, 2))
    total_marks: Mapped[Decimal] = mapped_column(Numeric(9, 2), nullable=False, server_default="0")
    pending_manual: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    passed: Mapped[bool | None] = mapped_column(Boolean)
    violation_count: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    last_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    active_session: Mapped[str | None] = mapped_column(Text)
    graded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Explicit advances for section / question timers (see ``timing_rules``); timeouts are derived.
    timing: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )


class ProctorEvent(UUIDPrimaryKeyMixin, Base):
    """Append-only timeline row (mirrors ``0048``; the runtime role has no UPDATE/DELETE)."""

    __tablename__ = "proctor_events"

    tenant_id: Mapped[uuid.UUID] = _tenant()
    attempt_id: Mapped[uuid.UUID] = _uuid()
    kind: Mapped[str] = mapped_column(Text, nullable=False)
    counted: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")
    violation_no: Mapped[int | None] = mapped_column(Integer)
    client_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )
    detail: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )


class AttemptAnswer(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "attempt_answers"

    tenant_id: Mapped[uuid.UUID] = _tenant()
    attempt_id: Mapped[uuid.UUID] = _uuid()
    question_version_id: Mapped[uuid.UUID] = _uuid()
    answer: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    marked_for_review: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")
    seq: Mapped[int] = mapped_column(BigInteger, nullable=False, server_default="0")
    saved_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )


class AttemptGrade(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "attempt_grades"

    tenant_id: Mapped[uuid.UUID] = _tenant()
    attempt_id: Mapped[uuid.UUID] = _uuid()
    question_version_id: Mapped[uuid.UUID] = _uuid()
    marks: Mapped[Decimal] = mapped_column(Numeric(8, 2), nullable=False, server_default="0")
    max_marks: Mapped[Decimal] = mapped_column(Numeric(8, 2), nullable=False)
    is_correct: Mapped[bool | None] = mapped_column(Boolean)
    grader_kind: Mapped[str] = mapped_column(Text, nullable=False, server_default="auto")
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default="final")
    feedback: Mapped[str | None] = mapped_column(Text)
    graded_by: Mapped[uuid.UUID | None] = _uuid(nullable=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False, server_default="1")
    graded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )


class AttemptGradeHistory(UUIDPrimaryKeyMixin, Base):
    """Append-only: one row per human grading action (mirrors ``0049``)."""

    __tablename__ = "attempt_grade_history"

    tenant_id: Mapped[uuid.UUID] = _tenant()
    attempt_id: Mapped[uuid.UUID] = _uuid()
    question_version_id: Mapped[uuid.UUID] = _uuid()
    old_marks: Mapped[Decimal | None] = mapped_column(Numeric(8, 2))
    new_marks: Mapped[Decimal] = mapped_column(Numeric(8, 2), nullable=False)
    feedback: Mapped[str | None] = mapped_column(Text)
    graded_by: Mapped[uuid.UUID | None] = _uuid(nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )


class QuestionImportBatch(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """One uploaded PDF/CSV/Excel file (only its SHA-256 is kept). Mirrors ``0050``."""

    __tablename__ = "question_import_batches"

    tenant_id: Mapped[uuid.UUID] = _tenant()
    bank_id: Mapped[uuid.UUID] = _uuid()
    source: Mapped[str] = mapped_column(Text, nullable=False)
    filename: Mapped[str] = mapped_column(Text, nullable=False)
    file_sha256: Mapped[str] = mapped_column(Text, nullable=False)
    total: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    warnings: Mapped[list[str]] = mapped_column(JSONB, nullable=False, server_default=text("'[]'"))
    created_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))


class QuestionDraft(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """An extracted question waiting for human review. Becomes a question only on approval."""

    __tablename__ = "question_drafts"

    tenant_id: Mapped[uuid.UUID] = _tenant()
    batch_id: Mapped[uuid.UUID] = _uuid()
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    source_ref: Mapped[str | None] = mapped_column(Text)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    confidence: Mapped[Decimal] = mapped_column(Numeric(4, 2), nullable=False, server_default="1")
    warnings: Mapped[list[str]] = mapped_column(JSONB, nullable=False, server_default=text("'[]'"))
    errors: Mapped[list[str]] = mapped_column(JSONB, nullable=False, server_default=text("'[]'"))
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default="needs_review")
    question_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    reviewed_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))

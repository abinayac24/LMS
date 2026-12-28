"""In-app notifications (outbox handler + jobs). Reuses the existing outbox events; adds no events.

Events -> notices (recipients are ALWAYS re-derived from the database under the event's tenant,
never taken from the payload):

* ``lms.assignment.published`` / ``deadline_extended`` -> students of the course (assignments);
* ``lms.assignment.submitted``     -> receipt to the submitter; "new submission" to the course's
  instructors (staff). No student name is put in staff notices;
* ``lms.assignment.evaluated`` / ``re_evaluated`` -> the student, only once the result is released;
* ``lms.course.published``         -> students of the course (learning);
* ``lms.lesson.revision_published``-> students of the course: "new lesson" (first revision) or
  "content updated" (later revisions), only for lessons they can actually see;
* ``lms.course.completed``         -> the student who completed it (the event's actor).

Reliability: a notice has a ``dedupe_key`` and ``UNIQUE (tenant, user, dedupe_key)`` with
``ON CONFLICT DO NOTHING``, so a redelivered event or a re-run job never duplicates. The handler
writes in its OWN transaction (same tenant, bound explicitly) and never raises: an e-mail failure
in another handler rolls back only the e-mail work, and a notification problem can never fail the
event or the LMS operation that caused it.

Jobs: ``notify_due_soon`` (deadline within 24 h, once per deadline per student who has not
submitted) and ``purge_notifications`` (retention: read/dismissed after 90 days, all after 180).
"""

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import delete, or_, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.config import Settings
from app.core.logging import get_logger
from app.db.tenant_context import bind_tenant
from app.modules.assessments.models import Assessment, AssessmentAttempt, AssessmentAudience
from app.modules.identity.models import User
from app.modules.institution.models import Batch
from app.modules.lms.models import (
    Assignment,
    AssignmentSubmission,
    Course,
    CourseAssignment,
    CourseInstructor,
    CourseLesson,
    CourseLessonRevision,
    CourseModule,
    CourseSection,
)
from app.modules.notifications.models import Notification
from app.modules.outbox.models import OutboxEvent
from app.modules.people.models import StudentEnrollment, StudentProfile
from app.modules.tenants.models import Tenant

logger = get_logger(__name__)

SessionFactory = async_sessionmaker[AsyncSession]
HANDLED = frozenset(
    {
        "lms.assignment.published",
        "lms.assignment.deadline_extended",
        "lms.assignment.submitted",
        "lms.assignment.evaluated",
        "lms.assignment.re_evaluated",
        "lms.course.published",
        "lms.lesson.revision_published",
        "lms.course.completed",
        "assessment.published",
        "assessment.attempt_graded",
        "assessment.attempt_terminated",
    }
)
REMIND_WITHIN = timedelta(hours=24)
READ_RETENTION = timedelta(days=90)
MAX_RETENTION = timedelta(days=180)
CHUNK = 500


def _when(value: datetime | None) -> str:
    return value.astimezone(UTC).strftime("%d %b %Y, %H:%M UTC") if value else "no deadline"


def _clip(text: str | None, n: int = 140) -> str:
    text = " ".join((text or "").split())
    return text if len(text) <= n else text[: n - 1] + "…"


async def _insert(session: AsyncSession, tenant_id: uuid.UUID, rows: list[dict[str, Any]]) -> None:
    for i in range(0, len(rows), CHUNK):
        chunk = [{**r, "tenant_id": tenant_id} for r in rows[i : i + CHUNK]]
        await session.execute(
            pg_insert(Notification)
            .values(chunk)
            .on_conflict_do_nothing(index_elements=["tenant_id", "user_id", "dedupe_key"])
        )


def _notice(user_id: uuid.UUID, key: str, **fields: Any) -> dict[str, Any]:
    return {"user_id": user_id, "dedupe_key": key, **fields}


async def cohort_users(session: AsyncSession, course_id: uuid.UUID) -> list[uuid.UUID]:
    """User ids of ACTIVE students with an active enrolment in an audience batch/section."""
    batches = select(CourseAssignment.batch_id).where(
        CourseAssignment.course_id == course_id, CourseAssignment.batch_id.is_not(None)
    )
    sections = select(CourseAssignment.section_id).where(
        CourseAssignment.course_id == course_id, CourseAssignment.section_id.is_not(None)
    )
    rows = await session.execute(
        select(StudentProfile.user_id)
        .select_from(StudentEnrollment)
        .join(StudentProfile, StudentProfile.id == StudentEnrollment.student_id)
        .join(User, User.id == StudentProfile.user_id)
        .join(Batch, Batch.id == StudentEnrollment.batch_id)
        .where(
            StudentEnrollment.status == "active",
            StudentProfile.status == "active",
            User.status == "active",
            Batch.status == "active",  # closed batches no longer see the course
            or_(
                StudentEnrollment.batch_id.in_(batches),
                StudentEnrollment.section_id.in_(sections),
            ),
        )
        .distinct()
    )
    return [r[0] for r in rows]


async def instructor_users(session: AsyncSession, course_id: uuid.UUID) -> list[uuid.UUID]:
    rows = await session.execute(
        select(CourseInstructor.user_id)
        .join(User, User.id == CourseInstructor.user_id)
        .where(CourseInstructor.course_id == course_id, User.status == "active")
    )
    return [r[0] for r in rows]


# ----------------------------------------------------------------------------- builders
async def _assignment_cohort(session: AsyncSession, event: OutboxEvent) -> list[dict[str, Any]]:
    row = (
        await session.execute(
            select(Assignment, Course.title, Course.status)
            .join(Course, Course.id == Assignment.course_id)
            .where(Assignment.id == event.entity_id)
        )
    ).first()
    if row is None:
        return []
    a, course_title, course_status = row
    if course_status != "published" or a.status not in ("published", "closed"):
        return []  # nothing for students to open
    extended = event.event_type.endswith("deadline_extended")
    fields = {
        "category": "assignments",
        "kind": "deadline_extended" if extended else "assignment_published",
        "title": f"Deadline extended: {a.title}" if extended else f"New assignment: {a.title}",
        "body": f"{course_title} · Due {_when(a.due_at)}",
        "priority": "high" if extended else "normal",
        "resource_type": "assignment",
        "resource_id": a.id,
        "course_id": a.course_id,
    }
    return [
        _notice(uid, f"{event.event_type}:{event.id}:{uid}", **fields)
        for uid in await cohort_users(session, a.course_id)
    ]


async def _submission(session: AsyncSession, event: OutboxEvent) -> list[dict[str, Any]]:
    row = (
        await session.execute(
            select(AssignmentSubmission, Assignment, Course.title, StudentProfile.user_id)
            .join(Assignment, Assignment.id == AssignmentSubmission.assignment_id)
            .join(Course, Course.id == Assignment.course_id)
            .join(StudentProfile, StudentProfile.id == AssignmentSubmission.student_id)
            .join(User, User.id == StudentProfile.user_id)
            .where(AssignmentSubmission.id == event.entity_id, User.status == "active")
        )
    ).first()
    if row is None:
        return []
    sub, a, course_title, student_user = row
    base = {"resource_type": "assignment", "resource_id": a.id, "course_id": a.course_id}
    kind = event.event_type
    if kind == "lms.assignment.submitted":
        late = " · marked late" if sub.is_late else ""
        out = [
            _notice(
                student_user,
                f"submitted:{event.id}:{student_user}",
                category="assignments",
                kind="submission_received",
                title=f"Submission received: {a.title}",
                body=f"{course_title} · attempt {sub.attempt_no}{late}",
                priority="normal",
                **base,
            )
        ]
        review = {
            "resource_type": "submission_review",
            "resource_id": a.id,
            "course_id": a.course_id,
        }
        for uid in await instructor_users(session, a.course_id):
            out.append(
                _notice(
                    uid,
                    f"staff_submitted:{event.id}:{uid}",
                    category="staff",
                    kind="submission_received",
                    title=f"New submission: {a.title}",
                    body=f"{course_title} · attempt {sub.attempt_no}{late}",
                    priority="normal",
                    **review,
                )
            )
        return out
    if sub.status != "evaluated":
        return []  # result not released: nothing to tell the student
    body = f"{course_title} · Marks {float(sub.marks or 0):g} / {float(a.max_marks):g}"
    if sub.feedback:
        body += f" · {_clip(sub.feedback)}"
    return [
        _notice(
            student_user,
            f"{kind}:{event.id}:{student_user}",
            category="assignments",
            kind="evaluated",
            title=f"Result available: {a.title}",
            body=body,
            priority="high",
            **base,
        )
    ]


async def _course_published(session: AsyncSession, event: OutboxEvent) -> list[dict[str, Any]]:
    course = await session.get(Course, event.entity_id)
    if course is None or course.status != "published":
        return []
    return [
        _notice(
            uid,
            f"course_published:{event.id}:{uid}",
            category="learning",
            kind="course_published",
            title=f"New course available: {course.title}",
            body=course.summary or course.code,
            priority="normal",
            resource_type="course",
            resource_id=course.id,
            course_id=course.id,
        )
        for uid in await cohort_users(session, course.id)
    ]


async def _lesson_published(session: AsyncSession, event: OutboxEvent) -> list[dict[str, Any]]:
    row = (
        await session.execute(
            select(CourseLesson, CourseLessonRevision, Course)
            .join(
                CourseLessonRevision, CourseLessonRevision.id == CourseLesson.published_revision_id
            )
            .join(Course, Course.id == CourseLesson.course_id)
            .where(CourseLesson.id == event.entity_id)
        )
    ).first()
    if row is None:
        return []
    lesson, rev, course = row
    module = await session.get(CourseModule, lesson.module_id)
    section = await session.get(CourseSection, lesson.section_id) if lesson.section_id else None
    visible = (
        course.status == "published"
        and lesson.is_published
        and module is not None
        and module.is_published
        and (section is None or section.is_published)
    )
    if not visible:
        return []
    first = rev.revision_number == 1
    return [
        _notice(
            uid,
            f"lesson:{lesson.id}:{rev.revision_number}:{uid}",
            category="learning",
            kind="lesson_available" if first else "content_updated",
            title=f"New lesson: {rev.title}" if first else f"Content updated: {rev.title}",
            body=course.title,
            priority="low",
            resource_type="lesson",
            resource_id=lesson.id,
            course_id=course.id,
        )
        for uid in await cohort_users(session, course.id)
    ]


async def _course_completed(session: AsyncSession, event: OutboxEvent) -> list[dict[str, Any]]:
    course = await session.get(Course, event.entity_id)
    if course is None or event.actor_user_id is None:
        return []
    uid = event.actor_user_id  # the student who completed it (the audit actor)
    return [
        _notice(
            uid,
            f"course_completed:{course.id}:{uid}",
            category="learning",
            kind="course_completed",
            title=f"Course completed: {course.title}",
            body="You have completed every required lesson.",
            priority="normal",
            resource_type="course",
            resource_id=course.id,
            course_id=course.id,
        )
    ]


async def _assessment_published(session: AsyncSession, event: OutboxEvent) -> list[dict[str, Any]]:
    """Students in the assessment's audience (batches / sections) when it is published."""
    a = await session.get(Assessment, event.entity_id)
    if a is None or a.status != "published":
        return []
    aud = (
        await session.execute(
            select(AssessmentAudience.batch_id, AssessmentAudience.section_id).where(
                AssessmentAudience.assessment_id == a.id
            )
        )
    ).all()
    batches = [b for b, _ in aud if b is not None]
    sections = [s for _, s in aud if s is not None]
    if not batches and not sections:
        return []
    rows = await session.execute(
        select(StudentProfile.user_id)
        .select_from(StudentEnrollment)
        .join(StudentProfile, StudentProfile.id == StudentEnrollment.student_id)
        .join(User, User.id == StudentProfile.user_id)
        .join(Batch, Batch.id == StudentEnrollment.batch_id)
        .where(
            StudentEnrollment.status == "active",
            StudentProfile.status == "active",
            User.status == "active",
            Batch.status == "active",
            or_(
                StudentEnrollment.batch_id.in_(batches),
                StudentEnrollment.section_id.in_(sections),
            ),
        )
        .distinct()
    )
    fields = {
        "category": "learning",
        "kind": "assessment_published",
        "title": f"New assessment: {a.title}",
        "body": (
            f"Opens {_when(a.open_at)} · Closes {_when(a.close_at)}"
            if a.open_at or a.close_at
            else "Available now"
        ),
        "priority": "normal",
        "resource_type": "assessment",
        "resource_id": a.id,
        "course_id": a.course_id,
    }
    return [_notice(r[0], f"assessment.published:{a.id}:{r[0]}", **fields) for r in rows]


async def _assessment_attempt(session: AsyncSession, event: OutboxEvent) -> list[dict[str, Any]]:
    """The student whose attempt was graded by hand or ended by the proctoring limit."""
    attempt = await session.get(AssessmentAttempt, event.entity_id)
    if attempt is None:
        return []
    a = await session.get(Assessment, attempt.assessment_id)
    uid = (
        await session.execute(
            select(StudentProfile.user_id).where(StudentProfile.id == attempt.student_id)
        )
    ).scalar_one_or_none()
    if a is None or uid is None:
        return []
    graded = event.event_type.endswith("graded")
    return [
        _notice(
            uid,
            f"{event.event_type}:{attempt.id}:{attempt.graded_at if graded else ''}",
            category="learning",
            kind="assessment_graded" if graded else "assessment_terminated",
            title=(f"Result ready: {a.title}" if graded else f"Attempt ended: {a.title}"),
            body=(
                "Your descriptive answers have been graded."
                if graded
                else "It was ended because the proctoring warning limit was reached."
            ),
            priority="normal",
            resource_type="assessment_attempt",
            resource_id=attempt.id,
            course_id=a.course_id,
        )
    ]


# ----------------------------------------------------------------------------- outbox handler
async def notify_inapp(session: AsyncSession, settings: Settings, event: OutboxEvent) -> None:
    kind = event.event_type
    if kind not in HANDLED or event.entity_id is None:
        return
    tenant_id, event_id = event.tenant_id, event.id
    engine = session.bind
    try:
        if engine is None:
            raise RuntimeError("no engine to open a notification session")
        async with async_sessionmaker(engine, expire_on_commit=False)() as own:
            await bind_tenant(own, tenant_id)  # explicit tenant context (RLS), from the event row
            if kind in ("lms.assignment.published", "lms.assignment.deadline_extended"):
                rows = await _assignment_cohort(own, event)
            elif kind.startswith("lms.assignment."):
                rows = await _submission(own, event)
            elif kind == "lms.course.published":
                rows = await _course_published(own, event)
            elif kind == "lms.lesson.revision_published":
                rows = await _lesson_published(own, event)
            elif kind == "assessment.published":
                rows = await _assessment_published(own, event)
            elif kind.startswith("assessment.attempt_"):
                rows = await _assessment_attempt(own, event)
            else:
                rows = await _course_completed(own, event)
            await _insert(own, tenant_id, rows)
            await own.commit()
    except Exception:  # noqa: BLE001 - a notice must never fail the event or the LMS action
        logger.warning("inapp_notification_failed", event_type=kind, event_id=str(event_id))


# ----------------------------------------------------------------------------- jobs
async def _tenant_ids(factory: SessionFactory) -> list[uuid.UUID]:
    async with factory() as session:  # unbound: ``tenants`` is a global table
        return list(
            (await session.execute(select(Tenant.id).where(Tenant.status == "active"))).scalars()
        )


async def notify_due_soon(factory: SessionFactory) -> int:
    """Deadline within 24 h -> one notice per student who has not submitted (per deadline)."""
    created = 0
    for tenant_id in await _tenant_ids(factory):
        async with factory() as session:
            await bind_tenant(session, tenant_id)
            now = datetime.now(UTC)
            rows = (
                await session.execute(
                    select(Assignment, Course.title)
                    .join(Course, Course.id == Assignment.course_id)
                    .where(
                        Assignment.status == "published",
                        Course.status == "published",
                        Assignment.due_at > now,
                        Assignment.due_at <= now + REMIND_WITHIN,
                    )
                )
            ).all()
            notices: list[dict[str, Any]] = []
            for a, course_title in rows:
                submitted = set(
                    (
                        await session.execute(
                            select(StudentProfile.user_id)
                            .join(
                                AssignmentSubmission,
                                AssignmentSubmission.student_id == StudentProfile.id,
                            )
                            .where(AssignmentSubmission.assignment_id == a.id)
                        )
                    ).scalars()
                )
                for uid in await cohort_users(session, a.course_id):
                    if uid in submitted or a.due_at is None:
                        continue
                    notices.append(
                        _notice(
                            uid,
                            f"due_soon:{a.id}:{int(a.due_at.timestamp())}:{uid}",
                            category="assignments",
                            kind="deadline_approaching",
                            title=f"Deadline approaching: {a.title}",
                            body=f"{course_title} · Due {_when(a.due_at)}",
                            priority="high",
                            resource_type="assignment",
                            resource_id=a.id,
                            course_id=a.course_id,
                        )
                    )
            await _insert(session, tenant_id, notices)
            await session.commit()
            created += len(notices)
    return created


async def purge_notifications(factory: SessionFactory) -> int:
    """Retention: read/dismissed notices after 90 days, everything after 180."""
    removed = 0
    now = datetime.now(UTC)
    for tenant_id in await _tenant_ids(factory):
        async with factory() as session:
            await bind_tenant(session, tenant_id)
            result = await session.execute(
                delete(Notification).where(
                    or_(
                        Notification.created_at < now - MAX_RETENTION,
                        (Notification.created_at < now - READ_RETENTION)
                        & (
                            Notification.read_at.is_not(None)
                            | Notification.dismissed_at.is_not(None)
                        ),
                    )
                )
            )
            await session.commit()
            removed += result.rowcount or 0
    return removed

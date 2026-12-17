"""Assignment notices (outbox handler) and the assignment housekeeping jobs.

Notices reuse the existing outbox + SMTP infrastructure (``notifications.email``); nothing new is
introduced besides a small de-duplication table. The handler runs inside the dispatcher's tenant
bound transaction, so every query is limited by RLS to the event's tenant, and recipients are
re-derived from the database at send time (active student, active enrolment in an audience batch or
section of a published course), never from the event payload.

Events handled (``audit`` writes them to the outbox):

* ``lms.assignment.published`` / ``lms.assignment.deadline_extended`` -> the course's students;
* ``lms.assignment.submitted`` -> a receipt to the student who submitted;
* ``lms.assignment.evaluated`` / ``lms.assignment.re_evaluated`` -> the student (result and
  feedback in one message).

Jobs (per tenant, each with its own explicitly bound session):

* ``activate_scheduled`` flips due scheduled assignments to published and queues the publish notice;
* ``remind_due_soon`` e-mails students who have not submitted when a deadline is within 24 hours;
* ``cleanup_orphan_uploads`` removes student uploads that were never submitted after 24 hours.

Duplicates: every notice has a key (``event id`` or ``assignment + deadline`` plus the recipient)
stored in ``assignment_notification_log`` before sending. Delivery is at-least-once, but a key that
exists is never sent again. If every send of a batch fails the claims are rolled back with the
transaction and the event is retried; if only some fail those keys are released and the failures
are counted (bad addresses are not worth retrying the whole batch).
"""

import uuid
from datetime import UTC, datetime, timedelta
from html import escape  # noqa: F401  (kept for future HTML bodies)

from sqlalchemy import delete, or_, select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.config import Settings
from app.core.logging import get_logger
from app.core.storage import get_storage
from app.db.tenant_context import bind_tenant
from app.modules.identity.models import User
from app.modules.institution.models import Batch
from app.modules.lms.models import (
    Assignment,
    AssignmentEvent,
    AssignmentNotificationLog,
    AssignmentSubmission,
    AssignmentSubmissionFile,
    ContentFile,
    Course,
    CourseAssignment,
)
from app.modules.notifications.email import OutgoingEmail, send_emails_detailed
from app.modules.notifications.portal_url import student_portal_base
from app.modules.notifications.smtp_config import enforce_public_target, resolve_smtp
from app.modules.outbox.models import OutboxEvent
from app.modules.outbox.service import emit_event
from app.modules.people.models import StudentEnrollment, StudentProfile
from app.modules.tenants.models import Tenant

logger = get_logger(__name__)

SessionFactory = async_sessionmaker[AsyncSession]
COHORT_EVENTS = frozenset({"lms.assignment.published", "lms.assignment.deadline_extended"})
STUDENT_EVENTS = frozenset(
    {"lms.assignment.submitted", "lms.assignment.evaluated", "lms.assignment.re_evaluated"}
)
ORPHAN_AFTER = timedelta(hours=24)
REMIND_WITHIN = timedelta(hours=24)


def _when(value: datetime | None) -> str:
    return value.astimezone(UTC).strftime("%d %b %Y, %H:%M UTC") if value else "no deadline"


def _link(settings: Settings, tenant: Tenant, assignment_id: uuid.UUID) -> str:
    base = student_portal_base(settings, tenant.settings)
    return f"{base}/student/assignments/{assignment_id}"


async def _cohort(session: AsyncSession, course_id: uuid.UUID) -> list[tuple[uuid.UUID, str, str]]:
    """(student id, email, name) of active students enrolled in an audience batch/section."""
    batches = select(CourseAssignment.batch_id).where(
        CourseAssignment.course_id == course_id, CourseAssignment.batch_id.is_not(None)
    )
    sections = select(CourseAssignment.section_id).where(
        CourseAssignment.course_id == course_id, CourseAssignment.section_id.is_not(None)
    )
    rows = (
        await session.execute(
            select(StudentProfile.id, User.email, User.full_name)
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
        )
    ).all()
    seen: set[uuid.UUID] = set()
    out: list[tuple[uuid.UUID, str, str]] = []
    for sid, email, name in rows:
        if sid not in seen:
            seen.add(sid)
            out.append((sid, str(email), name))
    return out


async def _send_once(
    session: AsyncSession,
    settings: Settings,
    tenant: Tenant,
    notices: list[tuple[str, OutgoingEmail]],
) -> None:
    """Send each (dedupe key, mail) at most once. See the module docstring for failure handling."""
    if not notices:
        return
    config, _source = resolve_smtp(settings, tenant.settings)
    if config is None:
        logger.info("assignment_email_skipped", reason="email_not_configured")
        return
    claimed: list[tuple[str, OutgoingEmail]] = []
    for key, mail in notices:
        got = await session.execute(
            pg_insert(AssignmentNotificationLog)
            .values(tenant_id=tenant.id, dedupe_key=key)
            .on_conflict_do_nothing()
            .returning(AssignmentNotificationLog.dedupe_key)
        )
        if got.scalar_one_or_none() is not None:
            claimed.append((key, mail))
    if not claimed:
        return
    errors = await send_emails_detailed(
        config, [m for _, m in claimed], enforce_public=enforce_public_target(settings)
    )
    failed = [key for (key, _), err in zip(claimed, errors, strict=True) if err]
    if len(failed) == len(claimed):
        raise RuntimeError(f"all {len(claimed)} assignment emails failed")  # rolls claims back
    if failed:
        await session.execute(
            delete(AssignmentNotificationLog).where(
                AssignmentNotificationLog.tenant_id == tenant.id,
                AssignmentNotificationLog.dedupe_key.in_(failed),
            )
        )
        logger.warning(
            "assignment_email_partial_failure", failed=len(failed), sent=len(claimed) - len(failed)
        )


# ----------------------------------------------------------------------------- outbox handler
async def notify_coursework(session: AsyncSession, settings: Settings, event: OutboxEvent) -> None:
    kind = event.event_type
    if kind not in COHORT_EVENTS and kind not in STUDENT_EVENTS:
        return
    tenant = await session.get(Tenant, event.tenant_id)
    if tenant is None or event.entity_id is None:
        return
    notices: list[tuple[str, OutgoingEmail]] = []

    if kind in COHORT_EVENTS:
        row = (
            await session.execute(
                select(Assignment, Course.title, Course.status)
                .join(Course, Course.id == Assignment.course_id)
                .where(Assignment.id == event.entity_id)
            )
        ).first()
        if row is None:
            return
        a, course_title, course_status = row
        if course_status != "published" or a.status not in ("published", "closed"):
            return  # nothing for students to open
        extended = kind == "lms.assignment.deadline_extended"
        for _sid, email, name in await _cohort(session, a.course_id):
            subject = f"Deadline extended: {a.title}" if extended else f"New assignment: {a.title}"
            lead = (
                f'The deadline for "{a.title}" ({course_title}) was extended to {_when(a.due_at)}.'
                if extended
                else f'A new assignment, "{a.title}", was published for {course_title}.'
            )
            text = (
                f"Hello {name},\n\n{lead}\n\nMaximum marks: {a.max_marks:g}\n"
                f"Deadline: {_when(a.due_at)}\n\nOpen it: {_link(settings, tenant, a.id)}\n"
            )
            notices.append(
                (
                    f"{kind}:{event.id}:{email.lower()}",
                    OutgoingEmail(to=email, subject=subject, text=text),
                )
            )
    else:
        row = (
            await session.execute(
                select(AssignmentSubmission, Assignment, Course.title, User.email, User.full_name)
                .join(Assignment, Assignment.id == AssignmentSubmission.assignment_id)
                .join(Course, Course.id == Assignment.course_id)
                .join(StudentProfile, StudentProfile.id == AssignmentSubmission.student_id)
                .join(User, User.id == StudentProfile.user_id)
                .where(AssignmentSubmission.id == event.entity_id, User.status == "active")
            )
        ).first()
        if row is None:
            return
        sub, a, course_title, email, name = row
        email = str(email)
        if kind == "lms.assignment.submitted":
            subject = f"Submission received: {a.title}"
            body = (
                f'Your submission (attempt {sub.attempt_no}) for "{a.title}" ({course_title}) was '
                f"received on {_when(sub.submitted_at)}"
                + (" and is marked late." if sub.is_late else ".")
            )
        else:
            subject = f"Result available: {a.title}"
            body = (
                f'Your submission for "{a.title}" ({course_title}) has been evaluated.\n'
                f"Marks: {sub.marks:g} / {a.max_marks:g}"
                + (f"\nFaculty feedback: {sub.feedback}" if sub.feedback else "")
            )
        text = f"Hello {name},\n\n{body}\n\nOpen it: {_link(settings, tenant, a.id)}\n"
        notices.append(
            (
                f"{kind}:{event.id}:{email.lower()}",
                OutgoingEmail(to=email, subject=subject, text=text),
            )
        )

    await _send_once(session, settings, tenant, notices)


# ----------------------------------------------------------------------------- housekeeping jobs
async def _tenant_ids(factory: SessionFactory) -> list[uuid.UUID]:
    async with factory() as session:  # unbound: ``tenants`` is a global table
        return list(
            (await session.execute(select(Tenant.id).where(Tenant.status == "active"))).scalars()
        )


async def activate_scheduled(factory: SessionFactory) -> int:
    """Persist scheduled -> published when the time has come and queue the publish notice."""
    total = 0
    for tenant_id in await _tenant_ids(factory):
        async with factory() as session:
            await bind_tenant(session, tenant_id)
            now = datetime.now(UTC)
            due = list(
                (
                    await session.execute(
                        select(Assignment)
                        .where(Assignment.status == "scheduled", Assignment.publish_at <= now)
                        .with_for_update(skip_locked=True)
                    )
                ).scalars()
            )
            for a in due:
                a.status, a.published_at = "published", a.publish_at
                session.add(
                    AssignmentEvent(
                        tenant_id=tenant_id,
                        assignment_id=a.id,
                        event="published",
                        from_status="scheduled",
                        to_status="published",
                        details={"scheduled": True},
                        actor_user_id=None,
                    )
                )
                await emit_event(
                    session,
                    tenant_id=tenant_id,
                    event_type="lms.assignment.published",
                    entity_type="assignment",
                    entity_id=a.id,
                    payload={"scheduled": True},
                )
            await session.commit()
            total += len(due)
    return total


async def remind_due_soon(factory: SessionFactory, settings: Settings) -> int:
    """E-mail students who have not submitted when a deadline is within 24 hours (once per
    deadline: extending the deadline earns a new reminder)."""
    sent = 0
    for tenant_id in await _tenant_ids(factory):
        async with factory() as session:
            await bind_tenant(session, tenant_id)
            tenant = await session.get(Tenant, tenant_id)
            if tenant is None:
                continue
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
            notices: list[tuple[str, OutgoingEmail]] = []
            for a, course_title in rows:
                done = set(
                    (
                        await session.execute(
                            select(AssignmentSubmission.student_id).where(
                                AssignmentSubmission.assignment_id == a.id
                            )
                        )
                    ).scalars()
                )
                for sid, email, name in await _cohort(session, a.course_id):
                    if sid in done or a.due_at is None:
                        continue
                    key = f"due_soon:{a.id}:{int(a.due_at.timestamp())}:{sid}"
                    text = (
                        f'Hello {name},\n\nThe deadline for "{a.title}" ({course_title}) is '
                        f"{_when(a.due_at)} and you have not submitted yet.\n\n"
                        f"Open it: {_link(settings, tenant, a.id)}\n"
                    )
                    notices.append(
                        (
                            key,
                            OutgoingEmail(
                                to=email, subject=f"Deadline approaching: {a.title}", text=text
                            ),
                        )
                    )
            try:
                await _send_once(session, settings, tenant, notices)
                sent += len(notices)
            except RuntimeError:
                await session.rollback()
                logger.warning("assignment_reminders_failed", tenant_id=str(tenant_id))
                continue
            await session.commit()
    return sent


async def cleanup_orphan_uploads(factory: SessionFactory, settings: Settings) -> int:
    """Remove files students uploaded but never attached to a submission (older than 24 h)."""
    removed = 0
    storage = get_storage(settings)
    cutoff = datetime.now(UTC) - ORPHAN_AFTER
    for tenant_id in await _tenant_ids(factory):
        async with factory() as session:
            await bind_tenant(session, tenant_id)
            rows = list(
                (
                    await session.execute(
                        select(ContentFile)
                        .where(
                            ContentFile.status == "ready",
                            ContentFile.created_at < cutoff,
                            ContentFile.created_by.in_(select(StudentProfile.user_id)),
                            ContentFile.id.not_in(select(AssignmentSubmissionFile.file_id)),
                        )
                        .limit(200)
                        .with_for_update(skip_locked=True)
                    )
                ).scalars()
            )
            for f in rows:
                await storage.delete(f.storage_key)
                await session.execute(
                    update(ContentFile)
                    .where(ContentFile.id == f.id)
                    .values(status="deleted", deleted_at=datetime.now(UTC))
                )
            await session.commit()
            removed += len(rows)
    return removed

"""Who may open which file of an assignment (reference files and submitted work).

Plugged into the existing signed-URL file serving (``file_access.py``) and the staff access
endpoint (``files.py``), so assignments reuse the same token, live re-authorisation and Range
streaming instead of adding a second file path.

* Student: a reference file of a PUBLISHED assignment of a course they currently see, or a file of
  THEIR OWN submission. Nothing else (never another student's work).
* Staff: ``course.view`` on the course is checked by the caller; on top of that a submitted file is
  readable only when the submitting student is inside the caller's batch/section scope
  (``progress._cohort``). A student upload that was never submitted is not readable by staff.
"""

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import and_, or_, select

from app.authz.context import AuthContext
from app.modules.lms.learning_rules import active_student_id, student_may_see_course
from app.modules.lms.models import (
    Assignment,
    AssignmentResource,
    AssignmentSubmission,
    AssignmentSubmissionFile,
    ContentFile,
    Course,
)
from app.modules.people.models import StudentProfile


def effective_status(a: Assignment, now: datetime) -> str:
    """The lifecycle state as people see it: a scheduled assignment whose time has come is
    published, whether or not the background job has persisted that yet."""
    if a.status == "scheduled" and a.publish_at is not None and a.publish_at <= now:
        return "published"
    return a.status


def learner_visible(now: datetime | None = None) -> Any:
    """SQL condition: assignments students may see (published, closed, or scheduled and due)."""
    now = now or datetime.now(UTC)
    return or_(
        Assignment.status.in_(("published", "closed")),
        and_(
            Assignment.status == "scheduled",
            Assignment.publish_at.is_not(None),
            Assignment.publish_at <= now,
        ),
    )


async def student_assignment_file_rule(ctx: AuthContext, file: ContentFile) -> bool:
    student_id = await active_student_id(ctx)
    if student_id is None:
        return False
    own = await ctx.db.scalar(
        select(AssignmentSubmissionFile.id)
        .join(
            AssignmentSubmission, AssignmentSubmission.id == AssignmentSubmissionFile.submission_id
        )
        .where(
            AssignmentSubmissionFile.file_id == file.id,
            AssignmentSubmission.student_id == student_id,
        )
        .limit(1)
    )
    if own is not None:
        return True
    course_ids = (
        await ctx.db.execute(
            select(Assignment.course_id)
            .join(AssignmentResource, AssignmentResource.assignment_id == Assignment.id)
            .where(AssignmentResource.file_id == file.id, learner_visible())
        )
    ).scalars()
    for course_id in set(course_ids):
        course = await ctx.db.get(Course, course_id)
        if course is not None and await student_may_see_course(ctx, course):
            return True
    return False


async def staff_submission_file_allowed(ctx: AuthContext, file: ContentFile) -> bool | None:
    """None: not a submission file (normal course-file rules apply). Otherwise whether the caller
    may read it. Call after ``course.view`` was authorised on the file's course."""
    from app.modules.lms.progress import _cohort  # lazy: progress imports the learner module

    student_id = await ctx.db.scalar(
        select(AssignmentSubmission.student_id)
        .join(
            AssignmentSubmissionFile,
            AssignmentSubmissionFile.submission_id == AssignmentSubmission.id,
        )
        .where(AssignmentSubmissionFile.file_id == file.id)
    )
    if student_id is None:
        # A student's upload that is not part of any submission is private to that student.
        uploaded_by_student = await ctx.db.scalar(
            select(StudentProfile.id).where(StudentProfile.user_id == file.created_by).limit(1)
        )
        return False if uploaded_by_student is not None else None
    course = await ctx.db.get(Course, file.course_id)
    if course is None:
        return False
    return bool(await _cohort(ctx, course, student_id))

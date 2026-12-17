"""Course audiences (Sprint 1D): which batches / sections a course is offered to.

``GET/PUT /courses/{id}/assignments``. The PUT replaces the whole set but only touches rows that
change, and every added OR removed batch/section must be inside the caller's own scope
(``batch.view`` / ``section.view`` on that record, 404 otherwise), so a campus-scoped administrator
can neither assign nor un-assign another campus's cohort. Assignment decides who MAY see a course once
it is published; it never publishes anything by itself. Closed batches and inactive sections cannot be
newly assigned (existing rows stay until removed).
"""

import uuid
from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy import delete, select

from app.authz.context import AuthContext
from app.authz.dependencies import require_permission
from app.authz.permissions import P
from app.authz.types import ResourceRef
from app.core.errors import NotFoundError, ValidationFailedError
from app.core.responses import Envelope, ok
from app.modules.crud.ratelimit import write_rate_limit
from app.modules.crud.toolkit import audit
from app.modules.institution.models import Batch, Section
from app.modules.lms.common import course_for
from app.modules.lms.models import CourseAssignment
from app.modules.lms.schemas import AssignmentIn, AssignmentOut

router = APIRouter(tags=["lms-assignments"])


async def _current(ctx: AuthContext, course_id: uuid.UUID) -> AssignmentOut:
    rows = (
        await ctx.db.execute(
            select(CourseAssignment).where(CourseAssignment.course_id == course_id)
        )
    ).scalars()
    batch_ids: list[uuid.UUID] = []
    section_ids: list[uuid.UUID] = []
    for r in rows:
        if r.batch_id is not None:
            batch_ids.append(r.batch_id)
        elif r.section_id is not None:
            section_ids.append(r.section_id)
    # Names carry the status and the campus/batch ids so the dialog can show assigned items that are
    # closed / inactive (they are not in the "assignable" lists) and still let the admin un-assign them.
    batches = (
        await ctx.db.execute(
            select(Batch.id, Batch.name, Batch.status, Batch.campus_id, Batch.program_id).where(
                Batch.id.in_(batch_ids)
            )
        )
    ).all()
    sections = (
        await ctx.db.execute(
            select(
                Section.id, Section.name, Batch.name, Section.status, Batch.id, Batch.campus_id,
                Batch.program_id,
            )
            .join(Batch, Batch.id == Section.batch_id)
            .where(Section.id.in_(section_ids))
        )
    ).all()
    return AssignmentOut(
        batch_ids=batch_ids,
        section_ids=section_ids,
        batches=[
            {"id": str(i), "name": n, "status": st, "campusId": str(c), "programId": str(p)}
            for i, n, st, c, p in batches
        ],
        sections=[
            {
                "id": str(i),
                "name": f"{b} / {n}",
                "sectionName": n,
                "status": st,
                "batchId": str(bid),
                "campusId": str(c),
                "programId": str(p),
            }
            for i, n, b, st, bid, c, p in sections
        ],
    )


@router.get(
    "/courses/{course_id}/assignments",
    response_model=Envelope[AssignmentOut],
    summary="The batches and sections this course is offered to",
)
async def get_assignments(
    course_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission(P.COURSE_VIEW)),
) -> dict[str, Any]:
    await course_for(ctx, course_id, P.COURSE_VIEW)
    return ok(await _current(ctx, course_id))


@router.put(
    "/courses/{course_id}/assignments",
    response_model=Envelope[AssignmentOut],
    dependencies=[Depends(write_rate_limit)],
    summary="Replace the batches and sections this course is offered to",
)
async def put_assignments(
    course_id: uuid.UUID,
    body: AssignmentIn,
    ctx: AuthContext = Depends(require_permission(P.COURSE_PUBLISH)),
) -> dict[str, Any]:
    await course_for(ctx, course_id, P.COURSE_PUBLISH, write=True, lock="share")
    old = await _current(ctx, course_id)
    want_b, want_s = set(body.batch_ids), set(body.section_ids)
    have_b, have_s = set(old.batch_ids), set(old.section_ids)
    add_b, drop_b = want_b - have_b, have_b - want_b
    add_s, drop_s = want_s - have_s, have_s - want_s

    # every changed target must be inside the caller's scope (404 otherwise)
    for bid in add_b | drop_b:
        await ctx.authz.authorize(P.BATCH_VIEW, ResourceRef("batch", bid))
    for sid in add_s | drop_s:
        await ctx.authz.authorize(P.SECTION_VIEW, ResourceRef("section", sid))

    if add_b:
        found = (
            await ctx.db.execute(select(Batch.id, Batch.status).where(Batch.id.in_(add_b)))
        ).all()
        if {i for i, _ in found} != add_b:
            raise NotFoundError("Batch not found")
        if any(status != "active" for _, status in found):
            raise ValidationFailedError(
                "A closed batch cannot be assigned a course", details=[{"field": "batchIds"}]
            )
    if add_s:
        found_s = (
            await ctx.db.execute(select(Section.id, Section.status).where(Section.id.in_(add_s)))
        ).all()
        if {i for i, _ in found_s} != add_s:
            raise NotFoundError("Section not found")
        if any(status != "active" for _, status in found_s):
            raise ValidationFailedError(
                "An inactive section cannot be assigned a course", details=[{"field": "sectionIds"}]
            )

    if drop_b:
        await ctx.db.execute(
            delete(CourseAssignment).where(
                CourseAssignment.course_id == course_id, CourseAssignment.batch_id.in_(drop_b)
            )
        )
    if drop_s:
        await ctx.db.execute(
            delete(CourseAssignment).where(
                CourseAssignment.course_id == course_id, CourseAssignment.section_id.in_(drop_s)
            )
        )
    for bid in add_b:
        ctx.db.add(
            CourseAssignment(
                tenant_id=ctx.tenant_id, course_id=course_id, batch_id=bid, created_by=ctx.user_id
            )
        )
    for sid in add_s:
        ctx.db.add(
            CourseAssignment(
                tenant_id=ctx.tenant_id, course_id=course_id, section_id=sid, created_by=ctx.user_id
            )
        )
    await ctx.db.flush()
    await audit(
        ctx,
        "lms.course.assignments_changed",
        "course",
        course_id,
        {
            "added_batches": [str(i) for i in add_b],
            "removed_batches": [str(i) for i in drop_b],
            "added_sections": [str(i) for i in add_s],
            "removed_sections": [str(i) for i in drop_s],
        },
    )
    await ctx.db.commit()
    return ok(await _current(ctx, course_id))

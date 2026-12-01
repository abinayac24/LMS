"""Rules for file resources attached to a lesson revision (Sprint 1C)."""

import uuid
from collections.abc import Sequence

from sqlalchemy import select

from app.authz.context import AuthContext
from app.core.errors import BusinessRuleError
from app.modules.lms.models import ContentFile
from app.modules.lms.schemas import ResourceIn


async def check_file_resources(
    ctx: AuthContext, course_id: uuid.UUID, lesson_type: str, resources: Sequence[ResourceIn]
) -> None:
    """Every referenced file must be a READY file of THIS course (a file of another course or
    institution is simply not found: RLS and the course filter both apply), listed once, and the
    primary file must fit the lesson type (documents for document lessons, videos for video
    lessons). Supporting files can be anything allowed."""
    ids = [r.file_id for r in resources if r.kind == "file" and r.file_id is not None]
    if not ids:
        return
    if len(ids) != len(set(ids)):
        raise BusinessRuleError("The same file is attached twice", code="DUPLICATE_FILE")
    rows = (
        (
            await ctx.db.execute(
                select(ContentFile).where(
                    ContentFile.id.in_(ids),
                    ContentFile.course_id == course_id,
                    ContentFile.status == "ready",
                )
            )
        )
        .scalars()
        .all()
    )
    found = {f.id: f for f in rows}
    missing = [str(i) for i in ids if i not in found]
    if missing:
        raise BusinessRuleError(
            "A file is not available: upload it to this course first (it may be still uploading or deleted).",
            code="FILE_NOT_AVAILABLE",
            details=[{"field": "resources", "message": f"Unknown file {m}"} for m in missing],
        )
    for r in resources:
        if r.kind != "file" or not r.is_primary or r.file_id is None:
            continue
        category = found[r.file_id].category
        wanted = {"document": "document", "video": "video"}.get(lesson_type)
        if wanted is not None and category != wanted:
            raise BusinessRuleError(
                f"The primary file of a {lesson_type} lesson must be a {wanted} file, not {category}.",
                code="FILE_TYPE_MISMATCH",
            )

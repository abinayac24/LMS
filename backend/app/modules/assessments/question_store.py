"""Writing a question version (shared by the manual builder and the import approval)."""

from app.authz.context import AuthContext
from app.modules.assessments.models import (
    Question,
    QuestionKey,
    QuestionOption,
    QuestionVersion,
)
from app.modules.assessments.rules import QuestionBody, normalise


async def insert_version(
    ctx: AuthContext, q: Question, version_no: int, body: QuestionBody
) -> None:
    options, key = normalise(body)
    v = QuestionVersion(
        tenant_id=ctx.tenant_id,
        question_id=q.id,
        version_no=version_no,
        qtype=body.qtype,
        stem=body.stem.strip(),
        passage=(body.passage or "").strip() or None,
        difficulty=body.difficulty,
        topic=(body.topic or "").strip() or None,
        tags=body.tags,
        marks=body.marks,
        created_by=ctx.user_id,
    )
    ctx.db.add(v)
    await ctx.db.flush()
    for i, text_ in enumerate(options):
        ctx.db.add(
            QuestionOption(
                tenant_id=ctx.tenant_id, question_version_id=v.id, position=i, text=text_
            )
        )
    ctx.db.add(
        QuestionKey(
            tenant_id=ctx.tenant_id,
            question_version_id=v.id,
            key=key,
            explanation=(body.explanation or "").strip() or None,
        )
    )
    await ctx.db.flush()

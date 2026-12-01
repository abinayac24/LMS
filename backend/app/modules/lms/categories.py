"""Course categories API endpoints."""

import uuid
from typing import Any

from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy import func, select, text
from sqlalchemy.exc import IntegrityError

from app.authz.context import AuthContext
from app.authz.dependencies import require_permission
from app.authz.permissions import P
from app.core.errors import (
    BusinessRuleError,
    ConflictError,
    NotFoundError,
    ValidationFailedError,
)
from app.core.responses import Envelope, ok
from app.modules.crud import idempotency as idem
from app.modules.crud.ratelimit import write_rate_limit
from app.modules.crud.toolkit import (
    apply_search,
    apply_sort,
    audit,
    integrity_to_conflict,
    list_params,
    paginate,
)
from app.modules.lms.models import Course, CourseCategory
from app.modules.lms.schemas import CategoryCreate, CategoryOut, CategoryUpdate

router = APIRouter(tags=["lms-categories"])

MAX_CATEGORY_DEPTH = 5  # levels, the root category being level 1

_SORT_FIELDS = {
    "name": CourseCategory.name,
    "code": CourseCategory.code,
    "createdAt": CourseCategory.created_at,
    "updatedAt": CourseCategory.updated_at,
}


@router.get(
    "/course-categories",
    response_model=Envelope[list[CategoryOut]],
    summary="List course categories",
)
async def list_course_categories(
    request: Request,
    ctx: AuthContext = Depends(require_permission(P.COURSE_VIEW)),
) -> dict[str, Any]:
    lp = list_params(request)
    course_count_subq = (
        select(func.count(Course.id))
        .where(Course.category_id == CourseCategory.id)
        .scalar_subquery()
    )
    parent_alias = CourseCategory.__table__.alias("parent_cat")
    stmt = select(
        CourseCategory,
        course_count_subq.label("course_count"),
        parent_alias.c.name.label("parent_name"),
    ).outerjoin(parent_alias, parent_alias.c.id == CourseCategory.parent_id)

    stmt = apply_search(stmt, lp.q, [CourseCategory.name, CourseCategory.code])
    stmt = apply_sort(stmt, lp.sort, _SORT_FIELDS, default="name")

    rows, meta = await paginate(ctx.db, stmt, lp)
    items = [
        CategoryOut(
            id=cat.id,
            name=cat.name,
            code=cat.code,
            description=cat.description,
            parent_id=cat.parent_id,
            parent_name=pname,
            course_count=int(cnt or 0),
            version=cat.version,
            created_at=cat.created_at,
            updated_at=cat.updated_at,
        )
        for cat, cnt, pname in rows
    ]
    return ok(items, meta)


@router.post(
    "/course-categories",
    response_model=Envelope[CategoryOut],
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(write_rate_limit)],
    summary="Create a course category",
)
async def create_course_category(
    request: Request,
    response: Response,
    body: CategoryCreate,
    ctx: AuthContext = Depends(require_permission(P.COURSE_CATEGORY_MANAGE)),
) -> dict[str, Any]:
    guard = await idem.begin(ctx, request, response, body)
    if guard.replay is not None:
        return guard.replay

    if body.parent_id is not None:
        await _lock_hierarchy(ctx)
        parent = await ctx.db.get(CourseCategory, body.parent_id)
        if parent is None:
            raise ValidationFailedError(
                "Parent category does not exist",
                details=[{"field": "parentId", "message": "Referenced parent category not found"}],
            )
        await _check_depth(ctx, body.parent_id)

    cat = CourseCategory(
        tenant_id=ctx.tenant_id,
        name=body.name.strip(),
        code=body.code.strip().upper(),
        description=body.description,
        parent_id=body.parent_id,
        created_by=ctx.user_id,
        updated_by=ctx.user_id,
        version=1,
    )
    ctx.db.add(cat)
    try:
        await ctx.db.flush()
    except IntegrityError as exc:
        raise integrity_to_conflict(
            exc,
            {
                "uq_course_categories_tenant_code": f"A category with code {body.code!r} already exists"
            },
        ) from exc

    await audit(
        ctx,
        "lms.category.created",
        "course_category",
        cat.id,
        {
            "name": cat.name,
            "code": cat.code,
            "parentId": str(cat.parent_id) if cat.parent_id else None,
        },
    )

    out = CategoryOut(
        id=cat.id,
        name=cat.name,
        code=cat.code,
        description=cat.description,
        parent_id=cat.parent_id,
        course_count=0,
        version=cat.version,
        created_at=cat.created_at,
        updated_at=cat.updated_at,
    )
    payload = ok(out)
    await guard.save(ctx, status.HTTP_201_CREATED, payload)
    await ctx.db.commit()
    return payload


@router.get(
    "/course-categories/{category_id}",
    response_model=Envelope[CategoryOut],
    summary="Get course category details",
)
async def get_course_category(
    category_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission(P.COURSE_VIEW)),
) -> dict[str, Any]:
    cat = await ctx.db.get(CourseCategory, category_id)
    if cat is None:
        raise NotFoundError("Course category not found")

    cnt = await ctx.db.scalar(select(func.count(Course.id)).where(Course.category_id == cat.id))
    parent_name = None
    if cat.parent_id is not None:
        p = await ctx.db.get(CourseCategory, cat.parent_id)
        parent_name = p.name if p else None

    out = CategoryOut(
        id=cat.id,
        name=cat.name,
        code=cat.code,
        description=cat.description,
        parent_id=cat.parent_id,
        parent_name=parent_name,
        course_count=int(cnt or 0),
        version=cat.version,
        created_at=cat.created_at,
        updated_at=cat.updated_at,
    )
    return ok(out)


@router.patch(
    "/course-categories/{category_id}",
    response_model=Envelope[CategoryOut],
    dependencies=[Depends(write_rate_limit)],
    summary="Update course category",
)
async def update_course_category(
    category_id: uuid.UUID,
    body: CategoryUpdate,
    ctx: AuthContext = Depends(require_permission(P.COURSE_CATEGORY_MANAGE)),
) -> dict[str, Any]:
    # Tree changes are serialised per tenant (no concurrent cycles or depth overruns); the row lock
    # makes the version check below race-free. Both come BEFORE the category is read.
    reparenting = "parent_id" in body.model_fields_set
    if reparenting:
        await _lock_hierarchy(ctx)
    cat = await ctx.db.get(CourseCategory, category_id, with_for_update=True)
    if cat is None:
        raise NotFoundError("Course category not found")

    if cat.version != body.version:
        raise ConflictError(
            "The category was updated by another user. Please refresh and try again.",
            code="STALE_VERSION",
        )

    # NB: model_fields_set holds the Python field name (parent_id), never the camelCase alias.
    if reparenting and body.parent_id is not None:
        if body.parent_id == category_id:
            raise ValidationFailedError(
                "A category cannot be its own parent",
                details=[{"field": "parentId", "message": "Self-referencing parent"}],
            )
        # Check ancestry cycles
        curr: uuid.UUID | None = body.parent_id
        while curr is not None:
            p = await ctx.db.get(CourseCategory, curr)
            if p is None:
                raise ValidationFailedError(
                    "Referenced parent category does not exist",
                    details=[{"field": "parentId", "message": "Parent category not found"}],
                )
            if p.parent_id == category_id:
                raise ValidationFailedError(
                    "Circular parent category reference detected",
                    details=[{"field": "parentId", "message": "Cycle in category hierarchy"}],
                )
            curr = p.parent_id
    if reparenting:
        await _check_depth(ctx, body.parent_id, moving=category_id)

    before = {
        "name": cat.name,
        "code": cat.code,
        "description": cat.description,
        "parentId": str(cat.parent_id) if cat.parent_id else None,
    }

    if body.name is not None:
        cat.name = body.name.strip()
    if body.code is not None:
        cat.code = body.code.strip().upper()
    if body.description is not None:
        cat.description = body.description
    if reparenting:
        cat.parent_id = body.parent_id

    cat.version += 1
    cat.updated_by = ctx.user_id

    try:
        await ctx.db.flush()
    except IntegrityError as exc:
        raise integrity_to_conflict(
            exc,
            {
                "uq_course_categories_tenant_code": f"A category with code {cat.code!r} already exists"
            },
        ) from exc

    after = {
        "name": cat.name,
        "code": cat.code,
        "description": cat.description,
        "parentId": str(cat.parent_id) if cat.parent_id else None,
    }
    await audit(
        ctx,
        "lms.category.updated",
        "course_category",
        cat.id,
        before_state=before,
        after_state=after,
    )
    await ctx.db.commit()

    cnt = await ctx.db.scalar(select(func.count(Course.id)).where(Course.category_id == cat.id))
    p_name = None
    if cat.parent_id:
        p_rec = await ctx.db.get(CourseCategory, cat.parent_id)
        p_name = p_rec.name if p_rec else None

    out = CategoryOut(
        id=cat.id,
        name=cat.name,
        code=cat.code,
        description=cat.description,
        parent_id=cat.parent_id,
        parent_name=p_name,
        course_count=int(cnt or 0),
        version=cat.version,
        created_at=cat.created_at,
        updated_at=cat.updated_at,
    )
    return ok(out)


@router.delete(
    "/course-categories/{category_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(write_rate_limit)],
    summary="Delete a course category",
)
async def delete_course_category(
    category_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission(P.COURSE_CATEGORY_MANAGE)),
) -> Response:
    cat = await ctx.db.get(CourseCategory, category_id)
    if cat is None:
        raise NotFoundError("Course category not found")

    # Dependency check 1: Subcategories
    has_subcats = await ctx.db.scalar(
        select(func.count(CourseCategory.id)).where(CourseCategory.parent_id == category_id)
    )
    if has_subcats and has_subcats > 0:
        raise ConflictError(
            f"Cannot delete category: {has_subcats} subcategory/subcategories are attached to it",
            code="IN_USE",
        )

    # Dependency check 2: Associated courses
    has_courses = await ctx.db.scalar(
        select(func.count(Course.id)).where(Course.category_id == category_id)
    )
    if has_courses and has_courses > 0:
        raise ConflictError(
            f"Cannot delete category: {has_courses} course(s) are assigned to it",
            code="IN_USE",
        )

    before = {
        "name": cat.name,
        "code": cat.code,
        "parentId": str(cat.parent_id) if cat.parent_id else None,
    }
    await ctx.db.delete(cat)
    await audit(ctx, "lms.category.deleted", "course_category", category_id, before_state=before)
    await ctx.db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# --------------------------------------------------------------------------- hierarchy rules
async def _lock_hierarchy(ctx: AuthContext) -> None:
    """Serialise every change of the category tree of this tenant, so two concurrent re-parents
    cannot together create a cycle or exceed the depth cap."""
    await ctx.db.execute(
        text("SELECT pg_advisory_xact_lock(hashtext('lms:categories:' || :t))"),
        {"t": str(ctx.tenant_id)},
    )


async def _levels_from_root(ctx: AuthContext, category_id: uuid.UUID | None) -> int:
    """Number of levels from the root down to this category (0 for 'no category')."""
    levels, current = 0, category_id
    while current is not None and levels <= MAX_CATEGORY_DEPTH:
        node = await ctx.db.get(CourseCategory, current)
        if node is None:
            break
        levels += 1
        current = node.parent_id
    return levels


async def _levels_below(ctx: AuthContext, category_id: uuid.UUID) -> int:
    """Height of the subtree under a category (0 for a leaf), bounded by the depth cap."""
    height, level = 0, [category_id]
    while level and height <= MAX_CATEGORY_DEPTH:
        children = list(
            (
                await ctx.db.execute(
                    select(CourseCategory.id).where(CourseCategory.parent_id.in_(level))
                )
            ).scalars()
        )
        if not children:
            break
        height += 1
        level = children
    return height


async def _check_depth(
    ctx: AuthContext, parent_id: uuid.UUID | None, moving: uuid.UUID | None = None
) -> None:
    """The category (and, when moving, its whole subtree) must fit under the depth cap."""
    needed = await _levels_from_root(ctx, parent_id) + 1
    if moving is not None:
        needed += await _levels_below(ctx, moving)
    if needed > MAX_CATEGORY_DEPTH:
        raise BusinessRuleError(
            f"Categories can be nested at most {MAX_CATEGORY_DEPTH} levels deep.",
            code="CATEGORY_TOO_DEEP",
        )

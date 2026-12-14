"""Pagination, sorting and filtering conventions with allow-lists.

Endpoints declare which sort fields and filters they accept; anything else is rejected,
so client-supplied names can never reach a query unchecked.
"""

from collections.abc import Collection, Mapping
from dataclasses import dataclass
from typing import Annotated, Any, Literal

from fastapi import Depends, Query

from app.core.config import get_settings
from app.core.exceptions import AppError

SortOrder = Literal["asc", "desc"]


@dataclass(frozen=True)
class PageParams:
    page: int
    page_size: int

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size

    def meta(self, total: int) -> dict[str, Any]:
        total_pages = (total + self.page_size - 1) // self.page_size if total else 0
        return {
            "page": self.page,
            "page_size": self.page_size,
            "total": total,
            "total_pages": total_pages,
        }


def get_page_params(
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1)] = 20,
) -> PageParams:
    max_size = get_settings().max_page_size
    if page_size > max_size:
        raise AppError(
            422,
            "VALIDATION_ERROR",
            "Request validation failed",
            [
                {
                    "field": "page_size",
                    "location": "query",
                    "message": f"Must be <= {max_size}",
                }
            ],
        )
    return PageParams(page=page, page_size=page_size)


PageDep = Annotated[PageParams, Depends(get_page_params)]


@dataclass(frozen=True)
class SortSpec:
    field: str
    order: SortOrder


def resolve_sort(
    sort_by: str | None,
    sort_order: str | None,
    *,
    allowed: Collection[str],
    default: str,
) -> SortSpec:
    """Return a validated sort. `allowed` must be the endpoint's allow-list."""
    field = sort_by or default
    order = (sort_order or "asc").lower()
    if field not in allowed:
        raise AppError(
            422,
            "INVALID_SORT_FIELD",
            "Unsupported sort field",
            [{"field": "sort_by", "allowed": sorted(allowed)}],
        )
    if order not in ("asc", "desc"):
        raise AppError(
            422,
            "INVALID_SORT_ORDER",
            "Sort order must be 'asc' or 'desc'",
            [{"field": "sort_order", "allowed": ["asc", "desc"]}],
        )
    return SortSpec(field=field, order="asc" if order == "asc" else "desc")


def validate_filters(
    requested: Mapping[str, str | None], *, allowed: Collection[str]
) -> dict[str, str]:
    """Reject unknown filters; drop empty ones. Returns only allow-listed filters."""
    unknown = sorted(set(requested) - set(allowed))
    if unknown:
        raise AppError(
            422,
            "INVALID_FILTER",
            "Unsupported filter",
            [{"field": name, "allowed": sorted(allowed)} for name in unknown],
        )
    return {name: value for name, value in requested.items() if value}

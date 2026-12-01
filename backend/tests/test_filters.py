import pytest

from app.core.exceptions import AppError
from app.core.pagination import validate_filters


def test_unknown_filter_rejected() -> None:
    with pytest.raises(AppError) as info:
        validate_filters({"status": "A", "is_admin": "1"}, allowed={"status"})
    assert info.value.code == "INVALID_FILTER"
    assert info.value.status_code == 422


def test_empty_filters_dropped() -> None:
    assert validate_filters({"status": None, "q": ""}, allowed={"status", "q"}) == {}

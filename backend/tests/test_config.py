import pytest
from pydantic import ValidationError

from app.core.config import Settings


def test_required_settings_fail_fast(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("AGNOHIRE_DATABASE_URL")
    monkeypatch.delenv("AGNOHIRE_REDIS_URL")
    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_values_come_from_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AGNOHIRE_MAX_PAGE_SIZE", "50")
    assert Settings(_env_file=None).max_page_size == 50

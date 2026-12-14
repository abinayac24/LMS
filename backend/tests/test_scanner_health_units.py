from datetime import UTC, datetime

from app.scripts.check_scanner_health import parse_definition_date


def test_parses_clamav_banner_date_with_padded_day():
    assert parse_definition_date("Mon Dec  7 06:25:44 2026") == datetime(2026, 12, 7, 6, 25, 44, tzinfo=UTC)
    assert parse_definition_date("Tue Dec 18 06:27:31 2026") == datetime(2026, 12, 18, 6, 27, 31, tzinfo=UTC)


def test_unreadable_date_is_none_so_the_check_fails_closed():
    assert parse_definition_date(None) is None
    assert parse_definition_date("") is None
    assert parse_definition_date("yesterday") is None

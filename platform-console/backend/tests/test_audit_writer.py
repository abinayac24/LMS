"""The audit writer keeps personal data out of audit rows (ADR-0021), and client facts are safe."""

import json
import uuid
from unittest.mock import MagicMock

import pytest
from fastapi import Request
from sqlalchemy.orm import Session

from app.audit.writer import AuditEvent, sanitize_values, write_audit_event
from app.core.client import MAX_USER_AGENT_LENGTH, client_ip, user_agent


def test_allow_listed_simple_values_pass_unchanged() -> None:
    values: dict[str, object] = {
        "reason": "bad_password",
        "audience": "tenant",
        "attempts": 5,
        "outcome": None,
        "status": True,
    }
    assert sanitize_values(values) == values
    assert sanitize_values(None) is None


def test_unknown_keys_are_rejected_so_new_fields_need_a_deliberate_review() -> None:
    for key in ("email", "full_name", "password", "token", "ip", "name"):
        with pytest.raises(ValueError, match="allow-listed"):
            sanitize_values({key: "x"})


def test_values_that_look_like_an_email_address_are_rejected() -> None:
    with pytest.raises(ValueError, match="email"):
        sanitize_values({"reason": "failed for person@example.test"})


def test_non_scalar_values_are_rejected() -> None:
    for bad in ({"a": 1}, ["x"], 1.5, object()):
        with pytest.raises(ValueError, match="must be"):
            sanitize_values({"reason": bad})


def test_an_email_in_the_free_text_reason_is_rejected_before_anything_is_written() -> None:
    session = MagicMock(spec=Session)
    with pytest.raises(ValueError, match="email"):
        write_audit_event(
            session,
            AuditEvent(action="auth.login_failed", resource_type="session", reason="a@b.test"),
        )
    session.execute.assert_not_called()


def test_a_clean_event_is_written_with_json_values_and_no_personal_data() -> None:
    session = MagicMock(spec=Session)
    actor = uuid.uuid4()
    write_audit_event(
        session,
        AuditEvent(
            action="auth.login_succeeded",
            resource_type="session",
            actor_user_id=actor,
            request_id="req-12345678",
            ip_address="203.0.113.9",
            after_values={"audience": "tenant", "method": "password"},
        ),
    )
    params = session.execute.call_args.args[1]
    assert params["actor"] == actor
    assert json.loads(params["after"]) == {"audience": "tenant", "method": "password"}
    assert params["before"] is None
    assert "@" not in json.dumps(params, default=str)


def request_with(client: tuple[str, int] | None, headers: list[tuple[bytes, bytes]]) -> Request:
    return Request({"type": "http", "client": client, "headers": headers})


def test_client_ip_is_a_valid_address_or_nothing() -> None:
    assert client_ip(request_with(("203.0.113.9", 1), [])) == "203.0.113.9"
    assert client_ip(request_with(("::1", 1), [])) == "::1"
    assert client_ip(request_with(("testclient", 1), [])) is None  # not an IP
    assert client_ip(request_with(None, [])) is None


def test_forwarded_for_is_not_trusted() -> None:
    request = request_with(("203.0.113.9", 1), [(b"x-forwarded-for", b"198.51.100.7")])
    assert client_ip(request) == "203.0.113.9"


def test_user_agent_is_cleaned_and_capped() -> None:
    assert user_agent(request_with(None, [])) is None
    dirty = request_with(None, [(b"user-agent", b"Mozilla/5.0\x00\x1b[31m (X11)")])
    assert user_agent(dirty) == "Mozilla/5.0[31m (X11)"
    long_ua = request_with(None, [(b"user-agent", b"a" * 1000)])
    assert len(user_agent(long_ua) or "") == MAX_USER_AGENT_LENGTH

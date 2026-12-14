"""The queue, the tenant-aware job validation and the invitation email job.

A fake sender records what would be emailed. The key claims: the job re-reads the database and
refuses anything stale or mismatched BEFORE it sends, the recipient and token come from the
database and the server key (never from the payload), temporary failures retry and then park, and
nothing sensitive reaches the queue, the dead list or the logs.
"""

import json
import logging
import smtplib
import time
import uuid
from collections.abc import Iterator
from email.message import EmailMessage
from typing import Any, ClassVar

import psycopg
import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.core.redis_client import get_redis
from app.mail.sender import MailDeliveryError, MailNotConfiguredError, SmtpSender
from app.workers import email_jobs, queue, runner
from app.workers.email_jobs import JOB_NAME, invitation_job_payload
from scripts import seed_test_tenants as s
from tests.invitations.conftest import (
    call,
    invitation_row,
    new_key,
    token_of,
    unique_email,
)

PLATFORM_BASE = "/api/v1/platform/invitations"


class FakeSender:
    def __init__(self, fail_with: Exception | None = None) -> None:
        self.sent: list[EmailMessage] = []
        self.fail_with = fail_with

    def send(self, message: EmailMessage) -> None:
        if self.fail_with is not None:
            raise self.fail_with
        self.sent.append(message)


@pytest.fixture
def sender(monkeypatch: pytest.MonkeyPatch) -> FakeSender:
    fake = FakeSender()
    monkeypatch.setattr(email_jobs, "sender_factory", lambda: fake)
    return fake


def make_invitation(
    api: TestClient,
    owner_token: str,
    workspace: uuid.UUID = s.WS_A1,
    org: uuid.UUID = s.ORG_A,
    role: uuid.UUID = s.ROLE_A1,
) -> tuple[str, str]:
    body = {
        "scope": "workspace",
        "email": unique_email("worker"),
        "organization_id": str(org),
        "workspace_id": str(workspace),
        "role_id": str(role),
    }
    response = call(api, "POST", PLATFORM_BASE, owner_token, json=body, key=new_key())
    assert response.status_code == 201, response.text
    return str(response.json()["data"]["id"]), str(body["email"])


def take() -> str:
    raw = queue.fetch(timeout_seconds=1)
    assert raw is not None, "expected a queued job"
    return raw


def dead_entries() -> list[dict[str, Any]]:
    return [json.loads(raw) for raw in get_redis().lrange(queue.DEAD, 0, -1)]


def payload_for(base_id: str, /, **overrides: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "invitation_id": base_id,
        "token_version": 1,
        "scope": "workspace",
        "organization_id": str(s.ORG_A),
        "workspace_id": str(s.WS_A1),
        "initiated_by": None,
    }
    base.update(overrides)
    return base


def run_job(payload: dict[str, Any], attempt: int = 0) -> tuple[str, str]:
    raw = queue.envelope(JOB_NAME, payload, attempt)
    get_redis().rpush(queue.PROCESSING, raw)
    return runner.process(raw), raw


# -------------------------------------------- happy path --------------------------------------


def test_the_job_emails_the_invitations_own_address_with_the_derived_link(
    api: TestClient, owner_token: str, sender: FakeSender
) -> None:
    invitation_id, email = make_invitation(api, owner_token)
    raw = take()
    assert email not in raw and token_of(invitation_id) not in raw  # identifiers only
    outcome = runner.process(raw)
    assert outcome == "done"
    [message] = sender.sent
    assert message["To"] == email
    body = message.get_content()
    assert f"/accept-invitation#token={token_of(invitation_id)}" in body
    assert get_settings().invitation_link_base in body
    assert queue.depth() == {"ready": 0, "processing": 0, "delayed": 0, "dead": 0}


def test_after_a_resend_only_the_new_token_is_ever_emailed(
    api: TestClient, owner_token: str, sender: FakeSender
) -> None:
    invitation_id, _ = make_invitation(api, owner_token)
    first = take()
    call(api, "POST", f"{PLATFORM_BASE}/{invitation_id}/resend", owner_token, key=new_key())
    second = take()
    # The first job is now stale (a resend replaced its token): refused, nothing sent for it.
    assert runner.process(first) == "rejected"
    assert sender.sent == []
    assert runner.process(second) == "done"
    assert token_of(invitation_id, 2) in sender.sent[0].get_content()
    assert token_of(invitation_id, 1) not in sender.sent[0].get_content()
    assert dead_entries()[0]["reason"] == "stale_token_version"


# ----------------------------------- refused before anything is sent --------------------------


@pytest.mark.parametrize(
    ("overrides", "reason"),
    [
        ({"scope": "organization", "workspace_id": None}, "context_mismatch"),
        ({"workspace_id": str(s.WS_A2)}, "context_mismatch"),  # a sibling workspace
        ({"organization_id": str(s.ORG_B)}, "workspace_not_found"),  # A1's id under org B
        ({"organization_id": str(s.ORG_B), "workspace_id": str(s.WS_B1)}, "context_mismatch"),
        ({"workspace_id": None}, "scope_mismatch"),
        ({"organization_id": None, "workspace_id": None}, "scope_mismatch"),
        ({"scope": "platform"}, "scope_mismatch"),
        ({"workspace_id": str(uuid.uuid4())}, "workspace_not_found"),
        ({"organization_id": str(uuid.uuid4())}, "organization_not_found"),
        ({"token_version": 2}, "stale_token_version"),
        ({"invitation_id": str(uuid.uuid4())}, "invitation_not_found"),
        ({"unexpected": "field"}, "invalid_payload"),
        ({"invitation_id": "not-a-uuid"}, "invalid_payload"),
        ({"token_version": "one"}, "invalid_payload"),
    ],
)
def test_a_mismatched_or_tampered_context_is_refused_and_nothing_is_sent(
    api: TestClient,
    owner_token: str,
    sender: FakeSender,
    overrides: dict[str, Any],
    reason: str,
) -> None:
    invitation_id, _ = make_invitation(api, owner_token)
    queue.fetch(timeout_seconds=1)
    get_redis().delete(queue.PROCESSING)
    outcome, _raw = run_job(payload_for(invitation_id, **overrides))
    assert outcome == "rejected"
    assert sender.sent == []
    assert [entry["reason"] for entry in dead_entries()] == [reason]
    assert queue.depth()["delayed"] == 0  # never retried


@pytest.mark.parametrize("state", ["revoked", "accepted", "expired"])
def test_an_invitation_that_is_no_longer_usable_is_not_emailed(
    api: TestClient,
    owner_token: str,
    sender: FakeSender,
    db_admin: "psycopg.Connection[Any]",
    state: str,
) -> None:
    invitation_id, _ = make_invitation(api, owner_token)
    raw = take()
    if state == "revoked":
        call(api, "POST", f"{PLATFORM_BASE}/{invitation_id}/revoke", owner_token)
    elif state == "expired":
        db_admin.execute(
            "UPDATE invitations SET expires_at = now() - interval '1 minute' WHERE id = %s",
            (invitation_id,),
        )
    else:
        db_admin.execute(
            "UPDATE invitations SET status = 'ACCEPTED', accepted_by = %s, accepted_at = now()"
            " WHERE id = %s",
            (s.USER_A2, invitation_id),
        )
    assert runner.process(raw) == "rejected"
    assert sender.sent == []
    expected = {"revoked": "invitation_not_pending", "accepted": "invitation_not_pending"}
    assert dead_entries()[0]["reason"] == expected.get(state, "invitation_expired")


@pytest.mark.parametrize("change", ["workspace", "organization"])
def test_a_suspended_workspace_or_organization_is_refused(
    api: TestClient,
    owner_token: str,
    sender: FakeSender,
    db_admin: "psycopg.Connection[Any]",
    change: str,
) -> None:
    invitation_id, _ = make_invitation(api, owner_token)
    raw = take()
    table, key = ("workspaces", s.WS_A1) if change == "workspace" else ("organizations", s.ORG_A)
    db_admin.execute(f"UPDATE {table} SET status = 'SUSPENDED' WHERE id = %s", (key,))
    try:
        assert runner.process(raw) == "rejected"
    finally:
        db_admin.execute(f"UPDATE {table} SET status = 'ACTIVE' WHERE id = %s", (key,))
    assert sender.sent == []
    assert dead_entries()[0]["reason"] == f"{change}_inactive"
    assert invitation_row(db_admin, invitation_id)["status"] == "PENDING"


def test_the_job_never_trusts_a_recipient_in_the_payload(
    api: TestClient, owner_token: str, sender: FakeSender
) -> None:
    invitation_id, email = make_invitation(api, owner_token)
    queue.fetch(timeout_seconds=1)
    get_redis().delete(queue.PROCESSING)
    outcome, _ = run_job(payload_for(invitation_id, email="attacker@example.test"))
    assert outcome == "rejected" and sender.sent == []  # unknown field: invalid payload
    assert email not in json.dumps(dead_entries())


def test_a_malformed_envelope_is_parked_not_run(api: TestClient, sender: FakeSender) -> None:
    for raw in (
        "not json",
        json.dumps({"job": "nope", "payload": {}}),
        json.dumps({"job": JOB_NAME, "payload": []}),
    ):
        get_redis().rpush(queue.PROCESSING, raw)
        assert runner.process(raw) == "rejected"
    assert [e["reason"] for e in dead_entries()] == ["malformed_job"] * 3
    assert sender.sent == []


# ------------------------------------------- retries -------------------------------------------


def test_a_temporary_failure_retries_later_then_succeeds(
    api: TestClient, owner_token: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    invitation_id, _ = make_invitation(api, owner_token)
    raw = take()
    flaky = FakeSender(fail_with=MailDeliveryError("SMTPConnectError"))
    monkeypatch.setattr(email_jobs, "sender_factory", lambda: flaky)
    assert runner.process(raw) == "retry"
    assert queue.depth() == {"ready": 0, "processing": 0, "delayed": 1, "dead": 0}
    assert queue.promote_due(now=time.time()) == 0  # not due yet
    assert queue.promote_due(now=time.time() + 3600) == 1
    retried = take()
    assert json.loads(retried)["attempt"] == 1
    flaky.fail_with = None
    assert runner.process(retried) == "done"
    assert token_of(invitation_id) in flaky.sent[0].get_content()


def test_a_job_that_keeps_failing_is_parked_after_the_maximum_attempts(
    api: TestClient, owner_token: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    make_invitation(api, owner_token)
    raw = take()
    monkeypatch.setattr(
        email_jobs, "sender_factory", lambda: FakeSender(fail_with=MailDeliveryError("OSError"))
    )
    limit = get_settings().email_max_attempts
    outcomes = []
    for _ in range(limit):
        outcomes.append(runner.process(raw))
        if outcomes[-1] == "retry":
            queue.promote_due(now=time.time() + 3600)
            raw = take()
    assert outcomes == ["retry"] * (limit - 1) + ["dead"]
    [entry] = dead_entries()
    assert entry["reason"] == "gave_up:delivery_OSError" and entry["attempt"] == limit - 1
    assert queue.depth() == {"ready": 0, "processing": 0, "delayed": 0, "dead": 1}


def test_unconfigured_mail_keeps_the_job_for_retry(
    api: TestClient, owner_token: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    make_invitation(api, owner_token)
    raw = take()

    def not_configured() -> Any:
        raise MailNotConfiguredError

    monkeypatch.setattr(email_jobs, "sender_factory", not_configured)
    assert runner.process(raw) == "retry"
    assert queue.depth()["delayed"] == 1 and queue.depth()["dead"] == 0


def test_an_unexpected_error_is_retried_and_leaks_nothing(
    api: TestClient,
    owner_token: str,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    invitation_id, email = make_invitation(api, owner_token)
    raw = take()
    bomb = FakeSender(fail_with=RuntimeError(f"secret {email} {token_of(invitation_id)}"))
    monkeypatch.setattr(email_jobs, "sender_factory", lambda: bomb)
    with caplog.at_level(logging.DEBUG):
        assert runner.process(raw) == "retry"
    logged = " ".join(record.getMessage() for record in caplog.records)
    assert email not in logged and token_of(invitation_id) not in logged
    assert queue.depth()["delayed"] == 1


# ----------------------------------------- queue mechanics -------------------------------------


def test_a_crashed_worker_loses_nothing(api: TestClient, owner_token: str) -> None:
    make_invitation(api, owner_token)
    raw = take()  # a worker took it...
    assert queue.depth() == {"ready": 0, "processing": 1, "delayed": 0, "dead": 0}
    assert queue.recover() == 1  # ...and died; the next start puts it back
    assert queue.depth()["ready"] == 1 and take() == raw


def test_dead_entries_hold_no_address_token_or_link(
    api: TestClient, owner_token: str, sender: FakeSender
) -> None:
    invitation_id, email = make_invitation(api, owner_token)
    raw = take()
    call(api, "POST", f"{PLATFORM_BASE}/{invitation_id}/revoke", owner_token)
    runner.process(raw)
    dumped = json.dumps(dead_entries())
    assert email not in dumped and "accept-invitation" not in dumped
    assert token_of(invitation_id) not in dumped


def test_enqueue_raises_a_clear_error_when_redis_is_down(
    api: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("AGNOHIRE_REDIS_URL", "redis://localhost:1/0")
    get_settings.cache_clear()
    get_redis.cache_clear()
    with pytest.raises(queue.QueueUnavailableError):
        queue.enqueue(
            JOB_NAME,
            invitation_job_payload(
                invitation_id=uuid.uuid4(),
                token_version=1,
                scope="workspace",
                organization_id=s.ORG_A,
                workspace_id=s.WS_A1,
                initiated_by=None,
            ),
        )


# --------------------------------------------- SMTP sender -------------------------------------


class FakeSmtp:
    instances: ClassVar[list["FakeSmtp"]] = []
    fail: ClassVar[Exception | None] = None

    def __init__(self, host: str, port: int, timeout: float) -> None:
        self.host, self.port, self.timeout = host, port, timeout
        self.calls: list[str] = []
        FakeSmtp.instances.append(self)

    def __enter__(self) -> "FakeSmtp":
        return self

    def __exit__(self, *args: object) -> None:
        return None

    def starttls(self, context: object) -> None:
        self.calls.append("starttls")

    def login(self, username: str, password: str) -> None:
        self.calls.append(f"login:{username}")

    def send_message(self, message: EmailMessage) -> None:
        if FakeSmtp.fail is not None:
            raise FakeSmtp.fail
        self.calls.append("send")


@pytest.fixture
def smtp(monkeypatch: pytest.MonkeyPatch) -> Iterator[type[FakeSmtp]]:
    FakeSmtp.instances, FakeSmtp.fail = [], None
    monkeypatch.setattr(smtplib, "SMTP", FakeSmtp)
    yield FakeSmtp


def message() -> EmailMessage:
    msg = EmailMessage()
    msg["To"] = "x@example.test"
    msg.set_content("hi")
    return msg


def test_the_smtp_sender_talks_to_the_configured_host(
    smtp: type[FakeSmtp], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("AGNOHIRE_SMTP_HOST", "mail.example.test")
    monkeypatch.setenv("AGNOHIRE_SMTP_PORT", "2525")
    monkeypatch.setenv("AGNOHIRE_SMTP_USERNAME", "robot")
    monkeypatch.setenv("AGNOHIRE_SMTP_PASSWORD", "hunter2-not-real")
    monkeypatch.setenv("AGNOHIRE_SMTP_STARTTLS", "true")
    get_settings.cache_clear()
    SmtpSender().send(message())
    [conn] = smtp.instances
    assert (conn.host, conn.port, conn.timeout) == ("mail.example.test", 2525, 10)
    assert conn.calls == ["starttls", "login:robot", "send"]


def test_the_smtp_sender_needs_a_host_and_reports_only_the_error_type(
    smtp: type[FakeSmtp], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("AGNOHIRE_SMTP_HOST", raising=False)
    get_settings.cache_clear()
    with pytest.raises(MailNotConfiguredError):
        SmtpSender()
    monkeypatch.setenv("AGNOHIRE_SMTP_HOST", "mail.example.test")
    get_settings.cache_clear()
    smtp.fail = smtplib.SMTPRecipientsRefused({"someone@example.test": (550, b"no such user")})
    with pytest.raises(MailDeliveryError) as info:
        SmtpSender().send(message())
    assert str(info.value) == "SMTPRecipientsRefused" and "someone" not in str(info.value)
    smtp.fail = OSError("connection refused to 10.0.0.1")
    with pytest.raises(MailDeliveryError) as info:
        SmtpSender().send(message())
    assert str(info.value) == "OSError"


# ------------------------------------ waiting on an idle queue ---------------------------------


def test_waiting_on_an_empty_queue_returns_nothing_instead_of_failing(api: TestClient) -> None:
    """The worker spends most of its life here. The wait must outlast the shared client's short
    socket timeout (the original bug: both were 2 seconds, so an idle queue raised a timeout)."""
    wait = int(get_settings().health_check_timeout_seconds)  # exactly the shared timeout
    started = time.monotonic()
    assert queue.fetch(timeout_seconds=wait) is None
    assert time.monotonic() - started >= wait - 0.2


def test_a_job_enqueued_while_waiting_is_picked_up(api: TestClient) -> None:
    import threading

    threading.Timer(0.5, lambda: queue.enqueue(JOB_NAME, payload_for(str(uuid.uuid4())))).start()
    raw = queue.fetch(timeout_seconds=5)
    assert raw is not None and json.loads(raw)["job"] == JOB_NAME

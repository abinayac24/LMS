"""Notification Management: email delivery settings (ADR-0041).

The table is a singleton shared by the whole suite, so every test starts and ends with it empty.
"""

import json
import os
import smtplib
import types
from collections.abc import Iterator
from email.message import EmailMessage
from typing import Any, ClassVar

import psycopg
import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.core.secret_box import decrypt_secret
from app.mail.config import portal_smtp_config, resolve_smtp_config
from app.mail.sender import MailNotConfiguredError
from app.mail.targets import target_problem
from app.platform_admin import email_settings as service
from tests.auth.helpers import error_shape, new_request_id
from tests.platform_admin.conftest import RoleFactory
from tests.platform_admin.helpers import (
    PERMISSION_DENIED,
    audit_rows,
    call,
    data_of,
    owner,
    with_permissions,
)

PATH = "/api/v1/platform/notification-settings/email"
TEST_PATH = f"{PATH}/test"
NOT_AUTHENTICATED = (401, "NOT_AUTHENTICATED", "Authentication required")
LIMITED = (429, "RATE_LIMITED", "Too many requests. Try again later.")
PASSWORD = "hunter2-not-real"
VIEW_KEYS = {
    "source",
    "host",
    "port",
    "security",
    "username",
    "password_set",
    "mail_from",
    "version",
    "updated_at",
    "encryption_available",
}


def body(**changes: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "host": "smtp.example.test",
        "port": 587,
        "security": "starttls",
        "username": "robot",
        "password": PASSWORD,
        "mail_from": "lms@example.test",
        "version": None,
    }
    return {**base, **changes}


@pytest.fixture(autouse=True)
def empty_settings(db_admin: "psycopg.Connection[Any]") -> Iterator[None]:
    db_admin.execute("DELETE FROM email_settings")
    yield
    db_admin.execute("DELETE FROM email_settings")


@pytest.fixture
def clean_env(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """No SMTP in the environment, and the settings cache rebuilt around each change.

    Not `monkeypatch.undo()`: that would also undo the `api` fixture's own environment.
    """
    names = [
        f"AGNOHIRE_SMTP_{name}" for name in ("HOST", "PORT", "USERNAME", "PASSWORD", "STARTTLS")
    ]
    for name in names:
        monkeypatch.delenv(name, raising=False)
    get_settings.cache_clear()
    yield
    for name in names:
        os.environ.pop(name, None)
    get_settings.cache_clear()


def use_env(monkeypatch: pytest.MonkeyPatch, **values: str) -> None:
    for name, value in values.items():
        monkeypatch.setenv(f"AGNOHIRE_SMTP_{name.upper()}", value)
    get_settings.cache_clear()


class FakeSmtp:
    instances: ClassVar[list["FakeSmtp"]] = []
    fail: ClassVar[Exception | None] = None

    def __init__(self, host: str, port: int, timeout: float, **extra: Any) -> None:
        self.host, self.port = host, port
        self.calls: list[str] = []
        self.sent: EmailMessage | None = None
        FakeSmtp.instances.append(self)

    def __enter__(self) -> "FakeSmtp":
        return self

    def __exit__(self, *args: object) -> None:
        return None

    def starttls(self, context: object) -> None:
        self.calls.append("starttls")

    def login(self, username: str, password: str) -> None:
        self.calls.append(f"login:{username}:{password}")

    def send_message(self, message: EmailMessage) -> None:
        if FakeSmtp.fail is not None:
            raise FakeSmtp.fail
        self.sent = message
        self.calls.append("send")


@pytest.fixture
def smtp(monkeypatch: pytest.MonkeyPatch) -> Iterator[type[FakeSmtp]]:
    FakeSmtp.instances, FakeSmtp.fail = [], None
    monkeypatch.setattr(smtplib, "SMTP", FakeSmtp)
    monkeypatch.setattr(smtplib, "SMTP_SSL", FakeSmtp)
    yield FakeSmtp


def stored(db_admin: "psycopg.Connection[Any]") -> dict[str, Any]:
    cursor = db_admin.execute(
        "SELECT host, port, security, username, password_encrypted, mail_from, version,"
        " created_by, updated_by FROM email_settings"
    )
    row = cursor.fetchone()
    assert row is not None
    names = [column.name for column in cursor.description or []]
    return dict(zip(names, row, strict=True))


# ------------------------------------------ who may call --------------------------------------


@pytest.mark.parametrize(
    ("method", "path"),
    [("GET", PATH), ("PUT", PATH), ("DELETE", PATH), ("POST", TEST_PATH)],
)
def test_every_route_needs_authentication(api: TestClient, method: str, path: str) -> None:
    assert error_shape(call(api, method, path, None, json=body())) == NOT_AUTHENTICATED


def test_viewing_needs_view_settings_and_changing_needs_update_settings(
    api: TestClient,
    db_admin: "psycopg.Connection[Any]",
    password_hash: str,
    make_role: RoleFactory,
    clean_env: None,
) -> None:
    nobody = with_permissions(api, db_admin, password_hash, make_role, "user.view_all")
    viewer = with_permissions(api, db_admin, password_hash, make_role, "notification.view_settings")
    editor = with_permissions(
        api, db_admin, password_hash, make_role, "notification.update_settings"
    )
    assert error_shape(call(api, "GET", PATH, nobody.token)) == PERMISSION_DENIED
    assert call(api, "GET", PATH, viewer.token).status_code == 200
    assert error_shape(call(api, "GET", PATH, editor.token)) == PERMISSION_DENIED  # needs view

    for method, path in (("PUT", PATH), ("DELETE", PATH), ("POST", TEST_PATH)):
        for denied in (nobody, viewer):
            sent = call(api, method, path, denied.token, json=body())
            assert error_shape(sent) == PERMISSION_DENIED, (method, path)
    assert call(api, "PUT", PATH, editor.token, json=body()).status_code == 200


def test_a_token_with_no_role_is_denied(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    from tests.auth.test_platform_actor import make_platform_user, platform_token

    email, _ = make_platform_user(db_admin, password_hash)
    token = platform_token(api, email)
    assert call(api, "GET", PATH, token).status_code == 403


def test_only_the_owner_role_holds_these_permissions_by_default(
    db_admin: "psycopg.Connection[Any]",
) -> None:
    rows = db_admin.execute(
        "SELECT r.code, p.code FROM role_permissions rp"
        " JOIN roles r ON r.id = rp.role_id JOIN permissions p ON p.id = rp.permission_id"
        " WHERE p.code LIKE 'notification.%' AND r.is_system"
    ).fetchall()
    assert {r[0] for r in rows} == {"platform_owner"}
    assert {r[1] for r in rows} == {"notification.view_settings", "notification.update_settings"}


# --------------------------------------------- reading ----------------------------------------


def test_nothing_configured_reads_as_source_none(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str, clean_env: None
) -> None:
    boss = owner(api, db_admin, password_hash)
    view = data_of(call(api, "GET", PATH, boss.token))
    assert set(view) == VIEW_KEYS
    assert view["source"] == "none" and view["host"] is None and view["password_set"] is False
    assert view["encryption_available"] is True


def test_the_environment_shows_as_the_fallback_without_its_password(
    api: TestClient,
    db_admin: "psycopg.Connection[Any]",
    password_hash: str,
    monkeypatch: pytest.MonkeyPatch,
    clean_env: None,
) -> None:
    use_env(
        monkeypatch, host="env.example.test", port="2525", username="envuser", password=PASSWORD
    )
    boss = owner(api, db_admin, password_hash)
    response = call(api, "GET", PATH, boss.token)
    view = data_of(response)
    assert view["source"] == "environment" and view["host"] == "env.example.test"
    assert view["port"] == 2525 and view["password_set"] is True and view["version"] is None
    assert PASSWORD not in response.text


# ---------------------------------------------- saving ----------------------------------------


def test_the_first_save_encrypts_the_password_and_never_returns_it(
    api: TestClient,
    db_admin: "psycopg.Connection[Any]",
    password_hash: str,
    clean_env: None,
) -> None:
    boss = owner(api, db_admin, password_hash)
    response = call(api, "PUT", PATH, boss.token, json=body())
    assert response.status_code == 200 and PASSWORD not in response.text
    view = data_of(response)
    assert set(view) == VIEW_KEYS
    assert (view["source"], view["host"], view["port"], view["security"]) == (
        "portal",
        "smtp.example.test",
        587,
        "starttls",
    )
    assert view["username"] == "robot" and view["password_set"] is True and view["version"] == 1
    assert PASSWORD not in call(api, "GET", PATH, boss.token).text

    row = stored(db_admin)
    assert row["password_encrypted"] != PASSWORD and PASSWORD not in row["password_encrypted"]
    assert decrypt_secret(row["password_encrypted"]) == PASSWORD
    assert row["created_by"] == boss.user_id and row["updated_by"] == boss.user_id


def test_host_is_lower_cased_and_trimmed(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str, clean_env: None
) -> None:
    boss = owner(api, db_admin, password_hash)
    sent = call(api, "PUT", PATH, boss.token, json=body(host="  SMTP.Example.Test "))
    assert data_of(sent)["host"] == "smtp.example.test"


def test_update_keeps_the_password_when_none_is_sent_and_replaces_it_when_one_is(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str, clean_env: None
) -> None:
    boss = owner(api, db_admin, password_hash)
    call(api, "PUT", PATH, boss.token, json=body())
    kept = call(
        api,
        "PUT",
        PATH,
        boss.token,
        json=body(password=None, version=1, mail_from="other@example.test"),
    )
    assert data_of(kept)["version"] == 2 and data_of(kept)["mail_from"] == "other@example.test"
    assert decrypt_secret(stored(db_admin)["password_encrypted"]) == PASSWORD

    call(api, "PUT", PATH, boss.token, json=body(password="a-new-one", version=2))
    assert decrypt_secret(stored(db_admin)["password_encrypted"]) == "a-new-one"


def test_removing_the_username_removes_the_login_and_the_stored_password(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str, clean_env: None
) -> None:
    boss = owner(api, db_admin, password_hash)
    call(api, "PUT", PATH, boss.token, json=body())
    sent = call(api, "PUT", PATH, boss.token, json=body(username=None, password=None, version=1))
    view = data_of(sent)
    assert view["username"] is None and view["password_set"] is False
    row = stored(db_admin)
    assert row["username"] is None and row["password_encrypted"] is None


def test_a_username_needs_a_password_on_first_save_and_after_removal(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str, clean_env: None
) -> None:
    boss = owner(api, db_admin, password_hash)
    first = call(api, "PUT", PATH, boss.token, json=body(password=None))
    assert first.status_code == 422 and first.json()["error"]["code"] == "VALIDATION_ERROR"
    assert first.json()["error"]["details"][0]["field"] == "password"
    call(api, "PUT", PATH, boss.token, json=body(username=None, password=None))
    again = call(api, "PUT", PATH, boss.token, json=body(password=None, version=1))
    assert again.status_code == 422


def test_ssl_on_465_and_no_login_are_accepted(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str, clean_env: None
) -> None:
    boss = owner(api, db_admin, password_hash)
    sent = call(
        api,
        "PUT",
        PATH,
        boss.token,
        json=body(port=465, security="ssl", username=None, password=None),
    )
    assert data_of(sent)["security"] == "ssl" and data_of(sent)["port"] == 465


@pytest.mark.parametrize(
    ("changes", "field"),
    [
        ({"host": ""}, "host"),
        ({"host": "bad host"}, "host"),
        ({"host": "smtp.example.test:587"}, "host"),
        ({"host": "http://smtp.example.test"}, "host"),
        ({"host": "a" * 254}, "host"),
        ({"port": 0}, "port"),
        ({"port": 65536}, "port"),
        ({"port": 587.5}, "port"),
        ({"security": "tls"}, "security"),
        ({"mail_from": "not-an-address"}, "mail_from"),
        ({"mail_from": "two@@example.test"}, "mail_from"),
        ({"mail_from": "a b@example.test"}, "mail_from"),
        ({"username": ""}, "username"),
        ({"password": ""}, "password"),
        ({"version": 0}, "version"),
    ],
)
def test_invalid_input_is_a_422_and_never_echoes_the_password(
    api: TestClient,
    db_admin: "psycopg.Connection[Any]",
    password_hash: str,
    clean_env: None,
    changes: dict[str, Any],
    field: str,
) -> None:
    boss = owner(api, db_admin, password_hash)
    response = call(api, "PUT", PATH, boss.token, json=body(**changes))
    assert response.status_code == 422 and response.json()["error"]["code"] == "VALIDATION_ERROR"
    named = {str(d.get("field")).split(".")[0] for d in response.json()["error"]["details"]}
    assert field in named
    assert PASSWORD not in response.text
    assert db_admin.execute("SELECT count(*) FROM email_settings").fetchone() == (0,)


def test_unknown_and_missing_fields_are_refused(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str, clean_env: None
) -> None:
    boss = owner(api, db_admin, password_hash)
    extra = call(api, "PUT", PATH, boss.token, json=body(is_admin=True))
    assert extra.status_code == 422
    missing = body()
    del missing["host"]
    assert call(api, "PUT", PATH, boss.token, json=missing).status_code == 422


def test_a_stale_or_missing_version_is_a_conflict(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str, clean_env: None
) -> None:
    boss = owner(api, db_admin, password_hash)
    call(api, "PUT", PATH, boss.token, json=body())
    stale = call(api, "PUT", PATH, boss.token, json=body(version=99))
    assert stale.status_code == 409 and stale.json()["error"]["code"] == "VERSION_CONFLICT"
    none = call(api, "PUT", PATH, boss.token, json=body(version=None))
    assert none.status_code == 409 and none.json()["error"]["code"] == "VERSION_CONFLICT"
    assert data_of(call(api, "PUT", PATH, boss.token, json=body(version=1)))["version"] == 2
    old = call(api, "PUT", PATH, boss.token, json=body(version=1))
    assert old.status_code == 409


def test_a_version_for_settings_that_do_not_exist_is_a_conflict(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str, clean_env: None
) -> None:
    boss = owner(api, db_admin, password_hash)
    sent = call(api, "PUT", PATH, boss.token, json=body(version=1))
    assert sent.status_code == 409 and sent.json()["error"]["code"] == "VERSION_CONFLICT"


def test_without_an_encryption_key_a_password_cannot_be_saved_but_no_login_can(
    api: TestClient,
    db_admin: "psycopg.Connection[Any]",
    password_hash: str,
    monkeypatch: pytest.MonkeyPatch,
    clean_env: None,
) -> None:
    monkeypatch.setattr(service, "encryption_available", lambda: False)
    boss = owner(api, db_admin, password_hash)
    refused = call(api, "PUT", PATH, boss.token, json=body())
    assert refused.status_code == 409
    assert refused.json()["error"]["code"] == "ENCRYPTION_NOT_CONFIGURED"
    assert data_of(call(api, "GET", PATH, boss.token))["encryption_available"] is False
    fine = call(api, "PUT", PATH, boss.token, json=body(username=None, password=None))
    assert fine.status_code == 200


def test_production_limits_apply_to_what_an_administrator_can_save(
    api: TestClient,
    db_admin: "psycopg.Connection[Any]",
    password_hash: str,
    monkeypatch: pytest.MonkeyPatch,
    clean_env: None,
) -> None:
    production = types.SimpleNamespace(environment="production")
    monkeypatch.setattr(service, "get_settings", lambda: production)
    monkeypatch.setattr(
        service, "target_problem", lambda host, port: target_problem(host, port, "production")
    )
    boss = owner(api, db_admin, password_hash)
    for changes, field in (
        ({"port": 22}, "port"),
        ({"port": 1025}, "port"),
        ({"host": "127.0.0.1"}, "host"),
        ({"host": "169.254.169.254"}, "host"),
        ({"security": "none"}, "security"),  # a login over an unencrypted connection
    ):
        response = call(api, "PUT", PATH, boss.token, json=body(**changes))
        assert response.status_code == 422, changes
        assert field in {d["field"] for d in response.json()["error"]["details"]}
    assert db_admin.execute("SELECT count(*) FROM email_settings").fetchone() == (0,)
    ok = call(
        api, "PUT", PATH, boss.token, json=body(host="93.184.216.34", port=465, security="ssl")
    )
    assert ok.status_code == 200


# ---------------------------------------------- audit ------------------------------------------


def test_audit_records_what_happened_but_no_host_username_address_or_password(
    api: TestClient,
    db_admin: "psycopg.Connection[Any]",
    password_hash: str,
    smtp: type[FakeSmtp],
    clean_env: None,
) -> None:
    boss = owner(api, db_admin, password_hash)
    created, updated = new_request_id("es-create"), new_request_id("es-update")
    tested, reset = new_request_id("es-test"), new_request_id("es-reset")
    call(api, "PUT", PATH, boss.token, json=body(), request_id=created)
    call(api, "PUT", PATH, boss.token, json=body(version=1), request_id=updated)
    call(api, "POST", TEST_PATH, boss.token, request_id=tested)
    call(api, "DELETE", PATH, boss.token, request_id=reset)

    seen = {rid: audit_rows(db_admin, rid) for rid in (created, updated, tested, reset)}
    assert [(r["action"], r["after_values"]) for r in seen[created]] == [
        ("email_settings.updated", {"outcome": "created"})
    ]
    assert [(r["action"], r["after_values"]) for r in seen[updated]] == [
        ("email_settings.updated", {"outcome": "updated"})
    ]
    assert [(r["action"], r["after_values"]) for r in seen[tested]] == [
        ("email_settings.test_sent", {"outcome": "sent"})
    ]
    assert [r["action"] for r in seen[reset]] == ["email_settings.reset"]
    everything = json.dumps(seen, default=str)
    for secret in (PASSWORD, "smtp.example.test", "robot", "lms@example.test", boss.email):
        assert secret not in everything
    for rows in seen.values():
        assert all(r["actor_user_id"] == boss.user_id for r in rows)


def test_a_refused_change_leaves_no_audit_event(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str, clean_env: None
) -> None:
    boss = owner(api, db_admin, password_hash)
    rid = new_request_id("es-refused")
    call(api, "PUT", PATH, boss.token, json=body(port=0), request_id=rid)
    assert [r for r in audit_rows(db_admin, rid) if r["action"].startswith("email_settings")] == []


# ---------------------------------------------- reset ------------------------------------------


def test_reset_forgets_the_saved_settings_and_returns_to_the_environment(
    api: TestClient,
    db_admin: "psycopg.Connection[Any]",
    password_hash: str,
    monkeypatch: pytest.MonkeyPatch,
    clean_env: None,
) -> None:
    use_env(monkeypatch, host="env.example.test")
    boss = owner(api, db_admin, password_hash)
    call(api, "PUT", PATH, boss.token, json=body())
    view = data_of(call(api, "DELETE", PATH, boss.token))
    assert view["source"] == "environment" and view["host"] == "env.example.test"
    assert db_admin.execute("SELECT count(*) FROM email_settings").fetchone() == (0,)


def test_reset_with_nothing_saved_is_a_404(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str, clean_env: None
) -> None:
    boss = owner(api, db_admin, password_hash)
    gone = call(api, "DELETE", PATH, boss.token)
    assert gone.status_code == 404 and gone.json()["error"]["code"] == "EMAIL_SETTINGS_NOT_FOUND"


# ------------------------------------------ the test email ------------------------------------


def test_the_test_email_goes_only_to_the_signed_in_admin_with_the_saved_settings(
    api: TestClient,
    db_admin: "psycopg.Connection[Any]",
    password_hash: str,
    smtp: type[FakeSmtp],
    clean_env: None,
) -> None:
    boss = owner(api, db_admin, password_hash)
    call(api, "PUT", PATH, boss.token, json=body())
    # A recipient in the request is not even a field: it is ignored, never used.
    response = call(api, "POST", TEST_PATH, boss.token, json={"to": "victim@example.test"})
    assert data_of(response) == {"source": "portal"}
    [conn] = smtp.instances
    assert (conn.host, conn.port) == ("smtp.example.test", 587)
    assert conn.calls == ["starttls", f"login:robot:{PASSWORD}", "send"]
    assert conn.sent is not None
    assert conn.sent.get_all("To") == [boss.email]
    assert conn.sent.get_all("From") == ["lms@example.test"]
    assert PASSWORD not in response.text


def test_the_test_email_can_use_the_environment_settings(
    api: TestClient,
    db_admin: "psycopg.Connection[Any]",
    password_hash: str,
    smtp: type[FakeSmtp],
    monkeypatch: pytest.MonkeyPatch,
    clean_env: None,
) -> None:
    use_env(monkeypatch, host="env.example.test", port="1025")
    boss = owner(api, db_admin, password_hash)
    assert data_of(call(api, "POST", TEST_PATH, boss.token)) == {"source": "environment"}
    assert smtp.instances[0].host == "env.example.test"


def test_the_test_email_without_any_settings_is_a_409(
    api: TestClient,
    db_admin: "psycopg.Connection[Any]",
    password_hash: str,
    smtp: type[FakeSmtp],
    clean_env: None,
) -> None:
    boss = owner(api, db_admin, password_hash)
    refused = call(api, "POST", TEST_PATH, boss.token)
    assert refused.status_code == 409 and refused.json()["error"]["code"] == "EMAIL_NOT_CONFIGURED"
    assert smtp.instances == []


@pytest.mark.parametrize(
    ("failure", "reason"),
    [
        (smtplib.SMTPAuthenticationError(535, b"bad login robot hunter2"), "login_refused"),
        (smtplib.SMTPRecipientsRefused({"x": (550, b"no")}), "recipient_refused"),
        (ConnectionRefusedError("10.0.0.5:587 refused"), "connection_failed"),
        (TimeoutError("timed out talking to 10.0.0.5"), "connection_failed"),
    ],
)
def test_a_failed_test_email_reports_a_short_reason_and_nothing_else(
    api: TestClient,
    db_admin: "psycopg.Connection[Any]",
    password_hash: str,
    smtp: type[FakeSmtp],
    clean_env: None,
    failure: Exception,
    reason: str,
) -> None:
    boss = owner(api, db_admin, password_hash)
    call(api, "PUT", PATH, boss.token, json=body())
    smtp.fail = failure
    rid = new_request_id("es-fail")
    response = call(api, "POST", TEST_PATH, boss.token, request_id=rid)
    assert response.status_code == 502
    assert response.json()["error"]["code"] == "EMAIL_TEST_FAILED"
    assert response.json()["error"]["details"] == [{"reason": reason}]
    for leaked in (PASSWORD, "robot", "10.0.0.5", "smtp.example.test"):
        assert leaked not in response.text
    [row] = [r for r in audit_rows(db_admin, rid) if r["action"] == "email_settings.test_sent"]
    assert row["after_values"] == {"outcome": reason}


def test_the_test_button_is_rate_limited_per_admin(
    api: TestClient,
    db_admin: "psycopg.Connection[Any]",
    password_hash: str,
    smtp: type[FakeSmtp],
    clean_env: None,
) -> None:
    boss, other = owner(api, db_admin, password_hash), owner(api, db_admin, password_hash)
    call(api, "PUT", PATH, boss.token, json=body())
    limit = get_settings().rate_limit_email_test
    for _ in range(limit):
        assert call(api, "POST", TEST_PATH, boss.token).status_code == 200
    blocked = call(api, "POST", TEST_PATH, boss.token)
    assert error_shape(blocked) == LIMITED and "Retry-After" in blocked.headers
    assert len(smtp.instances) == limit  # the refused attempt never opened a connection
    assert call(api, "POST", TEST_PATH, other.token).status_code == 200  # per admin, not global


# ----------------------------- what the worker resolves for a job -----------------------------


def test_portal_settings_win_over_the_environment_and_changes_apply_to_the_next_job(
    api: TestClient,
    db_admin: "psycopg.Connection[Any]",
    password_hash: str,
    monkeypatch: pytest.MonkeyPatch,
    clean_env: None,
) -> None:
    use_env(monkeypatch, host="env.example.test", username="envuser", password="env-pass")
    assert resolve_smtp_config().source == "environment"
    boss = owner(api, db_admin, password_hash)
    call(api, "PUT", PATH, boss.token, json=body(port=465, security="ssl"))
    chosen = resolve_smtp_config()
    assert (chosen.source, chosen.host, chosen.port, chosen.security) == (
        "portal",
        "smtp.example.test",
        465,
        "ssl",
    )
    assert (chosen.username, chosen.password, chosen.mail_from) == (
        "robot",
        PASSWORD,
        "lms@example.test",
    )
    call(api, "DELETE", PATH, boss.token)
    assert resolve_smtp_config().source == "environment"


def test_with_nothing_anywhere_mail_is_not_configured(clean_env: None, api: TestClient) -> None:
    assert portal_smtp_config() is None
    with pytest.raises(MailNotConfiguredError):
        resolve_smtp_config()


def test_a_password_the_current_keys_cannot_read_stops_the_job_with_a_safe_error(
    api: TestClient,
    db_admin: "psycopg.Connection[Any]",
    password_hash: str,
    clean_env: None,
) -> None:
    boss = owner(api, db_admin, password_hash)
    call(api, "PUT", PATH, boss.token, json=body())
    db_admin.execute("UPDATE email_settings SET password_encrypted = 'corrupted-token'")
    with pytest.raises(MailNotConfiguredError) as info:
        resolve_smtp_config()
    assert str(info.value) == "portal_password_unreadable"
    assert PASSWORD not in str(info.value)


def test_a_saved_target_that_is_no_longer_allowed_is_refused_when_used(
    api: TestClient,
    db_admin: "psycopg.Connection[Any]",
    password_hash: str,
    monkeypatch: pytest.MonkeyPatch,
    clean_env: None,
) -> None:
    boss = owner(api, db_admin, password_hash)
    call(
        api,
        "PUT",
        PATH,
        boss.token,
        json=body(host="127.0.0.1", port=22, username=None, password=None),
    )
    from app.mail import config as mail_config

    monkeypatch.setattr(
        mail_config, "target_problem", lambda host, port: target_problem(host, port, "production")
    )
    with pytest.raises(MailNotConfiguredError) as info:
        resolve_smtp_config()
    assert str(info.value) == "portal_target_not_allowed"


# --------------------------------------- the table itself -------------------------------------


def test_only_the_platform_role_can_touch_the_table(db_admin: "psycopg.Connection[Any]") -> None:
    grants = {
        (role, privilege): db_admin.execute(
            "SELECT has_table_privilege(%s, 'email_settings', %s)", (role, privilege)
        ).fetchone()
        for role in ("agnohire_app", "agnohire_auth", "agnohire_platform")
        for privilege in ("SELECT", "INSERT", "UPDATE", "DELETE")
    }
    for (role, privilege), result in grants.items():
        assert result is not None
        assert result[0] is (role == "agnohire_platform"), (role, privilege)


def test_the_database_refuses_a_login_without_both_halves_and_a_second_row(
    db_admin: "psycopg.Connection[Any]",
) -> None:
    insert = (
        "INSERT INTO email_settings (host, port, security, mail_from{cols})"
        " VALUES ('h.example.test', 587, 'starttls', 'a@example.test'{vals})"
    )
    plain = insert.format(cols="", vals="")
    with pytest.raises(psycopg.errors.CheckViolation):  # a name without a password
        db_admin.execute(insert.format(cols=", username", vals=", 'only-a-name'"))
    with pytest.raises(psycopg.errors.CheckViolation):  # a password without a name
        db_admin.execute(insert.format(cols=", password_encrypted", vals=", 'only-a-secret'"))

    db_admin.execute(plain)
    for update in (
        "UPDATE email_settings SET port = 0",
        "UPDATE email_settings SET security = 'tls'",
        "UPDATE email_settings SET host = 'bad host'",
        "UPDATE email_settings SET mail_from = 'nope'",
    ):
        with pytest.raises(psycopg.errors.CheckViolation):
            db_admin.execute(update)
    with pytest.raises(psycopg.errors.UniqueViolation):  # a second row
        db_admin.execute(
            plain.replace("(host,", "(id, host,").replace("VALUES (", "VALUES (true, ")
        )
    with pytest.raises(psycopg.errors.CheckViolation):  # the key is fixed: no other id exists
        db_admin.execute(
            plain.replace("(host,", "(id, host,").replace("VALUES (", "VALUES (false, ")
        )

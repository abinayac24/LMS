"""Email delivery building blocks (ADR-0041): secret box, SMTP modes and target limits."""

import base64
import smtplib
import ssl
from collections.abc import Iterator
from email.message import EmailMessage
from typing import Any, ClassVar

import pytest

from app.core.config import Settings
from app.core.secret_box import (
    SecretDecryptError,
    SecretKeyMissingError,
    decrypt_secret,
    encrypt_secret,
    encryption_available,
    generate_key,
)
from app.mail.sender import MailDeliveryError, SmtpConfig, SmtpSender
from app.mail.targets import target_problem
from app.platform_admin.email_settings import delivery_category

KEY_A = base64.urlsafe_b64encode(b"unit-test-key-a-0123456789abcdef").decode("ascii")
KEY_B = base64.urlsafe_b64encode(b"unit-test-key-b-0123456789abcdef").decode("ascii")


def settings(**kwargs: Any) -> Settings:
    return Settings(_env_file=None, **kwargs)


# ------------------------------------------- secret box ----------------------------------------


def test_a_secret_round_trips_and_is_not_stored_in_clear() -> None:
    cfg = settings(settings_encryption_key=KEY_A)
    token = encrypt_secret("p@ss w0rd", cfg)
    assert "p@ss" not in token and token != encrypt_secret("p@ss w0rd", cfg)  # random IV
    assert decrypt_secret(token, cfg) == "p@ss w0rd"


def test_no_key_means_nothing_can_be_stored_or_read() -> None:
    cfg = settings(settings_encryption_key=None)
    assert encryption_available(cfg) is False
    with pytest.raises(SecretKeyMissingError):
        encrypt_secret("x", cfg)
    with pytest.raises(SecretKeyMissingError):
        decrypt_secret("x", cfg)


def test_a_malformed_key_is_refused_without_echoing_it() -> None:
    cfg = settings(settings_encryption_key="not-a-fernet-key-but-secret")
    assert encryption_available(cfg) is False
    with pytest.raises(SecretKeyMissingError) as info:
        encrypt_secret("x", cfg)
    assert "not-a-fernet-key" not in str(info.value)


def test_rotation_new_key_first_old_key_still_reads() -> None:
    old = encrypt_secret("hello", settings(settings_encryption_key=KEY_A))
    rotated = settings(settings_encryption_key=f"{KEY_B},{KEY_A}")
    assert decrypt_secret(old, rotated) == "hello"
    fresh = encrypt_secret("hello", rotated)
    assert decrypt_secret(fresh, settings(settings_encryption_key=KEY_B)) == "hello"
    with pytest.raises(SecretDecryptError):  # the old key alone cannot read what the new one wrote
        decrypt_secret(fresh, settings(settings_encryption_key=KEY_A))


def test_a_removed_key_a_tampered_token_and_garbage_all_fail_the_same_safe_way() -> None:
    token = encrypt_secret("hello", settings(settings_encryption_key=KEY_A))
    for cfg, value in (
        (settings(settings_encryption_key=KEY_B), token),
        (settings(settings_encryption_key=KEY_A), token[:-4] + "AAAA"),
        (settings(settings_encryption_key=KEY_A), "garbage"),
        (settings(settings_encryption_key=KEY_A), "é"),
    ):
        with pytest.raises(SecretDecryptError) as info:
            decrypt_secret(value, cfg)
        assert "hello" not in str(info.value)


def test_a_generated_key_is_valid() -> None:
    cfg = settings(settings_encryption_key=generate_key())
    assert decrypt_secret(encrypt_secret("x", cfg), cfg) == "x"


def test_a_blank_key_in_the_environment_counts_as_unset() -> None:
    assert encryption_available(settings(settings_encryption_key="  ")) is False


# --------------------------------------------- sender ------------------------------------------


class FakeSmtp:
    instances: ClassVar[list["FakeSmtp"]] = []
    fail: ClassVar[Exception | None] = None
    kind = "plain"

    def __init__(self, host: str, port: int, timeout: float, **extra: Any) -> None:
        self.host, self.port, self.timeout, self.extra = host, port, timeout, extra
        self.calls: list[str] = []
        self.sent: EmailMessage | None = None
        FakeSmtp.instances.append(self)

    def __enter__(self) -> "FakeSmtp":
        return self

    def __exit__(self, *args: object) -> None:
        return None

    def starttls(self, context: object) -> None:
        assert isinstance(context, ssl.SSLContext) and context.verify_mode == ssl.CERT_REQUIRED
        self.calls.append("starttls")

    def login(self, username: str, password: str) -> None:
        self.calls.append(f"login:{username}")

    def send_message(self, message: EmailMessage) -> None:
        if FakeSmtp.fail is not None:
            raise FakeSmtp.fail
        self.sent = message
        self.calls.append("send")


class FakeSmtpSsl(FakeSmtp):
    kind = "ssl"


@pytest.fixture
def smtp(monkeypatch: pytest.MonkeyPatch) -> Iterator[type[FakeSmtp]]:
    FakeSmtp.instances, FakeSmtp.fail = [], None
    monkeypatch.setattr(smtplib, "SMTP", FakeSmtp)
    monkeypatch.setattr(smtplib, "SMTP_SSL", FakeSmtpSsl)
    yield FakeSmtp


def config(**kwargs: Any) -> SmtpConfig:
    base: dict[str, Any] = {
        "host": "smtp.example.test",
        "port": 587,
        "security": "starttls",
        "mail_from": "lms@example.test",
        "username": "robot",
        "password": "hunter2-not-real",
    }
    return SmtpConfig(**{**base, **kwargs})


def letter() -> EmailMessage:
    msg = EmailMessage()
    msg["From"] = "someone-else@example.test"
    msg["To"] = "x@example.test"
    msg.set_content("hi")
    return msg


def test_starttls_upgrades_before_it_logs_in(smtp: type[FakeSmtp]) -> None:
    SmtpSender(config()).send(letter())
    [conn] = smtp.instances
    assert conn.kind == "plain" and (conn.host, conn.port) == ("smtp.example.test", 587)
    assert conn.calls == ["starttls", "login:robot", "send"]


def test_ssl_connects_encrypted_from_the_start_and_never_issues_starttls(
    smtp: type[FakeSmtp],
) -> None:
    SmtpSender(config(port=465, security="ssl")).send(letter())
    [conn] = smtp.instances
    assert conn.kind == "ssl" and conn.port == 465
    assert isinstance(conn.extra["context"], ssl.SSLContext)
    assert conn.calls == ["login:robot", "send"]


def test_none_with_no_login_sends_in_the_clear_without_logging_in(smtp: type[FakeSmtp]) -> None:
    SmtpSender(config(security="none", username=None, password=None, port=1025)).send(letter())
    [conn] = smtp.instances
    assert conn.calls == ["send"]


def test_the_configured_sender_address_replaces_the_from_header(smtp: type[FakeSmtp]) -> None:
    SmtpSender(config()).send(letter())
    [conn] = smtp.instances
    assert conn.sent is not None
    assert conn.sent.get_all("From") == ["lms@example.test"]


def test_a_failure_reports_only_the_exception_type(smtp: type[FakeSmtp]) -> None:
    smtp.fail = smtplib.SMTPAuthenticationError(535, b"bad credentials for robot hunter2")
    with pytest.raises(MailDeliveryError) as info:
        SmtpSender(config()).send(letter())
    assert str(info.value) == "SMTPAuthenticationError"
    assert "hunter2" not in str(info.value) and "robot" not in str(info.value)


def test_the_password_never_shows_in_a_repr() -> None:
    assert "hunter2" not in repr(config())


@pytest.mark.parametrize(
    ("error_type", "category"),
    [
        ("SMTPAuthenticationError", "login_refused"),
        ("SSLCertVerificationError", "tls_failed"),
        ("gaierror", "host_not_found"),
        ("ConnectionRefusedError", "connection_failed"),
        ("SMTPRecipientsRefused", "recipient_refused"),
        ("SomethingUnexpected", "delivery_failed"),
    ],
)
def test_failures_map_to_short_safe_categories(error_type: str, category: str) -> None:
    assert delivery_category(error_type) == category


# ------------------------------------------- target limits -------------------------------------


def test_local_and_test_environments_allow_anything() -> None:
    assert target_problem("127.0.0.1", 1025, "local") is None
    assert target_problem("localhost", 22, "test") is None


@pytest.mark.parametrize("port", [25, 465, 587, 2525])
def test_the_standard_submission_ports_are_allowed_in_production(port: int) -> None:
    assert target_problem("93.184.216.34", port, "production") is None


@pytest.mark.parametrize("port", [22, 80, 443, 1025, 5432, 6379, 8000])
def test_other_ports_are_refused_in_production(port: int) -> None:
    assert target_problem("93.184.216.34", port, "production") == "port_not_allowed"


@pytest.mark.parametrize(
    "host",
    ["127.0.0.1", "::1", "169.254.169.254", "0.0.0.0", "224.0.0.1", "fe80::1"],  # noqa: S104
)
def test_loopback_link_local_and_unspecified_addresses_are_refused_in_production(
    host: str,
) -> None:
    assert target_problem(host, 587, "production") == "address_not_allowed"


def test_a_private_address_is_allowed_because_an_internal_relay_is_normal() -> None:
    assert target_problem("10.1.2.3", 587, "production") is None
    assert target_problem("192.168.1.10", 25, "production") is None


def test_a_name_that_resolves_to_loopback_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    import socket

    def fake_getaddrinfo(host: str, *args: Any, **kwargs: Any) -> list[Any]:
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("127.0.0.1", 0))]

    monkeypatch.setattr(socket, "getaddrinfo", fake_getaddrinfo)
    assert target_problem("evil.example.test", 587, "production") == "address_not_allowed"


def test_an_unresolvable_name_is_left_to_the_connection_to_report(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import socket

    def failing(host: str, *args: Any, **kwargs: Any) -> list[Any]:
        raise socket.gaierror("no such host")

    monkeypatch.setattr(socket, "getaddrinfo", failing)
    assert target_problem("nowhere.example.test", 587, "production") is None

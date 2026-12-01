"""Per-institution SMTP settings: stored encrypted, never returned, used for credential emails."""

from collections.abc import Callable
from typing import Any

import pytest
from app.modules.notifications.email import OutgoingEmail
from app.modules.notifications.smtp_config import SmtpConfig
from httpx import AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tests.integration.conftest import TenantData, access_token
from tests.integration.test_institution_people import Client, admin_of

pytestmark = pytest.mark.integration

SECRET = "smtp-Secret-Passw0rd"
BODY: dict[str, Any] = {
    "enabled": True,
    "host": "smtp.school.example",
    "port": 587,
    "security": "starttls",
    "username": "mailer@school.example",
    "password": SECRET,
    "fromAddress": "no-reply@school.example",
    "fromName": "Springfield University",
    "signInUrl": "https://{slug}.school.example/login",
}


def _capture(monkeypatch: pytest.MonkeyPatch, error: str | None = None) -> list[Any]:
    calls: list[Any] = []

    async def fake(
        config: SmtpConfig | None, mails: list[OutgoingEmail], *, enforce_public: bool = False
    ) -> list[str | None]:
        calls.append((config, mails))
        return [error] * len(mails)

    monkeypatch.setattr("app.modules.people.access.send_emails", _bool_wrapper(fake))
    monkeypatch.setattr("app.modules.notifications.router.send_emails_detailed", fake)
    return calls


def _bool_wrapper(fake: Any) -> Any:
    async def send(config: Any, mails: Any, *, enforce_public: bool = False) -> list[bool]:
        return [e is None for e in await fake(config, mails, enforce_public=enforce_public)]

    return send


async def test_settings_roundtrip_hides_and_encrypts_the_password(
    api: AsyncClient,
    make_tenant: Callable[..., Any],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)

    initial = await admin.ok("GET", "/institution/email-settings")
    assert initial["enabled"] is False and initial["passwordSet"] is False

    saved = await admin.ok("PUT", "/institution/email-settings", BODY)
    assert saved["passwordSet"] is True and saved["activeSource"] == "institution"
    assert SECRET not in str(saved) and "password" not in {k.lower() for k in saved}

    # at rest the password is ciphertext
    async with owner_sessions() as session:
        raw = (
            await session.execute(
                text("SELECT settings::text FROM tenants WHERE id = :id"), {"id": t.id}
            )
        ).scalar_one()
    assert SECRET not in raw and "passwordEnc" in raw

    # omitting the password keeps it; clearing it removes it
    kept = await admin.ok("PUT", "/institution/email-settings", {**BODY, "password": None})
    assert kept["passwordSet"] is True
    cleared = await admin.call(
        "PUT",
        "/institution/email-settings",
        {**BODY, "password": None, "clearPassword": True},
    )
    assert cleared.status_code == 400  # username set but no password: rejected, nothing changed
    assert (await admin.ok("GET", "/institution/email-settings"))["passwordSet"] is True


async def test_validation_and_permission(api: AsyncClient, make_tenant: Callable[..., Any]) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    for patch, field in (
        ({"host": None}, "host"),
        ({"fromAddress": "not-an-email"}, "fromAddress"),
        ({"signInUrl": "ftp://x"}, "signInUrl"),
        ({"port": 70000}, "port"),
    ):
        r = await admin.call("PUT", "/institution/email-settings", {**BODY, **patch})
        assert r.status_code == 400, (field, r.text)
        assert r.json()["error"]["details"][0]["field"] == field
    extra = await admin.call("PUT", "/institution/email-settings", {**BODY, "tenantId": "x"})
    assert extra.status_code == 400

    # faculty/students have no access to SMTP settings
    for role in ("faculty", "student"):
        other = Client(api, t, await access_token(api, t, role))
        assert (await other.call("GET", "/institution/email-settings")).status_code == 403
        assert (await other.call("PUT", "/institution/email-settings", BODY)).status_code == 403
        assert (await other.call("POST", "/institution/email-settings/test")).status_code == 403


async def test_institutions_are_isolated_and_credentials_use_own_smtp(
    api: AsyncClient, make_tenant: Callable[..., Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    calls = _capture(monkeypatch)
    t1: TenantData = await make_tenant()
    t2: TenantData = await make_tenant()
    a1, a2 = await admin_of(api, t1), await admin_of(api, t2)
    await a1.ok("PUT", "/institution/email-settings", BODY)

    assert (await a2.ok("GET", "/institution/email-settings"))["host"] is None

    created = await a1.ok(
        "POST", "/users", {"email": "own.smtp@x.test", "fullName": "Own Smtp"}, status=201
    )
    assert created["emailSent"] is True
    config, mails = calls[-1]
    assert config.host == "smtp.school.example" and config.password == SECRET
    assert config.from_address == "no-reply@school.example"
    assert f"https://{t1.slug}.school.example/login" in mails[0].text  # {slug} expanded

    calls.clear()
    await a2.ok("POST", "/users", {"email": "other@x.test", "fullName": "Other One"}, status=201)
    config2, _ = calls[-1]
    assert config2 is None or config2.host != "smtp.school.example"  # institution 2 unaffected


async def test_send_test_email_reports_success_and_failure(
    api: AsyncClient, make_tenant: Callable[..., Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)

    unconfigured = await admin.call("POST", "/institution/email-settings/test")
    # no institution settings and no platform default in the test environment
    assert unconfigured.status_code in (200, 422)

    await admin.ok("PUT", "/institution/email-settings", BODY)
    calls = _capture(monkeypatch)
    good = await admin.ok("POST", "/institution/email-settings/test")
    assert good["sent"] is True and good["to"] == f"admin@{t.slug}.test"
    assert calls[-1][1][0].to == good["to"]

    _capture(monkeypatch, error="SMTPAuthenticationError: (535, b'bad credentials')")
    bad = await admin.ok("POST", "/institution/email-settings/test")
    assert bad["sent"] is False and "SMTPAuthenticationError" in bad["error"]
    assert SECRET not in str(bad)

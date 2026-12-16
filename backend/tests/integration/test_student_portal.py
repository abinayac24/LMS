"""Student Portal separation and automatic student credentials.

Covers: generated password delivered by the worker (never returned, wiped after sending), the
first-login password change enforced by the API, portal-specific sign-in and refresh cookie,
resend, failed delivery and retry for bulk imports.
(Written together with the feature; run it with the rest of the integration suite.)
"""

from collections.abc import Callable
from typing import Any

import pytest
from app.db.tenant_context import bind_tenant
from httpx import AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tests.integration.conftest import DEMO_PASSWORD, TenantData, login
from tests.integration.invitation_helpers import drain_invitations, temporary_password
from tests.integration.test_institution_people import Client, admin_of, build_hierarchy

pytestmark = pytest.mark.integration

NEW_PASSWORD = "Chosen-By-Student9"


async def _signin(api: AsyncClient, t: TenantData, email: str, password: str, portal: str | None):
    headers = {**t.headers, **({"X-Portal": portal} if portal else {})}
    return await api.post(
        "/api/v1/auth/login", headers=headers, json={"email": email, "password": password}
    )


async def _create_student(
    admin: Client, h: dict[str, Any], email: str, number: str
) -> dict[str, Any]:
    return await admin.ok(
        "POST",
        "/students",
        {
            "email": email,
            "fullName": "Portal Student",
            "enrollmentNo": number,
            "enrollment": {
                "programId": h["program"],
                "batchId": h["batch"],
                "sectionId": h["a"],
                "academicYearId": h["year"],
            },
        },
        status=201,
    )


async def test_generated_password_is_emailed_by_the_worker_and_change_is_enforced(
    api: AsyncClient,
    make_tenant: Callable[..., Any],
    app_sessions: async_sessionmaker[AsyncSession],
    owner_sessions: async_sessionmaker[AsyncSession],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    h = await build_hierarchy(admin)

    created = await _create_student(admin, h, "portal.one@x.test", "PS-1")
    assert created["invitationStatus"] == "queued"
    assert "temporaryPassword" not in created and "password" not in str(created).lower()

    sent = await drain_invitations(app_sessions, t.id, monkeypatch)
    assert [m.to for m in sent] == ["portal.one@x.test"]
    mail = sent[0]
    assert mail.subject == "Welcome to AgnoHire LMS – Your Student Login Details"
    assert "Username:" in mail.text and "portal.one@x.test" in mail.text
    assert "localhost:5174/login/" in mail.text  # STUDENT_LOGIN_URL_TEMPLATE, not the admin address
    password = temporary_password(mail)

    # the plaintext does not stay in the database once the mail was accepted
    async with owner_sessions() as o:
        await bind_tenant(o, t.id)
        row = (
            await o.execute(
                text("SELECT status, secret_enc FROM credential_deliveries WHERE email = :e"),
                {"e": "portal.one@x.test"},
            )
        ).one()
    assert row.status == "sent" and row.secret_enc is None

    # sign-in on the Student Portal sets the student refresh cookie (and only that one)
    ok = await _signin(api, t, "portal.one@x.test", password, "student")
    assert ok.status_code == 200 and ok.json()["data"]["mustChangePassword"] is True
    cookies = ok.headers.get_list("set-cookie")
    assert any(c.startswith("lms_refresh_student=") for c in cookies)
    assert not any(c.startswith("lms_refresh=") for c in cookies)

    # the API (not only the UI) blocks everything but /auth/me and /auth/change-password
    student = Client(api, t, ok.json()["data"]["accessToken"])
    blocked = await student.call("GET", "/me/student")
    assert (
        blocked.status_code == 403 and blocked.json()["error"]["code"] == "PASSWORD_CHANGE_REQUIRED"
    )
    await student.ok(
        "POST",
        "/auth/change-password",
        {"currentPassword": password, "newPassword": NEW_PASSWORD},
        status=204,
    )
    assert (await student.call("GET", "/me/student")).status_code == 200
    again = await _signin(api, t, "portal.one@x.test", NEW_PASSWORD, "student")
    assert again.json()["data"]["mustChangePassword"] is False


async def test_accounts_must_use_their_own_portal(
    api: AsyncClient,
    make_tenant: Callable[..., Any],
) -> None:
    t: TenantData = await make_tenant()
    # right password, wrong portal: staff/admin accounts are refused on the Student Portal ...
    refused = await _signin(api, t, t.email("admin"), DEMO_PASSWORD, "student")
    assert refused.status_code == 403 and refused.json()["error"]["code"] == "WRONG_PORTAL"
    # ... and student accounts on the Admin Portal
    wrong = await _signin(api, t, t.email("student"), DEMO_PASSWORD, "admin")
    assert wrong.status_code == 403 and wrong.json()["error"]["code"] == "WRONG_PORTAL"
    # each account works on its own portal; no header = not portal-restricted (API clients)
    assert (await _signin(api, t, t.email("student"), DEMO_PASSWORD, "student")).status_code == 200
    assert (await _signin(api, t, t.email("admin"), DEMO_PASSWORD, "admin")).status_code == 200
    assert (await login(api, t, "student")).status_code == 200
    # a wrong password never reveals the portal rule
    assert (await _signin(api, t, t.email("admin"), "nope-nope-1", "student")).status_code == 401


async def test_resend_replaces_the_password_and_is_refused_after_activation(
    api: AsyncClient,
    make_tenant: Callable[..., Any],
    app_sessions: async_sessionmaker[AsyncSession],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    h = await build_hierarchy(admin)
    created = await _create_student(admin, h, "resend@x.test", "PS-2")
    first = temporary_password((await drain_invitations(app_sessions, t.id, monkeypatch))[0])

    resent = await admin.ok("POST", f"/students/{created['id']}/resend-invitation", status=202)
    assert resent == {"invitationStatus": "queued"}
    second_mail = await drain_invitations(app_sessions, t.id, monkeypatch)
    assert len(second_mail) == 1
    second = temporary_password(second_mail[0])
    assert second != first
    assert (await _signin(api, t, "resend@x.test", first, "student")).status_code == 401
    ok = await _signin(api, t, "resend@x.test", second, "student")
    assert ok.status_code == 200

    student = Client(api, t, ok.json()["data"]["accessToken"])
    await student.ok(
        "POST",
        "/auth/change-password",
        {"currentPassword": second, "newPassword": NEW_PASSWORD},
        status=204,
    )
    late = await admin.call("POST", f"/students/{created['id']}/resend-invitation")
    assert late.status_code == 422 and late.json()["error"]["code"] == "ALREADY_ACTIVATED"


async def test_failed_import_invitations_are_reported_and_can_be_retried(
    api: AsyncClient,
    make_tenant: Callable[..., Any],
    app_sessions: async_sessionmaker[AsyncSession],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    await build_hierarchy(admin)
    csv = (
        "email,full_name,enrollment_no,campus,program_code,batch_name,section_name\n"
        "r1@x.test,Retry One,R1,C1,P1,B1,A\n"
        "r2@x.test,Retry Two,R2,C1,P1,B1,A\n"
    )
    done = await admin.ok("POST", "/imports/students", {"csv": csv, "dryRun": False})
    job = done["jobId"]

    # the mail server refuses the addresses: permanent failure, secrets wiped, reported per job
    await drain_invitations(
        app_sessions, t.id, monkeypatch, error="SMTPRecipientsRefused: {'r1@x.test': (550, b'no')}"
    )
    status = await admin.ok("GET", f"/imports/{job}")
    assert status["deliveries"]["failed"] == 2 and status["deliveries"]["sent"] == 0
    assert {f["email"] for f in status["failedInvitations"]} == {"r1@x.test", "r2@x.test"}
    assert all(f["error"] == "SMTPRecipientsRefused" for f in status["failedInvitations"])

    retried = await admin.ok("POST", f"/imports/{job}/retry-invitations", status=202)
    assert retried["queued"] == 2
    sent = await drain_invitations(app_sessions, t.id, monkeypatch)
    assert sorted(m.to for m in sent) == ["r1@x.test", "r2@x.test"]
    status = await admin.ok("GET", f"/imports/{job}")
    assert status["deliveries"]["sent"] == 2 and status["failedInvitations"] == []
    # repeating the retry never queues a second email for someone already sent
    assert (await admin.ok("POST", f"/imports/{job}/retry-invitations", status=202))["queued"] == 0

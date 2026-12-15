"""New accounts: temporary password emailed, forced change on first sign-in."""

from collections.abc import Callable
from typing import Any

import pytest
from app.modules.notifications.email import OutgoingEmail
from httpx import AsyncClient

from tests.integration.conftest import TenantData, login
from tests.integration.invitation_helpers import drain_invitations, temporary_password
from tests.integration.test_institution_people import Client, admin_of

pytestmark = pytest.mark.integration

STRONG = "Brand-New-Passw0rd7"


def _capture(monkeypatch: pytest.MonkeyPatch, delivered: bool) -> list[OutgoingEmail]:
    sent: list[OutgoingEmail] = []

    async def fake_send(
        _config: Any, mails: list[OutgoingEmail], *, enforce_public: bool = False
    ) -> list[bool]:
        sent.extend(mails)
        return [delivered] * len(mails)

    monkeypatch.setattr("app.modules.people.access.send_emails", fake_send)
    return sent


async def _login(api: AsyncClient, t: TenantData, email: str, password: str) -> Any:
    return await api.post(
        "/api/v1/auth/login", headers=t.headers, json={"email": email, "password": password}
    )


async def test_credentials_are_emailed_not_returned_and_change_is_forced(
    api: AsyncClient, make_tenant: Callable[..., Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    sent = _capture(monkeypatch, delivered=True)
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)

    created = await admin.ok(
        "POST", "/users", {"email": "New.Person@x.test", "fullName": "New Person"}, status=201
    )
    # delivered by email, so the admin is never shown the password
    assert created["emailSent"] is True and created["temporaryPassword"] is None
    assert len(sent) == 1
    mail = sent[0]
    assert mail.to == "new.person@x.test"
    assert "temporary" in mail.text.lower() and "new, secure password" in mail.text
    assert t.slug in mail.text or "localhost" in mail.text  # contains the sign-in link
    password = next(
        line.split()[-1] for line in mail.text.splitlines() if line.startswith("Temporary password")
    )
    assert mail.html and password in mail.html

    first = await _login(api, t, "new.person@x.test", password)
    assert first.status_code == 200
    data = first.json()["data"]
    assert data["mustChangePassword"] is True
    user = Client(api, t, data["accessToken"])

    # until the password is changed only /auth/me and /auth/change-password work
    blocked = await user.call("GET", "/campuses")
    assert blocked.status_code == 403
    assert blocked.json()["error"]["code"] == "PASSWORD_CHANGE_REQUIRED"
    me = await user.ok("GET", "/auth/me")
    assert me["mustChangePassword"] is True

    # a second session for the same user
    second = await _login(api, t, "new.person@x.test", password)
    other = Client(api, t, second.json()["data"]["accessToken"])

    for body, field in (
        ({"currentPassword": "wrong-password-1", "newPassword": STRONG}, "currentPassword"),
        ({"currentPassword": password, "newPassword": "short1"}, "newPassword"),
        ({"currentPassword": password, "newPassword": "onlyletterslong"}, "newPassword"),
        ({"currentPassword": password, "newPassword": password}, "newPassword"),
    ):
        r = await user.call("POST", "/auth/change-password", body)
        assert r.status_code == 400, r.text
        assert r.json()["error"]["details"][0]["field"] == field

    await user.ok(
        "POST",
        "/auth/change-password",
        {"currentPassword": password, "newPassword": STRONG},
        status=204,
    )
    # the current session keeps working and is no longer restricted; others are signed out
    after = await user.call("GET", "/campuses")  # now a normal permission decision
    assert after.status_code == 403
    assert after.json()["error"]["code"] != "PASSWORD_CHANGE_REQUIRED"
    assert (await other.call("GET", "/auth/me")).status_code == 401
    assert (await _login(api, t, "new.person@x.test", password)).status_code == 401
    fresh = await _login(api, t, "new.person@x.test", STRONG)
    assert fresh.status_code == 200 and fresh.json()["data"]["mustChangePassword"] is False


async def test_password_is_shown_to_admin_when_email_cannot_be_delivered(
    api: AsyncClient, make_tenant: Callable[..., Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    _capture(monkeypatch, delivered=False)
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    created = await admin.ok(
        "POST", "/users", {"email": "fallback@x.test", "fullName": "Fall Back"}, status=201
    )
    assert created["emailSent"] is False and created["temporaryPassword"]
    assert (
        await _login(api, t, "fallback@x.test", created["temporaryPassword"])
    ).status_code == 200


async def test_bulk_import_queues_one_invitation_per_student_and_the_worker_emails_them(
    api: AsyncClient,
    make_tenant: Callable[..., Any],
    monkeypatch: pytest.MonkeyPatch,
    app_sessions: Any,
) -> None:
    from tests.integration.test_institution_people import build_hierarchy

    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    await build_hierarchy(admin)
    csv = (
        "email,full_name,enrollment_no,campus,program_code,batch_name,section_name\n"
        "a1@x.test,Student One,E1,C1,P1,B1,A\n"
        "a2@x.test,Student Two,E2,C1,P1,B1,A\n"
    )
    result = await admin.ok("POST", "/imports/students", {"csv": csv, "dryRun": False})
    assert result["status"] == "committed"
    assert result["accountsCreated"] == 2 and result["invitationsQueued"] == 2
    # nothing is sent (or returned) by the request itself
    assert all(
        c["temporaryPassword"] is None and c["invitationStatus"] == "queued"
        for c in result["created"]
    )
    sent = await drain_invitations(app_sessions, t.id, monkeypatch)
    assert sorted(m.to for m in sent) == ["a1@x.test", "a2@x.test"]
    assert all(m.subject.startswith("Welcome to AgnoHire LMS") for m in sent)
    # every student has an independent password
    assert len({temporary_password(m) for m in sent}) == 2
    # a second pass sends nothing again
    assert await drain_invitations(app_sessions, t.id, monkeypatch) == []


async def test_login_still_works_without_must_change_for_provisioned_members(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    r = await login(api, t, "admin")
    assert r.status_code == 200 and r.json()["data"]["mustChangePassword"] is False

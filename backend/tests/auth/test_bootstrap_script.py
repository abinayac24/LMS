"""The bootstrap command: it issues the first Super Admin's one-time link, and refuses otherwise.

The command is exercised in-process against the real (test) database through the platform role,
exactly as it would run in the container. The auth test database already contains a seeded platform
account, so "a fresh installation" is simulated by patching the one guard that looks for platform
accounts; the tests of that guard itself do not patch it.
"""

import logging
import re
from collections.abc import Iterator
from typing import Any

import psycopg
import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.invitations.service import platform_accounts_exist as real_platform_accounts_exist
from app.invitations.tokens import hash_invitation_token
from scripts import bootstrap_super_admin as bootstrap
from tests.auth.helpers import EMAIL_A1, PASSWORD, error_shape, login
from tests.auth.test_platform_invitation import PREVIEW, STRONG, accept, post, uniq

LINK = re.compile(
    r"http://localhost:5172/accept-invitation#token=([0-9a-f-]{36}\.[A-Za-z0-9_-]{43})"
    r"&name=([A-Za-z0-9%._-]+)"
)
INVALID = (400, "INVALID_INVITATION", "This invitation link is invalid or has expired")


class Runner:
    def __init__(self, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
        self.monkeypatch, self.capsys = monkeypatch, capsys

    def env(self, **values: str) -> None:
        for name, value in values.items():
            self.monkeypatch.setenv(f"AGNOHIRE_{name}", value)
        get_settings.cache_clear()

    def run(self, *argv: str) -> tuple[int, str, str]:
        code = bootstrap.main(list(argv))
        out, err = self.capsys.readouterr()
        return code, out, err

    def fresh_install(self) -> None:
        """Pretend no platform account exists yet (the seeded one is for other tests)."""
        self.monkeypatch.setattr(bootstrap, "platform_accounts_exist", lambda: False)


@pytest.fixture
def cli(
    api: TestClient, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> Iterator[Runner]:
    runner = Runner(monkeypatch, capsys)
    runner.env(BOOTSTRAP_ADMIN_EMAIL=uniq("first-admin"), BOOTSTRAP_ADMIN_NAME="Ada Admin")
    runner.fresh_install()
    yield runner
    get_settings.cache_clear()


def configured_email() -> str:
    email = get_settings().bootstrap_admin_email
    assert email is not None
    return email


def invitation_count(conn: "psycopg.Connection[Any]") -> int:
    row = conn.execute("SELECT count(*) FROM invitations").fetchone()
    assert row is not None
    return int(row[0])


def token_in(out: str) -> str:
    found = LINK.findall(out)
    assert len(found) == 1, out
    return str(found[0][0])


# ------------------------------------------- success -------------------------------------------


def test_it_prints_one_setup_link_and_issues_a_pending_platform_invitation(
    cli: Runner, db_admin: "psycopg.Connection[Any]"
) -> None:
    code, out, err = cli.run()
    assert (code, err) == (0, "")
    token = token_in(out)
    assert out.count(token) == 1  # the link is printed once and only once
    assert "name=Ada%20Admin" in out and "ONLY ONCE" in out
    row = db_admin.execute(
        "SELECT i.scope, i.status, i.email, i.invited_by, r.code, i.expires_at - now()"
        " FROM invitations i JOIN roles r ON r.id = i.role_id WHERE i.token_hash = %s",
        (hash_invitation_token(token),),
    ).fetchone()
    assert row is not None
    scope, status, email, invited_by, role, remaining = row
    assert (scope, status, email, invited_by, role) == (
        "platform",
        "PENDING",
        configured_email(),
        None,
        "platform_owner",
    )
    assert 71 * 3600 < remaining.total_seconds() <= 72 * 3600


def test_the_link_leads_through_the_whole_flow_to_a_working_super_admin_login(
    cli: Runner, api: TestClient
) -> None:
    token = token_in(cli.run()[1])
    preview = post(api, PREVIEW, {"token": token})
    assert preview.status_code == 200 and preview.json()["data"]["email"] == configured_email()
    assert accept(api, token, name="Ada Admin").status_code == 200
    session = login(api, configured_email(), STRONG, platform=True)
    assert session.status_code == 200
    me = api.get(
        "/api/v1/platform/auth/me",
        headers={"Authorization": f"Bearer {session.json()['data']['access_token']}"},
    )
    assert me.status_code == 200
    assert me.json()["data"]["platform_roles"] == ["platform_owner"]
    # The same link cannot be used twice.
    assert error_shape(accept(api, token, password="another strong passphrase 31")) == INVALID


def test_a_production_run_needs_the_flag_and_an_https_base_url(cli: Runner) -> None:
    cli.env(ENVIRONMENT="production", APP_BASE_URL="https://admin.example.test")
    code, out, _ = cli.run("--confirm-production")
    assert code == 0
    assert out.count("https://admin.example.test/accept-invitation#token=") == 1


def test_a_different_role_can_be_requested(
    cli: Runner, db_admin: "psycopg.Connection[Any]"
) -> None:
    code, out, _ = cli.run("--role-code", "platform_auditor")
    assert code == 0 and "platform_auditor" in out
    row = db_admin.execute(
        "SELECT r.code FROM invitations i JOIN roles r ON r.id = i.role_id WHERE i.token_hash = %s",
        (hash_invitation_token(token_in(out)),),
    ).fetchone()
    assert row == ("platform_auditor",)


# ------------------------------------ configuration refusals ----------------------------------

CONFIG_REFUSALS = [
    ("email missing", {"BOOTSTRAP_ADMIN_EMAIL": ""}, "AGNOHIRE_BOOTSTRAP_ADMIN_EMAIL is missing"),
    (
        "email placeholder",
        {"BOOTSTRAP_ADMIN_EMAIL": "CHANGE_ME_ADMIN_EMAIL"},
        "AGNOHIRE_BOOTSTRAP_ADMIN_EMAIL is missing or still a placeholder",
    ),
    ("name missing", {"BOOTSTRAP_ADMIN_NAME": ""}, "AGNOHIRE_BOOTSTRAP_ADMIN_NAME is missing"),
    (
        "name placeholder",
        {"BOOTSTRAP_ADMIN_NAME": "CHANGE_ME_ADMIN_NAME"},
        "AGNOHIRE_BOOTSTRAP_ADMIN_NAME is missing or still a placeholder",
    ),
    ("email malformed", {"BOOTSTRAP_ADMIN_EMAIL": "not-an-email"}, "not a valid email"),
    (
        "a password in the environment",
        {"BOOTSTRAP_ADMIN_PASSWORD": "hunter2 hunter2 hunter2"},
        "never uses a password",
    ),
    ("invitation key missing", {"INVITATION_TOKEN_KEY": ""}, "INVITATION_TOKEN_KEY is not config"),
    ("invitation key too short", {"INVITATION_TOKEN_KEY": "short"}, "at least 32"),
    ("staging without the flag", {"ENVIRONMENT": "staging"}, "without --confirm-production"),
    ("production without the flag", {"ENVIRONMENT": "production"}, "without --confirm-production"),
]


@pytest.mark.parametrize(
    ("env", "expected"),
    [(c[1], c[2]) for c in CONFIG_REFUSALS],
    ids=[c[0] for c in CONFIG_REFUSALS],
)
def test_every_configuration_problem_is_refused_and_issues_nothing(
    cli: Runner, db_admin: "psycopg.Connection[Any]", env: dict[str, str], expected: str
) -> None:
    before = invitation_count(db_admin)
    cli.env(**env)
    code, out, err = cli.run()
    assert code == 2
    assert expected in err
    assert out == "" and not LINK.search(err)  # nothing printed to stdout, no link anywhere
    assert invitation_count(db_admin) == before
    assert "hunter2" not in err  # a refused password is never echoed back


def test_production_with_the_flag_still_refuses_without_an_https_base_url(
    cli: Runner, db_admin: "psycopg.Connection[Any]"
) -> None:
    before = invitation_count(db_admin)
    cli.env(ENVIRONMENT="production")  # no AGNOHIRE_APP_BASE_URL
    code, out, err = cli.run("--confirm-production")
    assert code == 2 and "AGNOHIRE_APP_BASE_URL must be set" in err and out == ""
    cli.env(APP_BASE_URL="http://admin.example.test")
    code, out, err = cli.run("--confirm-production")
    assert code == 2 and "must be https" in err and out == ""
    assert invitation_count(db_admin) == before


def test_unknown_options_and_any_password_option_are_rejected(
    cli: Runner, db_admin: "psycopg.Connection[Any]"
) -> None:
    before = invitation_count(db_admin)
    for argument in ("--password", "--email", "--no-such-flag"):
        with pytest.raises(SystemExit) as exit_info:
            bootstrap.main([argument, "x"])
        assert exit_info.value.code == 2
    assert cli.capsys.readouterr().out == ""
    assert invitation_count(db_admin) == before


# --------------------------------------- state refusals ---------------------------------------


def test_it_refuses_when_a_platform_account_already_exists_unless_reissue_is_given(
    cli: Runner, db_admin: "psycopg.Connection[Any]"
) -> None:
    # Put the REAL guard back (the fixture replaced it): the seeded platform account now counts.
    cli.monkeypatch.setattr(bootstrap, "platform_accounts_exist", real_platform_accounts_exist)
    cli.env(BOOTSTRAP_ADMIN_EMAIL=uniq("second-admin"), BOOTSTRAP_ADMIN_NAME="Grace Admin")
    before = invitation_count(db_admin)
    code, out, err = cli.run()
    assert code == 3 and "platform account already exists" in err and out == ""
    assert invitation_count(db_admin) == before
    code, out, err = cli.run("--reissue")  # explicit and deliberate
    assert code == 0 and err == "" and LINK.search(out)
    assert invitation_count(db_admin) == before + 1


def test_it_refuses_a_second_pending_invitation_unless_reissue_replaces_it(
    cli: Runner, api: TestClient, db_admin: "psycopg.Connection[Any]"
) -> None:
    first = token_in(cli.run()[1])
    before = invitation_count(db_admin)
    code, out, err = cli.run()  # the first link is still pending
    assert code == 3 and "pending invitation already exists" in err and "--reissue" in err
    assert out == ""
    assert invitation_count(db_admin) == before

    code, out, err = cli.run("--reissue")
    assert code == 0 and err == ""
    second = token_in(out)
    assert second != first
    # The old link is dead, the new one works.
    assert error_shape(post(api, PREVIEW, {"token": first})) == INVALID
    assert post(api, PREVIEW, {"token": second}).status_code == 200
    statuses = db_admin.execute(
        "SELECT status FROM invitations WHERE email = %s ORDER BY created_at",
        (configured_email(),),
    ).fetchall()
    assert [row[0] for row in statuses] == ["REVOKED", "PENDING"]


def test_it_never_issues_a_link_for_an_email_that_already_has_an_account(
    cli: Runner, db_admin: "psycopg.Connection[Any]"
) -> None:
    cli.env(BOOTSTRAP_ADMIN_EMAIL=EMAIL_A1)
    before = invitation_count(db_admin)
    code, out, err = cli.run("--reissue")
    assert code == 3 and "already exists" in err and "not built yet" in err and out == ""
    assert invitation_count(db_admin) == before


def test_an_unknown_role_code_fails_without_issuing_anything(
    cli: Runner, db_admin: "psycopg.Connection[Any]"
) -> None:
    before = invitation_count(db_admin)
    code, out, err = cli.run("--role-code", "no_such_role")
    assert code == 4 and "no_such_role" in err and out == ""
    assert invitation_count(db_admin) == before


# ------------------------------------- audit and secrets --------------------------------------


def test_issuing_and_reissuing_are_audited_without_personal_data(
    cli: Runner, db_admin: "psycopg.Connection[Any]"
) -> None:
    cli.run()
    cli.run("--reissue")
    rows = db_admin.execute(
        "SELECT a.action, a.actor_user_id, a.after_values, row_to_json(a)::text"
        " FROM audit_events a JOIN invitations i ON i.id = a.resource_id"
        " WHERE i.email = %s ORDER BY a.action",
        (configured_email(),),
    ).fetchall()
    assert [r[0] for r in rows] == [
        "invitation.created",
        "invitation.created",
        "invitation.revoked",
    ]
    for _action, actor, _after, as_json in rows:
        assert actor is None  # issued by the operator command, not by a user
        for personal in ("@", "Ada", configured_email()):
            assert personal not in as_json
    assert [r[2] for r in rows if r[0] == "invitation.revoked"] == [
        {"scope": "platform", "reason": "reissued"}
    ]
    assert [r[2] for r in rows if r[0] == "invitation.created"] == [{"scope": "platform"}] * 2


def test_neither_the_link_nor_a_password_ever_reaches_a_log(
    cli: Runner, api: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    logging.getLogger("bootstrap-test").warning("sentinel")  # proves capture is on
    code, out, err = cli.run()
    token = token_in(out)
    assert code == 0 and err == ""
    # The setup page's follow-up: the password goes to the API, which must not log it either.
    assert accept(api, token, password=STRONG).status_code == 200
    assert login(api, configured_email(), PASSWORD, platform=True).status_code == 401
    assert login(api, configured_email(), STRONG, platform=True).status_code == 200
    assert "sentinel" in caplog.text
    secrets = (token, token.split(".")[1], hash_invitation_token(token), STRONG, PASSWORD)
    for secret in secrets:
        assert secret not in caplog.text
    assert STRONG not in out and STRONG not in err


def test_the_command_does_not_use_logging_at_all() -> None:
    import inspect

    source = inspect.getsource(bootstrap)
    assert "import logging" not in source and "getLogger" not in source

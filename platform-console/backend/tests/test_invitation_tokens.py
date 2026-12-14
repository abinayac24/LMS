"""Invitation token primitives, and the rule about who may build the issuing capability."""

import uuid
from pathlib import Path
from typing import Any

import pytest

from app.core.config import Settings
from app.invitations.tokens import (
    derive_token,
    hash_invitation_token,
    invitation_id_of,
    invitation_key,
)

KEY = "unit-test-invitation-key-0123456789abcdef"
INVITATION = uuid.uuid4()


def test_token_has_the_documented_shape_and_is_deterministic() -> None:
    token = derive_token(INVITATION, 1, KEY)
    claimed, secret = token.split(".")
    assert claimed == str(INVITATION) and len(secret) == 43  # base64url of 32 bytes, unpadded
    assert derive_token(INVITATION, 1, KEY) == token  # recomputable, so it never has to be stored


def test_a_resend_changes_the_token_and_so_kills_the_old_one() -> None:
    assert derive_token(INVITATION, 2, KEY) != derive_token(INVITATION, 1, KEY)
    assert hash_invitation_token(derive_token(INVITATION, 2, KEY)) != hash_invitation_token(
        derive_token(INVITATION, 1, KEY)
    )


def test_different_invitations_and_different_keys_give_different_tokens() -> None:
    assert derive_token(uuid.uuid4(), 1, KEY) != derive_token(INVITATION, 1, KEY)
    assert derive_token(INVITATION, 1, KEY + "x") != derive_token(INVITATION, 1, KEY)


def test_only_a_hash_is_ever_stored() -> None:
    token = derive_token(INVITATION, 1, KEY)
    digest = hash_invitation_token(token)
    assert len(digest) == 64 and token not in digest and digest not in token


def test_the_claimed_id_is_read_only_from_a_well_formed_token() -> None:
    assert invitation_id_of(derive_token(INVITATION, 1, KEY)) == INVITATION
    for malformed in (
        "",
        "no-dot",
        "a.b.c",
        ".secret",
        f"{INVITATION}.",
        "not-a-uuid.secret",
        f"{INVITATION}.{'x' * 500}",
    ):
        assert invitation_id_of(malformed) is None, malformed


def settings(**kwargs: Any) -> Settings:
    return Settings(_env_file=None, **kwargs)


def test_the_invitation_key_must_exist_and_be_long_enough() -> None:
    with pytest.raises(RuntimeError, match="not configured"):
        invitation_key(settings(invitation_token_key=None))
    with pytest.raises(RuntimeError, match="at least 32"):
        invitation_key(settings(invitation_token_key="short"))
    assert invitation_key(settings(invitation_token_key=KEY)) == KEY


def test_the_invitation_key_is_not_the_jwt_key_in_the_test_environment() -> None:
    cfg = settings()
    assert cfg.invitation_token_key is not None and cfg.jwt_signing_key is not None
    assert cfg.invitation_token_key.get_secret_value() != cfg.jwt_signing_key.get_secret_value()


# ------------------------------------ trust-boundary pins -------------------------------------

APP = Path(__file__).resolve().parents[1] / "app"


def modules_containing(needle: str) -> set[str]:
    return {
        path.relative_to(APP).as_posix()
        for path in APP.rglob("*.py")
        if "migrations" not in path.parts and needle in path.read_text(encoding="utf-8")
    }


def test_only_reviewed_modules_open_a_platform_database_session() -> None:
    """The platform role cannot tell who is calling (ADR-0018), so every use is reviewed."""
    assert modules_containing("platform_session(") == {
        "database/platform.py",  # the definition
        "invitations/service.py",  # issuing invitations (needs an InvitationIssuer)
        # Platform role assignments: needs an authorized PlatformActor, refuses self-changes,
        # audits every change (Step 3).
        "authorization/assignments.py",
        # Super Admin invitation management: every function needs a PlatformActor (Step 5).
        "invitations/platform_ops.py",
        # Super Admin user administration (accounts, sessions) and the role catalog read side:
        # every function takes a PlatformActor and applies the escalation rules (ADR-0039).
        "platform_admin/users.py",
        "platform_admin/roles.py",
        # Super Admin dashboard aggregate counts: aggregate numbers only, read through the
        # platform role, no tenant rows or customer names exposed (ADR-0040).
        "platform_admin/dashboard.py",
        # Email delivery settings (Notification Management): every function takes a
        # PlatformActor; the password is encrypted before it is stored (ADR-0041).
        "platform_admin/email_settings.py",
        # Super Admin organization and CRM management: every function takes a PlatformActor
        # and applies tenant isolation and audit rules (ADR-0042, ADR-0043).
        "platform_admin/organizations.py",
        # Plans, subscriptions and billing (reviewed with the plan system, Phases 3 to 8a): every
        # entry point takes a PlatformActor (Super Admin routes) or is the signed LMS link
        # (`internal_institution.py`, scoped to one organization id the LMS authenticated), or runs
        # in the console worker (reminders, invoice notices). Money rows are append-only or voided,
        # never deleted, and every change is audited.
        "platform_admin/plans.py",
        "platform_admin/entitlements.py",
        "platform_admin/lifecycle.py",
        "platform_admin/plan_requests.py",
        "platform_admin/plan_mail.py",
        "platform_admin/reminders.py",
        "platform_admin/billing.py",
        # License keys, overrides (incl. paid add-ons and the overdue sweep), suspension and the signed
        # export: Super Admin routes take a PlatformActor; the sweep runs in the console worker; the
        # payment hooks run inside billing. Append-only events, every change audited.
        "platform_admin/licenses.py",
        # Online payments (Phase 8b-2): the Razorpay settings (encrypted secrets, Super Admin only),
        # the order and settle engine (signature-verified gateway facts, idempotent, every step
        # audited) and the order summary. No tenant data beyond the organization id.
        "platform_admin/payment_settings.py",
        "platform_admin/purchases.py",
        "platform_admin/settle.py",
        # Payment operations (Phase 8b-5), reviewed: the velocity guard (Redis counters; the only
        # session is the admin's audited "clear pause", which takes an actor), the provider's order
        # panel and timelines (order data only; settling always goes through settle.py) and the
        # read-only reconciliation (no card data, changes nothing).
        "platform_admin/payment_guard.py",
        "platform_admin/online_ops.py",
        "platform_admin/reconcile.py",
        # Read-only views (Phases 6 and 7): the institution 360 picture and the audit trail
        # (list, filters, capped CSV export that is itself audited). Reads only, except the export's
        # own audit entry.
        "platform_admin/overview.py",
        "platform_admin/audit_log.py",
        # Which SMTP settings the worker uses for a job: reads the one settings row, no tenant data.
        "mail/config.py",
        # The worker has no tenant request to take a context from, so it reads metadata
        # (organization/workspace status, the invitation row) through the platform role,
        # and refuses any job whose context does not check out (Step 5).
        "workers/jobs.py",
        "workers/email_jobs.py",
    }


def test_application_code_never_builds_the_issuing_capability() -> None:
    """Only named constructors may hand it out, and only from reviewed callers."""
    assert modules_containing("InvitationIssuer(") == set()  # no direct construction anywhere
    # The bootstrap capability is reserved for the operator command in scripts/, never app code.
    assert modules_containing("InvitationIssuer.bootstrap(") == set()

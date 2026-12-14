"""E-mails about plans: new request (to the super admins), decision and reminders (to institution
admins). One small helper sends them with the SMTP settings saved in Notification Management.

Nothing here raises for a delivery problem: the caller records `delivered` and carries on, because a
plan change must never fail just because the mail server is down. Addresses and message bodies are
never logged or audited.
"""

import logging
from datetime import datetime
from email.message import EmailMessage
from urllib.parse import urlsplit

from sqlalchemy import text

from app.core import steptimer
from app.core.config import get_settings
from app.database.platform import platform_session
from app.mail.config import resolve_smtp_config
from app.mail.sender import MailDeliveryError, MailNotConfiguredError, SmtpSender

logger = logging.getLogger("app.platform_admin.plan_mail")

_PLATFORM_APPROVERS = text(
    "SELECT DISTINCT u.email FROM users u"
    " JOIN role_assignments ra ON ra.user_id = u.id"
    " JOIN role_permissions rp ON rp.role_id = ra.role_id"
    " JOIN permissions p ON p.id = rp.permission_id"
    " WHERE p.code = 'subscription.manage' AND ra.scope = 'platform' AND ra.status = 'ACTIVE'"
    " AND ra.deleted_at IS NULL AND (ra.expires_at IS NULL OR ra.expires_at > now())"
    " AND u.status = 'ACTIVE' AND u.deleted_at IS NULL ORDER BY u.email"
)


def institution_plan_url() -> str:
    """Where the institution admin opens "My plan" (the institution app, not the console)."""
    parts = urlsplit(get_settings().institution_accept_url)
    return f"{parts.scheme}://{parts.netloc}/app/plan"


def console_requests_url() -> str:
    return get_settings().invitation_link_base.rstrip("/") + "/plan-requests"


def approver_emails() -> list[str]:
    """Active Super Admins who may approve plan requests."""
    try:
        with platform_session() as session:
            return [r.email for r in session.execute(_PLATFORM_APPROVERS)]
    except Exception:
        logger.warning("could not read the approvers' addresses", exc_info=True)
        return []


def send(to: list[str], subject: str, body: str) -> bool:
    """True when the mail server accepted the message for every recipient."""
    recipients = sorted({a.strip().lower() for a in to if a and a.strip()})
    if not recipients:
        return False
    try:
        with steptimer.step("send email"):
            config = resolve_smtp_config()
            sender = SmtpSender(config)
            for address in recipients:
                message = EmailMessage()
                message["From"] = config.mail_from
                message["To"] = address
                message["Subject"] = subject
                message.set_content(body)
                sender.send(message)
    except (MailNotConfiguredError, MailDeliveryError):
        return False
    return True


def _when(value: object) -> str:
    return value.strftime("%Y-%m-%d %H:%M UTC") if hasattr(value, "strftime") else "—"


def request_submitted(*, organization: str, kind: str, plan: str, note: str | None) -> bool:
    action = "renew the current plan" if kind == "renew" else f"change to the {plan} plan"
    lines = [
        f"{organization} has asked to {action}.",
        "",
        f"Requested plan: {plan}",
    ]
    if note:
        lines += ["", f"Note from the institution: {note}"]
    lines += ["", f"Review it here: {console_requests_url()}"]
    return send(approver_emails(), f"Plan request from {organization}", "\n".join(lines) + "\n")


def request_decided(
    *,
    to: str,
    organization: str,
    approved: bool,
    plan: str,
    reason: str | None,
    awaiting_invoice: str | None = None,
) -> bool:
    if approved and awaiting_invoice:
        subject = f"Your plan request was approved: pay invoice {awaiting_invoice}"
        body = (
            f"Hello,\n\nYour request for the {plan} plan for {organization} was approved. It will "
            f"be activated as soon as invoice {awaiting_invoice} is paid.\n\nSee the invoice: "
            f"{institution_billing_url()}\n"
        )
    elif approved:
        subject = f"Your plan request was approved: {plan}"
        body = (
            f"Hello,\n\nYour request for the {plan} plan for {organization} was approved and is "
            f"now active.\n\nSee the details: {institution_plan_url()}\n"
        )
    else:
        subject = "Your plan request was not approved"
        body = (
            f"Hello,\n\nYour request for the {plan} plan for {organization} was not approved."
            + (f"\n\nReason: {reason}" if reason else "")
            + f"\n\nYou can send a new request here: {institution_plan_url()}\n"
        )
    return send([to], subject, body)


def institution_billing_url() -> str:
    parts = urlsplit(get_settings().institution_accept_url)
    return f"{parts.scheme}://{parts.netloc}/app/billing"


def invoice_notice(
    *, to: list[str], organization: str, kind: str, number: str, total: str, outstanding: str,
    due_at: object,
) -> bool:  # fmt: skip
    """`kind`: issued | payment | overdue. Sent to the institution admins; the invoice itself is
    read in the institution app, never attached."""
    due = _when(datetime.fromisoformat(due_at) if isinstance(due_at, str) else due_at)
    if kind == "issued":
        subject = f"Invoice {number} for {organization}"
        body = f"Invoice {number} for {organization} has been issued.\n\nTotal: {total}\nDue: {due}"
    elif kind == "payment":
        subject = f"Payment received for invoice {number}"
        body = (
            f"We recorded a payment for invoice {number} ({organization}).\n\n"
            f"Invoice total: {total}\nStill due: {outstanding}"
        )
    else:
        subject = f"Invoice {number} is overdue"
        body = (
            f"Invoice {number} for {organization} was due on {due} and is still unpaid.\n\n"
            f"Amount due: {outstanding}"
        )
    return send(to, subject, f"Hello,\n\n{body}\n\nView it here: {institution_billing_url()}\n")


def override_revoked_unpaid(
    *, to: list[str], organization: str, number: str, what: str, total: str, due_at: object
) -> bool:
    """The extra capacity or add-on module ended because its invoice was unpaid at the due date.

    Nothing already created is removed; only new additions beyond the plan are blocked."""
    subject = f"Extra capacity ended: invoice {number} unpaid"
    body = (
        f"Invoice {number} for {organization} ({total}) was due on {_when(due_at)} and is unpaid, "
        f"so this has ended: {what}.\n\n"
        "Everything already added to your institution stays as it is. New additions beyond your "
        "plan's limits are blocked until the invoice is settled and the Super Admin re-applies it."
    )
    return send(to, subject, f"Hello,\n\n{body}\n\nView it here: {institution_billing_url()}\n")


def reminder(
    *,
    to: list[str],
    organization: str,
    plan: str,
    stage: str,
    term_end: object,
    grace_ends: object,
) -> bool:
    expiry = _when(term_end)
    link = institution_plan_url()
    if stage.startswith("before_"):
        days = stage.removeprefix("before_")
        subject = f"Your plan ends in {days} day{'s' if days != '1' else ''}"
        body = f"The {plan} plan for {organization} ends on {expiry}."
    elif stage == "expired":
        subject = "Your plan has ended: grace period started"
        body = (
            f"The {plan} plan for {organization} ended on {expiry}. Everything still works "
            f"during the grace period, which ends on {_when(grace_ends)}."
        )
    elif stage.startswith("grace_day_"):
        subject = "Your plan has ended: renew to avoid restrictions"
        body = (
            f"The {plan} plan for {organization} ended on {expiry}. The grace period ends on "
            f"{_when(grace_ends)}, after which some features become read-only or unavailable."
        )
    else:
        subject = "Your plan has ended: some features are now limited"
        body = (
            f"The {plan} plan for {organization} ended on {expiry} and the grace period is over. "
            "Some features are now read-only or unavailable until the plan is renewed."
        )
    text_body = f"Hello,\n\n{body}\n\nRenew or request a change: {link}\n"
    return send(to, subject, text_body)

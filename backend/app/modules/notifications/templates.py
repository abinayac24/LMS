"""Plain-text + HTML bodies for transactional emails."""

from html import escape

from app.modules.notifications.email import OutgoingEmail


def credentials_email(
    *,
    to: str,
    full_name: str,
    institution: str,
    login_url: str,
    password: str,
) -> OutgoingEmail:
    """Welcome email carrying a temporary password and the instruction to replace it."""
    subject = f"Your {institution} account is ready - sign in and set a new password"
    text = (
        f"Hello {full_name},\n\n"
        f"An account has been created for you at {institution}.\n\n"
        f"Sign in:             {login_url}\n"
        f"Email:               {to}\n"
        f"Temporary password:  {password}\n\n"
        "This password is temporary. You will be asked to choose a new, secure password the "
        "first time you sign in, and you will not be able to use the platform until you do.\n\n"
        "Choose a password that is at least 10 characters long, mixes letters and digits, and "
        "is not used anywhere else. Do not share it with anyone - staff will never ask for it.\n\n"
        "If you were not expecting this email, please contact your institution administrator.\n"
    )
    h = {
        "name": escape(full_name),
        "inst": escape(institution),
        "url": escape(login_url, quote=True),
        "to": escape(to),
        "pw": escape(password),
    }
    html = f"""<!doctype html>
<html><body style="margin:0;padding:24px;background:#F7F9FC;font-family:Inter,Arial,sans-serif;color:#0F172A">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr><td align="center">
<table role="presentation" width="560" cellpadding="0" cellspacing="0"
 style="max-width:560px;background:#FFFFFF;border:1px solid #E2E8F0;border-radius:8px">
<tr><td style="padding:28px">
<h1 style="margin:0 0 12px;font-size:20px">Welcome to {h["inst"]}</h1>
<p style="margin:0 0 16px;color:#475569;font-size:14px;line-height:1.5">Hello {h["name"]}, an account has been created for you.
Use the details below to sign in.</p>
<table role="presentation" cellpadding="0" cellspacing="0" width="100%"
 style="background:#F7F9FC;border:1px solid #E2E8F0;border-radius:6px;font-size:14px">
<tr><td style="padding:12px 14px;color:#475569">Email</td><td style="padding:12px 14px;font-weight:600">{h["to"]}</td></tr>
<tr><td style="padding:12px 14px;color:#475569">Temporary password</td>
<td style="padding:12px 14px;font-weight:700;font-family:Consolas,monospace;font-size:15px">{h["pw"]}</td></tr>
</table>
<p style="margin:20px 0"><a href="{h["url"]}"
 style="display:inline-block;background:#3B6CF6;color:#FFFFFF;text-decoration:none;font-weight:600;
 font-size:14px;padding:10px 18px;border-radius:6px">Sign in</a></p>
<p style="margin:0 0 12px;font-size:14px;line-height:1.5"><strong>This password is temporary.</strong>
You will be asked to choose a new, secure password the first time you sign in, and you cannot use
the platform until you do.</p>
<p style="margin:0 0 12px;color:#475569;font-size:13px;line-height:1.5">Use at least 10 characters with letters and digits,
and a password you do not use anywhere else. Never share it &mdash; staff will never ask for it.</p>
<p style="margin:0;color:#475569;font-size:13px">If you were not expecting this email, contact your institution administrator.</p>
</td></tr></table></td></tr></table></body></html>"""
    return OutgoingEmail(to=to, subject=subject, text=text, html=html)


def invitation_email(
    *,
    to: str,
    full_name: str,
    institution: str,
    accept_url: str,
    expires_hours: int,
) -> OutgoingEmail:
    """Invitation to activate an administrator account. Carries a single-use link and NO password."""
    subject = f"Activate your {institution} administrator account"
    text = (
        f"Hello {full_name},\n\n"
        f"You have been invited to administer {institution} on AgnoHire LMS.\n\n"
        f"Activate your account and choose your password:\n{accept_url}\n\n"
        f"The link works once and expires in {expires_hours} hours. Your sign-in email is {to}.\n\n"
        "Choose a password with at least 10 characters, letters and digits, that you do not use "
        "anywhere else. Nobody from AgnoHire will ever ask you for it.\n\n"
        "If you were not expecting this invitation, ignore this email: nothing happens until the "
        "link is used.\n"
    )
    h = {
        "name": escape(full_name),
        "inst": escape(institution),
        "url": escape(accept_url, quote=True),
        "to": escape(to),
    }
    html = f"""<!doctype html>
<html><body style="margin:0;padding:24px;background:#F7F9FC;font-family:Inter,Arial,sans-serif;color:#0F172A">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr><td align="center">
<table role="presentation" width="560" cellpadding="0" cellspacing="0"
 style="max-width:560px;background:#FFFFFF;border:1px solid #E2E8F0;border-radius:8px">
<tr><td style="padding:28px">
<h1 style="margin:0 0 12px;font-size:20px">You are invited to {h["inst"]}</h1>
<p style="margin:0 0 16px;color:#475569;font-size:14px;line-height:1.5">Hello {h["name"]}, you have been invited to
administer {h["inst"]} on AgnoHire LMS. Your sign-in email will be <strong>{h["to"]}</strong>.</p>
<p style="margin:20px 0"><a href="{h["url"]}"
 style="display:inline-block;background:#3B6CF6;color:#FFFFFF;text-decoration:none;font-weight:600;
 font-size:14px;padding:10px 18px;border-radius:6px">Activate account</a></p>
<p style="margin:0 0 12px;font-size:14px;line-height:1.5">The link works once and expires in {expires_hours} hours.
You will choose your own password; none is sent by email.</p>
<p style="margin:0;color:#475569;font-size:13px">If you were not expecting this invitation, ignore this email.</p>
</td></tr></table></td></tr></table></body></html>"""
    return OutgoingEmail(to=to, subject=subject, text=text, html=html)


def student_invitation_email(
    *,
    to: str,
    full_name: str,
    institution: str,
    username: str,
    password: str,
    login_url: str,
    expires_hours: int,
) -> OutgoingEmail:
    """Student welcome: Student Portal address, username and a temporary password."""
    subject = "Welcome to AgnoHire LMS – Your Student Login Details"
    text = (
        f"Hello {full_name},\n\n"
        f"{institution} has created your student account on AgnoHire LMS.\n\n"
        f"Student Portal:      {login_url}\n"
        f"Username:            {username}\n"
        f"Temporary password:  {password}\n\n"
        "First sign-in:\n"
        "  1. Open the Student Portal address above.\n"
        "  2. Sign in with the username and temporary password.\n"
        "  3. You will be asked to choose a new password. Use at least 10 characters with "
        "letters and digits. You cannot use the portal until you do.\n\n"
        f"This email is valid for {expires_hours} hours. Do not share your password with "
        "anyone - staff will never ask for it.\n\n"
        "If you were not expecting this email, contact your institution.\n"
    )
    h = {
        "name": escape(full_name),
        "inst": escape(institution),
        "url": escape(login_url, quote=True),
        "user": escape(username),
        "pw": escape(password),
    }
    html = f"""<!doctype html>
<html><body style="margin:0;padding:24px;background:#F7F9FC;font-family:Inter,Arial,sans-serif;color:#0F172A">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr><td align="center">
<table role="presentation" width="560" cellpadding="0" cellspacing="0"
 style="max-width:560px;background:#FFFFFF;border:1px solid #E2E8F0;border-radius:8px">
<tr><td style="padding:28px">
<h1 style="margin:0 0 12px;font-size:20px">Welcome to {h["inst"]}</h1>
<p style="margin:0 0 16px;color:#475569;font-size:14px;line-height:1.5">Hello {h["name"]}, your student account on
AgnoHire LMS is ready. Use the details below to sign in to the Student Portal.</p>
<table role="presentation" cellpadding="0" cellspacing="0" width="100%"
 style="background:#F7F9FC;border:1px solid #E2E8F0;border-radius:6px;font-size:14px">
<tr><td style="padding:12px 14px;color:#475569">Username</td><td style="padding:12px 14px;font-weight:600">{h["user"]}</td></tr>
<tr><td style="padding:12px 14px;color:#475569">Temporary password</td>
<td style="padding:12px 14px;font-weight:700;font-family:Consolas,monospace;font-size:15px">{h["pw"]}</td></tr>
</table>
<p style="margin:20px 0"><a href="{h["url"]}"
 style="display:inline-block;background:#3B6CF6;color:#FFFFFF;text-decoration:none;font-weight:600;
 font-size:14px;padding:10px 18px;border-radius:6px">Open the Student Portal</a></p>
<p style="margin:0 0 6px;font-size:14px;font-weight:600">First sign-in</p>
<ol style="margin:0 0 12px;padding-left:20px;font-size:14px;line-height:1.6">
<li>Open the Student Portal and sign in with the details above.</li>
<li>Choose a new password (at least 10 characters, letters and digits). You cannot use the portal until you do.</li>
</ol>
<p style="margin:0 0 12px;color:#475569;font-size:13px;line-height:1.5">This email is valid for {expires_hours} hours.
Never share your password &mdash; staff will never ask for it.</p>
<p style="margin:0;color:#475569;font-size:13px">If you were not expecting this email, contact your institution.</p>
</td></tr></table></td></tr></table></body></html>"""
    return OutgoingEmail(to=to, subject=subject, text=text, html=html)

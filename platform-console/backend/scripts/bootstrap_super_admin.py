"""Issue the first Super Admin's one-time setup link (ADR-0030).

    docker compose --profile bootstrap run --rm bootstrap [--reissue] [--confirm-production]

What it does: reads the admin's email and name from the environment (AGNOHIRE_BOOTSTRAP_ADMIN_EMAIL
and AGNOHIRE_BOOTSTRAP_ADMIN_NAME), issues a single-use PLATFORM invitation for the top platform
role through the SAME service the accept endpoint uses, and prints the setup link ONCE. The person
opens the link and chooses their own password; no password ever exists in the environment, in a
file, in shell history or in a log. Nothing here bypasses the invitation flow.

What it refuses (exit code 2 unless noted):
- AGNOHIRE_BOOTSTRAP_ADMIN_EMAIL / _NAME missing, blank or still the CHANGE_ME placeholder.
- A password in the environment (AGNOHIRE_BOOTSTRAP_ADMIN_PASSWORD): the command never uses one,
  and refuses so one is not left lying around.
- staging or production without --confirm-production; and in production the link base must be an
  https AGNOHIRE_APP_BASE_URL.
- A missing/short AGNOHIRE_INVITATION_TOKEN_KEY, or a missing platform database URL.
- A platform account already existing, or a pending invitation for the email (exit code 3),
  unless --reissue is given. --reissue revokes the pending invitation first and issues a new link.
  An email that ALREADY has an account is always refused (exit code 3): signing an existing
  account in again belongs to the existing-account flow, which is not built yet.

The link is printed to stdout and nowhere else: this module does not use logging, and the token is
never put in an exception message. Clear your terminal after copying it. The link's token sits in
the URL fragment (after #), which browsers never send to servers, so it stays out of access logs
and Referer headers.
"""

import argparse
import sys
from urllib.parse import quote

from app.core.config import Settings, get_settings
from app.invitations.service import (
    InvitationConflict,
    InvitationIssuer,
    create_platform_invitation,
    normalize_email,
    platform_accounts_exist,
    revoke_pending_platform_invitations,
)
from app.invitations.tokens import invitation_key

DEFAULT_ROLE_CODE = "platform_owner"
PLACEHOLDER_MARKER = "change_me"
PROTECTED_ENVIRONMENTS = ("staging", "production")

EXIT_REFUSED_CONFIG = 2
EXIT_REFUSED_STATE = 3
EXIT_FAILED = 4


class Refusal(Exception):  # noqa: N818 - a control-flow signal with an exit code
    def __init__(self, code: int, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


def _required(value: str | None, variable: str) -> str:
    if not value or PLACEHOLDER_MARKER in value.lower():
        raise Refusal(
            EXIT_REFUSED_CONFIG, f"{variable} is missing or still a placeholder; set it in .env"
        )
    return value.strip()


def _check_environment(settings: Settings, confirm_production: bool) -> None:
    if settings.environment in PROTECTED_ENVIRONMENTS and not confirm_production:
        raise Refusal(
            EXIT_REFUSED_CONFIG,
            f"refusing to run in {settings.environment} without --confirm-production",
        )


def _link_base(settings: Settings) -> str:
    try:
        base = settings.invitation_link_base
    except RuntimeError as exc:
        raise Refusal(EXIT_REFUSED_CONFIG, str(exc)) from exc
    if settings.environment == "production" and not base.startswith("https://"):
        raise Refusal(EXIT_REFUSED_CONFIG, "AGNOHIRE_APP_BASE_URL must be https in production")
    return base


def _setup_link(base: str, token: str, name: str) -> str:
    return f"{base}/accept-invitation#token={token}&name={quote(name, safe='')}"


def run(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        prog="bootstrap_super_admin",
        description="Issue the first Super Admin's one-time setup link.",
    )
    parser.add_argument(
        "--reissue",
        action="store_true",
        help="revoke a pending invitation for this email and issue a new link, even if a "
        "platform account already exists",
    )
    parser.add_argument(
        "--confirm-production",
        action="store_true",
        help="required to run in staging or production",
    )
    parser.add_argument(
        "--role-code",
        default=DEFAULT_ROLE_CODE,
        help=f"platform role to grant (default: {DEFAULT_ROLE_CODE})",
    )
    args = parser.parse_args(argv)
    settings = get_settings()

    try:
        _check_environment(settings, args.confirm_production)
        if settings.bootstrap_admin_password is not None:
            raise Refusal(
                EXIT_REFUSED_CONFIG,
                "AGNOHIRE_BOOTSTRAP_ADMIN_PASSWORD is set, but this command never uses a "
                "password (you choose it on the setup page). Remove it from .env and the "
                "environment.",
            )
        raw_email = _required(settings.bootstrap_admin_email, "AGNOHIRE_BOOTSTRAP_ADMIN_EMAIL")
        name = _required(settings.bootstrap_admin_name, "AGNOHIRE_BOOTSTRAP_ADMIN_NAME")
        try:
            email = normalize_email(raw_email)
        except ValueError as exc:
            raise Refusal(
                EXIT_REFUSED_CONFIG, "AGNOHIRE_BOOTSTRAP_ADMIN_EMAIL is not a valid email address"
            ) from exc
        base = _link_base(settings)
        try:
            invitation_key(settings)  # fail before touching the database
        except RuntimeError as exc:
            raise Refusal(EXIT_REFUSED_CONFIG, str(exc)) from exc
        issuer = InvitationIssuer.bootstrap()

        try:
            if platform_accounts_exist() and not args.reissue:
                raise Refusal(
                    EXIT_REFUSED_STATE,
                    "a platform account already exists; pass --reissue only if you really need "
                    "a new setup link",
                )
            if args.reissue:
                revoke_pending_platform_invitations(issuer=issuer, email=email)
            created = create_platform_invitation(
                issuer=issuer, email=email, role_code=args.role_code
            )
        except InvitationConflict as exc:
            message = str(exc)
            if "pending" in message:
                message += "; pass --reissue to revoke it and issue a new link"
            elif "already exists" in message:
                message += " (accepting an invitation as an existing account is not built yet)"
            raise Refusal(EXIT_REFUSED_STATE, message) from exc
        except LookupError as exc:
            raise Refusal(EXIT_FAILED, f"{exc}; have the migrations been applied?") from exc
        except RuntimeError as exc:  # missing invitation key / platform database URL
            raise Refusal(EXIT_REFUSED_CONFIG, str(exc)) from exc
    except Refusal as refusal:
        print(f"bootstrap refused: {refusal.message}", file=sys.stderr)
        return refusal.code

    print(f"Super Admin setup link for {created.email} (role: {args.role_code})")
    print(f"Single use. Expires {created.expires_at:%Y-%m-%d %H:%M} UTC.")
    print("It is shown ONLY ONCE and is not stored or logged; clear your terminal after copying.")
    print()
    print(f"  {_setup_link(base, created.token, name)}")
    print()
    print("Open it in your browser, choose your password, then log in as a Super Admin.")
    return 0


def main(argv: list[str] | None = None) -> int:
    return run(sys.argv[1:] if argv is None else argv)


if __name__ == "__main__":
    raise SystemExit(main())

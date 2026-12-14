"""Facts about the calling client that are safe to store: a valid IP address and a short UA."""

import ipaddress

from fastapi import Request

MAX_USER_AGENT_LENGTH = 255  # matches ck_auth_sessions_user_agent


def client_ip(request: Request) -> str | None:
    """The direct peer address, or None when it is not a valid IP (for example in test clients).

    No X-Forwarded-For handling yet: trusting it without a configured proxy would let any client
    choose the address that lands in audit logs. Revisit with the deployment architecture.
    """
    if request.client is None:
        return None
    try:
        return str(ipaddress.ip_address(request.client.host))
    except ValueError:
        return None


def user_agent(request: Request) -> str | None:
    value = request.headers.get("user-agent")
    if not value:
        return None
    cleaned = "".join(ch for ch in value if ch.isprintable())
    return cleaned[:MAX_USER_AGENT_LENGTH] or None

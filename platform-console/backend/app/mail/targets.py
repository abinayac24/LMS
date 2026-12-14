"""Where an administrator may point the mail server (ADR-0041).

Saving settings and the "send test email" button make the SERVER open a connection to a host and
port an administrator typed. Without limits that is a way to probe the internal network from the
server. So, outside local development and tests:

- only the standard mail-submission ports are accepted (25, 465, 587 and 2525);
- a host that is, or resolves to, a loopback, link-local (which includes the cloud metadata
  address), unspecified or multicast address is refused.

Private addresses are allowed on purpose: an internal relay is a normal setup. DNS can change
between this check and the connection, so this narrows the risk; it does not remove it (ADR-0041).
"""

import ipaddress
import socket

from app.core.config import get_settings

SUBMISSION_PORTS = frozenset({25, 465, 587, 2525})
LOCAL_ONLY_PORTS = frozenset({1025})  # Mailpit
LOCAL_ENVIRONMENTS = frozenset({"local", "test"})


def _forbidden(address: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    return (
        address.is_loopback
        or address.is_link_local
        or address.is_unspecified
        or address.is_multicast
    )


def _addresses(host: str) -> list[ipaddress.IPv4Address | ipaddress.IPv6Address]:
    try:
        return [ipaddress.ip_address(host)]
    except ValueError:
        pass
    try:
        found = socket.getaddrinfo(host, None, proto=socket.IPPROTO_TCP)
    except OSError:
        return []  # unresolvable now: the connection itself will fail and say so
    addresses: list[ipaddress.IPv4Address | ipaddress.IPv6Address] = []
    for info in found:
        try:
            addresses.append(ipaddress.ip_address(info[4][0]))
        except ValueError:
            continue
    return addresses


def target_problem(host: str, port: int, environment: str | None = None) -> str | None:
    """None if acceptable, else a short code: port_not_allowed or address_not_allowed."""
    environment = environment or get_settings().environment
    if environment in LOCAL_ENVIRONMENTS:
        return None
    if port not in SUBMISSION_PORTS:
        return "port_not_allowed"
    if any(_forbidden(address) for address in _addresses(host)):
        return "address_not_allowed"
    return None

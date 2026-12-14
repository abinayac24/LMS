"""Defence in depth for "the converter operates offline".

Nothing in the converter opens a connection. While a conversion runs, socket creation, connection and
name resolution are additionally replaced by functions that refuse, so an accidental network call (in
this code or a future change) fails loudly instead of leaking data. Run the converter in a container
with ``--network none`` as well (see README).

KNOWN LIMITATION (documented, verified in Phase 1, covered by a test): this is a tripwire inside the Python
process, NOT a sandbox. Code that imports the C module ``_socket`` directly (``_socket.socket()``), uses
``socket.socketpair``/``fromfd``, a subprocess, or ctypes is not stopped by it. The converter does none of
that and the guard exists to catch mistakes, not malice. The execution boundary is the container: run with
``--network none`` (no network namespace interface at all) and a read-only input mount. Do not rely on this
guard when running untrusted code.
"""

import socket
from collections.abc import Iterator
from contextlib import contextmanager

from .errors import ConversionRefused


def _deny(*_args: object, **_kwargs: object) -> None:
    raise ConversionRefused("NETWORK_FORBIDDEN", "The converter must not use the network.")


class _DeniedSocket(socket.socket):
    def __init__(self, *args: object, **kwargs: object) -> None:  # noqa: D401 - refuse always
        _deny()


@contextmanager
def no_network() -> Iterator[None]:
    saved = (socket.socket, socket.create_connection, socket.getaddrinfo, socket.gethostbyname)
    socket.socket = _DeniedSocket  # type: ignore[misc]
    socket.create_connection = _deny  # type: ignore[assignment]
    socket.getaddrinfo = _deny  # type: ignore[assignment]
    socket.gethostbyname = _deny  # type: ignore[assignment]
    try:
        yield
    finally:
        (socket.socket, socket.create_connection, socket.getaddrinfo, socket.gethostbyname) = saved  # type: ignore[misc]

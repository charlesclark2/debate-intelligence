"""Which addresses the article fetcher may connect to, and the connection that keeps to them (v1-e42-t07).

A link names a host; what that name leads to is up to whoever runs its DNS. Without a lookup of its
own, a fetcher that refuses `127.0.0.1` written out still fetches `http://pointed-at-loopback.example/`,
and in the tub's cut worker, which takes links from a web form, that is a way into the function's own
network (ADR-0021, section 4). So the fetcher looks each name up itself, at its public-address gate,
and refuses it when any answer is not public. It then connects only to the addresses it checked. A
name that answers differently the next time it is asked (DNS rebinding) gains nothing, because nothing
asks it again.

**The pieces.**

* :func:`is_public_address` is the rule.
* :class:`SystemResolver` looks names up with the operating system's resolver, from the event loop's
  thread pool. Tests inject a resolver of their own and never look a name up.
* :func:`pinned_to` records, for the request being sent, the host and the addresses the gate checked.
  It is a context variable, so two concurrent fetches, each in its own task, never see each other's.
* :class:`PinnedNetworkBackend` is what httpcore opens connections with. Asked for a host, it connects
  to that request's checked addresses, in order, within one connect timeout. It holds no resolver, so
  it cannot look a name up. Asked for a host nothing was checked for, it refuses (fails closed).
* :class:`PinnedTransport` is httpx's own transport with its connection pool built over that backend.
  The URL is never rewritten. So TLS still checks the certificate against the name (httpcore passes it
  as `server_hostname`), the `Host` header is the name, and the pool keys connections by name. A
  reused connection therefore went to an address checked for that same name.

**No proxy.** Behind a proxy the proxy does its own lookup, and the pin would hold only the connection
to the proxy. The fetcher's client reads no proxy from the environment (`trust_env=False`) and is given
none. If a proxy is ever needed, this check moves into it.

**What is not public.** An address is public when :mod:`ipaddress` calls it global and none of the
following applies:

* It is multicast. `is_global` calls `224.0.0.1` and `ff02::1` global.
* It is IPv4-compatible IPv6 (`::/96`, deprecated). `is_global` calls `::127.0.0.1` global.
* It is site-local IPv6 (`fec0::/10`, deprecated). `is_global` calls `fec0::1` global. Added by the
  PM's ruling of 2026-12-21.
* It carries a zone id (`fe80::1%eth0`). Only a link-scoped address has one.

An IPv4-mapped (`::ffff:0:0/96`) or NAT64 (`64:ff9b::/96`) address is judged by the IPv4 address
inside it. `is_global` calls `64:ff9b::7f00:1`, which is 127.0.0.1, global. Everything else comes
from `is_global` as the interpreter that `requires-python` names implements the IANA registries:
loopback, private, link-local (instance metadata included), shared address space, this-host,
reserved, documentation, benchmarking, unique local, 6to4 and Teredo.
`tests/integrations/test_public_addresses.py` pins each range by hand, so a Python release that
changes the stdlib's table shows up as a failing row.
"""

from __future__ import annotations

import asyncio
import ipaddress
import socket
import time
from collections.abc import Awaitable, Callable, Generator, Iterable, Sequence
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from typing import Final, cast

import httpcore
import httpx

__all__ = [
    "CheckedHost",
    "IpAddress",
    "PinnedNetworkBackend",
    "PinnedTransport",
    "Resolver",
    "SystemResolver",
    "is_public_address",
    "pinned_to",
]

type IpAddress = ipaddress.IPv4Address | ipaddress.IPv6Address

type Resolver = Callable[[str, int], Awaitable[Sequence[IpAddress]]]
"""Looks up a host name for a port: its addresses, or `OSError` (`socket.gaierror`) when it has none."""

_IPV4_COMPATIBLE: Final = ipaddress.IPv6Network("::/96")
_NAT64_WELL_KNOWN: Final = ipaddress.IPv6Network("64:ff9b::/96")
_SITE_LOCAL: Final = ipaddress.IPv6Network("fec0::/10")


def is_public_address(address: IpAddress) -> bool:
    """Whether the fetcher may connect to `address`; the module docstring gives the rule."""
    if isinstance(address, ipaddress.IPv6Address):
        if address.scope_id is not None:
            return False
        if address.ipv4_mapped is not None:
            return is_public_address(address.ipv4_mapped)
        if address in _NAT64_WELL_KNOWN:
            return is_public_address(ipaddress.IPv4Address(int(address) & 0xFFFFFFFF))
        if address in _IPV4_COMPATIBLE or address in _SITE_LOCAL:
            return False
    return address.is_global and not address.is_multicast


@dataclass(frozen=True, slots=True)
class CheckedHost:
    """A host as httpcore will ask to connect to it (lower case, IDNA), and the addresses checked for it.

    `addresses` is empty when nothing was looked up: under a test's injected transport, which opens no
    connection, or for a URL with no host, which httpx refuses before connecting.
    """

    host: str
    addresses: tuple[IpAddress, ...]


_CHECKED: Final[ContextVar[CheckedHost | None]] = ContextVar("debate_core_checked_host", default=None)
"""The host and addresses checked for the request being sent in this task; `None` outside one."""


@contextmanager
def pinned_to(checked: CheckedHost) -> Generator[None]:
    """While the block runs, connections in this task may go to `checked`'s addresses, and nowhere else."""
    token = _CHECKED.set(checked)
    try:
        yield
    finally:
        _CHECKED.reset(token)


class SystemResolver:
    """The operating system's resolver, run in the event loop's thread pool.

    The fetcher bounds a lookup by its connect timeout. A lookup it stops waiting for finishes in its
    thread, which cannot be cancelled, and its answer is dropped.
    """

    def __repr__(self) -> str:
        return f"{type(self).__name__}()"

    async def __call__(self, host: str, port: int) -> Sequence[IpAddress]:
        """Each address `host` resolves to for a TCP connection on `port`, once, in the resolver's order."""
        answers = await asyncio.get_running_loop().getaddrinfo(host, port, type=socket.SOCK_STREAM)
        addresses: list[IpAddress] = []
        for family, _type, _proto, _canonname, sockaddr in answers:
            if family not in (socket.AF_INET, socket.AF_INET6):
                continue
            text = str(sockaddr[0])
            if family == socket.AF_INET6 and len(sockaddr) > 3 and sockaddr[3] and "%" not in text:
                text = f"{text}%{sockaddr[3]}"
            address = ipaddress.ip_address(text)
            if address not in addresses:
                addresses.append(address)
        return addresses


class PinnedNetworkBackend(httpcore.AsyncNetworkBackend):
    """Opens connections only to the addresses checked for the request being sent; never looks a name up.

    `inner` opens the real connection to an address. It is httpcore's anyio backend, or a test's
    stand-in that opens no socket.
    """

    def __init__(self, inner: httpcore.AsyncNetworkBackend | None = None) -> None:
        # httpcore exports a stand-in AnyIOBackend, not a backend, when anyio is absent; the checker
        # sees both. httpx depends on anyio, so here it is always the real one.
        self._inner = (
            inner if inner is not None else cast(httpcore.AsyncNetworkBackend, httpcore.AnyIOBackend())
        )

    async def connect_tcp(
        self,
        host: str,
        port: int,
        timeout: float | None = None,
        local_address: str | None = None,
        socket_options: Iterable[httpcore.SOCKET_OPTION] | None = None,
    ) -> httpcore.AsyncNetworkStream:
        checked = _CHECKED.get()
        if checked is None or checked.host != host.lower() or not checked.addresses:
            raise httpcore.ConnectError(
                f"no address was checked for {host} in this request; nothing is opened"
            )
        deadline = None if timeout is None else time.monotonic() + timeout
        failure: httpcore.ConnectError | httpcore.ConnectTimeout | None = None
        for address in checked.addresses:
            remaining = None if deadline is None else deadline - time.monotonic()
            if remaining is not None and remaining <= 0:
                raise httpcore.ConnectTimeout(f"no checked address for {host} answered in time")
            try:
                return await self._inner.connect_tcp(
                    str(address),
                    port,
                    timeout=remaining,
                    local_address=local_address,
                    socket_options=socket_options,
                )
            except (httpcore.ConnectError, httpcore.ConnectTimeout) as error:
                failure = error
        assert failure is not None
        raise failure

    async def connect_unix_socket(
        self,
        path: str,
        timeout: float | None = None,
        socket_options: Iterable[httpcore.SOCKET_OPTION] | None = None,
    ) -> httpcore.AsyncNetworkStream:
        raise httpcore.ConnectError("the article fetcher never opens a unix socket")

    async def sleep(self, seconds: float) -> None:
        await self._inner.sleep(seconds)


class PinnedTransport(httpx.AsyncHTTPTransport):
    """httpx's HTTP/1.1 transport, its connection pool built over a :class:`PinnedNetworkBackend`.

    httpx offers no argument for a network backend, so the pool it builds is replaced. Its attribute,
    `_pool`, is httpx's own: if a later httpx stops building one, construction fails here rather than
    leaving httpx's unpinned pool in place. The certificate store is certifi's, as httpx's default, and
    the environment's TLS variables are not read, as the client reads no other.
    """

    def __init__(self, backend: PinnedNetworkBackend) -> None:
        super().__init__(trust_env=False)
        if not isinstance(vars(self).get("_pool"), httpcore.AsyncConnectionPool):
            raise RuntimeError(
                "httpx.AsyncHTTPTransport no longer builds its connection pool as `_pool`; "
                "the article fetcher cannot pin its connections to checked addresses"
            )
        self._pool = httpcore.AsyncConnectionPool(
            ssl_context=httpx.create_ssl_context(trust_env=False),
            max_connections=100,
            max_keepalive_connections=20,
            keepalive_expiry=5.0,
            http1=True,
            http2=False,
            network_backend=backend,
        )

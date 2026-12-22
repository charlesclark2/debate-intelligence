"""SKELETON for the red run (v1-e42-t07): every signature, no rule. Replaced before the green run."""

from __future__ import annotations

import ipaddress
from collections.abc import Awaitable, Callable, Iterable, Iterator, Sequence
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from typing import Final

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


@dataclass(frozen=True, slots=True)
class CheckedHost:
    host: str
    addresses: tuple[IpAddress, ...]


_CHECKED: Final[ContextVar[CheckedHost | None]] = ContextVar("debate_core_checked_host", default=None)


@contextmanager
def pinned_to(checked: CheckedHost) -> Iterator[None]:
    token = _CHECKED.set(checked)
    try:
        yield
    finally:
        _CHECKED.reset(token)


def is_public_address(address: IpAddress) -> bool:
    return True


class SystemResolver:
    async def __call__(self, host: str, port: int) -> Sequence[IpAddress]:
        return ()


class PinnedNetworkBackend(httpcore.AsyncNetworkBackend):
    def __init__(self, inner: httpcore.AsyncNetworkBackend | None = None) -> None:
        self._inner = inner if inner is not None else httpcore.AnyIOBackend()

    async def connect_tcp(
        self,
        host: str,
        port: int,
        timeout: float | None = None,
        local_address: str | None = None,
        socket_options: Iterable[httpcore.SOCKET_OPTION] | None = None,
    ) -> httpcore.AsyncNetworkStream:
        return await self._inner.connect_tcp(host, port, timeout, local_address, socket_options)

    async def connect_unix_socket(
        self,
        path: str,
        timeout: float | None = None,
        socket_options: Iterable[httpcore.SOCKET_OPTION] | None = None,
    ) -> httpcore.AsyncNetworkStream:
        return await self._inner.connect_unix_socket(path, timeout, socket_options)

    async def sleep(self, seconds: float) -> None:
        await self._inner.sleep(seconds)


class PinnedTransport(httpx.AsyncHTTPTransport):
    def __init__(self, backend: PinnedNetworkBackend) -> None:
        super().__init__(trust_env=False)
        self._pool = httpcore.AsyncConnectionPool(
            ssl_context=httpx.create_ssl_context(trust_env=False), network_backend=backend
        )

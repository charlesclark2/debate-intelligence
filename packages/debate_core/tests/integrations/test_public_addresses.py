"""Which addresses are public, the system resolver, and the backend that keeps to them (v1-e42-t07).

The table is written by hand from the IANA special-purpose registries and the PM's rulings of
2026-12-21, not from what `ipaddress` answers: four of its rows (`224.0.0.1`, `ff02::1`,
`::127.0.0.1`, `64:ff9b::7f00:1`) and `fec0::1` are ones `is_global` alone calls public.

No name is looked up here: the system resolver runs against a patched `getaddrinfo`, and the
backend wraps a recording stand-in that opens no socket.
"""

from __future__ import annotations

import asyncio
import socket
from collections.abc import Iterable
from ipaddress import ip_address
from typing import Any

import httpcore
import pytest

from debate_core.integrations import public_addresses
from debate_core.integrations.public_addresses import (
    CheckedHost,
    PinnedNetworkBackend,
    SystemResolver,
    is_public_address,
    pinned_to,
)

pytestmark = pytest.mark.anyio


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


NOT_PUBLIC = [
    ("0.0.0.0", "this host"),
    ("127.0.0.1", "loopback"),
    ("127.255.255.254", "loopback, top of the range"),
    ("10.1.2.3", "private"),
    ("172.16.0.1", "private"),
    ("172.31.255.255", "private, top of the range"),
    ("192.168.1.1", "private"),
    ("169.254.169.254", "link-local: EC2 and Lambda instance metadata"),
    ("169.254.170.2", "link-local: ECS task metadata"),
    ("100.64.0.0", "shared address space, first address"),
    ("100.127.255.255", "shared address space, last address"),
    ("192.0.2.1", "documentation"),
    ("198.18.0.1", "benchmarking"),
    ("240.0.0.1", "reserved"),
    ("255.255.255.255", "broadcast"),
    ("224.0.0.1", "multicast, which is_global calls public"),
    ("239.1.1.1", "multicast, administratively scoped"),
    ("::", "unspecified"),
    ("::1", "loopback"),
    ("::127.0.0.1", "IPv4-compatible, which is_global calls public"),
    ("::8.8.8.8", "IPv4-compatible, deprecated even around a public address"),
    ("::ffff:127.0.0.1", "IPv4-mapped loopback"),
    ("::ffff:10.0.0.1", "IPv4-mapped private"),
    ("::ffff:169.254.169.254", "IPv4-mapped instance metadata"),
    ("64:ff9b::7f00:1", "NAT64 around 127.0.0.1, which is_global calls public"),
    ("64:ff9b::a9fe:a9fe", "NAT64 around 169.254.169.254"),
    ("fe80::1", "link-local"),
    ("fe80::1%eth0", "link-local with a zone id"),
    ("2606:4700::1111%en0", "a zone id on any address: only link-scoped addresses carry one"),
    ("fc00::1", "unique local"),
    ("fd00:ec2::254", "unique local: EC2's IPv6 instance metadata"),
    ("fec0::1", "site-local (deprecated), which is_global calls public"),
    ("feff:ffff::1", "site-local, top of the range"),
    ("ff02::1", "multicast, link-local scope, which is_global calls public"),
    ("ff0e::1", "multicast, global scope"),
    ("2002:7f00:1::1", "6to4 around 127.0.0.1"),
    ("2002:808:808::1", "6to4 around a public address: the whole of 2002::/16 is refused"),
    ("2001:0:4136:e378:8000:63bf:80ff:fffe", "Teredo"),
    ("2001:db8::1", "documentation"),
]

PUBLIC = [
    ("8.8.8.8", "a public resolver"),
    ("93.184.215.14", "a public web server"),
    ("100.63.255.255", "just below the shared address space"),
    ("100.128.0.0", "just above the shared address space"),
    ("172.32.0.1", "just above 172.16.0.0/12"),
    ("2606:4700::1111", "a public IPv6 address"),
    ("::ffff:8.8.8.8", "IPv4-mapped public: judged by the address inside"),
    ("64:ff9b::808:808", "NAT64 around a public address: judged by the address inside"),
]


@pytest.mark.parametrize(("text", "why"), NOT_PUBLIC, ids=[text for text, _ in NOT_PUBLIC])
def test_these_addresses_are_not_public(text: str, why: str) -> None:
    assert is_public_address(ip_address(text)) is False, why


@pytest.mark.parametrize(("text", "why"), PUBLIC, ids=[text for text, _ in PUBLIC])
def test_these_addresses_are_public(text: str, why: str) -> None:
    assert is_public_address(ip_address(text)) is True, why


# --------------------------------------------------------------------------------------------
# The system resolver, on a patched getaddrinfo
# --------------------------------------------------------------------------------------------


def patch_getaddrinfo(
    monkeypatch: pytest.MonkeyPatch, answer: list[tuple[Any, ...]] | Exception
) -> list[Any]:
    calls: list[Any] = []

    async def getaddrinfo(_loop: Any, host: str, port: int, **kwargs: Any) -> list[tuple[Any, ...]]:
        calls.append((host, port, kwargs))
        if isinstance(answer, Exception):
            raise answer
        return answer

    monkeypatch.setattr(asyncio.BaseEventLoop, "getaddrinfo", getaddrinfo)
    return calls


async def test_the_system_resolver_returns_each_address_once_in_the_order_given(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = patch_getaddrinfo(
        monkeypatch,
        [
            (socket.AF_INET6, socket.SOCK_STREAM, 6, "", ("2606:4700::1111", 443, 0, 0)),
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.215.14", 443)),
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.215.14", 443)),
            (socket.AF_INET6, socket.SOCK_STREAM, 6, "", ("fe80::1", 443, 0, 4)),
        ],
    )

    addresses = await SystemResolver()("news.example.org", 443)

    assert [str(address) for address in addresses] == ["2606:4700::1111", "93.184.215.14", "fe80::1%4"]
    assert calls == [("news.example.org", 443, {"type": socket.SOCK_STREAM})]


async def test_the_system_resolver_lets_a_lookup_failure_through(monkeypatch: pytest.MonkeyPatch) -> None:
    patch_getaddrinfo(monkeypatch, socket.gaierror(socket.EAI_NONAME, "nodename nor servname provided"))

    with pytest.raises(socket.gaierror):
        await SystemResolver()("nowhere.example.org", 443)


# --------------------------------------------------------------------------------------------
# The pinned backend fails closed
# --------------------------------------------------------------------------------------------


class MonotonicClock:
    """Stands in for the `time` module the backend reads its deadline from."""

    def __init__(self) -> None:
        self.now = 1000.0

    def monotonic(self) -> float:
        return self.now


class RecordingBackend(httpcore.AsyncNetworkBackend):
    """Stands in for the real network: records where it was asked to connect, opens nothing."""

    def __init__(
        self, refuse: Iterable[str] = (), *, clock: MonotonicClock | None = None, refusal_takes: float = 0.0
    ) -> None:
        self.asked: list[tuple[str, int, float | None]] = []
        self.refuse = set(refuse)
        self.clock = clock
        self.refusal_takes = refusal_takes

    async def connect_tcp(
        self,
        host: str,
        port: int,
        timeout: float | None = None,
        local_address: str | None = None,
        socket_options: Iterable[httpcore.SOCKET_OPTION] | None = None,
    ) -> httpcore.AsyncNetworkStream:
        self.asked.append((host, port, timeout))
        if host in self.refuse:
            if self.clock is not None:
                self.clock.now += self.refusal_takes
            raise httpcore.ConnectError(f"{host} refused")
        return httpcore.AsyncMockStream([])

    async def connect_unix_socket(
        self,
        path: str,
        timeout: float | None = None,
        socket_options: Iterable[httpcore.SOCKET_OPTION] | None = None,
    ) -> httpcore.AsyncNetworkStream:
        raise AssertionError("never asked for")

    async def sleep(self, seconds: float) -> None:
        return None


CHECKED = CheckedHost("news.example.org", (ip_address("93.184.215.14"), ip_address("8.8.8.8")))


async def test_the_backend_refuses_a_connection_when_nothing_was_checked_for_this_request() -> None:
    inner = RecordingBackend()

    with pytest.raises(httpcore.ConnectError):
        await PinnedNetworkBackend(inner).connect_tcp("news.example.org", 443, timeout=5)

    assert inner.asked == [], "it neither connects nor looks the name up"


async def test_the_backend_refuses_a_host_other_than_the_one_checked_for_this_request() -> None:
    inner = RecordingBackend()

    with pinned_to(CHECKED), pytest.raises(httpcore.ConnectError):
        await PinnedNetworkBackend(inner).connect_tcp("intranet.example.net", 443, timeout=5)

    assert inner.asked == []


async def test_the_backend_refuses_a_checked_host_with_no_addresses() -> None:
    inner = RecordingBackend()

    with pinned_to(CheckedHost("news.example.org", ())), pytest.raises(httpcore.ConnectError):
        await PinnedNetworkBackend(inner).connect_tcp("news.example.org", 443, timeout=5)

    assert inner.asked == []


async def test_the_backend_connects_to_the_checked_addresses_in_order_until_one_answers(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    clock = MonotonicClock()
    monkeypatch.setattr(public_addresses, "time", clock)
    inner = RecordingBackend(refuse={"93.184.215.14"}, clock=clock, refusal_takes=2.0)

    with pinned_to(CHECKED):
        await PinnedNetworkBackend(inner).connect_tcp("NEWS.example.org", 443, timeout=5)

    assert inner.asked == [("93.184.215.14", 443, 5.0), ("8.8.8.8", 443, 3.0)], (
        "in order, and the second address gets what the first left of the one connect timeout"
    )


async def test_the_backend_stops_when_the_connect_timeout_is_spent(monkeypatch: pytest.MonkeyPatch) -> None:
    clock = MonotonicClock()
    monkeypatch.setattr(public_addresses, "time", clock)
    inner = RecordingBackend(refuse={"93.184.215.14"}, clock=clock, refusal_takes=5.0)

    with pinned_to(CHECKED), pytest.raises(httpcore.ConnectTimeout):
        await PinnedNetworkBackend(inner).connect_tcp("news.example.org", 443, timeout=5)

    assert [host for host, _, _ in inner.asked] == ["93.184.215.14"]


async def test_the_backend_raises_the_last_failure_when_no_checked_address_answers() -> None:
    inner = RecordingBackend(refuse={"93.184.215.14", "8.8.8.8"})

    with pinned_to(CHECKED), pytest.raises(httpcore.ConnectError, match="8.8.8.8"):
        await PinnedNetworkBackend(inner).connect_tcp("news.example.org", 443, timeout=5)

    assert len(inner.asked) == 2


async def test_the_backend_never_opens_a_unix_socket() -> None:
    with pinned_to(CHECKED), pytest.raises(httpcore.ConnectError):
        await PinnedNetworkBackend(RecordingBackend()).connect_unix_socket("/var/run/docker.sock")


async def test_the_checked_answer_is_gone_once_the_request_ends() -> None:
    inner = RecordingBackend()
    backend = PinnedNetworkBackend(inner)

    with pinned_to(CHECKED):
        await backend.connect_tcp("news.example.org", 443, timeout=5)
    with pytest.raises(httpcore.ConnectError):
        await backend.connect_tcp("news.example.org", 443, timeout=5)

    assert len(inner.asked) == 1

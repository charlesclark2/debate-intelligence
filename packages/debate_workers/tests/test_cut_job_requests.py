"""Every request a student's link causes goes through the address check (`v1-e42-t02`, ac6).

The job runs whole, on the fetcher the function runs: its own connection pool, over a resolver and a network
that are this file's. :class:`EveryOtherWayOut` stands on every other way a Python process has of reaching a
network. It writes down who tried and refuses them, since the pipeline swallows some failures. The one named
exception is Crossref's lookup of the page's DOI, whose host is fixed (`test_crossref_doi.py`).
"""

from __future__ import annotations

import contextlib
import ipaddress
import socket
import subprocess
import urllib.request
from collections.abc import Callable, Iterable, Sequence
from typing import Any, Final

import httpcore
import httpx
import pytest
import urllib3.connectionpool
from tests.fixtures.http.cassettes import cassette_names, load_cassette

from debate_core.application.cut_jobs.record import CutFailure, CutState
from debate_core.integrations.page_metadata import PageMetadata
from debate_core.integrations.public_addresses import PinnedTransport

from .cut_worker_world import JOURNAL_PDF, NEWS_PAGE, CutWorkerWorld

PUBLIC: Final = ipaddress.ip_address("93.184.216.34")
PRIVATE: Final = ipaddress.ip_address("10.0.0.7")


class RecordedNetwork(httpcore.AsyncNetworkBackend):
    """The network beneath the fetcher: it answers from the cassettes, and keeps every address dialled."""

    def __init__(self) -> None:
        self.dialled: list[str] = []
        self.asked: list[str] = []
        self.answers = {
            interaction.url: interaction
            for name in cassette_names()
            for interaction in load_cassette(name).interactions
        }

    async def connect_tcp(
        self,
        host: str,
        port: int,
        timeout: float | None = None,  # noqa: ASYNC109 - httpcore's signature
        local_address: str | None = None,
        socket_options: Iterable[httpcore.SOCKET_OPTION] | None = None,
    ) -> httpcore.AsyncNetworkStream:
        self.dialled.append(host)
        return _Conversation(self, "https" if port == 443 else "http")


class _Conversation(httpcore.AsyncNetworkStream):
    def __init__(self, network: RecordedNetwork, scheme: str) -> None:
        self._network = network
        self._scheme = scheme
        self._answer = b""

    async def start_tls(
        self,
        ssl_context: Any,
        server_hostname: str | None = None,
        timeout: float | None = None,  # noqa: ASYNC109 - httpcore's signature
    ) -> httpcore.AsyncNetworkStream:
        return self

    async def write(self, buffer: bytes, timeout: float | None = None) -> None:  # noqa: ASYNC109
        if not buffer.startswith(b"GET "):
            return
        head = buffer.decode("ascii").split("\r\n")
        host = next(line[6:] for line in head if line.lower().startswith("host: "))
        url = f"{self._scheme}://{host}{head[0].split(' ')[1]}"
        self._network.asked.append(url)
        found = self._network.answers[url]
        headers = "".join(f"{name}: {value}\r\n" for name, value in found.headers)
        self._answer = (
            f"HTTP/1.1 {found.status_code} Recorded\r\n{headers}content-length: {len(found.body)}\r\n\r\n"
        ).encode() + found.body

    async def read(self, max_bytes: int, timeout: float | None = None) -> bytes:  # noqa: ASYNC109
        taken, self._answer = self._answer[:max_bytes], self._answer[max_bytes:]
        return taken

    async def aclose(self) -> None:
        return None


class EveryOtherWayOut:
    """Refuses and writes down every use of a network but the fetcher's own pool."""

    def __init__(self, monkeypatch: pytest.MonkeyPatch) -> None:
        self.tried: list[str] = []
        for owner, name in (
            (socket, "getaddrinfo"),
            (socket, "gethostbyname"),
            (socket, "create_connection"),
            (httpx.HTTPTransport, "handle_request"),
            (urllib3.connectionpool.HTTPConnectionPool, "urlopen"),
            (urllib.request.OpenerDirector, "open"),
            (subprocess.Popen, "__init__"),
        ):
            monkeypatch.setattr(owner, name, self._refusing(name))
        send = httpx.AsyncHTTPTransport.handle_async_request

        async def only_pinned(transport: httpx.AsyncHTTPTransport, request: httpx.Request) -> httpx.Response:
            if not isinstance(transport, PinnedTransport):
                self.tried.append("httpx.AsyncClient")
                raise httpx.ConnectError("another way out")
            return await send(transport, request)

        monkeypatch.setattr(httpx.AsyncHTTPTransport, "handle_async_request", only_pinned)

    def _refusing(self, name: str) -> Callable[..., Any]:
        def refuse(*arguments: object, **named: object) -> None:
            self.tried.append(name)
            raise OSError("another way out")

        return refuse


def refuse_the_search(request: httpx.Request) -> httpx.Response:
    raise AssertionError(f"a link's job asked a search provider: {request.url.host}")


@pytest.fixture
def network() -> RecordedNetwork:
    return RecordedNetwork()


def seams_over(network: RecordedNetwork, looked_up: list[str], address: Any = PUBLIC) -> dict[str, Any]:
    async def resolve(host: str, port: int) -> Sequence[Any]:
        looked_up.append(host)
        return [address]

    return {
        "article_transport": None,
        "resolver": resolve,
        "network_backend": network,
        "discovery_transport": httpx.MockTransport(refuse_the_search),
    }


@pytest.mark.parametrize("link", [NEWS_PAGE, JOURNAL_PDF], ids=["a-page", "a-pdf-with-a-doi"])
def test_a_cut_job_from_a_link_makes_every_request_through_the_address_check(
    cut_world: CutWorkerWorld, network: RecordedNetwork, monkeypatch: pytest.MonkeyPatch, link: str
) -> None:
    cut_world.queue(link=link)
    looked_up: list[str] = []
    worker = cut_world.worker(**seams_over(network, looked_up))
    others = EveryOtherWayOut(monkeypatch)

    job = cut_world.run(worker)

    assert (job.state, job.failure) == (CutState.DONE, None)
    assert others.tried == []
    host = httpx.URL(link).host
    assert network.asked == [f"https://{host}/robots.txt", link]
    assert set(looked_up) == {host}
    assert set(network.dialled) == {str(PUBLIC)}
    asked_crossref = {request.url.host for request in cut_world.crossref.requests}
    assert asked_crossref == ({"api.crossref.org"} if link == JOURNAL_PDF else set())


def test_a_cut_job_whose_links_name_leads_inside_a_network_dials_nothing(
    cut_world: CutWorkerWorld, network: RecordedNetwork, monkeypatch: pytest.MonkeyPatch
) -> None:
    cut_world.queue(link=NEWS_PAGE)
    worker = cut_world.worker(**seams_over(network, [], PRIVATE))
    others = EveryOtherWayOut(monkeypatch)

    assert cut_world.run(worker).failure is CutFailure.LINK_NOT_ALLOWED
    assert (network.dialled, others.tried, cut_world.bedrock.calls) == ([], [], [])


@pytest.mark.parametrize(
    ("client", "seen"),
    [
        (lambda: httpx.get(NEWS_PAGE), "handle_request"),
        (lambda: urllib.request.urlopen(NEWS_PAGE), "open"),
        (lambda: socket.create_connection(("www.dailymeridian.example", 443)), "create_connection"),
        (lambda: urllib3.PoolManager().request("GET", NEWS_PAGE), "urlopen"),
        (lambda: subprocess.run(["curl", NEWS_PAGE], check=False), "__init__"),
    ],
    ids=["httpx", "urllib", "socket", "urllib3", "a-command"],
)
def test_a_second_client_put_into_a_cut_job_is_seen(
    cut_world: CutWorkerWorld,
    network: RecordedNetwork,
    monkeypatch: pytest.MonkeyPatch,
    client: Callable[[], object],
    seen: str,
) -> None:
    """The check above can fail: a citation step that asked for the page again, and hid that it could not."""
    reads = PageMetadata.read

    def and_asks_again(self: PageMetadata, *arguments: Any, **named: Any) -> Any:
        with contextlib.suppress(OSError, httpx.HTTPError):
            client()
        return reads(self, *arguments, **named)

    monkeypatch.setattr(PageMetadata, "read", and_asks_again)
    cut_world.queue(link=NEWS_PAGE)
    worker = cut_world.worker(**seams_over(network, []))
    others = EveryOtherWayOut(monkeypatch)

    assert cut_world.run(worker).state is CutState.DONE

    assert seen in others.tried

"""The feed providers: publisher RSS/Atom (`rss`) and Google News RSS, and the contract kit for both.

Every feed is hand-written in `packages/debate_core/tests/fixtures/discovery/feeds/` (its README says
what each one covers), and every expected mapping is written by hand from those bodies (working
agreement 6). Nothing here reaches the network: requests go to a respx router that serves the
recordings and refuses anything else.
"""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator, Callable, Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Final

import httpx
import pytest
import respx
from pydantic import SecretStr

from debate_core.application.errors import ProviderRateLimited, ProviderUnavailable
from debate_core.application.ports.providers import MultiQuerySearchProvider, SearchProvider
from debate_core.application.settings import HttpSettings, ProviderSettings, SearchProviderName
from debate_core.domain.discovery import CandidateResult, ProviderQuery
from debate_core.domain.search import SearchFilters
from debate_core.integrations.discovery import feed_history as feed_history_module
from debate_core.integrations.discovery import feeds as feeds_module
from debate_core.integrations.discovery.feed_cache import (
    CachedFeed,
    FeedCache,
    FileFeedCache,
    InMemoryFeedCache,
    cache_file_name,
)
from debate_core.integrations.discovery.feed_config import (
    FeedConfig,
    FeedReview,
    FeedSource,
    GoogleNewsConfig,
)
from debate_core.integrations.discovery.feed_history import (
    FeedHistory,
    FileFeedHistory,
    InMemoryFeedHistory,
    KeptEntry,
    KeptFeed,
    kept_entries,
    merged,
)
from debate_core.integrations.discovery.feed_parsing import MAX_SNIPPET_CHARS, FeedEntry
from debate_core.integrations.discovery.feeds import (
    PROVIDER_NAME,
    FeedProvider,
    feed_factory,
    in_window,
    matches_terms,
    query_terms,
)
from debate_core.integrations.discovery.google_news_rss import PROVIDER_NAME as GOOGLE_NEWS_PROVIDER_NAME
from debate_core.integrations.discovery.google_news_rss import (
    GoogleNewsRssProvider,
    PublisherHeadlines,
    candidate_from_item,
    google_news_factory,
    is_google_hosted,
    publisher_url_from_google_link,
    search_url,
)
from debate_core.integrations.discovery.redaction import PROTECTED_LOGGERS
from debate_core.integrations.discovery.registry import ProviderRegistry
from debate_core.testing.contracts.search_provider import (
    Recording,
    ReplayedProvider,
    ReplayFactory,
    SearchProviderContract,
    SentRequest,
    TransportFailure,
    load_recording,
)
from debate_core.testing.fakes.clock_and_ids import FixedClock

pytestmark = pytest.mark.anyio

FIXTURES: Final = Path(__file__).resolve().parents[2] / "fixtures" / "discovery" / "feeds"
VERSION: Final = "0.0.0-test"
CONTACT_EMAIL: Final = "feeds-coach@example.org"
OPENALEX_KEY: Final = "openalex-key-not-for-feeds-7d1a"
RSS_URL: Final = "https://news.example.org/rss/politics.xml"
ATOM_URL: Final = "https://www.example.com/atom/health.xml"
COURIER: Final = FeedSource(url=RSS_URL, publisher="Example Courier", review=FeedReview.AWAITING_COACH_REVIEW)
LEDGER: Final = FeedSource(url=ATOM_URL, publisher="Example Health Ledger", review=FeedReview.COACH_REVIEWED)
TOPIC: Final = FeedConfig(topic="health-insurance", description="The Policy topic.", feeds=(COURIER, LEDGER))
WINDOW: Final = SearchFilters(
    since=datetime(2026, 10, 1, tzinfo=UTC), until=datetime(2026, 10, 21, tzinfo=UTC), max_results=10
)


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
def bare_protected_loggers() -> Iterator[None]:
    """The protected loggers start with no filters, and get theirs back afterwards (working agreement 10)."""
    saved = {name: list(logging.getLogger(name).filters) for name in PROTECTED_LOGGERS}
    for name in PROTECTED_LOGGERS:
        logging.getLogger(name).filters.clear()
    yield
    for name, filters in saved.items():
        logging.getLogger(name).filters[:] = filters


def provider_settings() -> ProviderSettings:
    """`rss` enabled, beside credentials the feed providers are never given and must never surface."""
    return ProviderSettings(
        enabled=(SearchProviderName.RSS,),
        contact_email=SecretStr(CONTACT_EMAIL),
        openalex_api_key=SecretStr(OPENALEX_KEY),
    )


def build_feeds(
    transport: httpx.AsyncBaseTransport,
    *,
    topics: tuple[FeedConfig, ...] = (TOPIC,),
    cache: FeedCache | None = None,
    clock: FixedClock | None = None,
    history: FeedHistory | None = None,
) -> FeedProvider:
    """The feed provider exactly as the registry builds it, over `transport`."""
    factory = feed_factory(
        HttpSettings(),
        version=VERSION,
        clock=clock or FixedClock(),
        topics=topics,
        cache=cache if cache is not None else InMemoryFeedCache(),
        history=history,
        transport=transport,
    )
    return factory(provider_settings())


def replay_with_respx(
    build: Callable[[httpx.AsyncBaseTransport], SearchProvider], seen: list[httpx.Request] | None = None
) -> ReplayFactory:
    """Serve a recording's exchanges through respx, and nothing else.

    A copy of the FakeProvider binding's (`test_fake_provider.py`), as OpenAlex's is: the adapter is
    built from a transport, so that the factory's own client is the one under test, and every
    request is kept in `seen` when given, so that a test can read its headers. Transport failures
    are raised here rather than as respx side effects, because respx re-raises a side effect `from`
    an error that quotes the matched route.
    """

    def replay(recording: Recording) -> ReplayedProvider:
        router = respx.MockRouter(assert_all_called=False, assert_all_mocked=True)
        failures: dict[SentRequest, TransportFailure] = {}
        for exchange in recording.exchanges:
            if exchange.failure is not None:
                failures[SentRequest(exchange.method.upper(), exchange.url)] = exchange.failure
            elif exchange.response is not None:
                answer = exchange.response
                router.route(method=exchange.method, url=exchange.url).return_value = httpx.Response(
                    answer.status, headers=answer.headers, content=answer.body
                )
        sent: list[SentRequest] = []

        async def transport(request: httpx.Request) -> httpx.Response:
            this = SentRequest(request.method, str(request.url))
            sent.append(this)
            if seen is not None:
                seen.append(request)
            failure = failures.get(this)
            if failure is TransportFailure.TIMEOUT:
                raise httpx.ReadTimeout("timed out", request=request)
            if failure is TransportFailure.CONNECTION_ERROR:
                raise httpx.ConnectError("connection refused", request=request)
            return await router.async_handler(request)

        return ReplayedProvider(build(httpx.MockTransport(transport)), lambda: tuple(sent))

    return replay


def recording(name: str) -> Recording:
    return load_recording(FIXTURES / f"{name}.json")


def serving(answers: dict[str, httpx.Response]) -> httpx.MockTransport:
    """A transport that answers each URL in `answers` and fails the test on any other."""

    def handle(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        assert url in answers, f"unexpected request to {url}"
        return answers[url]

    return httpx.MockTransport(handle)


def feed_response(name: str, **headers: str) -> httpx.Response:
    return httpx.Response(200, headers=headers, content=(FIXTURES / name).read_bytes())


def an_entry(title: str, snippet: str | None = None, published_at: datetime | None = None) -> FeedEntry:
    return FeedEntry(title=title, link="https://a.example.org/x", snippet=snippet, published_at=published_at)


async def chunks(*parts: bytes) -> AsyncIterator[bytes]:
    """A body with no declared length, so that only counting it as it arrives can catch its size."""
    for part in parts:
        yield part


def dumped(results: tuple[CandidateResult, ...]) -> list[dict[str, object]]:
    return [result.model_dump(mode="json") for result in results]


# --------------------------------------------------------------------------------------------
# Which feed entries are kept
# --------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("query", "terms"),
    [
        ("health insurance", ("health", "insurance")),
        ('"health insurance" Medicaid', ("health insurance", "medicaid")),
        ("  HEALTH   Insurance ", ("health", "insurance")),
        ('""', ()),
    ],
)
def test_feed_query_terms_are_quoted_phrases_then_words_folded(query: str, terms: tuple[str, ...]) -> None:
    assert query_terms(query) == terms


@pytest.mark.parametrize(
    ("title", "snippet", "query", "kept"),
    [
        ("Health insurance subsidies", None, "health insurance", True),
        ("Subsidies", "Health and dental insurance", "health insurance", True),
        ("Subsidies", "Health and dental insurance", '"health insurance"', False),
        ("Health Insurance, explained", None, '"health insurance"', True),
        ("Reinsurance pool and health costs", "Reinsurance only.", "health insurance", False),
        ("Healthy insurance markets", None, "health insurance", False),
        ("Health insurance", None, "health insurance medicaid", False),
        ("Anything at all", None, '""', True),
    ],
)
def test_a_feed_entry_is_kept_when_every_term_is_a_whole_word_in_title_or_snippet(
    title: str, snippet: str | None, query: str, kept: bool
) -> None:
    assert matches_terms(an_entry(title, snippet), query_terms(query)) is kept


@pytest.mark.parametrize(
    ("title", "snippet", "kept"),
    [
        ("Senate election forecast", None, True),
        ("Election night in the Senate", None, True),
        ("Senate", "Who wins the election", True),
        ("Senate vote count on the stopgap", None, False),
        ("Election forecast", None, False),
        ("Senate elections ahead", None, False),
    ],
)
def test_a_digest_templates_two_words_are_both_required_by_the_same_every_word_rule(
    title: str, snippet: str | None, kept: bool
) -> None:
    """v1-e08-t25, the PM's ruling of 2026-11-12: `daily` asks shorter queries, and the feeds' rule is
    unchanged. `Senate election` keeps an entry only with both words, whole, anywhere in its title or
    snippet, never one with only `Senate`."""
    assert query_terms("Senate election") == ("senate", "election")
    assert matches_terms(an_entry(title, snippet), query_terms("Senate election")) is kept


@pytest.mark.parametrize(
    ("published_at", "inside"),
    [
        (datetime(2026, 10, 1, tzinfo=UTC), True),
        (datetime(2026, 10, 21, tzinfo=UTC), True),
        (datetime(2026, 9, 30, 23, 59, 59, tzinfo=UTC), False),
        (datetime(2026, 10, 21, 0, 0, 1, tzinfo=UTC), False),
        (None, False),
    ],
)
def test_a_feed_window_includes_both_ends_and_never_an_undated_entry(
    published_at: datetime | None, inside: bool
) -> None:
    assert in_window(published_at, WINDOW) is inside


def test_with_no_feed_window_every_entry_is_inside_dated_or_not() -> None:
    assert in_window(None, SearchFilters()) is True
    assert in_window(datetime(1999, 1, 1, tzinfo=UTC), SearchFilters()) is True
    assert in_window(None, SearchFilters(since=datetime(2026, 10, 1, tzinfo=UTC))) is False
    assert in_window(None, SearchFilters(until=datetime(2026, 10, 1, tzinfo=UTC))) is False


# --------------------------------------------------------------------------------------------
# The feed provider
# --------------------------------------------------------------------------------------------


async def test_the_feed_recording_maps_to_news_candidates_newest_first() -> None:
    replayed = replay_with_respx(build_feeds)(recording("feeds_search"))
    response = await replayed.provider.search(ProviderQuery(query="health insurance", filters=WINDOW))
    assert dumped(response.results) == dumped(recording("feeds_search").expected)
    assert {result.source_type.value for result in response.results} == {"news"}
    assert all(
        result.published_at is not None and result.published_at.tzinfo is not None
        for result in response.results
    )


async def test_feed_snippets_never_carry_feed_content_and_never_pass_500_characters() -> None:
    long_summary = "<p>" + "Premiums rise in every state. " * 40 + "</p>"
    feed = (
        '<rss version="2.0" xmlns:content="http://purl.org/rss/1.0/modules/content/"><channel><item>'
        "<title>Health insurance premiums</title><link>https://a.example.org/premiums</link>"
        f"<description><![CDATA[{long_summary}]]></description>"
        "<content:encoded><![CDATA[FULL ARTICLE TEXT FROM THE FEED]]></content:encoded>"
        "</item></channel></rss>"
    ).encode()
    provider = build_feeds(
        serving({RSS_URL: httpx.Response(200, content=feed)}),
        topics=(FeedConfig(topic="t", description="T.", feeds=(COURIER,)),),
    )
    response = await provider.search(ProviderQuery(query="health insurance"))
    (only,) = response.results
    assert only.snippet is not None
    assert len(only.snippet) <= MAX_SNIPPET_CHARS
    assert only.snippet.startswith("Premiums rise in every state.")
    assert "FULL ARTICLE TEXT" not in only.model_dump_json()


async def test_with_no_feed_window_undated_entries_are_kept_and_listed_last() -> None:
    transport = serving(
        {RSS_URL: feed_response("publisher_rss.xml"), ATOM_URL: feed_response("publisher_atom.xml")}
    )
    response = await build_feeds(transport).search(
        ProviderQuery(query="health insurance", filters=SearchFilters(max_results=50))
    )
    titles = [result.title for result in response.results]
    undated = [result.title for result in response.results if result.published_at is None]
    assert undated == [
        "Undated health insurance explainer",
        "UK health insurance comparison",
        "Health insurance glossary",
        "Health insurance with a date and no offset",
    ]
    assert titles[-len(undated) :] == undated
    assert "Health insurance rules from last year" in titles


async def test_a_feed_listing_one_link_twice_yields_it_once() -> None:
    transport = serving(
        {RSS_URL: feed_response("publisher_rss.xml"), ATOM_URL: feed_response("publisher_atom.xml")}
    )
    response = await build_feeds(transport).search(
        ProviderQuery(query="subsidy", filters=SearchFilters(max_results=50))
    )
    assert [result.provider_record_id for result in response.results] == ["courier-1001"]


async def test_feed_results_are_cut_to_max_results_after_ordering() -> None:
    replayed = replay_with_respx(build_feeds)(recording("feeds_search"))
    filters = WINDOW.model_copy(update={"max_results": 3})
    response = await replayed.provider.search(ProviderQuery(query="health insurance", filters=filters))
    assert [result.provider_record_id for result in response.results] == [
        "courier-1001",
        "tag:example.com,2026:mergers",
        "courier-1002",
    ]


async def test_feed_conditional_get_sends_validators_and_a_304_reuses_the_entries_unparsed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    cache = InMemoryFeedCache()
    seen: list[httpx.Request] = []
    query = ProviderQuery(query="health insurance", filters=WINDOW)
    first = replay_with_respx(lambda transport: build_feeds(transport, cache=cache), seen)(
        recording("feeds_search")
    )
    fresh = await first.provider.search(query)
    assert all("if-none-match" not in request.headers for request in seen)
    assert all("if-modified-since" not in request.headers for request in seen)

    def must_not_parse(body: bytes) -> object:
        raise AssertionError("a 304 must not parse anything")

    monkeypatch.setattr(feeds_module, "parse_feed", must_not_parse)
    seen.clear()
    second = replay_with_respx(lambda transport: build_feeds(transport, cache=cache), seen)(
        recording("feeds_not_modified")
    )
    again = await second.provider.search(query)
    sent = {str(request.url): request.headers for request in seen}
    assert sent[RSS_URL].get("if-none-match") == '"courier-v1"'
    assert "if-modified-since" not in sent[RSS_URL]
    assert sent[ATOM_URL].get("if-modified-since") == "Tue, 20 Oct 2026 13:00:00 GMT"
    assert "if-none-match" not in sent[ATOM_URL]
    assert dumped(again.results) == dumped(fresh.results) == dumped(recording("feeds_not_modified").expected)
    assert not again.partial


async def test_feed_conditional_get_survives_a_new_process_through_the_file_cache(tmp_path: Path) -> None:
    query = ProviderQuery(query="health insurance", filters=WINDOW)
    first = replay_with_respx(lambda transport: build_feeds(transport, cache=FileFeedCache(tmp_path)))
    await first(recording("feeds_search")).provider.search(query)
    seen: list[httpx.Request] = []
    second = replay_with_respx(lambda transport: build_feeds(transport, cache=FileFeedCache(tmp_path)), seen)
    response = await second(recording("feeds_not_modified")).provider.search(query)
    assert dumped(response.results) == dumped(recording("feeds_search").expected)
    assert {request.headers.get("if-none-match") for request in seen} == {'"courier-v1"', None}
    stored = "".join(path.read_text(encoding="utf-8") for path in tmp_path.iterdir())
    assert "FULL ARTICLE TEXT" not in stored


async def test_a_feed_304_with_nothing_cached_is_a_failure_not_an_empty_feed() -> None:
    topics = (FeedConfig(topic="t", description="T.", feeds=(COURIER,)),)
    provider = build_feeds(serving({RSS_URL: httpx.Response(304)}), topics=topics)
    with pytest.raises(ProviderUnavailable, match="nothing cached"):
        await provider.search(ProviderQuery(query="health insurance"))


async def test_one_feed_rate_limited_makes_the_answer_partial_and_names_the_publisher() -> None:
    replayed = replay_with_respx(build_feeds)(recording("feeds_rate_limited"))
    response = await replayed.provider.search(ProviderQuery(query="health insurance", filters=WINDOW))
    assert response.partial
    assert response.error == "1 of 2 feeds failed: Example Courier: HTTP 429 (retry after 600.0s)"
    assert dumped(response.results) == dumped(recording("feeds_rate_limited").expected)
    assert [request.url for request in replayed.sent()].count(RSS_URL) == 1


async def test_the_only_feed_rate_limited_raises_with_its_retry_after() -> None:
    topics = (FeedConfig(topic="t", description="T.", feeds=(COURIER,)),)
    transport = serving({RSS_URL: httpx.Response(429, headers={"Retry-After": "600"})})
    with pytest.raises(ProviderRateLimited) as raised:
        await build_feeds(transport, topics=topics).search(ProviderQuery(query="health insurance"))
    assert raised.value.retry_after_seconds == 600


async def test_when_every_feed_fails_the_first_failure_is_raised() -> None:
    transport = serving({RSS_URL: httpx.Response(503), ATOM_URL: httpx.Response(429)})
    with pytest.raises(ProviderUnavailable, match="HTTP 503"):
        await build_feeds(transport).search(ProviderQuery(query="health insurance"))


@pytest.mark.parametrize("name", ["entity_expansion.xml", "external_entity.xml"])
async def test_a_hostile_feed_is_refused_as_unreadable(name: str) -> None:
    topics = (FeedConfig(topic="t", description="T.", feeds=(COURIER,)),)
    transport = serving({RSS_URL: feed_response(name)})
    with pytest.raises(ProviderUnavailable, match="unreadable feed: refused: EntitiesForbidden"):
        await build_feeds(transport, topics=topics).search(ProviderQuery(query="health insurance"))


async def test_a_hostile_feed_beside_a_good_one_costs_only_itself() -> None:
    transport = serving(
        {RSS_URL: feed_response("entity_expansion.xml"), ATOM_URL: feed_response("publisher_atom.xml")}
    )
    response = await build_feeds(transport).search(ProviderQuery(query="health insurance", filters=WINDOW))
    assert response.partial
    assert (
        response.error == "1 of 2 feeds failed: Example Courier: unreadable feed: refused: EntitiesForbidden"
    )
    assert dumped(response.results) == dumped(recording("feeds_rate_limited").expected)


@pytest.mark.parametrize(
    "response",
    [
        pytest.param(
            lambda: httpx.Response(200, content=chunks(b"<rss>", b" " * 2048)), id="streamed-too-long"
        ),
        pytest.param(
            lambda: httpx.Response(200, headers={"Content-Length": "999999"}, content=b"<rss/>"),
            id="declared-too-long",
        ),
    ],
)
async def test_a_feed_larger_than_the_cap_is_abandoned_not_truncated(
    response: Callable[[], httpx.Response],
) -> None:
    topics = (FeedConfig(topic="t", description="T.", feeds=(COURIER,)),)
    provider = FeedProvider(
        httpx.AsyncClient(transport=serving({RSS_URL: response()})),
        topics=topics,
        cache=InMemoryFeedCache(),
        clock=FixedClock(),
        max_bytes=1024,
    )
    with pytest.raises(ProviderUnavailable, match="larger than 1024 bytes"):
        await provider.search(ProviderQuery(query="health insurance"))


async def test_a_feed_that_redirects_is_followed() -> None:
    moved = "https://news.example.org/rss/politics-v2.xml"
    topics = (FeedConfig(topic="t", description="T.", feeds=(COURIER,)),)
    transport = serving(
        {RSS_URL: httpx.Response(301, headers={"Location": moved}), moved: feed_response("publisher_rss.xml")}
    )
    response = await build_feeds(transport, topics=topics).search(
        ProviderQuery(query="health insurance", filters=WINDOW)
    )
    assert response.results[0].provider_record_id == "courier-1001"


async def test_a_feed_cache_that_cannot_be_written_costs_nothing_but_the_next_304(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    blocked = tmp_path / "feeds"
    blocked.write_text("a file where the directory should be", encoding="utf-8")
    replayed = replay_with_respx(lambda transport: build_feeds(transport, cache=FileFeedCache(blocked)))
    with caplog.at_level(logging.WARNING, logger="debate_core.integrations.discovery"):
        response = await replayed(recording("feeds_search")).provider.search(
            ProviderQuery(query="health insurance", filters=WINDOW)
        )
    assert dumped(response.results) == dumped(recording("feeds_search").expected)
    assert "feed cache not written" in caplog.text


async def test_feed_requests_identify_the_platform_and_ask_for_feeds() -> None:
    seen: list[httpx.Request] = []
    replayed = replay_with_respx(build_feeds, seen)(recording("feeds_search"))
    await replayed.provider.search(ProviderQuery(query="health insurance", filters=WINDOW))
    for request in seen:
        assert request.headers["user-agent"].startswith(f"debate-research/{VERSION} (+")
        assert "application/rss+xml" in request.headers["accept"]
        assert "cookie" not in request.headers


async def test_feed_logs_counts_and_never_a_title(caplog: pytest.LogCaptureFixture) -> None:
    replayed = replay_with_respx(build_feeds)(recording("feeds_search"))
    with caplog.at_level(logging.DEBUG, logger="debate_core.integrations.discovery"):
        await replayed.provider.search(ProviderQuery(query="health insurance", filters=WINDOW))
    lines = [
        record.getMessage()
        for record in caplog.records
        if record.name == "debate_core.integrations.discovery"
    ]
    assert lines == [
        "rss: Example Courier: 5 of 11 entries matched a query",
        "rss: Example Health Ledger: 3 of 5 entries matched a query",
        "rss: 2 feeds read, 0 unchanged, 0 failed, 0 entries from earlier reads searched",
    ]


# --------------------------------------------------------------------------------------------
# Every query of a search from one read of each feed (v1-e08-t10)
# --------------------------------------------------------------------------------------------

THREE_QUERIES: Final = tuple(
    ProviderQuery(query=text, filters=WINDOW) for text in ("health insurance", "senate", "reinsurance")
)


class CountingFeeds:
    """Serves the Courier's RSS and the Ledger's Atom, counting the requests for each URL."""

    def __init__(self) -> None:
        self.requests: dict[str, int] = {}

    def handle(self, request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        self.requests[url] = self.requests.get(url, 0) + 1
        name = {RSS_URL: "publisher_rss.xml", ATOM_URL: "publisher_atom.xml"}[url]
        return feed_response(name)


def titles(results: tuple[CandidateResult, ...]) -> list[str]:
    return [result.title for result in results]


async def test_feeds_answer_every_query_of_a_search_from_one_read_of_each_feed() -> None:
    """Three queries, two feeds: two requests, where asking each query on its own took six."""
    served = CountingFeeds()
    provider = build_feeds(httpx.MockTransport(served.handle))

    responses = await provider.search_each(THREE_QUERIES)

    assert served.requests == {RSS_URL: 1, ATOM_URL: 1}
    assert [titles(response.results) for response in responses] == [
        titles(recording("feeds_search").expected),
        ["Senate panel advances health insurance subsidy bill", "Polling shows a tight Senate race"],
        ["Reinsurance pool and health costs"],
    ]
    assert [response.partial for response in responses] == [False, False, False]


async def test_each_querys_answer_from_one_read_is_its_answer_asked_alone() -> None:
    together = await build_feeds(httpx.MockTransport(CountingFeeds().handle)).search_each(THREE_QUERIES)
    alone = [
        await build_feeds(httpx.MockTransport(CountingFeeds().handle)).search(query)
        for query in THREE_QUERIES
    ]
    assert [dumped(response.results) for response in together] == [
        dumped(response.results) for response in alone
    ]


async def test_one_feed_failing_marks_every_querys_answer_from_one_read_partial() -> None:
    served = CountingFeeds()

    def handle(request: httpx.Request) -> httpx.Response:
        if str(request.url) == RSS_URL:
            served.requests[RSS_URL] = served.requests.get(RSS_URL, 0) + 1
            return httpx.Response(503)
        return served.handle(request)

    responses = await build_feeds(httpx.MockTransport(handle)).search_each(THREE_QUERIES)

    assert served.requests == {RSS_URL: 1, ATOM_URL: 1}
    assert [titles(response.results) for response in responses] == [
        [
            "Health insurance mergers draw scrutiny",
            "Health insurance costs, explained",
            "Employers rethink coverage",
        ],
        [],
        [],
    ]
    assert {response.error for response in responses} == {"1 of 2 feeds failed: Example Courier: HTTP 503"}


async def test_feeds_log_per_feed_how_many_entries_any_query_of_the_search_matched(
    caplog: pytest.LogCaptureFixture,
) -> None:
    provider = build_feeds(httpx.MockTransport(CountingFeeds().handle))
    with caplog.at_level(logging.INFO, logger="debate_core.integrations.discovery"):
        await provider.search_each(THREE_QUERIES)
    lines = [
        record.getMessage()
        for record in caplog.records
        if record.name == "debate_core.integrations.discovery"
    ]
    assert lines == [
        "rss: Example Courier: 7 of 11 entries matched a query",
        "rss: Example Health Ledger: 3 of 5 entries matched a query",
        "rss: 2 feeds read, 0 unchanged, 0 failed, 0 entries from earlier reads searched",
    ]


def test_the_feed_provider_answers_several_queries_at_once_and_google_news_asks_each() -> None:
    feeds = build_feeds(httpx.MockTransport(CountingFeeds().handle))
    assert isinstance(feeds, MultiQuerySearchProvider)
    google_news = google_news_factory(
        HttpSettings(), version=VERSION, clock=FixedClock(), topics=(TOPIC,), cache=InMemoryFeedCache()
    )(provider_settings())
    assert not isinstance(google_news, MultiQuerySearchProvider)


async def test_the_feed_registry_builds_rss_wrapped_and_it_answers() -> None:
    def build(transport: httpx.AsyncBaseTransport) -> SearchProvider:
        factory = feed_factory(
            HttpSettings(),
            version=VERSION,
            clock=FixedClock(),
            topics=(TOPIC,),
            cache=InMemoryFeedCache(),
            transport=transport,
        )
        registry = ProviderRegistry.from_settings(
            provider_settings(), {SearchProviderName.RSS: factory}, clock=FixedClock()
        )
        assert registry.names == (PROVIDER_NAME,)
        return registry.get(PROVIDER_NAME)

    replayed = replay_with_respx(build)(recording("feeds_search"))
    assert repr(replayed.provider).startswith("ResilientProvider(name='rss'")
    response = await replayed.provider.search(ProviderQuery(query="health insurance", filters=WINDOW))
    assert dumped(response.results) == dumped(recording("feeds_search").expected)


# --------------------------------------------------------------------------------------------
# The contract kit
# --------------------------------------------------------------------------------------------


@pytest.mark.usefixtures("bare_protected_loggers")
class TestFeedProviderContract(SearchProviderContract):
    """The publisher feed provider on its recorded RSS and Atom feeds."""

    @pytest.fixture
    def replay(self) -> ReplayFactory:
        return replay_with_respx(build_feeds)

    @pytest.fixture
    def recording(self) -> Recording:
        return recording("feeds_search")

    @pytest.fixture
    def secrets(self) -> tuple[str, ...]:
        return (CONTACT_EMAIL, OPENALEX_KEY)

    @pytest.fixture
    def max_attempts(self) -> int:
        return 1


# --------------------------------------------------------------------------------------------
# Google News RSS
# --------------------------------------------------------------------------------------------

GOOGLE_TOPIC: Final = FeedConfig(
    topic="health-insurance", description="The Policy topic.", google_news=GoogleNewsConfig(enabled=True)
)
GOOGLE_SEARCH_URL: Final = (
    "https://news.google.com/rss/search?q=health+insurance+after%3A2026-09-30+before%3A2026-10-22"
    "&hl=en-US&gl=US&ceid=US%3Aen"
)
GOOGLE_SEARCH_URL_NO_WINDOW: Final = (
    "https://news.google.com/rss/search?q=health+insurance&hl=en-US&gl=US&ceid=US%3Aen"
)
LEGACY_LINK: Final = (
    "https://news.google.com/rss/articles/"
    "CBMiPGh0dHBzOi8vd3d3LmV4YW1wbGUubmV0L25ld3MvMjAyNi8xMC8xOS9tYXJrZXRwbGFjZS1wcmVtaXVtc9IBAA?oc=5"
)
OPAQUE_LINK: Final = (
    "https://news.google.com/rss/articles/CBMiaEFVX3lxTE1zeW50aGV0aWNPcGFxdWVUb2tlbk5vdEFVcmwtMDEyMzQ1Njc4OWFi"
    "Y2RlZmdoaWprbG1ub3BxcnN0dXZ3eHl6QUJDREVGR0hJSktMTU5PUFFSU1RVVl8wMTIzNDU2Nzg5?oc=5"
)
GOOGLE_OWN_LINK: Final = "https://news.google.com/rss/articles/CBMiMWh0dHBzOi8vbmV3cy5nb29nbGUuY29tL3N0b3JpZXMvc3ludGhldGljLWNsdXN0ZXLSAQA?oc=5"


def build_google_news(
    transport: httpx.AsyncBaseTransport,
    *,
    topics: tuple[FeedConfig, ...] = (GOOGLE_TOPIC,),
    cache: FeedCache | None = None,
    clock: FixedClock | None = None,
    history: FeedHistory | None = None,
) -> GoogleNewsRssProvider:
    """The Google News provider exactly as the registry builds it, over `transport`."""
    factory = google_news_factory(
        HttpSettings(),
        version=VERSION,
        clock=clock or FixedClock(),
        topics=topics,
        cache=cache if cache is not None else InMemoryFeedCache(),
        history=history,
        transport=transport,
    )
    return factory(provider_settings())


def test_google_news_search_url_carries_the_query_the_widened_window_and_the_edition() -> None:
    assert search_url(ProviderQuery(query="health insurance", filters=WINDOW), GOOGLE_TOPIC.google_news) == (
        GOOGLE_SEARCH_URL
    )
    british = GoogleNewsConfig(enabled=True, language="en-GB", country="GB", edition="GB:en")
    assert search_url(ProviderQuery(query="NHS waiting lists"), british) == (
        "https://news.google.com/rss/search?q=NHS+waiting+lists&hl=en-GB&gl=GB&ceid=GB%3Aen"
    )


@pytest.mark.parametrize(
    ("link", "publisher_url"),
    [
        pytest.param(
            LEGACY_LINK, "https://www.example.net/news/2026/10/19/marketplace-premiums", id="legacy-id"
        ),
        pytest.param(OPAQUE_LINK, None, id="current-opaque-id"),
        pytest.param(GOOGLE_OWN_LINK, None, id="id-holding-a-google-url"),
        pytest.param("https://news.google.com/rss/articles/!!!not-base64!!!", None, id="not-base64"),
        pytest.param("https://news.google.com/rss/articles/CBMi", None, id="truncated"),
        pytest.param("https://news.google.com/rss/articles/", None, id="no-id"),
        pytest.param("https://news.google.com/topics/CAAqBwgKMKHL9QowkqbaAg", None, id="not-an-article"),
        pytest.param("https://www.google.com/url?q=https://www.example.net/a", None, id="google-redirect"),
        pytest.param(
            "https://www.example.net/news/direct",
            "https://www.example.net/news/direct",
            id="already-publisher",
        ),
    ],
)
def test_google_news_links_resolve_offline_or_not_at_all(link: str, publisher_url: str | None) -> None:
    assert publisher_url_from_google_link(link) == publisher_url


def test_google_news_hosts_are_google_and_lookalikes_are_not() -> None:
    assert is_google_hosted("https://news.google.com/rss/articles/x")
    assert is_google_hosted("https://google.com/")
    assert not is_google_hosted("https://notgoogle.com/news")
    assert not is_google_hosted("https://google.com.example.net/news")


async def test_google_news_recording_maps_to_publisher_urls_and_names() -> None:
    replayed = replay_with_respx(build_google_news)(recording("google_news_search"))
    response = await replayed.provider.search(ProviderQuery(query="health insurance", filters=WINDOW))
    assert dumped(response.results) == dumped(recording("google_news_search").expected)
    assert [request.url for request in replayed.sent()] == [GOOGLE_SEARCH_URL]


async def test_google_news_never_returns_a_google_url_or_a_source_url() -> None:
    provider = build_google_news(
        serving({GOOGLE_SEARCH_URL_NO_WINDOW: feed_response("google_news_search.xml")})
    )
    response = await provider.search(ProviderQuery(query="health insurance"))
    source_urls = {"https://www.example.net", "https://herald.example.com", "https://www.example.org"}
    assert response.results
    for result in response.results:
        assert not is_google_hosted(result.url), result.url
        assert result.url not in source_urls
        assert result.snippet is None


async def test_google_news_drops_unresolvable_items_and_logs_the_count(
    caplog: pytest.LogCaptureFixture,
) -> None:
    provider = build_google_news(
        serving({GOOGLE_SEARCH_URL_NO_WINDOW: feed_response("google_news_search.xml")})
    )
    with caplog.at_level(logging.INFO, logger="debate_core.integrations.discovery"):
        response = await provider.search(ProviderQuery(query="health insurance"))
    lines = [
        record.getMessage()
        for record in caplog.records
        if record.name == "debate_core.integrations.discovery"
    ]
    assert lines == [
        "google_news: 2 of 5 items dropped, publisher URL not resolvable without asking Google; "
        "0 resolved by headline in a configured publisher's feed"
    ]
    assert [result.title for result in response.results] == [
        "Marketplace premiums climb for 2027",
        "Medicaid rolls shrink again",
        "Open enrollment preview",
    ]


# Google News items resolved by headline in a configured publisher's own feed (v1-e07-t09)

HERALD_FEED_URL: Final = "https://feeds.herald.example/rss.xml"
BULLETIN_FEED_URL: Final = "https://bulletin.example/feed/"
HERALD: Final = FeedSource(url=HERALD_FEED_URL, publisher="Example Herald", review=FeedReview.COACH_REVIEWED)
BULLETIN: Final = FeedSource(
    url=BULLETIN_FEED_URL, publisher="Example Bulletin", review=FeedReview.COACH_REVIEWED
)
HEADLINE_TOPIC: Final = FeedConfig(
    topic="health-insurance",
    description="The Policy topic.",
    feeds=(HERALD, BULLETIN),
    google_news=GoogleNewsConfig(enabled=True),
)
HEADLINE_SEARCH: Final = ProviderQuery(query="health insurance", filters=WINDOW)
HERALD_INSURERS_URL: Final = "https://www.herald.example/2026/10/20/insurers-file-new-rates"


async def read_publisher_feeds(cache: FeedCache) -> None:
    """The feed provider's read of the Herald's and the Bulletin's feeds for the search, kept in `cache`."""
    transport = serving(
        {
            HERALD_FEED_URL: feed_response("herald_rss.xml"),
            BULLETIN_FEED_URL: feed_response("bulletin_rss.xml"),
        }
    )
    await build_feeds(transport, topics=(HEADLINE_TOPIC,), cache=cache).search(HEADLINE_SEARCH)


def google_news_log(caplog: pytest.LogCaptureFixture) -> list[str]:
    return [
        record.getMessage()
        for record in caplog.records
        if record.name == "debate_core.integrations.discovery"
    ]


async def test_google_news_items_take_the_url_of_their_headline_in_the_publishers_own_feed() -> None:
    cache = InMemoryFeedCache()
    await read_publisher_feeds(cache)
    replayed = replay_with_respx(
        lambda transport: build_google_news(transport, topics=(HEADLINE_TOPIC,), cache=cache)
    )(recording("google_news_title_match"))
    response = await replayed.provider.search(HEADLINE_SEARCH)
    assert dumped(response.results) == dumped(recording("google_news_title_match").expected)
    assert [request.url for request in replayed.sent()] == [GOOGLE_SEARCH_URL]


async def test_google_news_drops_and_counts_headlines_found_in_no_configured_feed(
    caplog: pytest.LogCaptureFixture,
) -> None:
    cache = InMemoryFeedCache()
    await read_publisher_feeds(cache)
    provider = build_google_news(
        serving({GOOGLE_SEARCH_URL: feed_response("google_news_title_match.xml")}),
        topics=(HEADLINE_TOPIC,),
        cache=cache,
    )
    caplog.clear()
    with caplog.at_level(logging.INFO, logger="debate_core.integrations.discovery"):
        response = await provider.search(HEADLINE_SEARCH)
    assert google_news_log(caplog) == [
        "google_news: 7 of 10 items dropped, publisher URL not resolvable without asking Google; "
        "2 resolved by headline in a configured publisher's feed"
    ]
    assert len(response.results) == 3


async def test_google_news_with_no_publisher_feed_read_yet_drops_every_undecodable_item(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Nothing in the cache means nothing to match: no publisher feed is fetched on Google News's behalf."""
    provider = build_google_news(
        serving({GOOGLE_SEARCH_URL: feed_response("google_news_title_match.xml")}),
        topics=(HEADLINE_TOPIC,),
        cache=InMemoryFeedCache(),
    )
    with caplog.at_level(logging.INFO, logger="debate_core.integrations.discovery"):
        response = await provider.search(HEADLINE_SEARCH)
    assert [result.url for result in response.results] == [
        "https://www.example.net/news/2026/10/19/marketplace-premiums"
    ]
    assert google_news_log(caplog) == [
        "google_news: 9 of 10 items dropped, publisher URL not resolvable without asking Google; "
        "0 resolved by headline in a configured publisher's feed"
    ]


async def test_google_news_reads_the_headlines_the_feed_provider_kept_in_an_earlier_process(
    tmp_path: Path,
) -> None:
    await read_publisher_feeds(FileFeedCache(tmp_path))
    replayed = replay_with_respx(
        lambda transport: build_google_news(
            transport, topics=(HEADLINE_TOPIC,), cache=FileFeedCache(tmp_path)
        )
    )(recording("google_news_title_match"))
    response = await replayed.provider.search(HEADLINE_SEARCH)
    assert dumped(response.results) == dumped(recording("google_news_title_match").expected)


async def test_google_news_headline_matches_are_never_a_source_url_or_a_front_page() -> None:
    cache = InMemoryFeedCache()
    await read_publisher_feeds(cache)
    provider = build_google_news(
        serving({GOOGLE_SEARCH_URL_NO_WINDOW: feed_response("google_news_title_match.xml")}),
        topics=(HEADLINE_TOPIC,),
        cache=cache,
    )
    response = await provider.search(ProviderQuery(query="health insurance"))
    source_urls = {"https://www.herald.example", "https://bulletin.example", "https://ledger.example"}
    assert HERALD_INSURERS_URL in {result.url for result in response.results}
    for result in response.results:
        assert not is_google_hosted(result.url), result.url
        assert result.url not in source_urls
        assert result.url.rstrip("/") not in source_urls


def a_feed_entry(title: str, link: str) -> FeedEntry:
    return FeedEntry(title=title, link=link)


def an_item(title: str, source_url: str | None = "https://www.herald.example") -> FeedEntry:
    """A Google News item with an id that cannot be decoded, from the outlet at `source_url`."""
    return FeedEntry(title=title, link=OPAQUE_LINK, source_name="Example Herald", source_url=source_url)


SECOND_HERALD_FEED_URL: Final = "https://www.herald.example/politics/feed/"
UNREAD_FEED_URL: Final = "https://unread.example/feed/"
GOOGLE_TOPIC_FEED_URL: Final = "https://news.google.com/rss/topics/CAAqSyntheticTopic"


def headlines_cache() -> InMemoryFeedCache:
    """Two Herald feeds, the Bulletin's and a Google News topic feed, as the feed provider kept them.

    One configured feed was never read, and one feed was read but is not configured.
    """
    cache = InMemoryFeedCache()
    herald = (
        a_feed_entry("Insurers file new rates for 2027's marketplace", HERALD_INSURERS_URL),
        a_feed_entry("Live updates: open enrollment", "https://www.herald.example/live/day-1"),
        a_feed_entry("Live Updates - Open Enrollment", "https://www.herald.example/live/day-2"),
        a_feed_entry("Rate filings, explained", "https://syndicate.example/herald/rate-filings"),
        a_feed_entry("Coverage roundup", "https://herald.example/"),
        a_feed_entry("Weekly digest", "https://www.herald.example"),
        a_feed_entry("Health desk", "https://www.herald.example/health"),
        a_feed_entry("***", "https://www.herald.example/2026/10/01/stars"),
        a_feed_entry("Senate votes on subsidies", "https://www.herald.example/2026/10/19/senate-votes"),
    )
    second_herald = (
        a_feed_entry("Senate votes on subsidies", "https://www.herald.example/2026/10/19/senate-votes"),
    )
    bulletin = (a_feed_entry("Premium tax credits set to lapse", "https://bulletin.example/news/credits"),)
    cache.put(CachedFeed(url=HERALD_FEED_URL, entries=herald))
    cache.put(CachedFeed(url=SECOND_HERALD_FEED_URL, entries=second_herald))
    cache.put(CachedFeed(url=BULLETIN_FEED_URL, entries=bulletin))
    google_topic = (a_feed_entry("Full coverage of open enrollment", OPAQUE_LINK),)
    cache.put(CachedFeed(url=GOOGLE_TOPIC_FEED_URL, entries=google_topic))
    cache.put(
        CachedFeed(
            url="https://unlisted.example/feed/",
            entries=(a_feed_entry("Hospital prices", "https://unlisted.example/a"),),
        )
    )
    return cache


HEADLINE_FEEDS: Final = (
    HERALD,
    FeedSource(url=SECOND_HERALD_FEED_URL, publisher="Example Herald", review=FeedReview.COACH_REVIEWED),
    BULLETIN,
    FeedSource(url=UNREAD_FEED_URL, publisher="Example Unread", review=FeedReview.COACH_REVIEWED),
    FeedSource(url=GOOGLE_TOPIC_FEED_URL, publisher="Google News", review=FeedReview.AWAITING_COACH_REVIEW),
)


@pytest.mark.parametrize(
    ("item", "url"),
    [
        pytest.param(
            an_item("INSURERS FILE NEW RATES FOR 2027’S MARKETPLACE"),
            HERALD_INSURERS_URL,
            id="normalized-as-dedupe",
        ),
        pytest.param(
            an_item("Insurers file new rates for 2027's marketplace", "https://news.herald.example/"),
            HERALD_INSURERS_URL,
            id="source-on-another-host-of-the-site",
        ),
        pytest.param(
            an_item("Senate votes on subsidies"),
            "https://www.herald.example/2026/10/19/senate-votes",
            id="one-entry-in-two-of-the-publishers-feeds",
        ),
        pytest.param(an_item("Insurers file new rates for 2027's"), None, id="part-of-a-headline"),
        pytest.param(an_item("Medicaid waivers pile up"), None, id="headline-in-no-feed"),
        pytest.param(
            an_item("Premium tax credits set to lapse"), None, id="headline-in-another-publishers-feed"
        ),
        pytest.param(an_item("Live updates: open enrollment"), None, id="two-entries-with-the-headline"),
        pytest.param(an_item("Rate filings, explained"), None, id="entry-on-another-site"),
        pytest.param(an_item("Coverage roundup"), None, id="entry-at-the-front-page"),
        pytest.param(an_item("Weekly digest"), None, id="entry-at-the-bare-site"),
        pytest.param(
            an_item("Health desk", "https://www.herald.example/health"), None, id="entry-at-the-source-url"
        ),
        pytest.param(
            an_item("Insurers file new rates for 2027's marketplace", "https://ledger.example"),
            None,
            id="source-not-configured",
        ),
        pytest.param(
            an_item("Hospital prices", "https://unlisted.example"),
            None,
            id="source-cached-but-not-configured",
        ),
        pytest.param(
            an_item("Insurers file new rates for 2027's marketplace", "https://news.google.com"),
            None,
            id="source-is-google",
        ),
        pytest.param(
            an_item("Full coverage of open enrollment", "https://news.google.com"),
            None,
            id="entry-in-a-configured-google-feed",
        ),
        pytest.param(an_item("Insurers file new rates for 2027's marketplace", None), None, id="no-source"),
        pytest.param(an_item("Anything", "https://unread.example"), None, id="configured-feed-never-read"),
        pytest.param(an_item("!!!"), None, id="no-words"),
    ],
)
def test_a_google_news_headline_resolves_only_to_one_entry_on_its_publishers_own_site(
    item: FeedEntry, url: str | None
) -> None:
    assert PublisherHeadlines.read(HEADLINE_FEEDS, headlines_cache()).url_for(item) == url


def test_publisher_headlines_are_read_from_the_cache_that_the_feed_provider_writes() -> None:
    """Every feed's cache entry is read once, and a cache that has none is no failure."""
    asked: list[str] = []

    class CountingCache(InMemoryFeedCache):
        def get(self, url: str) -> CachedFeed | None:
            asked.append(url)
            return super().get(url)

    cache = CountingCache()
    cache.put(
        CachedFeed(url=HERALD_FEED_URL, entries=(a_feed_entry("A headline here", HERALD_INSURERS_URL),))
    )
    headlines = PublisherHeadlines.read(HEADLINE_FEEDS, cache)
    assert headlines.url_for(an_item("A headline here")) == HERALD_INSURERS_URL
    assert headlines.url_for(an_item("Another headline")) is None
    assert asked == [feed.url for feed in HEADLINE_FEEDS]


async def test_google_news_off_for_every_topic_sends_nothing() -> None:
    def refuse(request: httpx.Request) -> httpx.Response:
        raise AssertionError(f"Google News is off, yet {request.url} was requested")

    provider = build_google_news(httpx.MockTransport(refuse), topics=(TOPIC,))
    response = await provider.search(ProviderQuery(query="health insurance"))
    assert response.results == ()
    assert not response.partial
    assert provider.editions == ()


async def test_google_news_asks_once_per_edition_of_the_topics_that_enable_it() -> None:
    off = FeedConfig(topic="politics", description="Off.", google_news=GoogleNewsConfig(enabled=False))
    same_edition = FeedConfig(topic="other", description="Same.", google_news=GoogleNewsConfig(enabled=True))
    british = FeedConfig(
        topic="nhs",
        description="UK.",
        google_news=GoogleNewsConfig(enabled=True, language="en-GB", country="GB", edition="GB:en"),
    )
    provider = build_google_news(
        httpx.MockTransport(lambda request: httpx.Response(500)),
        topics=(off, GOOGLE_TOPIC, same_edition, british),
    )
    assert [edition.edition for edition in provider.editions] == ["US:en", "GB:en"]


async def test_google_news_with_one_edition_failing_is_partial() -> None:
    british = FeedConfig(
        topic="nhs",
        description="UK.",
        google_news=GoogleNewsConfig(enabled=True, language="en-GB", country="GB", edition="GB:en"),
    )
    query = ProviderQuery(query="health insurance", filters=WINDOW)
    british_url = search_url(query, british.google_news)
    transport = serving(
        {GOOGLE_SEARCH_URL: feed_response("google_news_search.xml"), british_url: httpx.Response(503)}
    )
    response = await build_google_news(transport, topics=(GOOGLE_TOPIC, british)).search(query)
    assert response.partial
    assert response.error == "1 of 2 editions failed: GB:en: HTTP 503"
    assert dumped(response.results) == dumped(recording("google_news_search").expected)


@pytest.mark.parametrize(
    ("title", "source", "kept_title"),
    [
        ("Marketplace premiums climb - Example Gazette", "Example Gazette", "Marketplace premiums climb"),
        (
            "Marketplace premiums climb - Example Gazette",
            "Other Outlet",
            "Marketplace premiums climb - Example Gazette",
        ),
        (" - Example Gazette", "Example Gazette", "- Example Gazette"),
        ("Marketplace premiums climb", None, "Marketplace premiums climb"),
    ],
)
def test_google_news_titles_lose_only_their_own_publisher_suffix(
    title: str, source: str | None, kept_title: str
) -> None:
    entry = FeedEntry(title=title.strip(), link=LEGACY_LINK, source_name=source)
    candidate = candidate_from_item(entry)
    assert candidate is not None
    assert candidate.title == kept_title


async def test_the_google_news_registry_builds_it_wrapped_under_its_own_name() -> None:
    def build(transport: httpx.AsyncBaseTransport) -> SearchProvider:
        factory = google_news_factory(
            HttpSettings(),
            version=VERSION,
            clock=FixedClock(),
            topics=(GOOGLE_TOPIC,),
            cache=InMemoryFeedCache(),
            transport=transport,
        )
        settings = ProviderSettings(enabled=(SearchProviderName.GOOGLE_NEWS,))
        registry = ProviderRegistry.from_settings(
            settings, {SearchProviderName.GOOGLE_NEWS: factory}, clock=FixedClock()
        )
        assert registry.names == (GOOGLE_NEWS_PROVIDER_NAME,) == ("google_news",)
        return registry.get(GOOGLE_NEWS_PROVIDER_NAME)

    replayed = replay_with_respx(build)(recording("google_news_search"))
    response = await replayed.provider.search(ProviderQuery(query="health insurance", filters=WINDOW))
    assert dumped(response.results) == dumped(recording("google_news_search").expected)


@pytest.mark.parametrize(
    ("build", "name"),
    [(build_feeds, "feeds_search"), (build_google_news, "google_news_search")],
    ids=["feeds", "google-news"],
)
async def test_feed_and_google_news_candidates_carry_discovery_fields_only(
    build: Callable[[httpx.AsyncBaseTransport], SearchProvider], name: str
) -> None:
    """A title, a publisher, a date, a short snippet and the publisher's URL; nothing an article has."""
    replayed = replay_with_respx(build)(recording(name))
    response = await replayed.provider.search(ProviderQuery(query="health insurance", filters=WINDOW))
    assert response.results
    for result in response.results:
        assert result.source_type.value == "news"
        assert result.snippet is None or len(result.snippet) <= MAX_SNIPPET_CHARS
        assert result.canonical_url is None
        assert result.identifiers.model_dump(exclude_defaults=True) == {}
        assert (result.open_access_url, result.open_access, result.citation_count, result.raw_ref) == (
            None,
            None,
            None,
            None,
        )


@pytest.mark.usefixtures("bare_protected_loggers")
class TestGoogleNewsRssProviderContract(SearchProviderContract):
    """The Google News provider on its recorded search."""

    @pytest.fixture
    def replay(self) -> ReplayFactory:
        return replay_with_respx(build_google_news)

    @pytest.fixture
    def recording(self) -> Recording:
        return recording("google_news_search")

    @pytest.fixture
    def secrets(self) -> tuple[str, ...]:
        return (CONTACT_EMAIL, OPENALEX_KEY)

    @pytest.fixture
    def max_attempts(self) -> int:
        return 1


# --------------------------------------------------------------------------------------------
# A feed's entries kept for thirty days (v1-e07-t28)
# --------------------------------------------------------------------------------------------
#
# The Example Gazette's feed, read on Monday 2026-11-02 and again on Thursday 2026-11-05
# (`gazette_rss_monday.xml`, `gazette_rss_thursday.xml`). Every expectation below is worked out by
# hand from those two bodies.

GAZETTE_FEED_URL: Final = "https://feeds.gazette.example/rss.xml"
GAZETTE: Final = FeedSource(
    url=GAZETTE_FEED_URL, publisher="Example Gazette", review=FeedReview.COACH_REVIEWED
)
GAZETTE_TOPIC: Final = FeedConfig(
    topic="military-ai",
    description="The LD topic.",
    feeds=(GAZETTE,),
    google_news=GoogleNewsConfig(enabled=True),
)
MONDAY: Final = datetime(2026, 11, 2, 12, 0, tzinfo=UTC)
THURSDAY: Final = datetime(2026, 11, 5, 12, 0, tzinfo=UTC)
GAZETTE_WINDOW: Final = SearchFilters(
    since=datetime(2026, 10, 15, tzinfo=UTC), until=datetime(2026, 11, 6, tzinfo=UTC), max_results=10
)
AUTONOMOUS_WEAPONS: Final = ProviderQuery(query="autonomous weapons", filters=GAZETTE_WINDOW)
EVERYTHING: Final = ProviderQuery(query="autonomous weapons", filters=SearchFilters(max_results=50))
GAZETTE_SEARCH_URL: Final = search_url(AUTONOMOUS_WEAPONS, GAZETTE_TOPIC.google_news)


def gazette(day: str, *, history: FeedHistory, clock: FixedClock, **headers: str) -> FeedProvider:
    """The feed provider over the Gazette's feed, which serves that day's body."""
    transport = serving({GAZETTE_FEED_URL: feed_response(f"gazette_rss_{day}.xml", **headers)})
    return build_feeds(transport, topics=(GAZETTE_TOPIC,), clock=clock, history=history)


def gazette_titles(results: tuple[CandidateResult, ...]) -> list[tuple[str, str]]:
    return [(result.title, result.url.removeprefix("https://www.gazette.example/")) for result in results]


async def test_a_search_matches_entries_an_earlier_read_served_inside_its_window() -> None:
    history = InMemoryFeedHistory()
    await gazette("monday", history=history, clock=FixedClock(MONDAY)).search(AUTONOMOUS_WEAPONS)
    response = await gazette("thursday", history=history, clock=FixedClock(THURSDAY)).search(
        AUTONOMOUS_WEAPONS
    )
    assert gazette_titles(response.results) == [
        ("Navy fields autonomous weapons testbed", "2026/11/05/navy-testbed"),
        ("Drone swarms tested over the Pacific, with protests", "2026/11/02/drone-swarms"),
        ("Pentagon updates its autonomy directive", "2026/10/30/autonomy-directive"),
    ]
    assert not response.partial


async def test_a_search_logs_how_many_entries_it_searched_from_earlier_reads(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Thursday's read lists three entries; Monday's kept letter, budget item and directive are the rest."""
    history = InMemoryFeedHistory()
    await gazette("monday", history=history, clock=FixedClock(MONDAY)).search(AUTONOMOUS_WEAPONS)
    caplog.clear()
    with caplog.at_level(logging.INFO, logger="debate_core.integrations.discovery"):
        await gazette("thursday", history=history, clock=FixedClock(THURSDAY)).search(AUTONOMOUS_WEAPONS)
    assert google_news_log(caplog) == [
        "rss: Example Gazette: 3 of 6 entries matched a query",
        "rss: 1 feeds read, 0 unchanged, 0 failed, 3 entries from earlier reads searched",
    ]


async def test_without_a_history_only_the_last_read_is_searched() -> None:
    """The same Thursday search on a history that never saw Monday's read."""
    response = await gazette("thursday", history=InMemoryFeedHistory(), clock=FixedClock(THURSDAY)).search(
        AUTONOMOUS_WEAPONS
    )
    assert gazette_titles(response.results) == [
        ("Navy fields autonomous weapons testbed", "2026/11/05/navy-testbed"),
        ("Drone swarms tested over the Pacific, with protests", "2026/11/02/drone-swarms"),
    ]


async def test_kept_entries_are_pruned_at_thirty_days_by_date_or_undated_by_their_last_read() -> None:
    """Monday's read held a September entry and an undated letter; unwindowed, Thursday keeps the letter."""
    history = InMemoryFeedHistory()
    monday = await gazette("monday", history=history, clock=FixedClock(MONDAY)).search(EVERYTHING)
    assert "Arms control envoys meet in Geneva" in titles(monday.results)
    thursday = await gazette("thursday", history=history, clock=FixedClock(THURSDAY)).search(EVERYTHING)
    assert titles(thursday.results) == [
        "Navy fields autonomous weapons testbed",
        "Drone swarms tested over the Pacific, with protests",
        "Pentagon updates its autonomy directive",
        "Letters: the autonomous weapons debate",
    ]
    # 2026-12-01 12:00 is 30 days after Monday's read and 32 after the directive's date: the letter stays,
    # the directive goes. A day later the letter, last served on Monday, goes too.
    december_first = datetime(2026, 12, 1, 12, 0, tzinfo=UTC)
    later = await gazette("thursday", history=history, clock=FixedClock(december_first)).search(EVERYTHING)
    assert titles(later.results) == [
        "Navy fields autonomous weapons testbed",
        "Drone swarms tested over the Pacific, with protests",
        "Letters: the autonomous weapons debate",
    ]
    december_second = datetime(2026, 12, 2, 12, 0, 1, tzinfo=UTC)
    last = await gazette("thursday", history=history, clock=FixedClock(december_second)).search(EVERYTHING)
    assert titles(last.results) == [
        "Navy fields autonomous weapons testbed",
        "Drone swarms tested over the Pacific, with protests",
    ]


async def test_an_entry_read_twice_is_kept_once_in_its_newest_copy() -> None:
    history = InMemoryFeedHistory()
    await gazette("monday", history=history, clock=FixedClock(MONDAY)).search(EVERYTHING)
    await gazette("thursday", history=history, clock=FixedClock(THURSDAY)).search(EVERYTHING)
    kept = history.get(GAZETTE_FEED_URL)
    assert kept is not None
    links = [item.entry.link for item in kept.entries]
    assert len(links) == len(set(links))
    (drones,) = (item for item in kept.entries if item.entry.link.endswith("/drone-swarms"))
    assert drones.entry.title == "Drone swarms tested over the Pacific, with protests"
    assert drones.entry.snippet == "An autonomous weapons trial drew protests at sea."
    assert drones.seen_at == THURSDAY


async def test_the_kept_history_is_newest_first_and_holds_no_entry_past_thirty_days() -> None:
    history = InMemoryFeedHistory()
    await gazette("monday", history=history, clock=FixedClock(MONDAY)).search(EVERYTHING)
    await gazette("thursday", history=history, clock=FixedClock(THURSDAY)).search(EVERYTHING)
    kept = history.get(GAZETTE_FEED_URL)
    assert kept is not None
    assert [item.entry.link.removeprefix("https://www.gazette.example/") for item in kept.entries] == [
        "2026/11/05/navy-testbed",
        "2026/11/04/budget-deal",
        "letters/autonomous-weapons",
        "2026/11/02/drone-swarms",
        "2026/11/01/budget-talks",
        "2026/10/30/autonomy-directive",
    ]


async def test_a_history_survives_a_new_process_through_its_files(tmp_path: Path) -> None:
    await gazette("monday", history=FileFeedHistory(tmp_path), clock=FixedClock(MONDAY)).search(EVERYTHING)
    response = await gazette(
        "thursday", history=FileFeedHistory(tmp_path), clock=FixedClock(THURSDAY)
    ).search(AUTONOMOUS_WEAPONS)
    assert "Pentagon updates its autonomy directive" in titles(response.results)
    assert [path.name for path in tmp_path.iterdir()] == [cache_file_name(GAZETTE_FEED_URL)]


async def test_a_history_file_that_cannot_be_read_is_an_empty_history(tmp_path: Path) -> None:
    (tmp_path / cache_file_name(GAZETTE_FEED_URL)).write_text("not a history", encoding="utf-8")
    response = await gazette(
        "thursday", history=FileFeedHistory(tmp_path), clock=FixedClock(THURSDAY)
    ).search(AUTONOMOUS_WEAPONS)
    assert len(response.results) == 2
    kept = FileFeedHistory(tmp_path).get(GAZETTE_FEED_URL)
    assert kept is not None
    assert len(kept.entries) == 3


async def test_a_history_that_cannot_be_written_costs_the_search_nothing(tmp_path: Path) -> None:
    blocked = tmp_path / "blocked"
    blocked.write_text("a file where the directory would go", encoding="utf-8")
    response = await gazette("thursday", history=FileFeedHistory(blocked), clock=FixedClock(THURSDAY)).search(
        AUTONOMOUS_WEAPONS
    )
    assert len(response.results) == 2
    assert not response.partial


async def test_a_feed_failing_now_is_still_searched_in_its_history() -> None:
    history = InMemoryFeedHistory()
    await gazette("monday", history=history, clock=FixedClock(MONDAY)).search(AUTONOMOUS_WEAPONS)
    topic = FeedConfig(topic="military-ai", description="The LD topic.", feeds=(GAZETTE, COURIER))
    transport = serving({GAZETTE_FEED_URL: httpx.Response(503), RSS_URL: feed_response("publisher_rss.xml")})
    provider = build_feeds(transport, topics=(topic,), clock=FixedClock(THURSDAY), history=history)
    response = await provider.search(AUTONOMOUS_WEAPONS)
    assert gazette_titles(response.results) == [
        ("Drone swarms tested over the Pacific", "2026/11/02/drone-swarms"),
        ("Pentagon updates its autonomy directive", "2026/10/30/autonomy-directive"),
    ]
    assert response.error == "1 of 2 feeds failed: Example Gazette: HTTP 503"


async def test_a_304_keeps_the_history_and_refreshes_it_from_the_cached_read() -> None:
    history = InMemoryFeedHistory()
    cache = InMemoryFeedCache()
    await build_feeds(
        serving({GAZETTE_FEED_URL: feed_response("gazette_rss_monday.xml", etag='"monday"')}),
        topics=(GAZETTE_TOPIC,),
        cache=cache,
        clock=FixedClock(MONDAY),
        history=history,
    ).search(EVERYTHING)
    response = await build_feeds(
        serving({GAZETTE_FEED_URL: httpx.Response(304)}),
        topics=(GAZETTE_TOPIC,),
        cache=cache,
        clock=FixedClock(THURSDAY),
        history=history,
    ).search(AUTONOMOUS_WEAPONS)
    assert titles(response.results) == [
        "Drone swarms tested over the Pacific",
        "Pentagon updates its autonomy directive",
    ]
    kept = history.get(GAZETTE_FEED_URL)
    assert kept is not None
    (letter,) = (item for item in kept.entries if item.entry.published_at is None)
    assert letter.seen_at == THURSDAY


async def test_google_news_resolves_a_headline_the_publishers_feed_no_longer_lists(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """The cache's last read is Thursday's; the directive's headline is only in Monday's, kept."""
    history = InMemoryFeedHistory()
    cache = InMemoryFeedCache()
    monday = serving({GAZETTE_FEED_URL: feed_response("gazette_rss_monday.xml")})
    thursday = serving({GAZETTE_FEED_URL: feed_response("gazette_rss_thursday.xml")})
    await build_feeds(
        monday, topics=(GAZETTE_TOPIC,), cache=cache, clock=FixedClock(MONDAY), history=history
    ).search(AUTONOMOUS_WEAPONS)
    await build_feeds(
        thursday, topics=(GAZETTE_TOPIC,), cache=cache, clock=FixedClock(THURSDAY), history=history
    ).search(AUTONOMOUS_WEAPONS)
    provider = build_google_news(
        serving({GAZETTE_SEARCH_URL: feed_response("google_news_gazette.xml")}),
        topics=(GAZETTE_TOPIC,),
        cache=cache,
        clock=FixedClock(THURSDAY),
        history=history,
    )
    caplog.clear()
    with caplog.at_level(logging.INFO, logger="debate_core.integrations.discovery"):
        response = await provider.search(AUTONOMOUS_WEAPONS)
    assert gazette_titles(response.results) == [
        ("Navy fields autonomous weapons testbed", "2026/11/05/navy-testbed"),
        ("Pentagon updates its autonomy directive", "2026/10/30/autonomy-directive"),
    ]
    assert google_news_log(caplog) == [
        "google_news: 1 of 3 items dropped, publisher URL not resolvable without asking Google; "
        "2 resolved by headline in a configured publisher's feed"
    ]


def test_publisher_headlines_read_the_history_beside_the_cache_and_leave_out_what_is_past_thirty_days() -> (
    None
):
    history = InMemoryFeedHistory()
    old = FeedEntry(
        title="Arms control envoys meet in Geneva",
        link="https://www.gazette.example/2026/09/20/envoys-meet",
        published_at=datetime(2026, 9, 20, tzinfo=UTC),
    )
    kept = FeedEntry(
        title="Pentagon updates its autonomy directive",
        link="https://www.gazette.example/2026/10/30/autonomy-directive",
        published_at=datetime(2026, 10, 30, tzinfo=UTC),
    )
    history.put(
        KeptFeed(
            url=GAZETTE_FEED_URL,
            entries=(KeptEntry(entry=kept, seen_at=MONDAY), KeptEntry(entry=old, seen_at=MONDAY)),
        )
    )
    cache = InMemoryFeedCache()
    cache.put(
        CachedFeed(
            url=GAZETTE_FEED_URL,
            entries=(
                a_feed_entry("Navy fields autonomous weapons testbed", "https://www.gazette.example/navy"),
            ),
        )
    )
    headlines = PublisherHeadlines.read((GAZETTE,), cache, history, now=THURSDAY)

    def item(title: str) -> FeedEntry:
        return FeedEntry(
            title=title,
            link=OPAQUE_LINK,
            source_name="Example Gazette",
            source_url="https://www.gazette.example",
        )

    assert (
        headlines.url_for(item("Navy fields autonomous weapons testbed"))
        == "https://www.gazette.example/navy"
    )
    assert headlines.url_for(item("Pentagon updates its autonomy directive")) == kept.link
    assert headlines.url_for(item("Arms control envoys meet in Geneva")) is None


# The merge rules, on entries built here.


def kept_link(name: str, published_at: datetime | None = None, title: str = "A headline") -> FeedEntry:
    return FeedEntry(title=title, link=f"https://www.gazette.example/{name}", published_at=published_at)


def test_a_reads_first_listing_of_a_link_is_the_copy_kept() -> None:
    first = kept_link("same", THURSDAY, title="First listing")
    second = kept_link("same", THURSDAY, title="Second listing")
    entries = merged((), (first, second), now=THURSDAY)
    assert [item.entry.title for item in entries] == ["First listing"]


def test_a_later_read_replaces_the_kept_copy_even_when_it_carries_an_older_date() -> None:
    earlier = (KeptEntry(entry=kept_link("same", THURSDAY, title="As first published"), seen_at=MONDAY),)
    entries = merged(earlier, (kept_link("same", MONDAY, title="As corrected"),), now=THURSDAY)
    assert [(item.entry.title, item.seen_at) for item in entries] == [("As corrected", THURSDAY)]


def test_the_age_limit_is_thirty_days_with_the_boundary_kept() -> None:
    boundary = THURSDAY - timedelta(days=30)
    entries = merged(
        (),
        (kept_link("at-the-limit", boundary), kept_link("past-it", boundary - timedelta(seconds=1))),
        now=THURSDAY,
    )
    assert [item.entry.link.rsplit("/", 1)[1] for item in entries] == ["at-the-limit"]


def test_the_history_keeps_the_newest_entries_up_to_its_count(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(feed_history_module, "MAX_HISTORY_ENTRIES", 2)
    read = tuple(kept_link(f"day-{day}", THURSDAY - timedelta(days=day)) for day in (3, 0, 2, 1))
    assert [item.entry.link.rsplit("/", 1)[1] for item in merged((), read, now=THURSDAY)] == [
        "day-0",
        "day-1",
    ]


def test_the_history_keeps_the_newest_entries_up_to_its_size(monkeypatch: pytest.MonkeyPatch) -> None:
    read = tuple(kept_link(f"day-{day}", THURSDAY - timedelta(days=day)) for day in (2, 0, 1))
    one = len(KeptEntry(entry=read[0], seen_at=THURSDAY).model_dump_json()) + 1
    monkeypatch.setattr(feed_history_module, "MAX_HISTORY_BYTES", 2 * one + one // 2)
    assert [item.entry.link.rsplit("/", 1)[1] for item in merged((), read, now=THURSDAY)] == [
        "day-0",
        "day-1",
    ]


def test_kept_entries_leave_out_what_has_aged_past_thirty_days_since_it_was_written() -> None:
    history = InMemoryFeedHistory()
    history.put(
        KeptFeed(
            url=GAZETTE_FEED_URL,
            entries=(
                KeptEntry(entry=kept_link("dated", MONDAY), seen_at=MONDAY),
                KeptEntry(entry=kept_link("undated"), seen_at=MONDAY - timedelta(days=1)),
            ),
        )
    )
    assert [
        entry.link.rsplit("/", 1)[1] for entry in kept_entries(history, GAZETTE_FEED_URL, now=THURSDAY)
    ] == [
        "dated",
        "undated",
    ]
    thirty_days_on = MONDAY + timedelta(days=30)
    assert [
        entry.link.rsplit("/", 1)[1] for entry in kept_entries(history, GAZETTE_FEED_URL, now=thirty_days_on)
    ] == ["dated"]
    assert kept_entries(history, "https://unread.example/feed/", now=THURSDAY) == ()

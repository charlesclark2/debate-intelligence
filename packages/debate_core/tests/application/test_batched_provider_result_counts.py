"""A batching provider's results are counted once per work, not once per query (v1-e08-t19).

Since v1-e08-t10 a provider that answers several queries at once (a `MultiQuerySearchProvider`: OpenAlex
and the publisher feeds) is asked every query of a search in one call, and gives each work to every
query it answered; OpenAlex gives a work no query's words match to every query of its request. The
search keeps that attribution, one record per query. What
:func:`~debate_core.application.federated_search.results_returned` counts for such a provider is the
distinct works its one call returned; a provider asked one query a call is counted per query, as before.

Every provider here is the real adapter over a recorded body, wrapped by the real registry, and the
search is the real fan-out. Expected values are written by hand from the fixtures' READMEs and bodies
(working agreement 6).
"""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from typing import Final

import httpx
from pydantic import SecretStr

from debate_core.application.federated_search import FederatedSearchService, results_returned
from debate_core.application.federated_search_types import SearchOutcome, SearchRequest, SearchState
from debate_core.application.settings import HttpSettings, ProviderSettings, SearchProviderName
from debate_core.domain.discovery import ProviderQuery
from debate_core.domain.search import SearchFilters
from debate_core.integrations.discovery.crossref import crossref_factory
from debate_core.integrations.discovery.feed_cache import InMemoryFeedCache
from debate_core.integrations.discovery.feed_config import FeedConfig, FeedReview, FeedSource
from debate_core.integrations.discovery.feeds import feed_factory
from debate_core.integrations.discovery.openalex import openalex_factory
from debate_core.integrations.discovery.registry import ProviderRegistry
from debate_core.testing.fakes.clock_and_ids import SequentialIdGenerator
from debate_core.testing.fakes.persistence import InMemorySearchRepository
from debate_core.testing.virtual_time import EventLoopClock, run_in_virtual_time

DISCOVERY: Final = Path(__file__).resolve().parent.parent / "fixtures" / "discovery"
VERSION: Final = "0.0.0-test"

OPENALEX_PATH: Final[tuple[str, str]] = ("api.openalex.org", "/works")
CROSSREF_PATH: Final[tuple[str, str]] = ("api.crossref.org", "/works")
RSS_URL: Final = "https://news.example.org/rss/politics.xml"
BODIES: Final[dict[tuple[str, str], Path]] = {
    OPENALEX_PATH: DISCOVERY / "openalex" / "works_joined.body.json",
    CROSSREF_PATH: DISCOVERY / "crossref" / "works_query.body.json",
}
COURIER: Final = FeedSource(url=RSS_URL, publisher="Example Courier", review=FeedReview.COACH_REVIEWED)
TOPIC: Final = FeedConfig(topic="health-insurance", description="The Policy topic.", feeds=(COURIER,))

CARBON_WINDOW: Final = SearchFilters(since=datetime(2022, 1, 1, tzinfo=UTC), max_results=20)
CARBON_QUERIES: Final = ("carbon tax revenue", "carbon tax unpopular voters", "border adjustment")
"""`works_joined.body.json`'s three queries (its README): by hand, the first query's answer is W5550000001,
W5550000002 and W5550000004; the second's W5550000002 and W5550000004; the third's W5550000003 and
W5550000004. Seven records, four works."""

FEED_WINDOW: Final = SearchFilters(
    since=datetime(2026, 10, 1, tzinfo=UTC), until=datetime(2026, 10, 21, tzinfo=UTC), max_results=10
)
FEED_QUERIES: Final = ("Senate", "subsidy")
"""Over `publisher_rss.xml` inside October 2026, by hand: `Senate` keeps "Senate panel advances health
insurance subsidy bill" (20 Oct, listed twice at one link, so once) and "Polling shows a tight Senate
race" (16 Oct); `subsidy` keeps the Senate panel's item alone (the first item's description says
"subsidies", another word). Three records, two entries."""


class Recorded:
    """Answers each provider's request from its recorded body, and refuses anything else."""

    def __init__(self) -> None:
        self.unrecorded: list[str] = []

    def handle(self, request: httpx.Request) -> httpx.Response:
        body = BODIES.get((request.url.host, request.url.path))
        if body is not None:
            return httpx.Response(
                200, headers={"content-type": "application/json"}, content=body.read_bytes()
            )
        if str(request.url) == RSS_URL:
            content = (DISCOVERY / "feeds" / "publisher_rss.xml").read_bytes()
            return httpx.Response(200, headers={"content-type": "application/rss+xml"}, content=content)
        self.unrecorded.append(str(request.url))
        return httpx.Response(599)


class Queries:
    """An expand stage: the search asks `texts`, each under `filters`."""

    def __init__(self, texts: tuple[str, ...], filters: SearchFilters) -> None:
        self.texts = texts
        self._queries = tuple(ProviderQuery(query=text, filters=filters) for text in texts)

    async def run(self, state: SearchState) -> SearchState:
        return state.evolve(queries=self._queries)


def searched(enabled: tuple[SearchProviderName, ...], queries: Queries) -> SearchOutcome:
    """The search through the real registry and fan-out, each provider over its recorded body."""
    served = Recorded()
    transport = httpx.MockTransport(served.handle)
    clock = EventLoopClock()
    http = HttpSettings()
    factories = {
        SearchProviderName.OPENALEX: openalex_factory(
            http, version=VERSION, clock=clock, transport=transport
        ),
        SearchProviderName.RSS: feed_factory(
            http,
            version=VERSION,
            clock=clock,
            topics=(TOPIC,),
            cache=InMemoryFeedCache(),
            transport=transport,
        ),
        SearchProviderName.CROSSREF: crossref_factory(
            http, version=VERSION, clock=clock, transport=transport
        ),
    }
    settings = ProviderSettings(enabled=enabled, contact_email=SecretStr("coach@example.org"))
    registry = ProviderRegistry.from_settings(
        settings, {name: factories[name] for name in enabled}, clock=clock
    )
    service = FederatedSearchService(
        registry,
        InMemorySearchRepository(),
        clock=clock,
        ids=SequentialIdGenerator("SRCH"),
        expand=queries,
    )
    outcome = run_in_virtual_time(service.search(SearchRequest(query=queries.texts[0])))
    assert served.unrecorded == [], "a request no fixture recorded"
    return outcome


def records(outcome: SearchOutcome, provider: str) -> list[list[str | None]]:
    """Each query's record of `provider`: the ids of the works it was given, in order."""
    return [
        [result.provider_record_id for result in status.response.results]
        for status in outcome.provider_statuses
        if status.provider == provider and status.response is not None
    ]


def test_a_batching_provider_counts_each_work_it_returned_once_however_many_queries_it_answered() -> None:
    """OpenAlex, asked three queries in one joined request: seven records, four works."""
    outcome = searched((SearchProviderName.OPENALEX,), Queries(CARBON_QUERIES, CARBON_WINDOW))

    assert outcome.asked_together == frozenset({"openalex"})
    assert records(outcome, "openalex") == [
        ["W5550000001", "W5550000002", "W5550000004"],
        ["W5550000002", "W5550000004"],
        ["W5550000003", "W5550000004"],
    ]
    assert results_returned(outcome.provider_statuses, asked_together=outcome.asked_together) == {
        "openalex": 4
    }


def test_a_batching_feed_provider_counts_an_entry_two_queries_kept_once() -> None:
    """The feeds, read once for both queries: the Senate panel's item answered both, and counts once."""
    outcome = searched((SearchProviderName.RSS,), Queries(FEED_QUERIES, FEED_WINDOW))

    assert outcome.asked_together == frozenset({"rss"})
    titles = [
        [result.title for result in status.response.results]
        for status in outcome.provider_statuses
        if status.response is not None
    ]
    assert titles == [
        ["Senate panel advances health insurance subsidy bill", "Polling shows a tight Senate race"],
        ["Senate panel advances health insurance subsidy bill"],
    ]
    assert results_returned(outcome.provider_statuses, asked_together=outcome.asked_together) == {"rss": 2}


def test_beside_a_batching_provider_one_asked_each_query_alone_is_counted_per_query_as_before() -> None:
    """Crossref is asked each query in a call of its own and answers each with the five works of its
    recorded body (its README and `works_query.expected.json`): fifteen, as before v1-e08-t19. OpenAlex
    beside it, asked together, counts four."""
    outcome = searched(
        (SearchProviderName.OPENALEX, SearchProviderName.CROSSREF), Queries(CARBON_QUERIES, CARBON_WINDOW)
    )

    assert outcome.asked_together == frozenset({"openalex"})
    assert [len(ids) for ids in records(outcome, "crossref")] == [5, 5, 5]
    assert results_returned(outcome.provider_statuses, asked_together=outcome.asked_together) == {
        "openalex": 4,
        "crossref": 15,
    }


def test_a_batching_provider_asked_one_query_counts_what_that_query_returned() -> None:
    """A typed search asks one query: nothing is asked together, and the count is that record's length.
    Alone, `border adjustment` is answered by every work of the body: four."""
    outcome = searched((SearchProviderName.OPENALEX,), Queries(("border adjustment",), CARBON_WINDOW))

    assert outcome.asked_together == frozenset()
    assert results_returned(outcome.provider_statuses, asked_together=outcome.asked_together) == {
        "openalex": 4
    }

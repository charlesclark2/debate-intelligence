"""The one-time seed of the feed history (v1-e07-t28).

Every feed body is hand-written here: invented outlets on `.example` hosts, with entries dated by how
many days before :data:`NOW` they were published, so each page's span can be read off the test. Every
expected count, stop and request list is worked out by hand from those bodies (working agreement 6).
Nothing reaches the network: :class:`Site` answers the URLs a test gives it and fails on any other.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from email.utils import format_datetime
from typing import Final

import httpx
import pytest

from debate_core.application.feed_history_seed import FeedSeedResult, SeedStop
from debate_core.application.settings import HttpSettings, ProviderSettings
from debate_core.domain.discovery import ProviderQuery
from debate_core.domain.search import SearchFilters
from debate_core.integrations.discovery.feed_cache import InMemoryFeedCache
from debate_core.integrations.discovery.feed_config import FeedConfig, FeedReview, FeedSource
from debate_core.integrations.discovery.feed_history import InMemoryFeedHistory
from debate_core.integrations.discovery.feed_seed import FeedHistorySeed, feed_seed_factory, paged_url
from debate_core.integrations.discovery.feeds import feed_factory
from debate_core.testing.fakes.clock_and_ids import FixedClock

pytestmark = pytest.mark.anyio

NOW: Final = datetime(2026, 12, 12, 12, 0, tzinfo=UTC)
DISPATCH_FEED: Final = "https://www.dispatch.example/feed/"
DISPATCH_ROBOTS: Final = "https://www.dispatch.example/robots.txt"
POST_FEED: Final = "https://post.example/rss/all/"
POST_ROBOTS: Final = "https://post.example/robots.txt"
DISPATCH: Final = FeedSource(
    url=DISPATCH_FEED,
    publisher="Example Dispatch",
    review=FeedReview.COACH_REVIEWED,
    paging_parameter="paged",
)
POST: Final = FeedSource(url=POST_FEED, publisher="Example Post", review=FeedReview.COACH_REVIEWED)
INTERVAL: Final = 2.0


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


def page(url: str, number: int) -> str:
    return paged_url(url, "paged", number)


def rss(*days: float | None, slug: str = "story") -> httpx.Response:
    """An RSS page whose entries were published `days` before :data:`NOW` (`None`: undated), in that order."""
    items: list[str] = []
    for day in days:
        name = f"{slug}-{'undated' if day is None else str(day).replace('.', '-')}"
        date = "" if day is None else f"<pubDate>{format_datetime(NOW - timedelta(days=day))}</pubDate>"
        items.append(
            f"<item><title>Autonomous weapons story {name}</title>"
            f"<link>https://www.dispatch.example/{name}</link>{date}"
            "<description>A synthetic entry written for the seed's tests.</description></item>"
        )
    body = (
        '<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>Example Dispatch</title>'
        f"<link>https://www.dispatch.example/</link>{''.join(items)}</channel></rss>"
    )
    return httpx.Response(200, headers={"content-type": "application/rss+xml"}, content=body.encode())


def robots(text: str = "", status: int = 200) -> httpx.Response:
    return httpx.Response(status, headers={"content-type": "text/plain"}, content=text.encode())


@dataclass
class Site:
    """Answers each URL it was given, in turn and one at a time, and records the order they were asked."""

    answers: dict[str, httpx.Response | type[httpx.RequestError]]
    asked: list[str] = field(default_factory=list[str])
    in_flight: int = 0
    most_in_flight: int = 0

    async def handle(self, request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        assert url in self.answers, f"a request no answer was written for: {url}"
        self.asked.append(url)
        self.in_flight += 1
        self.most_in_flight = max(self.most_in_flight, self.in_flight)
        try:
            await asyncio.sleep(0)
            answer = self.answers[url]
            if isinstance(answer, httpx.Response):
                return answer
            raise answer("refused", request=request)
        finally:
            self.in_flight -= 1


@dataclass
class Waits:
    """The seed's sleep: records each wait and returns at once."""

    seconds: list[float] = field(default_factory=list[float])

    async def __call__(self, seconds: float) -> None:
        self.seconds.append(seconds)


def seeder(
    site: Site,
    *feeds: FeedSource,
    history: InMemoryFeedHistory | None = None,
    waits: Waits | None = None,
    max_pages: int | None = None,
) -> FeedHistorySeed:
    seed = feed_seed_factory(
        HttpSettings(per_host_interval_seconds=INTERVAL),
        version="0.0.0-test",
        clock=FixedClock(NOW),
        topics=(FeedConfig(topic="military-ai", description="The LD topic.", feeds=feeds or (DISPATCH,)),),
        history=history if history is not None else InMemoryFeedHistory(),
        transport=httpx.MockTransport(site.handle),
        sleep=waits if waits is not None else Waits(),
    )
    if max_pages is not None:
        seed._max_pages = max_pages  # pyright: ignore[reportPrivateUsage]
    return seed


async def seeded(
    site: Site,
    *feeds: FeedSource,
    history: InMemoryFeedHistory | None = None,
    max_pages: int | None = None,
) -> tuple[FeedSeedResult, ...]:
    seed = seeder(site, *feeds, history=history, max_pages=max_pages)
    try:
        return (await seed.seed()).feeds
    finally:
        await seed.aclose()


# --------------------------------------------------------------------------------------------
# How far a paged feed is read
# --------------------------------------------------------------------------------------------


async def test_a_paged_feed_is_read_until_a_page_holds_an_entry_older_than_thirty_days() -> None:
    history = InMemoryFeedHistory()
    site = Site(
        {
            DISPATCH_ROBOTS: robots("User-agent: *\nDisallow: /wp-admin/\n"),
            DISPATCH_FEED: rss(0.5, 1, 2),
            page(DISPATCH_FEED, 2): rss(4, 9, 15),
            page(DISPATCH_FEED, 3): rss(22, 29, 31, slug="older"),
        }
    )
    (result,) = await seeded(site, history=history)
    assert result == FeedSeedResult(
        publisher="Example Dispatch",
        paged=True,
        stop=SeedStop.REACHED_THIRTY_DAYS,
        pages=3,
        entries_read=9,
        entries_kept=8,
        days_reached=29,
    )
    assert site.asked == [
        DISPATCH_ROBOTS,
        DISPATCH_FEED,
        "https://www.dispatch.example/feed/?paged=2",
        "https://www.dispatch.example/feed/?paged=3",
    ]
    kept = history.get(DISPATCH_FEED)
    assert kept is not None
    assert [item.entry.link.rsplit("/", 1)[1] for item in kept.entries][-2:] == ["older-22", "older-29"]


async def test_a_paged_feed_stops_at_an_empty_page() -> None:
    site = Site({DISPATCH_ROBOTS: robots(), DISPATCH_FEED: rss(0, 1), page(DISPATCH_FEED, 2): rss()})
    (result,) = await seeded(site)
    assert (result.stop, result.pages, result.entries_read, result.days_reached) == (
        SeedStop.EMPTY_PAGE,
        2,
        2,
        1,
    )


async def test_a_paged_feed_stops_at_a_refused_page_and_keeps_what_it_read() -> None:
    site = Site(
        {
            DISPATCH_ROBOTS: robots(),
            DISPATCH_FEED: rss(0, 1),
            page(DISPATCH_FEED, 2): rss(3, 5, slug="second"),
            page(DISPATCH_FEED, 3): httpx.Response(404),
        }
    )
    (result,) = await seeded(site)
    assert (result.stop, result.pages, result.entries_read, result.entries_kept) == (
        SeedStop.PAGE_REFUSED,
        2,
        4,
        4,
    )
    assert result.reason is not None
    assert result.reason.startswith("HTTP 404")


async def test_a_feed_that_ignores_its_paging_parameter_stops_at_the_repeated_page() -> None:
    site = Site(
        {DISPATCH_ROBOTS: robots(), DISPATCH_FEED: rss(0, 1, 2), page(DISPATCH_FEED, 2): rss(0, 1, 2)}
    )
    (result,) = await seeded(site)
    assert (result.stop, result.pages, result.entries_read) == (SeedStop.REPEATED_PAGE, 2, 3)


async def test_a_paged_feed_stops_at_the_page_limit() -> None:
    site = Site(
        {
            DISPATCH_ROBOTS: robots(),
            DISPATCH_FEED: rss(0, slug="first"),
            page(DISPATCH_FEED, 2): rss(1, slug="second"),
            page(DISPATCH_FEED, 3): rss(2, slug="third"),
        }
    )
    (result,) = await seeded(site, max_pages=3)
    assert (result.stop, result.pages, result.entries_read) == (SeedStop.PAGE_LIMIT, 3, 3)


async def test_a_feed_with_no_paging_parameter_is_seeded_with_its_current_read_only() -> None:
    site = Site({POST_ROBOTS: robots(), POST_FEED: rss(0, 2, None, 6)})
    (result,) = await seeded(site, POST)
    assert result == FeedSeedResult(
        publisher="Example Post",
        paged=False,
        stop=SeedStop.NOT_PAGED,
        pages=1,
        entries_read=4,
        entries_kept=4,
        days_reached=6,
    )
    assert site.asked == [POST_ROBOTS, POST_FEED]


async def test_a_current_read_already_past_thirty_days_is_not_paged_further() -> None:
    site = Site({DISPATCH_ROBOTS: robots(), DISPATCH_FEED: rss(1, 12, 40)})
    (result,) = await seeded(site)
    assert (result.stop, result.pages, result.entries_read, result.entries_kept, result.days_reached) == (
        SeedStop.REACHED_THIRTY_DAYS,
        1,
        3,
        2,
        12,
    )


async def test_a_feed_failing_on_its_own_url_keeps_nothing_and_the_next_feed_is_still_seeded() -> None:
    history = InMemoryFeedHistory()
    site = Site(
        {
            DISPATCH_ROBOTS: robots(),
            DISPATCH_FEED: httpx.Response(503),
            POST_ROBOTS: robots(),
            POST_FEED: rss(0, 1),
        }
    )
    dispatch, post = await seeded(site, DISPATCH, POST, history=history)
    assert (dispatch.stop, dispatch.pages, dispatch.entries_kept, dispatch.days_reached) == (
        SeedStop.FEED_FAILED,
        0,
        0,
        None,
    )
    assert dispatch.reason == "HTTP 503"
    assert history.get(DISPATCH_FEED) is None
    assert (post.stop, post.entries_kept) == (SeedStop.NOT_PAGED, 2)


# --------------------------------------------------------------------------------------------
# robots.txt
# --------------------------------------------------------------------------------------------


async def test_a_feed_robots_txt_disallows_is_never_asked_for() -> None:
    site = Site({DISPATCH_ROBOTS: robots("User-agent: debate-research\nDisallow: /feed/\n")})
    (result,) = await seeded(site)
    assert (result.stop, result.pages, result.reason) == (SeedStop.FEED_REFUSED_BY_ROBOTS, 0, "disallowed")
    assert site.asked == [DISPATCH_ROBOTS]


async def test_a_paged_form_robots_txt_disallows_stops_the_seed_after_the_current_read() -> None:
    site = Site({DISPATCH_ROBOTS: robots("User-agent: *\nDisallow: /*?paged=\n"), DISPATCH_FEED: rss(0, 1)})
    (result,) = await seeded(site)
    assert (result.stop, result.pages, result.entries_read) == (SeedStop.ROBOTS_DISALLOWS_PAGE, 1, 2)
    assert site.asked == [DISPATCH_ROBOTS, DISPATCH_FEED]


@pytest.mark.parametrize(
    ("answer", "reason"),
    [
        pytest.param(robots(status=403), "robots_access_denied", id="robots-403"),
        pytest.param(robots(status=503), "robots_unreachable", id="robots-503"),
        pytest.param(httpx.ConnectError, "robots_unreachable", id="robots-connection-refused"),
    ],
)
async def test_a_robots_txt_that_cannot_be_read_or_is_denied_keeps_the_seed_off_its_site(
    answer: httpx.Response | type[httpx.RequestError], reason: str
) -> None:
    site = Site({DISPATCH_ROBOTS: answer})
    (result,) = await seeded(site)
    assert (result.stop, result.reason) == (SeedStop.FEED_REFUSED_BY_ROBOTS, reason)
    assert site.asked == [DISPATCH_ROBOTS]


async def test_a_site_with_no_robots_txt_publishes_no_rules_and_is_seeded() -> None:
    site = Site({DISPATCH_ROBOTS: robots(status=404), DISPATCH_FEED: rss(0), page(DISPATCH_FEED, 2): rss()})
    (result,) = await seeded(site)
    assert (result.stop, result.pages) == (SeedStop.EMPTY_PAGE, 2)


async def test_robots_txt_is_read_once_per_site() -> None:
    other_dispatch_feed = FeedSource(
        url="https://www.dispatch.example/category/defense/feed/",
        publisher="Example Dispatch",
        review=FeedReview.COACH_REVIEWED,
    )
    site = Site(
        {DISPATCH_ROBOTS: robots(), POST_ROBOTS: robots(), POST_FEED: rss(0), other_dispatch_feed.url: rss(1)}
    )
    site.answers[DISPATCH_FEED] = rss(0, slug="dispatch")
    site.answers[page(DISPATCH_FEED, 2)] = rss()
    await seeded(site, DISPATCH, POST, other_dispatch_feed)
    assert site.asked == [
        DISPATCH_ROBOTS,
        DISPATCH_FEED,
        page(DISPATCH_FEED, 2),
        POST_ROBOTS,
        POST_FEED,
        other_dispatch_feed.url,
    ]


# --------------------------------------------------------------------------------------------
# Pace, and what the history holds afterwards
# --------------------------------------------------------------------------------------------


async def test_the_seed_sends_one_request_at_a_time_with_the_interval_between_any_two() -> None:
    waits = Waits()
    site = Site(
        {
            DISPATCH_ROBOTS: robots(),
            DISPATCH_FEED: rss(0),
            page(DISPATCH_FEED, 2): rss(1, slug="second"),
            page(DISPATCH_FEED, 3): rss(),
            POST_ROBOTS: robots(),
            POST_FEED: rss(0, slug="post"),
        }
    )
    seed = seeder(site, DISPATCH, POST, waits=waits)
    summary = await seed.seed()
    await seed.aclose()
    assert summary.requests == len(site.asked) == 6
    assert site.most_in_flight == 1
    assert waits.seconds == [INTERVAL] * 5


async def test_a_seeded_entry_is_found_by_a_search_of_its_window() -> None:
    history = InMemoryFeedHistory()
    site = Site(
        {
            DISPATCH_ROBOTS: robots(),
            DISPATCH_FEED: rss(0, 1),
            page(DISPATCH_FEED, 2): rss(20, 25, slug="older"),
            page(DISPATCH_FEED, 3): httpx.Response(404),
        }
    )
    await seeded(site, history=history)
    later_read = httpx.MockTransport(lambda request: rss(0, 1))
    provider = feed_factory(
        HttpSettings(),
        version="0.0.0-test",
        clock=FixedClock(NOW),
        topics=(FeedConfig(topic="military-ai", description="The LD topic.", feeds=(DISPATCH,)),),
        cache=InMemoryFeedCache(),
        history=history,
        transport=later_read,
    )(ProviderSettings())
    window = SearchFilters(since=NOW - timedelta(days=21), until=NOW, max_results=10)
    response = await provider.search(ProviderQuery(query="autonomous weapons", filters=window))
    assert [result.url.rsplit("/", 1)[1] for result in response.results] == ["story-0", "story-1", "older-20"]


# --------------------------------------------------------------------------------------------
# Paged URLs and the configuration key
# --------------------------------------------------------------------------------------------


def test_a_paged_url_sets_the_parameter_beside_any_query_the_feed_has() -> None:
    assert (
        paged_url("https://www.dispatch.example/feed/", "paged", 2)
        == "https://www.dispatch.example/feed/?paged=2"
    )
    assert paged_url("https://www.dispatch.example/?feed=rss2&cat=4", "paged", 3) == (
        "https://www.dispatch.example/?feed=rss2&cat=4&paged=3"
    )


@pytest.mark.parametrize("parameter", ["paged=2", "page number", "", "?paged"])
def test_a_paging_parameter_is_one_query_parameter_name(parameter: str) -> None:
    with pytest.raises(ValueError, match="paging_parameter"):
        FeedSource(
            url=DISPATCH_FEED,
            publisher="Example Dispatch",
            review=FeedReview.COACH_REVIEWED,
            paging_parameter=parameter,
        )

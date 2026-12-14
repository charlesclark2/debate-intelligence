"""The one-time seed of the feed history, from a feed's older pages where it serves them (v1-e07-t28).

A feed's history (:mod:`~debate_core.integrations.discovery.feed_history`) only grows from the day it
ships, so :class:`FeedHistorySeed`, which `debate-research feeds seed` runs once, fills it with up to
thirty days of each configured feed's entries.

**Which pages.** Page one is the configured feed URL itself. A feed whose topic file names a
`paging_parameter` (WordPress documents `paged`: `/feed/?paged=2` is the feed's second page of posts)
is then read page by page, `?<parameter>=2`, `3`, and so on, until one of these stops it
(:class:`~debate_core.application.feed_history_seed.SeedStop`): a page holds an entry older than the
thirty days the history keeps; a page lists nothing; a page is refused or unreadable (WordPress
answers `404` past its last page); robots.txt disallows the next page; a page lists only entries
already read, which is a feed ignoring the parameter; or :data:`MAX_SEED_PAGES` pages are read. A
feed with no paging parameter is seeded with its current read alone. Nothing is ever fetched but the
configured feed URLs, their paged forms and each site's `/robots.txt`; no article page is.

**Politely.** Every request waits its turn: one at a time across the whole seed, never two at once to
any host, with `http.per_host_interval_seconds` between any two. Before any request to a site, the
site's `/robots.txt` is read once, with the platform's User-Agent, and every page is checked against
it by RFC 9309 (:class:`~debate_core.retrieval.robots_rules.RobotsRules`, the article fetcher's
reading): a page it disallows is never asked for, and a robots.txt that cannot be read, or that
answers 401 or 403, disallows everything on its site. `Crawl-delay` is not read, as the fetcher does
not read it.

**What it keeps.** Every page's entries join the feed's history in one write, as a search's read does
(:func:`~debate_core.integrations.discovery.feed_history.record_read`): one copy per link, the newest
page's copy first, pruned at thirty days and bounded in size. The result for each feed is counts and
days only, never an entry's text.
"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable, Sequence
from datetime import datetime
from typing import Final
from urllib.parse import urlsplit

import httpx

from debate_core.application.errors import ProviderError
from debate_core.application.feed_history_seed import FeedSeedResult, FeedSeedSummary, SeedStop
from debate_core.application.ports.providers import Clock
from debate_core.application.settings import HttpSettings
from debate_core.integrations.discovery.feed_cache import InMemoryFeedCache
from debate_core.integrations.discovery.feed_config import FeedConfig, FeedSource, feeds_of
from debate_core.integrations.discovery.feed_history import (
    HISTORY_WINDOW,
    FeedHistory,
    kept_entries,
    record_read,
)
from debate_core.integrations.discovery.feed_parsing import FeedEntry
from debate_core.integrations.discovery.feeds import (
    MAX_FEED_BYTES,
    PROVIDER_NAME,
    FeedFetcher,
    feed_client,
)
from debate_core.integrations.discovery.redaction import logger
from debate_core.retrieval.robots_rules import ROBOTS_MAX_BYTES, RobotsRules

__all__ = ["MAX_SEED_PAGES", "FeedHistorySeed", "feed_seed_factory", "paged_url"]

MAX_SEED_PAGES: Final = 100
"""The most pages of one feed the seed reads: thirty days of a feed of ten entries a page and thirty a day,
about 200 seconds of requests at dev's two-second pace."""

Sleep = Callable[[float], Awaitable[None]]


def paged_url(url: str, parameter: str, page: int) -> str:
    """Page `page` of the feed at `url`: the URL with `parameter=page` set in its query."""
    return str(httpx.URL(url).copy_set_param(parameter, str(page)))


class FeedHistorySeed:
    """Seeds each feed's history once, by the rules in the module docstring. Owns `client`."""

    def __init__(
        self,
        client: httpx.AsyncClient,
        *,
        feeds: Sequence[FeedSource],
        history: FeedHistory,
        clock: Clock,
        product_token: str,
        interval_seconds: float,
        sleep: Sleep = asyncio.sleep,
        max_bytes: int = MAX_FEED_BYTES,
        max_pages: int = MAX_SEED_PAGES,
    ) -> None:
        self._client = client
        self._feeds = tuple(feeds)
        self._history = history
        self._clock = clock
        self._product_token = product_token
        self._interval = interval_seconds
        self._sleep = sleep
        self._max_pages = max_pages
        self._fetcher = FeedFetcher(
            client, cache=InMemoryFeedCache(), clock=clock, provider=PROVIDER_NAME, max_bytes=max_bytes
        )
        self._robots: dict[str, RobotsRules] = {}
        self._requests = 0

    @property
    def feeds(self) -> tuple[FeedSource, ...]:
        return self._feeds

    def __repr__(self) -> str:
        return f"{type(self).__name__}(feeds={len(self._feeds)})"

    async def aclose(self) -> None:
        """Close the HTTP client and its connections."""
        await self._client.aclose()

    async def seed(self) -> FeedSeedSummary:
        """Seed every feed, one after another, and say what each reached."""
        now = self._clock.now()
        results = tuple([await self._seed_feed(feed, now) for feed in self._feeds])
        return FeedSeedSummary(feeds=results, requests=self._requests)

    async def _seed_feed(self, feed: FeedSource, now: datetime) -> FeedSeedResult:
        cutoff = now - HISTORY_WINDOW
        read: list[FeedEntry] = []
        links: set[str] = set()
        pages = 0
        reason: str | None = None
        page = 1
        while True:
            url = feed.url if page == 1 else paged_url(feed.url, feed.paging_parameter or "", page)
            refusal = (await self._robots_for(url)).refusal_for(url, product_token=self._product_token)
            if refusal is not None:
                stop = SeedStop.FEED_REFUSED_BY_ROBOTS if page == 1 else SeedStop.ROBOTS_DISALLOWS_PAGE
                reason = refusal.value
                break
            try:
                await self._take_turn()
                entries = self._fetcher.read(await self._fetcher.fetch_body(url)).entries
            except ProviderError as error:
                stop = SeedStop.FEED_FAILED if page == 1 else SeedStop.PAGE_REFUSED
                reason = str(error).removeprefix(f"{error.provider}: ")
                break
            pages += 1
            if not entries:
                stop = SeedStop.EMPTY_PAGE
                break
            new = [entry for entry in entries if entry.link not in links]
            if not new:
                stop = SeedStop.REPEATED_PAGE
                break
            links.update(entry.link for entry in new)
            read.extend(new)
            if any(entry.published_at is not None and entry.published_at < cutoff for entry in entries):
                stop = SeedStop.REACHED_THIRTY_DAYS
                break
            if feed.paging_parameter is None:
                stop = SeedStop.NOT_PAGED
                break
            if page >= self._max_pages:
                stop = SeedStop.PAGE_LIMIT
                break
            page += 1
        kept = (
            record_read(self._history, feed.url, read, now=now)
            if read
            else kept_entries(self._history, feed.url, now=now)
        )
        dated = [entry.published_at for entry in kept if entry.published_at is not None]
        result = FeedSeedResult(
            publisher=feed.publisher,
            paged=feed.paging_parameter is not None,
            stop=stop,
            pages=pages,
            entries_read=len(read),
            entries_kept=len(kept),
            days_reached=(now - min(dated)).days if dated else None,
            reason=reason,
        )
        logger.info(
            "feed seed: %s: %s after %d pages, %d entries read, %d kept",
            feed.publisher,
            stop.value,
            pages,
            len(read),
            len(kept),
        )
        return result

    async def _take_turn(self) -> None:
        """Wait out the interval after the previous request, then count this one."""
        if self._requests:
            await self._sleep(self._interval)
        self._requests += 1

    async def _robots_for(self, url: str) -> RobotsRules:
        """The robots.txt rules of `url`'s site, read once per seed."""
        parts = urlsplit(url)
        origin = f"{parts.scheme}://{parts.netloc}"
        rules = self._robots.get(origin)
        if rules is None:
            rules = await self._read_robots(f"{origin}/robots.txt")
            self._robots[origin] = rules
        return rules

    async def _read_robots(self, url: str) -> RobotsRules:
        await self._take_turn()
        try:
            async with self._client.stream(
                "GET", url, headers={"Accept": "text/plain, */*;q=0.1"}
            ) as response:
                body = bytearray()
                async for chunk in response.aiter_bytes():
                    body.extend(chunk)
                    if len(body) > ROBOTS_MAX_BYTES:
                        break
                return RobotsRules.from_response(response.status_code, bytes(body))
        except httpx.HTTPError as error:
            logger.info("feed seed: robots.txt unreadable (%s); its site is not seeded", type(error).__name__)
            return RobotsRules.unreachable()


def feed_seed_factory(
    http: HttpSettings,
    *,
    version: str,
    clock: Clock,
    topics: Sequence[FeedConfig],
    history: FeedHistory,
    transport: httpx.AsyncBaseTransport | None = None,
    sleep: Sleep = asyncio.sleep,
) -> FeedHistorySeed:
    """The seed over `topics`' feeds, each once, keeping into `history`, at the platform's per-host pace."""
    return FeedHistorySeed(
        feed_client(http, version=version, transport=transport),
        feeds=feeds_of(topics),
        history=history,
        clock=clock,
        product_token=http.user_agent_product,
        interval_seconds=http.per_host_interval_seconds,
        sleep=sleep,
        max_bytes=min(http.max_response_bytes, MAX_FEED_BYTES),
    )

"""Google News RSS search as a discovery provider, resolved to publisher URLs offline (v1-e07-t05).

:class:`GoogleNewsRssProvider` asks Google News's RSS search for the query, in the edition each
enabled topic names (`google_news:` in `config/feeds/<topic>.yaml`, off unless a topic turns it on),
and returns news :class:`~debate_core.domain.discovery.CandidateResult` values that point at the
publisher's own article, never at Google. Like the publisher feed provider it is discovery only and
is wrapped in :class:`~debate_core.integrations.discovery.resilience.ResilientProvider`; it fetches
and parses through :class:`~debate_core.integrations.discovery.feeds.FeedFetcher`, so conditional
GET, the size cap and the safe parser are the same.

**The request** (:func:`search_url`) is one `GET https://news.google.com/rss/search` per edition:
`q` is the query with `after:` the day before `since` and `before:` the day after `until`, because
Google reads those operators by whole days in an unstated time zone; `hl`, `gl` and `ceid` are the
edition. The exact window is then applied here, as the feed provider applies it. The query terms
are not matched again: Google matched them against the article, and the feed carries only titles.

**Resolving an item to its publisher** (PM ruling 2026-10-22). An item's `<link>` is a
`news.google.com/rss/articles/<id>` URL, and nothing may be asked of Google beyond the search feed
itself: no `batchexecute` call, no request for the article's page.
:func:`publisher_url_from_google_link` therefore decodes the id offline. Until late 2024 the id was
base64url of a small protobuf message whose field 4 held the publisher URL, and such an id still
decodes. The current ids hold an opaque token instead. The `<source url>` an item carries is the
outlet's home page, never the article, and is never a candidate's URL: one outlet's every story
would share it, and E08 would merge them all.

**Resolving an item by its headline** (v1-e07-t09). An item whose id does not decode can still be
found in its publisher's own feed (:class:`PublisherHeadlines`). Its `<source url>` names the site
(the registrable domain, so `www.npr.org` is the site of the configured `feeds.npr.org` feed), and
when exactly one entry of that site's configured feeds carries the same headline, as dedupe
normalizes titles (:func:`~debate_core.application.federated_dedupe.title_tokens`), the item takes
that entry's URL. The feeds are not fetched for this: their entries are the publisher feed
provider's last read of each, kept in the feed cache both providers share. In a search that asks
both providers that is usually the previous search's read, because the two run at once; a feed the
cache holds nothing for matches nothing. An entry on another site, at a site's front page or at
the item's `<source url>`, or on Google, is never taken, and neither is a headline two entries
share. An item resolved by neither route is dropped, as is one whose decoded URL is Google's own,
and each search logs how many it dropped and how many it resolved by headline. Google News stays
off in every topic until the coach turns it on.

**What a candidate keeps**: the title without the ` - Publisher` suffix Google appends, the
`<source>` name as the publication, the date, and Google's id for the item. The item's
`<description>` is only the headline and the outlet again, linked to Google, so there is no
snippet.
"""

from __future__ import annotations

import binascii
import time
from base64 import urlsafe_b64decode
from collections import defaultdict
from collections.abc import Callable, Mapping, Sequence
from datetime import datetime, timedelta
from typing import Final
from urllib.parse import urlsplit

import httpx
from pydantic import ValidationError

from debate_core.application.errors import ProviderError
from debate_core.application.federated_dedupe import title_tokens
from debate_core.application.ports.providers import Clock
from debate_core.application.settings import HttpSettings, ProviderSettings, SearchProviderName
from debate_core.domain.discovery import CandidateResult, ProviderQuery, ProviderResponse
from debate_core.domain.enums import SourceType
from debate_core.integrations.discovery.feed_cache import FeedCache
from debate_core.integrations.discovery.feed_config import FeedConfig, FeedSource, GoogleNewsConfig, feeds_of
from debate_core.integrations.discovery.feed_history import FeedHistory, InMemoryFeedHistory, kept_entries
from debate_core.integrations.discovery.feed_parsing import FeedEntry
from debate_core.integrations.discovery.feeds import (
    MAX_FEED_BYTES,
    FeedFetcher,
    FetchedFeed,
    feed_client,
    in_window,
    newest_first,
)
from debate_core.integrations.discovery.redaction import logger
from debate_core.retrieval import registrable_domain

__all__ = [
    "GOOGLE_NEWS_SEARCH_URL",
    "PROVIDER_NAME",
    "GoogleNewsRssProvider",
    "PublisherHeadlines",
    "candidate_at",
    "candidate_from_item",
    "google_news_factory",
    "headline",
    "is_google_hosted",
    "publisher_url_from_google_link",
    "search_url",
]

PROVIDER_NAME: Final = SearchProviderName.GOOGLE_NEWS.value
"""The name settings enable this provider by, and every result carries."""

GOOGLE_NEWS_SEARCH_URL: Final = "https://news.google.com/rss/search"
"""Google News's RSS search endpoint."""

_URL_FIELD_WIRE_TYPE: Final = 2
"""Protobuf's length-delimited wire type, the one a string field such as the URL is sent in."""


# --------------------------------------------------------------------------------------------
# Resolving an item to its publisher
# --------------------------------------------------------------------------------------------


def is_google_hosted(url: str) -> bool:
    """Whether `url` is on google.com or one of its subdomains (news.google.com included)."""
    host = (urlsplit(url).hostname or "").lower()
    return host == "google.com" or host.endswith(".google.com")


def publisher_url_from_google_link(link: str) -> str | None:
    """The publisher's URL for a Google News item link, decoded offline; `None` when it cannot be.

    A link that is not Google-hosted is already the publisher's. A `news.google.com` article link is
    decoded from its id (see the module docstring); anything else Google-hosted, or an id that holds
    no http(s) URL, or one that holds a Google URL, is `None`.
    """
    if not is_google_hosted(link):
        return _http_url(link)
    segments = [segment for segment in urlsplit(link).path.split("/") if segment]
    if "articles" not in segments[:-1]:
        return None
    article_id = segments[segments.index("articles") + 1]
    try:
        payload = urlsafe_b64decode(article_id + "=" * (-len(article_id) % 4))
    except (binascii.Error, ValueError):
        return None
    for value in _length_delimited_fields(payload):
        if not value.startswith((b"http://", b"https://")):
            continue
        try:
            url = _http_url(value.decode("ascii"))
        except UnicodeDecodeError:
            continue
        if url is not None and not is_google_hosted(url):
            return url
    return None


def _length_delimited_fields(payload: bytes) -> list[bytes]:
    """The values of the top-level length-delimited fields of a protobuf message, until it stops parsing."""
    values: list[bytes] = []
    position = 0
    while position < len(payload):
        key, position = _varint(payload, position)
        if key is None:
            break
        wire_type = key & 0x07
        if wire_type == 0:
            value, position = _varint(payload, position)
            if value is None:
                break
        elif wire_type == _URL_FIELD_WIRE_TYPE:
            length, position = _varint(payload, position)
            if length is None or position + length > len(payload):
                break
            values.append(payload[position : position + length])
            position += length
        elif wire_type == 1:
            position += 8
        elif wire_type == 5:
            position += 4
        else:
            break
    return values


def _varint(payload: bytes, position: int) -> tuple[int | None, int]:
    value = 0
    for shift in range(0, 64, 7):
        if position >= len(payload):
            return None, position
        byte = payload[position]
        position += 1
        value |= (byte & 0x7F) << shift
        if not byte & 0x80:
            return value, position
    return None, position


def _http_url(value: str) -> str | None:
    if not value or any(character.isspace() for character in value):
        return None
    parts = urlsplit(value)
    if parts.scheme not in ("http", "https") or not parts.netloc:
        return None
    return value


def _site(url: str) -> str | None:
    """The registrable domain of `url`'s host (`npr.org` for `feeds.npr.org`); `None` when it has none."""
    return registrable_domain((urlsplit(url).hostname or "").lower())


def _is_front_page(url: str) -> bool:
    """Whether `url` is a site's front page (no path beyond `/`, no query): it names the site, not a story."""
    parts = urlsplit(url)
    return parts.path in ("", "/") and not parts.query


class PublisherHeadlines:
    """The configured publishers' headlines, from the last read of each feed kept in the shared cache.

    Built by :meth:`read` from the entries the feed provider keeps for each configured feed, keyed by
    the feed's site (its registrable domain) and the headline's :func:`title_tokens`, dedupe's own
    normalization. An entry whose link is on another site, is a front page, or is Google's is left
    out: it is not the publisher's own article. :meth:`url_for` then answers for one Google News item.
    """

    def __init__(self, links: Mapping[tuple[str, tuple[str, ...]], frozenset[str]] | None = None) -> None:
        self._links = dict(links or {})

    @classmethod
    def read(
        cls,
        feeds: Sequence[FeedSource],
        cache: FeedCache,
        history: FeedHistory | None = None,
        *,
        now: datetime | None = None,
    ) -> PublisherHeadlines:
        """The headlines of `feeds` as `cache` holds them; a feed never read gives none and is not fetched."""
        links: dict[tuple[str, tuple[str, ...]], set[str]] = defaultdict(set)
        for feed in feeds:
            cached = cache.get(feed.url)
            site = _site(feed.url)
            if site is None:
                continue
            last_read = cached.entries if cached is not None else ()
            earlier = (
                kept_entries(history, feed.url, now=now) if history is not None and now is not None else ()
            )
            for entry in (*last_read, *earlier):
                if _site(entry.link) != site or _is_front_page(entry.link) or is_google_hosted(entry.link):
                    continue
                tokens = title_tokens(entry.title)
                if tokens:
                    links[(site, tokens)].add(entry.link)
        return cls({key: frozenset(found) for key, found in links.items()})

    def url_for(self, entry: FeedEntry) -> str | None:
        """The URL of the publisher's own entry with this item's headline; `None` unless there is exactly one.

        The publisher is the site of the item's `<source url>`, which is matched and never returned.
        """
        if entry.source_url is None:
            return None
        site = _site(entry.source_url)
        if site is None:
            return None
        links = self._links.get((site, title_tokens(headline(entry))), frozenset())
        if len(links) != 1:
            return None
        (link,) = links
        if link.rstrip("/") == entry.source_url.rstrip("/"):
            return None
        return link


def headline(entry: FeedEntry) -> str:
    """A Google News item's title without the ` - Publisher` suffix Google appends."""
    title = entry.title
    suffix = f" - {entry.source_name}" if entry.source_name else None
    if suffix is not None and title.endswith(suffix) and len(title) > len(suffix):
        title = title.removesuffix(suffix)
    return title


def candidate_from_item(entry: FeedEntry) -> CandidateResult | None:
    """One Google News item as a news candidate at the publisher URL decoded from its link, or `None`."""
    url = publisher_url_from_google_link(entry.link)
    return None if url is None else candidate_at(entry, url)


def candidate_at(entry: FeedEntry, url: str) -> CandidateResult | None:
    """One Google News item as a news candidate at its publisher's `url`; `None` if that is not valid."""
    try:
        return CandidateResult(
            provider=PROVIDER_NAME,
            provider_record_id=entry.entry_id,
            title=headline(entry),
            url=url,
            source_type=SourceType.NEWS,
            publication=entry.source_name,
            published_at=entry.published_at,
        )
    except ValidationError:
        return None


# --------------------------------------------------------------------------------------------
# The request and the adapter
# --------------------------------------------------------------------------------------------


def search_url(query: ProviderQuery, edition: GoogleNewsConfig) -> str:
    """The RSS search URL for `query` in `edition`; see the module docstring for the date operators."""
    terms = [query.query]
    if query.filters.since is not None:
        terms.append(f"after:{(query.filters.since.date() - timedelta(days=1)).isoformat()}")
    if query.filters.until is not None:
        terms.append(f"before:{(query.filters.until.date() + timedelta(days=1)).isoformat()}")
    parameters = {
        "q": " ".join(terms),
        "hl": edition.language,
        "gl": edition.country,
        "ceid": edition.edition,
    }
    return str(httpx.URL(GOOGLE_NEWS_SEARCH_URL, params=parameters))


def _editions(topics: Sequence[FeedConfig]) -> tuple[GoogleNewsConfig, ...]:
    """The distinct editions of the topics that enable Google News, in topic order."""
    seen: dict[tuple[str, str, str], GoogleNewsConfig] = {}
    for topic in topics:
        config = topic.google_news
        if config.enabled:
            seen.setdefault((config.language, config.country, config.edition), config)
    return tuple(seen.values())


class GoogleNewsRssProvider:
    """Searches Google News's RSS search for the enabled topics; a discovery `SearchProvider`.

    With no topic enabling Google News it answers every search with nothing and sends no request.
    Owns `client`; close it with :meth:`aclose`.
    """

    def __init__(
        self,
        client: httpx.AsyncClient,
        *,
        topics: Sequence[FeedConfig],
        cache: FeedCache,
        clock: Clock,
        history: FeedHistory | None = None,
        max_bytes: int = MAX_FEED_BYTES,
    ) -> None:
        self._client = client
        self._clock = clock
        self._editions = _editions(topics)
        self._publisher_feeds = feeds_of(topics)
        self._cache = cache
        self._history: FeedHistory = history if history is not None else InMemoryFeedHistory()
        self._fetcher = FeedFetcher(
            client, cache=cache, clock=clock, provider=PROVIDER_NAME, max_bytes=max_bytes
        )

    @property
    def name(self) -> str:
        return PROVIDER_NAME

    @property
    def editions(self) -> tuple[GoogleNewsConfig, ...]:
        """The editions every search asks, one request each."""
        return self._editions

    def __repr__(self) -> str:
        return f"{type(self).__name__}(editions={len(self._editions)})"

    async def aclose(self) -> None:
        """Close the HTTP client and its connections."""
        await self._client.aclose()

    async def search(self, query: ProviderQuery) -> ProviderResponse:
        started = time.perf_counter()
        outcomes: list[tuple[GoogleNewsConfig, FetchedFeed | ProviderError]] = []
        for edition in self._editions:
            try:
                outcomes.append((edition, await self._fetcher.fetch(search_url(query, edition))))
            except ProviderError as error:
                outcomes.append((edition, error))
        failures = [(edition, outcome) for edition, outcome in outcomes if isinstance(outcome, ProviderError)]
        if self._editions and len(failures) == len(self._editions):
            raise failures[0][1]
        kept: list[CandidateResult] = []
        seen_urls: set[str] = set()
        items = dropped = by_headline = 0
        headlines: PublisherHeadlines | None = None
        for _, outcome in outcomes:
            if isinstance(outcome, ProviderError):
                continue
            for entry in outcome.entries:
                items += 1
                url = publisher_url_from_google_link(entry.link)
                found_by_headline = False
                if url is None:
                    if headlines is None:
                        headlines = PublisherHeadlines.read(
                            self._publisher_feeds, self._cache, self._history, now=self._clock.now()
                        )
                    url = headlines.url_for(entry)
                    found_by_headline = url is not None
                candidate = None if url is None else candidate_at(entry, url)
                if candidate is None:
                    dropped += 1
                    continue
                by_headline += found_by_headline
                if candidate.url in seen_urls or not in_window(candidate.published_at, query.filters):
                    continue
                seen_urls.add(candidate.url)
                kept.append(candidate)
        if outcomes:
            logger.info(
                "%s: %d of %d items dropped, publisher URL not resolvable without asking Google; "
                "%d resolved by headline in a configured publisher's feed",
                self.name,
                dropped,
                items,
                by_headline,
            )
        results = tuple(newest_first(kept, lambda candidate: candidate.published_at))[
            : query.filters.max_results
        ]
        elapsed_ms = (time.perf_counter() - started) * 1000
        if failures:
            reasons = "; ".join(
                f"{edition.edition}: {str(error).removeprefix(f'{error.provider}: ')}"
                for edition, error in failures
            )
            return ProviderResponse(
                provider=self.name,
                results=results,
                elapsed_ms=elapsed_ms,
                partial=True,
                error=f"{len(failures)} of {len(self._editions)} editions failed: {reasons}",
            )
        return ProviderResponse(provider=self.name, results=results, elapsed_ms=elapsed_ms)


def google_news_factory(
    http: HttpSettings,
    *,
    version: str,
    clock: Clock,
    topics: Sequence[FeedConfig],
    cache: FeedCache,
    history: FeedHistory | None = None,
    transport: httpx.AsyncBaseTransport | None = None,
) -> Callable[[ProviderSettings], GoogleNewsRssProvider]:
    """The registry's factory for `google_news`, over the same topics and cache as `rss`'s."""

    def build(settings: ProviderSettings) -> GoogleNewsRssProvider:
        del settings
        return GoogleNewsRssProvider(
            feed_client(http, version=version, transport=transport),
            topics=topics,
            cache=cache,
            clock=clock,
            history=history,
            max_bytes=min(http.max_response_bytes, MAX_FEED_BYTES),
        )

    return build

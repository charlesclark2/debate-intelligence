"""The one-time seed of the feed history as the CLI sees it: what `debate-research feeds seed` runs.

Added by v1-e07-t28. The seed itself is the feed adapters'
(:class:`~debate_core.integrations.discovery.feed_seed.FeedHistorySeed`), built by the composition
root; a delivery package reaches it through :class:`FeedHistorySeeding` and reads its
:class:`FeedSeedSummary`, so no command imports an adapter.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol

__all__ = ["FeedHistorySeeding", "FeedSeedResult", "FeedSeedSummary", "SeedStop"]


class SeedStop(StrEnum):
    """Why the seed stopped reading one feed."""

    REACHED_THIRTY_DAYS = "reached_thirty_days"
    """A page held an entry older than the history keeps: the feed's thirty days are read."""
    EMPTY_PAGE = "empty_page"
    """A page listed no entry."""
    PAGE_REFUSED = "page_refused"
    """An older page was refused or unreadable (WordPress answers 404 past its last page)."""
    ROBOTS_DISALLOWS_PAGE = "robots_disallows_page"
    """The site's robots.txt disallows the next older page, so it was not asked for."""
    REPEATED_PAGE = "repeated_page"
    """An older page listed only entries already read: the feed ignores its paging parameter."""
    PAGE_LIMIT = "page_limit"
    """The most pages one feed is read for were read."""
    NOT_PAGED = "not_paged"
    """The feed has no paging parameter configured, so only its current read was taken."""
    FEED_REFUSED_BY_ROBOTS = "feed_refused_by_robots"
    """The site's robots.txt disallows the feed itself, or could not be read: nothing was asked for."""
    FEED_FAILED = "feed_failed"
    """The feed's own URL was refused or unreadable: nothing was kept."""


@dataclass(frozen=True, slots=True)
class FeedSeedResult:
    """What the seed read from one feed and what its history holds after it. Counts only, never an entry."""

    publisher: str
    paged: bool
    """Whether the feed has a paging parameter configured."""
    stop: SeedStop
    pages: int
    """Pages of the feed read, its current page included."""
    entries_read: int
    """Distinct entries those pages listed."""
    entries_kept: int
    """Entries in the feed's history after the seed, within thirty days."""
    days_reached: int | None
    """Whole days from the seed back to the oldest dated entry kept; `None` when none is dated."""
    reason: str | None = None
    """Why the last request failed or was not sent, without any feed text (`HTTP 404`, `disallowed`)."""


@dataclass(frozen=True, slots=True)
class FeedSeedSummary:
    """The whole seed: one result per feed, in the order they were read, and every request it sent."""

    feeds: tuple[FeedSeedResult, ...]
    requests: int
    """Requests sent, robots.txt included."""


class FeedHistorySeeding(Protocol):
    """Seeds the configured feeds' histories once; owns its HTTP client until :meth:`aclose`."""

    async def seed(self) -> FeedSeedSummary: ...

    async def aclose(self) -> None: ...

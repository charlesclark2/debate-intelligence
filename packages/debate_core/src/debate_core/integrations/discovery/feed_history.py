"""Every entry a publisher feed has served, kept for thirty days (v1-e07-t28).

A feed lists only its newest entries, 2 to 4 days of them for most outlets, while most of what a
search's window reaches is older. So each time the
:class:`~debate_core.integrations.discovery.feeds.FeedProvider` reads a configured feed, the entries
it read join that feed's **history**, and a search matches its queries against the history as well
as the read; the Google News headline match
(:class:`~debate_core.integrations.discovery.google_news_rss.PublisherHeadlines`) reads it too. The
one-time seed (:mod:`~debate_core.integrations.discovery.feed_seed`) fills a history from a feed's
older pages, where the feed has them.

**What is kept** (:func:`merged`):

* every entry a read served, as the read reduced it
  (:class:`~debate_core.integrations.discovery.feed_parsing.FeedEntry`: a title, a link, a snippet of
  at most 500 characters, never a feed's full content), with the moment of the read that served it;
* one copy per link. A read's copy of an entry replaces the copy kept from an earlier read, so the
  newest copy wins, and within one read the first listing wins, as a search's own listing does. Every
  entry has a link (the parser skips one without), so the link is always the key;
* for :data:`HISTORY_WINDOW`, thirty days, counted from the entry's date, or, for an entry with no
  date, from the last read that served it. An older entry is pruned when the history is written and
  left out when it is read;
* at most :data:`MAX_HISTORY_ENTRIES` entries and :data:`MAX_HISTORY_BYTES` bytes per feed, the newest
  kept, so a feed that publishes hundreds of items a day still keeps a bounded file.

**On disk**: :class:`FileFeedHistory` keeps one JSON file per feed in `<storage.data_dir>/feed_history/`
(:data:`FEED_HISTORY_DIRECTORY`), named as the feed cache names its files, by the SHA-256 of the feed's
URL. It is local to the machine, like the feed cache, and is never uploaded. A file that cannot be read,
or that was written for another URL, is an empty history; one that cannot be written costs the next
search the entries it would have kept, never the search itself. :class:`InMemoryFeedHistory` is the
same for tests, and what a provider built without a history keeps for its own lifetime.
"""

from __future__ import annotations

import os
import tempfile
from collections.abc import Sequence
from datetime import datetime, timedelta
from pathlib import Path
from typing import Final, Protocol, runtime_checkable

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from debate_core.integrations.discovery.feed_cache import cache_file_name
from debate_core.integrations.discovery.feed_parsing import FeedEntry
from debate_core.integrations.discovery.redaction import logger

__all__ = [
    "FEED_HISTORY_DIRECTORY",
    "HISTORY_DAYS",
    "HISTORY_WINDOW",
    "MAX_HISTORY_BYTES",
    "MAX_HISTORY_ENTRIES",
    "FeedHistory",
    "FileFeedHistory",
    "InMemoryFeedHistory",
    "KeptEntry",
    "KeptFeed",
    "kept_entries",
    "merged",
    "record_read",
]

HISTORY_DAYS: Final = 30
"""How many days of a feed's entries are kept: a search's usual window (the spec's thirty days)."""

HISTORY_WINDOW: Final = timedelta(days=HISTORY_DAYS)
""":data:`HISTORY_DAYS` as a duration."""

MAX_HISTORY_ENTRIES: Final = 3000
"""The most entries kept for one feed: thirty days of a feed publishing 100 items a day."""

MAX_HISTORY_BYTES: Final = 4 * 1024 * 1024
"""The most bytes of JSON kept for one feed's entries, the newest first."""

FEED_HISTORY_DIRECTORY: Final = "feed_history"
"""The directory inside `storage.data_dir` the composition root gives :class:`FileFeedHistory`."""


class KeptEntry(BaseModel):
    """One entry of a feed's history, with the moment the read that served this copy was made."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    entry: FeedEntry
    seen_at: datetime = Field(description="When the read that served this copy of the entry was made.")

    @property
    def dated(self) -> datetime:
        """What the entry's age counts from: its date, or, undated, the read that last served it."""
        return self.entry.published_at if self.entry.published_at is not None else self.seen_at


class KeptFeed(BaseModel):
    """One feed's history: its entries, newest first."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    url: str = Field(description="The feed URL the entries were read from.")
    entries: tuple[KeptEntry, ...] = Field(default=(), description="The kept entries, newest first.")


@runtime_checkable
class FeedHistory(Protocol):
    """Where the feed provider keeps each feed's history."""

    def get(self, url: str) -> KeptFeed | None:
        """The history kept for `url`, or `None`."""
        ...

    def put(self, feed: KeptFeed) -> None:
        """Keep `feed` as the history for its URL, replacing the earlier one."""
        ...


class InMemoryFeedHistory:
    """A :class:`FeedHistory` that lasts as long as the object."""

    def __init__(self) -> None:
        self._feeds: dict[str, KeptFeed] = {}

    def get(self, url: str) -> KeptFeed | None:
        return self._feeds.get(url)

    def put(self, feed: KeptFeed) -> None:
        self._feeds[feed.url] = feed


class FileFeedHistory:
    """A :class:`FeedHistory` of JSON files in one directory, created on first write."""

    def __init__(self, directory: Path) -> None:
        self._directory = directory

    @property
    def directory(self) -> Path:
        return self._directory

    def __repr__(self) -> str:
        return f"{type(self).__name__}({str(self._directory)!r})"

    def get(self, url: str) -> KeptFeed | None:
        path = self._directory / cache_file_name(url)
        try:
            text = path.read_text(encoding="utf-8")
        except FileNotFoundError:
            return None
        except (OSError, UnicodeDecodeError) as error:
            logger.warning(
                "feed history file %s unreadable (%s); starting it afresh", path.name, type(error).__name__
            )
            return None
        try:
            feed = KeptFeed.model_validate_json(text)
        except ValidationError:
            logger.warning("feed history file %s is not a feed history; starting it afresh", path.name)
            return None
        return feed if feed.url == url else None

    def put(self, feed: KeptFeed) -> None:
        self._directory.mkdir(parents=True, exist_ok=True)
        path = self._directory / cache_file_name(feed.url)
        handle, temporary = tempfile.mkstemp(dir=self._directory, prefix=".", suffix=".tmp")
        try:
            with os.fdopen(handle, "w", encoding="utf-8") as stream:
                stream.write(feed.model_dump_json())
            Path(temporary).replace(path)
        except BaseException:
            Path(temporary).unlink(missing_ok=True)
            raise


def merged(kept: Sequence[KeptEntry], read: Sequence[FeedEntry], *, now: datetime) -> tuple[KeptEntry, ...]:
    """`kept` with the entries of a read made at `now` joined to it, by the rules in the module docstring.

    Newest first; entries of equal age keep the read's order, then the history's.
    """
    by_link: dict[str, KeptEntry] = {}
    for entry in read:
        by_link.setdefault(entry.link, KeptEntry(entry=entry, seen_at=now))
    for earlier in kept:
        by_link.setdefault(earlier.entry.link, earlier)
    cutoff = now - HISTORY_WINDOW
    current = [item for item in by_link.values() if item.dated >= cutoff]
    current.sort(key=lambda item: item.dated, reverse=True)
    bounded: list[KeptEntry] = []
    size = 0
    for item in current[:MAX_HISTORY_ENTRIES]:
        size += len(item.model_dump_json()) + 1
        if size > MAX_HISTORY_BYTES:
            break
        bounded.append(item)
    return tuple(bounded)


def kept_entries(history: FeedHistory, url: str, *, now: datetime) -> tuple[FeedEntry, ...]:
    """The entries kept for `url` that are not yet :data:`HISTORY_WINDOW` old at `now`, newest first."""
    feed = history.get(url)
    if feed is None:
        return ()
    cutoff = now - HISTORY_WINDOW
    return tuple(item.entry for item in feed.entries if item.dated >= cutoff)


def record_read(
    history: FeedHistory, url: str, read: Sequence[FeedEntry], *, now: datetime
) -> tuple[FeedEntry, ...]:
    """Join a read of `url` made at `now` to its history, keep it, and return the entries kept, newest first.

    A history that cannot be written is logged and costs nothing else: the entries are returned as if
    it had been.
    """
    earlier = history.get(url)
    entries = merged(earlier.entries if earlier is not None else (), read, now=now)
    try:
        history.put(KeptFeed(url=url, entries=entries))
    except OSError as error:
        logger.warning("feed history not written (%s)", type(error).__name__)
    return tuple(item.entry for item in entries)

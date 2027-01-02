"""The landscape bundles, as the pilot's landscape pages read them (`v1-e39-t17`, gate item 11).

:class:`LandscapeShelf` holds, for each caselist with a published bundle, the newest snapshot's
`report.md` and, unless a removal deleted it, its `schools.md`, each turned into whatever the pages
need by the `prepare` function the app gives it (rendered pages, in `debate_api`), so a page view
renders nothing it rendered a moment ago.

## Held no longer than five minutes

Before answering, a shelf older than :data:`~debate_core.domain.landscape_pages.LANDSCAPE_HOLD` lists
`reports/landscape/` again. A caselist whose newest bundle's files are the ones held (by key, size and
modification time) keeps what was prepared; any other is read again and prepared again. So a deleted
school view, a republished report or a newer snapshot reaches the pages within five minutes, and a
caselist whose bundles are all gone drops off.

If the listing or a read fails (a file deleted between the two included), the shelf is dropped and
:class:`LandscapeUnavailable` raised: an old shelf is never served past its five minutes because the
bucket did not answer.

## Each earlier topic's last report (`v1-e39-t39`)

A caselist's newest report is on its current topic. :func:`landscape_topics` groups the older ones by the
`Topic` row each holds and takes each topic's latest snapshot: its school view is that snapshot's or none.
The rows are read from each report's first bytes, :data:`TOPIC_ROWS_AT_ONCE` at a time, and kept until the
file's key, size or time changes. An earlier report is read when somebody opens it and served for five minutes
from the start of that read, then read again, so a page of it never shows a file read longer ago than that. At
most :data:`EARLIER_REPORTS_HELD` are held.

**None of this is waited for by a view of a newest report.** The rows and the earlier reports have a lock
each, taken only after the newest bundles' own is let go, and `earlier` reads them through its own threads:
six reads that hang would otherwise fill the pool that the newest bundles are read on.

## What it reads, and how

Through :class:`LandscapeObjects`, which :class:`~debate_core.integrations.s3.S3EvidenceObjectStore`
already is, and :class:`EarlierReportObjects`, which
:class:`~debate_core.integrations.s3.earlier_reports.S3EarlierReports` is: one listing of the prefix (the
function's role may list `reports/landscape/` and nothing else), a report's first bytes, and each file read
whole downloaded to a scratch directory that is gone when the read is. Nothing here logs a key, a topic, a
school or a team code.
"""

from __future__ import annotations

import asyncio
import tempfile
from collections import OrderedDict
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Final, Protocol

from debate_core.application.errors import BlobIntegrityError, DomainError, NotFound, StoreError
from debate_core.application.ports.evidence_store import ObjectInfo, ObjectKey
from debate_core.domain.landscape_pages import (
    LANDSCAPE_HOLD,
    LANDSCAPE_PREFIX,
    REPORT_FILE,
    SCHOOL_VIEW_FILE,
    bundle_file,
)
from debate_core.domain.landscape_topics import (
    TOPIC_ROW_BYTES,
    landscape_address,
    past_seasons,
    report_topic,
)

__all__ = [
    "EARLIER_REPORTS_HELD",
    "TOPIC_ROWS_AT_ONCE",
    "EarlierReportObjects",
    "HeldBundle",
    "LandscapeBundle",
    "LandscapeObjects",
    "LandscapeShelf",
    "LandscapeTopic",
    "LandscapeTopics",
    "LandscapeUnavailable",
    "landscape_topics",
    "newest_bundles",
    "published_bundles",
]

EARLIER_REPORTS_HELD: Final = 4
"""The most earlier reports held at once, the one being read included; the longest unread makes room."""

TOPIC_ROWS_AT_ONCE: Final = 6
"""How many reports' `Topic` rows are read at the same time."""

type _FileStamp = tuple[str, int, datetime | None]
"""What says whether a file is the one already read: its key, size and time."""


class LandscapeObjects(Protocol):
    """The reads of the evidence bucket that the newest reports need."""

    async def list_objects(self, prefix: str) -> tuple[ObjectInfo, ...]: ...

    async def get_file(self, key: ObjectKey, destination: Path) -> ObjectInfo: ...


class EarlierReportObjects(Protocol):
    """The reads of the same bucket that the earlier topics need."""

    async def get_file(self, key: ObjectKey, destination: Path) -> ObjectInfo: ...

    async def first_bytes(self, key: ObjectKey, count: int) -> bytes: ...


class LandscapeUnavailable(DomainError):
    """The bundles could not be read, so no landscape page is shown."""

    def __init__(self) -> None:
        super().__init__("the landscape bundles could not be read")


@dataclass(frozen=True, slots=True)
class PublishedBundle:
    """The files of one complete bundle, as the listing gave them."""

    caselist: str
    snapshot: date
    report: ObjectInfo
    school_view: ObjectInfo | None

    @property
    def files(self) -> tuple[_FileStamp, ...]:
        """What says whether these are the files already held."""
        return tuple(_stamp(one) for one in (self.report, self.school_view) if one is not None)


@dataclass(frozen=True, slots=True)
class LandscapeBundle:
    """One bundle's two Markdown files, as `prepare` is given them."""

    caselist: str
    snapshot: date
    report_markdown: str
    school_view_markdown: str | None
    """`None` when the snapshot holds no `schools.md`: a removal deleted it."""
    ended_topic: str | None = None
    """The earlier topic this is the last report on; `None` for a caselist's newest report."""


@dataclass(frozen=True, slots=True)
class HeldBundle[PreparedT]:
    caselist: str
    snapshot: date
    prepared: PreparedT
    files: tuple[_FileStamp, ...]
    topic: str | None = None
    """The topic its `Topic` row names, or `None` when the row can't be read."""


@dataclass(frozen=True, slots=True)
class LandscapeTopic:
    """One topic of a caselist, and the bundle that is its last."""

    topic: str | None
    """`None` for a newest report whose `Topic` row can't be read."""
    ended: bool
    published: PublishedBundle

    @property
    def caselist(self) -> str:
        return self.published.caselist

    @property
    def snapshot(self) -> date:
        return self.published.snapshot

    @property
    def has_school_view(self) -> bool:
        return self.published.school_view is not None

    @property
    def address(self) -> str:
        """Where its report is: under `/topics/` once the topic has ended."""
        return landscape_address(self.caselist, self.topic if self.ended else None)


@dataclass(frozen=True, slots=True)
class LandscapeTopics:
    current: tuple[LandscapeTopic, ...]
    """One for each caselist, but for a past season's, by caselist."""
    earlier: tuple[LandscapeTopic, ...]
    """The newest snapshot first."""

    def find(self, caselist: str, topic: str) -> LandscapeTopic | None:
        every = (*self.current, *self.earlier)
        return next((one for one in every if (one.caselist, one.topic) == (caselist, topic)), None)


def _stamp(info: ObjectInfo) -> _FileStamp:
    return (info.key, info.size, info.last_modified)


def published_bundles(listing: tuple[ObjectInfo, ...]) -> dict[str, tuple[PublishedBundle, ...]]:
    """For each caselist, every snapshot holding `report.md`, oldest first, each with its own `schools.md`."""
    by_snapshot: dict[tuple[str, date], dict[str, ObjectInfo]] = {}
    for info in listing:
        found = bundle_file(info.key)
        if found is not None and found.name in (REPORT_FILE, SCHOOL_VIEW_FILE):
            by_snapshot.setdefault((found.caselist, found.snapshot), {})[found.name] = info
    published: dict[str, tuple[PublishedBundle, ...]] = {}
    for (caselist, snapshot), files in sorted(by_snapshot.items()):
        if REPORT_FILE in files:
            bundle = PublishedBundle(
                caselist=caselist,
                snapshot=snapshot,
                report=files[REPORT_FILE],
                school_view=files.get(SCHOOL_VIEW_FILE),
            )
            published[caselist] = (*published.get(caselist, ()), bundle)
    return published


def newest_bundles(listing: tuple[ObjectInfo, ...]) -> dict[str, PublishedBundle]:
    """For each caselist, its newest snapshot holding `report.md`, and that snapshot's `schools.md` if any."""
    return {caselist: bundles[-1] for caselist, bundles in published_bundles(listing).items()}


def landscape_topics(
    published: Mapping[str, Sequence[PublishedBundle]],
    topic_of: Callable[[PublishedBundle], str | None],
) -> LandscapeTopics:
    """Each caselist's current topic and its earlier ones, each with its last bundle.

    A topic's last bundle is its latest snapshot, chosen by the reports alone: whether that snapshot still has
    its school view plays no part, so an older week's is never taken in its place. An older report whose topic
    can't be read is left out. A newest one keeps its place, and its caselist then lists no earlier topic.
    """
    past = past_seasons(published)
    current: list[LandscapeTopic] = []
    earlier: list[LandscapeTopic] = []
    for caselist, bundles in sorted(published.items()):
        newest, topic = bundles[-1], topic_of(bundles[-1])
        ended = topic is not None and caselist in past
        (earlier if ended else current).append(LandscapeTopic(topic, ended, newest))
        if topic is not None:
            last = {topic_of(bundle): bundle for bundle in bundles}
            earlier += [LandscapeTopic(one, True, last[one]) for one in last if one not in (None, topic)]
    earlier.sort(key=lambda one: one.snapshot, reverse=True)
    return LandscapeTopics(tuple(current), tuple(earlier))


class LandscapeShelf[PreparedT]:
    """The newest bundles, held at most five minutes, each prepared once while it is unchanged; and, read
    when one is opened, each earlier topic's last bundle."""

    def __init__(
        self,
        objects: LandscapeObjects,
        *,
        earlier: EarlierReportObjects,
        prepare: Callable[[LandscapeBundle], PreparedT],
        clock: Callable[[], datetime],
    ) -> None:
        """`earlier` reads the `Topic` rows and the earlier reports from the same bucket: in the function
        through threads of its own, so that nothing hung there holds up a newest bundle."""
        self._objects = objects
        self._earlier_objects = earlier
        self._prepare = prepare
        self._clock = clock
        self._published: Mapping[str, tuple[PublishedBundle, ...]] = {}
        self._held: dict[str, HeldBundle[PreparedT]] = {}
        self._read_at: datetime | None = None
        self._lock = asyncio.Lock()
        self._topic_rows: dict[_FileStamp, str | None] = {}
        self._topic_rows_lock = asyncio.Lock()
        self._earlier: OrderedDict[tuple[str, str | None], tuple[datetime, HeldBundle[PreparedT]]] = (
            OrderedDict()
        )
        """Each earlier report held, by caselist and topic, with the time its read began; last used last."""
        self._earlier_lock = asyncio.Lock()

    async def bundles(self) -> Mapping[str, HeldBundle[PreparedT]]:
        """Every caselist's newest bundle, by caselist, read again first if the shelf is five minutes old.

        :class:`LandscapeUnavailable` when the bucket cannot be listed or a file read.
        """
        return (await self._shelf())[1]

    async def topics(self) -> LandscapeTopics:
        """Every topic with a report. :class:`LandscapeUnavailable` when a `Topic` row could not be read."""
        published, newest = await self._shelf()
        return await self._topics(published, newest)

    async def last_report(self, caselist: str, topic: str) -> HeldBundle[PreparedT] | None:
        """The last bundle on `topic`: the newest one while the topic is current; `None` if it has none.

        `topic` is only ever compared with the topics found, so nothing asked for reaches a key.
        """
        published, newest = await self._shelf()
        found = (await self._topics(published, newest)).find(caselist, topic)
        if found is None:
            return None
        if not found.ended:
            return newest[caselist]
        held = self._held_earlier(found)
        if held is not None:
            return held
        async with self._earlier_lock:
            return self._held_earlier(found) or await self._read_earlier(found)

    # The newest bundles -----------------------------------------------------------------------

    async def _shelf(
        self,
    ) -> tuple[Mapping[str, tuple[PublishedBundle, ...]], Mapping[str, HeldBundle[PreparedT]]]:
        """Every bundle in the listing, and the newest ones held, both from the same listing."""
        async with self._lock:
            now = self._clock()
            if self._read_at is None or now - self._read_at >= LANDSCAPE_HOLD:
                try:
                    listing = await self._objects.list_objects(LANDSCAPE_PREFIX)
                    self._published = published_bundles(listing)
                    self._held = await self._read(self._held)
                except (StoreError, NotFound, BlobIntegrityError):
                    self._published, self._held, self._read_at = {}, {}, None
                    self._earlier.clear()
                    raise LandscapeUnavailable() from None
                self._read_at = now
                self._drop_what_is_gone()
            return self._published, dict(self._held)

    async def _read(self, held: Mapping[str, HeldBundle[PreparedT]]) -> dict[str, HeldBundle[PreparedT]]:
        fresh: dict[str, HeldBundle[PreparedT]] = {}
        for caselist, bundles in self._published.items():
            published, kept = bundles[-1], held.get(caselist)
            if kept is not None and (kept.snapshot, kept.files) == (published.snapshot, published.files):
                fresh[caselist] = kept
                continue
            bundle = LandscapeBundle(
                caselist=caselist,
                snapshot=published.snapshot,
                report_markdown=await self._text(self._objects, published.report),
                school_view_markdown=(
                    None
                    if published.school_view is None
                    else await self._text(self._objects, published.school_view)
                ),
            )
            fresh[caselist] = await self._prepared(bundle, published)
        return fresh

    # The earlier topics -----------------------------------------------------------------------

    async def _topics(
        self,
        published: Mapping[str, tuple[PublishedBundle, ...]],
        newest: Mapping[str, HeldBundle[PreparedT]],
    ) -> LandscapeTopics:
        older = {_stamp(one.report): one.report for bundles in published.values() for one in bundles[:-1]}
        async with self._topic_rows_lock:
            rows = {stamp: self._topic_rows[stamp] for stamp in older if stamp in self._topic_rows}
            self._topic_rows = rows
            gate = asyncio.Semaphore(TOPIC_ROWS_AT_ONCE)

            async def read(stamp: _FileStamp, report: ObjectInfo) -> None:
                async with gate:
                    rows[stamp] = await self._topic_row(report)

            try:
                await asyncio.gather(*(read(*one) for one in older.items() if one[0] not in rows))
            except (StoreError, BlobIntegrityError):
                raise LandscapeUnavailable() from None

        def topic_of(bundle: PublishedBundle) -> str | None:
            stamp = _stamp(bundle.report)
            return rows[stamp] if stamp in rows else newest[bundle.caselist].topic

        return landscape_topics(published, topic_of)

    async def _topic_row(self, report: ObjectInfo) -> str | None:
        """The topic `report` names; `None` too for one deleted since the listing, or empty."""
        if report.size == 0:
            return None
        try:
            return report_topic(await self._earlier_objects.first_bytes(report.key, TOPIC_ROW_BYTES))
        except NotFound:
            return None

    def _held_earlier(self, found: LandscapeTopic) -> HeldBundle[PreparedT] | None:
        """`found`'s report as it is held, if its files are the listing's and its five minutes not over."""
        key = (found.caselist, found.topic)
        if key not in self._earlier:
            return None
        read_at, held = self._earlier[key]
        if held.files != found.published.files or self._clock() - read_at >= LANDSCAPE_HOLD:
            return None
        self._earlier.move_to_end(key)
        return held

    async def _read_earlier(self, found: LandscapeTopic) -> HeldBundle[PreparedT]:
        key, published = (found.caselist, found.topic), found.published
        self._earlier.pop(key, None)
        while len(self._earlier) >= EARLIER_REPORTS_HELD:
            self._earlier.popitem(last=False)
        read_at = self._clock()
        try:
            bundle = LandscapeBundle(
                caselist=found.caselist,
                snapshot=found.snapshot,
                report_markdown=await self._text(self._earlier_objects, published.report),
                school_view_markdown=await self._school_view_text(published.school_view),
                ended_topic=found.topic,
            )
        except (StoreError, NotFound, BlobIntegrityError):
            raise LandscapeUnavailable() from None
        held = await self._prepared(bundle, published)
        if self._clock() - read_at >= LANDSCAPE_HOLD:
            raise LandscapeUnavailable()
        self._earlier[key] = (read_at, held)
        return held

    async def _school_view_text(self, info: ObjectInfo | None) -> str | None:
        """An earlier report's school view; `None` too when it was deleted since the listing."""
        if info is None:
            return None
        try:
            return await self._text(self._earlier_objects, info)
        except NotFound:
            return None

    def _drop_what_is_gone(self) -> None:
        """Let go of an earlier report whose files the listing no longer holds, as after a removal."""
        stored = {bundle.files for bundles in self._published.values() for bundle in bundles}
        for key in [key for key, (_, held) in self._earlier.items() if held.files not in stored]:
            del self._earlier[key]

    # Reading one bundle -----------------------------------------------------------------------

    async def _prepared(self, bundle: LandscapeBundle, published: PublishedBundle) -> HeldBundle[PreparedT]:
        return HeldBundle(
            caselist=bundle.caselist,
            snapshot=bundle.snapshot,
            prepared=await asyncio.to_thread(self._prepare, bundle),
            files=published.files,
            topic=report_topic(bundle.report_markdown[:TOPIC_ROW_BYTES].encode()[:TOPIC_ROW_BYTES]),
        )

    async def _text(self, objects: LandscapeObjects | EarlierReportObjects, info: ObjectInfo) -> str:
        with tempfile.TemporaryDirectory(prefix="tub-landscape-") as scratch:
            destination = Path(scratch) / "bundle-file"
            await objects.get_file(info.key, destination)
            return destination.read_text(encoding="utf-8", errors="replace")

"""How the shelf reads and holds each earlier topic's last report (`v1-e39-t39`).

What the pages show is `packages/debate_api/tests/test_landscape_pages_earlier_topics.py`'s. Here a made-up
bucket counts what is read, and can hold a read until the test lets it go.
"""

from __future__ import annotations

import asyncio
from collections.abc import Generator
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from debate_core.application.errors import NotFound, StoreUnavailable
from debate_core.application.ports.evidence_store import ObjectInfo, ObjectKey
from debate_core.application.tub.landscape_pages import (
    EARLIER_REPORTS_HELD,
    TOPIC_ROWS_AT_ONCE,
    LandscapeBundle,
    LandscapeShelf,
    LandscapeUnavailable,
)

pytestmark = pytest.mark.anyio

AT = datetime(2026, 12, 27, 6, 0, tzinfo=UTC)
JUST_UNDER_FIVE_MINUTES = timedelta(minutes=4, seconds=59)


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


def report(topic: str) -> bytes:
    return (
        f"# Made up\n\n## About this report\n\n| | |\n|---|---|\n| Topic | {topic} |\n\nMade up.\n".encode()
    )


def key(snapshot: str, name: str = "report.md", caselist: str = "synthld26") -> str:
    return f"reports/landscape/{caselist}/{snapshot}/{name}"


class Bucket:
    """A made-up bucket. A read of a key in `hung` waits until `let_go` is set."""

    def __init__(self, files: dict[str, bytes]) -> None:
        self.files = {one: (content, AT) for one, content in files.items()}
        self.now = AT
        self.failing = False
        self.hung: set[str] = set()
        self.let_go = asyncio.Event()
        self.waiting = 0
        self.first_reads: list[str] = []
        self.reads: list[str] = []
        self.most_first_reads_at_once = self._first_reads_now = 0

    def clock(self) -> datetime:
        return self.now

    def put(self, one: str, content: bytes) -> None:
        self.files[one] = (content, self.now)

    def _content(self, one: str) -> bytes:
        if self.failing:
            raise StoreUnavailable("GetObject", one, "synthetic outage")
        if one not in self.files:
            raise NotFound("evidence object", one)
        return self.files[one][0]

    async def _wait(self, one: str) -> None:
        if one in self.hung:
            self.waiting += 1
            await self.let_go.wait()

    async def list_objects(self, prefix: str) -> tuple[ObjectInfo, ...]:
        if self.failing:
            raise StoreUnavailable("ListObjectsV2", prefix, "synthetic outage")
        return tuple(ObjectInfo(one, len(text), last_modified=at) for one, (text, at) in self.files.items())

    async def get_file(self, key: ObjectKey, destination: Path) -> ObjectInfo:
        self.reads.append(key)
        content = self._content(key)
        await self._wait(key)
        destination.write_bytes(content)
        return ObjectInfo(key, len(content))

    async def first_bytes(self, key: ObjectKey, count: int) -> bytes:
        self.first_reads.append(key)
        with self._counted():
            await self._wait(key)
            await asyncio.sleep(0)
            return self._content(key)[:count]

    @contextmanager
    def _counted(self) -> Generator[None]:
        self._first_reads_now += 1
        self.most_first_reads_at_once = max(self.most_first_reads_at_once, self._first_reads_now)
        try:
            yield
        finally:
            self._first_reads_now -= 1


class Prepared:
    """Stands in for the renderer: what is prepared is the bundle itself, and each one is counted."""

    def __init__(self) -> None:
        self.bundles: list[LandscapeBundle] = []

    def __call__(self, bundle: LandscapeBundle) -> LandscapeBundle:
        self.bundles.append(bundle)
        return bundle


def comets_then_lanterns() -> Bucket:
    return Bucket(
        {
            key("2026-11-24"): report("comets"),
            key("2026-12-01"): report("comets"),
            key("2026-12-01", "schools.md"): b"the schools of 2026-12-01",
            key("2026-11-24", "schools.md"): b"the schools of 2026-11-24",
            key("2026-12-22"): report("lanterns"),
        }
    )


def shelf_over(bucket: Bucket, prepare: Prepared | None = None) -> LandscapeShelf[LandscapeBundle]:
    return LandscapeShelf(bucket, prepare=prepare or Prepared(), clock=bucket.clock)


async def until_waiting(bucket: Bucket, count: int = 1) -> None:
    async with asyncio.timeout(5):
        while bucket.waiting < count:
            await asyncio.sleep(0.001)


@pytest.mark.parametrize("slow", ["the topic rows", "an earlier report"])
async def test_a_view_of_the_newest_report_never_waits_for_an_earlier_topics_read(slow: str) -> None:
    """Change A. Even after five minutes, when the newest report's view lists the bucket again."""
    bucket = comets_then_lanterns()
    shelf = shelf_over(bucket)
    if slow == "an earlier report":
        await shelf.topics()
    bucket.hung = {key("2026-12-01")}
    opening = asyncio.create_task(shelf.last_report("synthld26", "comets"))
    await until_waiting(bucket)

    async with asyncio.timeout(5):
        now = await shelf.bundles()
        bucket.now += timedelta(minutes=5)
        later = await shelf.bundles()

    assert now["synthld26"].topic == later["synthld26"].topic == "lanterns"
    assert not opening.done()
    bucket.now -= timedelta(minutes=5)
    bucket.let_go.set()
    opened = await opening
    assert opened is not None and opened.snapshot.isoformat() == "2026-12-01"


async def test_two_people_opening_an_earlier_topic_at_once_have_it_read_and_rendered_once() -> None:
    bucket, prepare = comets_then_lanterns(), Prepared()
    shelf = shelf_over(bucket, prepare)
    bucket.hung = {key("2026-12-01")}
    await shelf.bundles()
    bucket.let_go.set()
    await shelf.topics()
    bucket.let_go.clear()
    bucket.waiting = 0

    both = [asyncio.create_task(shelf.last_report("synthld26", "comets")) for _ in range(2)]
    await until_waiting(bucket)
    await asyncio.sleep(0.01)
    bucket.let_go.set()
    first, second = await asyncio.gather(*both)

    assert first is second
    assert [one.ended_topic for one in prepare.bundles] == [None, "comets"]
    assert bucket.reads.count(key("2026-12-01")) == 1


async def test_topic_rows_are_read_six_at_a_time_and_again_only_when_a_file_changes() -> None:
    weeks = [f"2026-{month:02d}-{day:02d}" for month in (9, 10) for day in range(1, 11)]
    bucket = Bucket({key(week): report("comets") for week in weeks})
    shelf = shelf_over(bucket)

    await shelf.topics()
    first = sorted(bucket.first_reads)
    bucket.now += timedelta(minutes=5)
    await shelf.topics()
    unchanged = len(bucket.first_reads)
    bucket.put(key(weeks[3]), report("tides"))
    bucket.now += timedelta(minutes=5)
    after = await shelf.topics()

    assert bucket.most_first_reads_at_once == TOPIC_ROWS_AT_ONCE == 6
    assert first == [key(week) for week in weeks[:-1]]
    assert unchanged == len(first)
    assert bucket.first_reads[unchanged:] == [key(weeks[3])]
    assert [(one.topic, one.snapshot.isoformat()) for one in after.earlier] == [("tides", weeks[3])]


async def test_a_report_deleted_since_the_listing_or_empty_names_no_topic_and_stops_nothing() -> None:
    bucket = comets_then_lanterns()
    shelf = shelf_over(bucket)
    bucket.put(key("2026-11-24"), b"")
    await shelf.bundles()
    del bucket.files[key("2026-12-01")]

    assert (await shelf.topics()).earlier == ()
    assert bucket.first_reads == [key("2026-12-01")]


async def test_an_earlier_report_is_read_again_five_minutes_after_its_own_read_began() -> None:
    """Change C. The listing is four minutes older than the read, and a later one finds nothing changed: the
    report still goes back to the bucket once its own five minutes are over."""
    bucket = comets_then_lanterns()
    shelf = shelf_over(bucket)
    await shelf.topics()
    bucket.now += timedelta(minutes=4)
    await shelf.last_report("synthld26", "comets")
    bucket.now += JUST_UNDER_FIVE_MINUTES
    await shelf.last_report("synthld26", "comets")
    held = bucket.reads.count(key("2026-12-01"))
    bucket.now += timedelta(seconds=1)
    await shelf.last_report("synthld26", "comets")

    assert (held, bucket.reads.count(key("2026-12-01"))) == (1, 2)


async def test_an_earlier_school_view_deleted_after_a_check_is_not_shown_five_minutes_after_it_was_read() -> (
    None
):
    """Change C. Read at 0:00, found unchanged by the check at 5:00 if nothing opened it, deleted at 5:01."""
    bucket = comets_then_lanterns()
    shelf = shelf_over(bucket)
    first = await shelf.last_report("synthld26", "comets")
    bucket.now += timedelta(minutes=5)
    await shelf.bundles()
    bucket.now += timedelta(seconds=1)
    del bucket.files[key("2026-12-01", "schools.md")]
    second = await shelf.last_report("synthld26", "comets")

    assert first is not None and first.prepared.school_view_markdown == "the schools of 2026-12-01"
    assert second is not None and second.prepared.school_view_markdown is None


async def test_an_earlier_report_that_was_replaced_is_shown_as_it_is_now_at_the_next_check() -> None:
    bucket = comets_then_lanterns()
    shelf = shelf_over(bucket)
    bucket.now += timedelta(minutes=4)
    await shelf.bundles()
    await shelf.last_report("synthld26", "comets")
    bucket.now += timedelta(minutes=4)
    await shelf.last_report("synthld26", "comets")
    bucket.put(key("2026-12-01"), report("comets") + b"Replaced.\n")
    bucket.now += timedelta(minutes=1)
    after = await shelf.last_report("synthld26", "comets")

    assert after is not None and "Replaced." in after.prepared.report_markdown


@pytest.mark.parametrize("minutes", [5, 6])
async def test_an_earlier_report_whose_check_or_read_fails_is_not_served_old(minutes: int) -> None:
    bucket = comets_then_lanterns()
    shelf = shelf_over(bucket)
    await shelf.last_report("synthld26", "comets")
    bucket.failing = True
    bucket.now += timedelta(minutes=minutes)

    with pytest.raises(LandscapeUnavailable):
        await shelf.last_report("synthld26", "comets")


async def test_an_earlier_report_whose_read_takes_five_minutes_is_not_served() -> None:
    bucket = comets_then_lanterns()
    shelf = shelf_over(bucket)
    await shelf.topics()
    bucket.hung = {key("2026-12-01")}
    opening = asyncio.create_task(shelf.last_report("synthld26", "comets"))
    await until_waiting(bucket)
    bucket.now += timedelta(minutes=5)
    bucket.let_go.set()

    with pytest.raises(LandscapeUnavailable):
        await opening


async def test_the_earlier_reports_held_are_bounded_and_the_longest_unopened_makes_room() -> None:
    """Change D."""
    topics = [f"topic-{number}" for number in range(EARLIER_REPORTS_HELD + 2)]
    bucket = Bucket({key(f"2026-10-{10 + n}"): report(topic) for n, topic in enumerate(topics)})
    shelf = shelf_over(bucket)
    *earlier, _ = topics

    for topic in earlier[:EARLIER_REPORTS_HELD]:
        await shelf.last_report("synthld26", topic)
    await shelf.last_report("synthld26", earlier[0])
    await shelf.last_report("synthld26", earlier[-1])
    bucket.reads.clear()
    for topic in (earlier[0], *earlier[2:]):
        await shelf.last_report("synthld26", topic)
    still_held = list(bucket.reads)
    await shelf.last_report("synthld26", earlier[1])

    assert still_held == []
    assert bucket.reads == [key("2026-10-11")]

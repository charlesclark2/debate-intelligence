"""What the index holder tells the app log: load times, sizes on `/tmp`, search times (`v1-e39-t10`).

ac5: the operator reads the cold-start index load, the query time (p50, p95) and the peak `/tmp` use
across one index replacement from the app log. These tests hold the two `INFO` lines those numbers
come from, word for word, since a CloudWatch Logs Insights `parse` reads them by their words. The
sizes are read from the published fixture's own bytes, never from the holder.

The timer is a test's own :class:`AdvancingTimer`, which stands still until a fake moves it: the bucket
while it answers (:class:`TimedBucket`), the reader's open, and the search (:class:`TimedSearchService`).
So a time is a line of code, however many times the holder reads the timer (`v1-e39-t32`).

Every value is synthetic: invented tags, cites, words and the caselist slug `hsld26`.
"""

from __future__ import annotations

import hashlib
import logging
import random
import threading
from collections.abc import Callable, Iterator
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace
from typing import IO, Any, Final

import pytest

import debate_core.application.search_index_holder as holder_module
from debate_core.application.evidence_search import EvidenceSearchService
from debate_core.application.ports.search_index import IndexedOccurrence, SearchDocument
from debate_core.application.ports.search_index_object import ObjectDecoderFactory, SearchIndexObjectDecoder
from debate_core.application.ports.search_index_reader import SearchIndexReader
from debate_core.application.search_index_holder import (
    POINTER_RECHECK_INTERVAL,
    SearchIndexHolder,
    SearchIndexUnavailable,
)
from debate_core.domain.evidence_search import SearchPage
from debate_core.domain.search_index import CARD_HALF_FORMAT_VERSION, SEARCH_INDEX_FORMAT_VERSION
from debate_core.integrations.local.search_index import SqliteSearchIndexWriter
from debate_core.integrations.local.search_index_object import object_decoder
from debate_core.integrations.local.search_index_reader import SqliteSearchIndexReader
from debate_core.testing.search_index import (
    InMemorySearchIndexSource,
    PublishedIndex,
    format_four_index,
    format_three_index,
    published_index,
    published_pair,
)

HOLDER_LOGGER: Final = "debate_core.application.search_index_holder"
START: Final = datetime(2026, 11, 2, 15, 0, tzinfo=UTC)
QUERY_WORD: Final = "zephyr"


class Clock:
    def __init__(self) -> None:
        self.now = START

    def __call__(self) -> datetime:
        return self.now


class AdvancingTimer(threading.local):
    """`time.perf_counter` as a test moves it: it reads the same until a fake advances it. Each thread
    reads a clock of its own, so a step on a thread beside the request's moves only its own part
    (`v1-e39-t44`), whichever of them runs first."""

    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


class TimedBucket(InMemorySearchIndexSource):
    """The bucket, taking the time a test gives it: per manifest read, before the object's first byte,
    per byte of the object, and to say the object has ended, each advanced on the test's timer while
    the holder waits for it."""

    def __init__(self, timer: AdvancingTimer) -> None:
        super().__init__()
        self.timer = timer
        self.manifest_seconds = 0.0
        self.first_byte_seconds = 0.0
        self.seconds_per_byte = 0.0
        self.end_seconds = 0.0
        self.last_chunk_after = 0.0
        """The time from the last object's asking to its last chunk."""

    def read_object(self, key: str, *, max_bytes: int) -> bytes:
        self.timer.advance(self.manifest_seconds)
        return super().read_object(key, max_bytes=max_bytes)

    def stream_object(self, key: str) -> Iterator[bytes]:
        first, asked_at = True, self.timer.now
        for chunk in super().stream_object(key):
            if first:
                self.timer.advance(self.first_byte_seconds)
                first = False
            self.timer.advance(len(chunk) * self.seconds_per_byte)
            self.last_chunk_after = self.timer.now - asked_at
            yield chunk
        self.timer.advance(self.end_seconds)


class TimedSearchService(EvidenceSearchService):
    """The search service, taking `seconds` on the test's timer for every search."""

    def __init__(self, reader: SearchIndexReader, *, timer: AdvancingTimer, seconds: float) -> None:
        super().__init__(reader)
        self._test_timer = timer
        self._seconds = seconds

    def search(self, *args: Any, **kwargs: Any) -> SearchPage:
        page = super().search(*args, **kwargs)
        self._test_timer.advance(self._seconds)
        return page


class Timings:
    """What each fake takes on the timer: the bucket's three, the reader's open, and a search."""

    def __init__(self, timer: AdvancingTimer, bucket: TimedBucket) -> None:
        self.timer = timer
        self.bucket = bucket
        self.open_seconds = 0.0
        self.search_seconds = 0.0
        self.object_decoder: ObjectDecoderFactory = object_decoder

    def set(
        self,
        *,
        manifest: float = 0.0,
        first_byte: float = 0.0,
        per_byte: float = 0.0,
        end: float = 0.0,
        open_file: float = 0.0,
        search: float = 0.0,
    ) -> None:
        self.bucket.manifest_seconds = manifest
        self.bucket.first_byte_seconds = first_byte
        self.bucket.seconds_per_byte = per_byte
        self.bucket.end_seconds = end
        self.open_seconds = open_file
        self.search_seconds = search


def document(doc_id: int, words: str) -> SearchDocument:
    return SearchDocument(
        doc_id=doc_id,
        caselist="hsld26",
        cluster_id=f"{doc_id:064x}",
        event="LD",
        camp=None,
        tag="Invented claim",
        cite="Lindqvist 26, Invented Quarterly",
        short_cite="Lindqvist 26",
        read_aloud="",
        text=words,
        completeness="FULL",
        formatting_spans=(),
        font_size_spans=(),
        sides=("NEG",),
        first_seen="2026-09-01",
        last_seen="2026-09-08",
        file_count=1,
        team_count=1,
        occurrences=(
            IndexedOccurrence(
                ordinal=0,
                caselist="hsld26",
                source_sha256=f"{doc_id:064x}"[::-1],
                disclosure=f"{doc_id:064x}",
                first_element_index=0,
                last_element_index=2,
                snapshot="2026-09-01",
                last_snapshot="2026-09-08",
                completeness="FULL",
                attributed=True,
                provenance=True,
                side="NEG",
                school="Maple Grove",
                team_code="QX",
                tournament="Invented Invitational",
                round="Round 4",
            ),
        ),
    )


def published(
    directory: Path, *documents: SearchDocument, version: int = SEARCH_INDEX_FORMAT_VERSION
) -> tuple[PublishedIndex, int]:
    """An index of `documents`, published in memory in format 3, 4 or 5, and the size of the SQLite file
    the first search loads: format 5's search half, the one file before it."""
    directory.mkdir()
    stores = {"hsld26": len(documents)}
    if version >= CARD_HALF_FORMAT_VERSION:
        path = directory / "search-index.sqlite"
        sink = SqliteSearchIndexWriter().create(path)
        for one in documents:
            sink.add(one)
        sink.finish()
        return published_pair(path, documents_by_store=stores), path.stat().st_size
    sqlite = format_four_index(documents)
    if version == 3:
        sqlite = format_three_index(sqlite)
    return published_index(sqlite, documents_by_store=stores, format_version=version), len(sqlite)


@pytest.fixture
def timer() -> AdvancingTimer:
    return AdvancingTimer()


@pytest.fixture
def bucket(timer: AdvancingTimer) -> TimedBucket:
    return TimedBucket(timer)


@pytest.fixture
def timings(timer: AdvancingTimer, bucket: TimedBucket) -> Timings:
    return Timings(timer, bucket)


@pytest.fixture
def clock() -> Clock:
    return Clock()


@pytest.fixture
def make_holder(
    tmp_path: Path, bucket: TimedBucket, clock: Clock, timings: Timings
) -> Iterator[Callable[[], SearchIndexHolder]]:
    made: list[SearchIndexHolder] = []

    def open_reader(path: Path, index_id: str) -> SqliteSearchIndexReader:
        reader = SqliteSearchIndexReader(path, index_id=index_id)
        timings.timer.advance(timings.open_seconds)
        return reader

    def build_service(reader: SearchIndexReader) -> EvidenceSearchService:
        return TimedSearchService(reader, timer=timings.timer, seconds=timings.search_seconds)

    def make() -> SearchIndexHolder:
        holder = SearchIndexHolder(
            bucket,
            directory=tmp_path / "tub-index",
            open_reader=open_reader,
            object_decoder=lambda version: timings.object_decoder(version),
            clock=clock,
            build_service=build_service,
            timer=timings.timer,
        )
        made.append(holder)
        return holder

    yield make
    for holder in made:
        holder.close()


def holder_lines(caplog: pytest.LogCaptureFixture) -> list[tuple[int, str]]:
    return [
        (record.levelno, record.getMessage()) for record in caplog.records if record.name == HOLDER_LOGGER
    ]


def test_a_cold_load_logs_its_time_its_file_and_object_bytes_and_the_directory_total(
    make_holder: Callable[[], SearchIndexHolder],
    bucket: TimedBucket,
    timings: Timings,
    tmp_path: Path,
    caplog: pytest.LogCaptureFixture,
) -> None:
    index, sqlite_bytes = published(tmp_path / "first", document(1, "zephyr granite"))
    object_bytes = len(index.objects[index.object_key])
    assert len(index.sqlite) == sqlite_bytes
    bucket.publish(index)
    timings.set(manifest=0.5, first_byte=0.5, open_file=0.25, search=0.042)
    holder = make_holder()

    with caplog.at_level(logging.INFO, logger=HOLDER_LOGGER), holder.lease() as search:
        search.search(QUERY_WORD)

    assert holder_lines(caplog) == [
        (
            logging.INFO,
            f"search index {index.index_id} loaded in 1.25 s: {sqlite_bytes} bytes from a "
            f"{object_bytes}-byte object; {sqlite_bytes} bytes in its directory",
        ),
        (
            logging.INFO,
            f"search index {index.index_id} load parts: manifest 500 ms, reading the object 500 ms, "
            "unzstd 0 ms, object sha256 0 ms, file writes 0 ms, open 250 ms; "
            f"the object arrived at {object_bytes / 0.5 / 1_000_000:.1f} MB/s",
        ),
        (logging.INFO, "search answered in 42 ms"),
    ]


def test_at_a_replacement_the_directory_total_is_the_peak_both_files_before_the_old_one_goes(
    make_holder: Callable[[], SearchIndexHolder],
    bucket: TimedBucket,
    timings: Timings,
    clock: Clock,
    tmp_path: Path,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """ac5's peak `/tmp` use across one index replacement: A's SQLite file plus B's (v1-e39-t14's working)."""
    first, first_bytes = published(tmp_path / "first", document(1, "zephyr granite"))
    second, second_bytes = published(
        tmp_path / "second", document(1, "zephyr granite"), document(2, "zephyr basalt")
    )
    second_object_bytes = len(second.objects[second.object_key])
    bucket.publish(first)
    timings.set(manifest=0.5, first_byte=0.25, open_file=0.25, search=0.003)
    holder = make_holder()
    with holder.lease() as search:
        search.search(QUERY_WORD)

    timings.set(manifest=0.5, first_byte=1.25, open_file=0.25, search=0.0101)
    bucket.publish(second)
    clock.now += POINTER_RECHECK_INTERVAL
    with caplog.at_level(logging.INFO, logger=HOLDER_LOGGER), holder.lease() as search:
        search.search(QUERY_WORD)

    assert holder_lines(caplog) == [
        (
            logging.INFO,
            f"search index {second.index_id} loaded in 2.00 s: {second_bytes} bytes from a "
            f"{second_object_bytes}-byte object; {first_bytes + second_bytes} bytes in its directory",
        ),
        (
            logging.INFO,
            f"search index {second.index_id} load parts: manifest 500 ms, reading the object 1250 ms, "
            "unzstd 0 ms, object sha256 0 ms, file writes 0 ms, open 250 ms; "
            f"the object arrived at {second_object_bytes / 1.25 / 1_000_000:.1f} MB/s",
        ),
        (logging.INFO, f"search index {first.index_id} closed and deleted"),
        (logging.INFO, "search answered in 10 ms"),
    ]
    assert sum(path.stat().st_size for path in (tmp_path / "tub-index").iterdir()) == second_bytes


def test_a_passage_search_logs_its_time_alone_and_no_line_holds_the_query(
    make_holder: Callable[[], SearchIndexHolder],
    bucket: TimedBucket,
    timings: Timings,
    tmp_path: Path,
    caplog: pytest.LogCaptureFixture,
) -> None:
    index, _ = published(tmp_path / "first", document(1, "zephyr granite basalt"))
    bucket.publish(index)
    timings.set(manifest=0.05, first_byte=0.05, search=0.2)
    holder = make_holder()

    with caplog.at_level(logging.DEBUG), holder.lease() as search:
        search.search("zephyr granite basalt", passage=True)

    assert holder_lines(caplog)[-1] == (logging.INFO, "search answered in 200 ms")
    logged = " ".join(record.getMessage() for record in caplog.records)
    for word in ("zephyr", "granite", "basalt", "passage", "Maple Grove", "QX", "Lindqvist"):
        assert word not in logged, word


def test_a_lease_that_only_reads_a_card_logs_no_search_time(
    make_holder: Callable[[], SearchIndexHolder],
    bucket: TimedBucket,
    timings: Timings,
    tmp_path: Path,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """A card page is not a query, so it is not among the times p50 and p95 are read from. The first
    card loads format 5's card half, whose line is its own and no search's (`v1-e39-t35`); the second
    logs nothing."""
    index, _ = published(tmp_path / "first", document(1, "zephyr granite"))
    bucket.publish(index)
    timings.set(manifest=0.1)
    holder = make_holder()
    with holder.lease():
        pass

    with caplog.at_level(logging.INFO, logger=HOLDER_LOGGER), holder.lease() as search:
        assert search.card("hsld26", f"{1:064x}") is not None
    first = holder_lines(caplog)
    caplog.clear()
    with caplog.at_level(logging.INFO, logger=HOLDER_LOGGER), holder.lease() as search:
        assert search.card("hsld26", f"{1:064x}") is not None

    assert [message.split(" loaded in ")[0] for _, message in first] == [
        f"search index {index.index_id} card half"
    ]
    assert holder_lines(caplog) == []


# The load's parts (`v1-e39-t32`) -----------------------------------------------------------------
#
# Each step of a load takes its own rate on the test's timer, per byte it handles: the bucket per
# byte it sends, each sha256 per byte it is given, the inflater per byte it gives out, the file per
# byte written. The object's hash sees the compressed bytes, and nothing hashes the file, so a
# figure booked to the wrong step shows as a wrong number, never as a coincidence.

MANIFEST_SECONDS: Final = 0.04
FIRST_BYTE_SECONDS: Final = 0.3
READ_PER_BYTE: Final = 1e-6
END_SECONDS: Final = 0.02
HASH_PER_BYTE: Final = 2e-6
INFLATE_PER_BYTE: Final = 3e-6
WRITE_PER_BYTE: Final = 5e-6
OPEN_SECONDS: Final = 0.07


def invented_words(count: int) -> str:
    """Synthetic words that compress poorly enough for the object to span several reads."""
    pick = random.Random(32)
    letters = "abcdefghijklmnopqrstuvwxyz"
    return " ".join("".join(pick.choice(letters) for _ in range(pick.randint(3, 9))) for _ in range(count))


class TimedSha256:
    """`hashlib.sha256`, taking HASH_PER_BYTE on the test's timer for every byte `update` is given."""

    def __init__(self, timer: AdvancingTimer, data: bytes = b"") -> None:
        self._timer = timer
        self._hash = hashlib.sha256(data)

    def update(self, data: bytes) -> None:
        self._timer.advance(len(data) * HASH_PER_BYTE)
        self._hash.update(data)

    def hexdigest(self) -> str:
        return self._hash.hexdigest()


class TimedDecoder:
    """The real decoder, taking INFLATE_PER_BYTE on the test's timer for every byte it gives out."""

    def __init__(self, timer: AdvancingTimer, inner: SearchIndexObjectDecoder) -> None:
        self._timer = timer
        self._inner = inner

    @property
    def finished(self) -> bool:
        return self._inner.finished

    def decode(self, chunk: bytes) -> Iterator[bytes]:
        for piece in self._inner.decode(chunk):
            self._timer.advance(len(piece) * INFLATE_PER_BYTE)
            yield piece


class TimedFile:
    """A file being written, taking WRITE_PER_BYTE on the test's timer for every byte written."""

    def __init__(self, handle: IO[bytes], timer: AdvancingTimer) -> None:
        self._handle = handle
        self._timer = timer

    def write(self, data: bytes) -> int:
        self._timer.advance(len(data) * WRITE_PER_BYTE)
        return self._handle.write(data)

    def __enter__(self) -> TimedFile:
        return self

    def __exit__(self, *exc: object) -> None:
        self._handle.close()


@pytest.fixture
def timed_steps(monkeypatch: pytest.MonkeyPatch, timings: Timings) -> None:
    """The holder's hashes, decoder and partial file, each taking its rate on the test's timer."""
    timer = timings.timer
    timings.object_decoder = lambda version: TimedDecoder(timer, object_decoder(version))
    monkeypatch.setattr(
        holder_module,
        "hashlib",
        SimpleNamespace(sha256=lambda data=b"": TimedSha256(timer, data)),
    )

    real_open = Path.open

    def open_path(path: Path, mode: str = "r", *args: Any, **kwargs: Any) -> Any:
        handle = real_open(path, mode, *args, **kwargs)
        return TimedFile(handle, timer) if path.suffix == ".part" else handle

    monkeypatch.setattr(Path, "open", open_path)
    timings.set(
        manifest=MANIFEST_SECONDS,
        first_byte=FIRST_BYTE_SECONDS,
        per_byte=READ_PER_BYTE,
        end=END_SECONDS,
        open_file=OPEN_SECONDS,
        search=0.015,
    )


def ms(seconds: float) -> str:
    return f"{seconds * 1000:.0f}"


@pytest.mark.usefixtures("timed_steps")
@pytest.mark.parametrize(("version", "step"), [(5, "unzstd"), (4, "unzstd"), (3, "gunzip")])
def test_first_search_load_parts_give_each_steps_time_on_a_line_after_the_load_line(
    version: int,
    step: str,
    make_holder: Callable[[], SearchIndexHolder],
    bucket: TimedBucket,
    tmp_path: Path,
    caplog: pytest.LogCaptureFixture,
) -> None:
    index, sqlite_bytes = published(tmp_path / "first", document(1, invented_words(4000)), version=version)
    object_bytes = len(index.objects[index.object_key])
    assert object_bytes > 3 * 4096, "the object spans several reads of the in-memory bucket"
    bucket.publish(index)
    reading = FIRST_BYTE_SECONDS + object_bytes * READ_PER_BYTE + END_SECONDS
    parts = (
        MANIFEST_SECONDS,
        reading,
        sqlite_bytes * INFLATE_PER_BYTE,
        object_bytes * HASH_PER_BYTE,
        sqlite_bytes * WRITE_PER_BYTE,
        OPEN_SECONDS,
    )
    # The hash and the writes are on threads of their own, so the load does not wait for their sum.
    waited = MANIFEST_SECONDS + reading + sqlite_bytes * INFLATE_PER_BYTE + OPEN_SECONDS
    holder = make_holder()

    with caplog.at_level(logging.INFO, logger=HOLDER_LOGGER), holder.lease() as search:
        search.search(QUERY_WORD)

    megabytes_a_second = object_bytes / bucket.last_chunk_after / 1_000_000
    assert holder_lines(caplog) == [
        (
            logging.INFO,
            f"search index {index.index_id} loaded in {waited:.2f} s: {sqlite_bytes} bytes from a "
            f"{object_bytes}-byte object; {sqlite_bytes} bytes in its directory",
        ),
        (
            logging.INFO,
            f"search index {index.index_id} load parts: manifest {ms(parts[0])} ms, "
            f"reading the object {ms(parts[1])} ms, {step} {ms(parts[2])} ms, "
            f"object sha256 {ms(parts[3])} ms, file writes {ms(parts[4])} ms, open {ms(parts[5])} ms; "
            f"the object arrived at {megabytes_a_second:.1f} MB/s",
        ),
        (logging.INFO, "search answered in 15 ms"),
    ]


def test_the_objects_speed_is_its_bytes_over_the_time_to_its_last_chunk_and_no_more(
    make_holder: Callable[[], SearchIndexHolder],
    bucket: TimedBucket,
    timings: Timings,
    tmp_path: Path,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """`v1-e39-t44`: the manifest, the object's end and the reader's open are not the network's time."""
    index, _ = published(tmp_path / "first", document(1, invented_words(4000)))
    bucket.publish(index)
    timings.set(manifest=0.04, per_byte=1 / 152_300_000, end=0.02, open_file=0.07)
    holder = make_holder()

    with caplog.at_level(logging.INFO, logger=HOLDER_LOGGER), holder.lease():
        pass

    [parts] = [message for _, message in holder_lines(caplog) if " load parts: " in message]
    assert parts.endswith(", open 70 ms; the object arrived at 152.3 MB/s")


@pytest.mark.usefixtures("timed_steps")
def test_first_search_load_parts_are_logged_once_per_load_not_per_search(
    make_holder: Callable[[], SearchIndexHolder],
    bucket: TimedBucket,
    tmp_path: Path,
    caplog: pytest.LogCaptureFixture,
) -> None:
    index, _ = published(tmp_path / "first", document(1, "zephyr granite"))
    bucket.publish(index)
    holder = make_holder()

    with caplog.at_level(logging.INFO, logger=HOLDER_LOGGER):
        for _ in range(3):
            with holder.lease() as search:
                search.search(QUERY_WORD)

    parts = [message for _, message in holder_lines(caplog) if " load parts: " in message]
    assert len(parts) == 1, parts


@pytest.mark.usefixtures("timed_steps")
def test_first_search_load_refused_logs_neither_a_load_nor_its_parts(
    make_holder: Callable[[], SearchIndexHolder],
    bucket: TimedBucket,
    tmp_path: Path,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """An object that does not inflate to the file the pointer names loads nothing, so has no load time."""
    index, _ = published(tmp_path / "first", document(1, "zephyr granite"))
    bucket.publish(index)
    damaged = bytearray(bucket.objects[index.object_key])
    damaged[len(damaged) // 2] ^= 0xFF
    bucket.objects[index.object_key] = bytes(damaged)
    holder = make_holder()

    with (
        caplog.at_level(logging.INFO, logger=HOLDER_LOGGER),
        pytest.raises(SearchIndexUnavailable),
        holder.lease(),
    ):
        pass

    messages = [message for _, message in holder_lines(caplog)]
    assert messages, "the refusal is logged"
    assert not [message for message in messages if " loaded in " in message or " load parts: " in message]

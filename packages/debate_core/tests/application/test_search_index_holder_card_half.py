"""The function's holder on a format 5 index: the search half first, the card half on a card's first need.

The PM's ruling Q2 of 2026-12-21, with Q5: the first search waits for the search half alone; the first
card page, copy or download in an environment fetches the card half, with its own object's digest
checked as the search half's is; a card half that is missing, damaged or another index's refuses the
card with :class:`~debate_core.application.search_index_holder.CardHalfUnavailable` and never stops a
search; the two halves are swapped and deleted as a pair.

Every index is written by the running writer under `tmp_path` and served by
:class:`~debate_core.testing.search_index.InMemorySearchIndexSource`. Every value is invented.
"""

from __future__ import annotations

import logging
import re
from collections.abc import Callable, Iterator, Mapping
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Final

import pytest
from backports import zstd

from debate_core.application.ports.search_index import SearchDocument
from debate_core.application.search_index_holder import (
    POINTER_RECHECK_INTERVAL,
    CardHalfUnavailable,
    SearchIndexHolder,
    SearchIndexRefusal,
    SearchIndexRefused,
    SearchIndexUnavailable,
)
from debate_core.domain.search_index import SearchIndexPointer, card_half_path
from debate_core.integrations.local.search_index import SqliteSearchIndexWriter
from debate_core.integrations.local.search_index_object import object_decoder
from debate_core.integrations.local.search_index_reader import SqliteSearchIndexReader
from debate_core.testing.search_index import InMemorySearchIndexSource, PublishedIndex, published_index
from debate_core.testing.search_index_proof import synthetic_documents

START: Final = datetime(2026, 12, 23, 15, 0, tzinfo=UTC)

LOADED: Final = re.compile(r"search index (?P<index>[0-9a-f]{16}) loaded in ")
PARTS: Final = re.compile(r"search index (?P<index>[0-9a-f]{16}) load parts: ")
"""`scripts/first_search_wait.py`'s two patterns, by their leading words: a card half's line matches
neither."""


class Clock:
    def __init__(self) -> None:
        self.now = START

    def __call__(self) -> datetime:
        return self.now


def written(directory: Path, documents: tuple[SearchDocument, ...]) -> tuple[bytes, bytes]:
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / "search-index.sqlite"
    sink = SqliteSearchIndexWriter().create(path)
    for one in documents:
        sink.add(one)
    sink.finish()
    return path.read_bytes(), card_half_path(path).read_bytes()


DOCUMENTS: Final = synthetic_documents(24)
OPEN: Final = DOCUMENTS[0]
WORD: Final = OPEN.text.split()[0]


@pytest.fixture(scope="module")
def first_pair(tmp_path_factory: pytest.TempPathFactory) -> tuple[bytes, bytes]:
    return written(tmp_path_factory.mktemp("first"), DOCUMENTS)


@pytest.fixture(scope="module")
def second_pair(tmp_path_factory: pytest.TempPathFactory) -> tuple[bytes, bytes]:
    return written(tmp_path_factory.mktemp("second"), DOCUMENTS[:-1])


def stores(documents: tuple[SearchDocument, ...]) -> dict[str, int]:
    counted: dict[str, int] = {}
    for one in documents:
        counted[one.caselist] = counted.get(one.caselist, 0) + 1
    return counted


@pytest.fixture(scope="module")
def first_index(first_pair: tuple[bytes, bytes]) -> PublishedIndex:
    search, cards = first_pair
    return published_index(search, cards=cards, documents_by_store=stores(DOCUMENTS))


@pytest.fixture(scope="module")
def second_index(second_pair: tuple[bytes, bytes]) -> PublishedIndex:
    search, cards = second_pair
    return published_index(search, cards=cards, documents_by_store=stores(DOCUMENTS[:-1]))


@pytest.fixture
def bucket() -> InMemorySearchIndexSource:
    return InMemorySearchIndexSource()


@pytest.fixture
def clock() -> Clock:
    return Clock()


@pytest.fixture
def make_holder(
    tmp_path: Path, bucket: InMemorySearchIndexSource, clock: Clock
) -> Iterator[Callable[[], SearchIndexHolder]]:
    made: list[SearchIndexHolder] = []

    def make() -> SearchIndexHolder:
        holder = SearchIndexHolder(
            bucket,
            directory=tmp_path / "tub-index",
            open_reader=lambda path, index_id: SqliteSearchIndexReader(path, index_id=index_id),
            object_decoder=object_decoder,
            clock=clock,
        )
        made.append(holder)
        return holder

    yield make
    for holder in made:
        holder.close()


def directory_of(tmp_path: Path) -> list[str]:
    return sorted(
        "cards" if entry.name.endswith("-cards.sqlite") else "search"
        for entry in (tmp_path / "tub-index").iterdir()
    )


def test_the_first_search_fetches_the_search_half_and_not_the_card_half(
    tmp_path: Path,
    bucket: InMemorySearchIndexSource,
    make_holder: Callable[[], SearchIndexHolder],
    first_index: PublishedIndex,
) -> None:
    bucket.publish(first_index)
    holder = make_holder()

    with holder.lease() as search:
        hits = search.search(WORD).hits

    assert hits
    assert first_index.card_object_key not in bucket.reads
    assert bucket.reads.count(first_index.object_key) == 1
    assert directory_of(tmp_path) == ["search"]


def test_the_first_card_fetches_the_card_half_once_and_shows_the_card(
    tmp_path: Path,
    bucket: InMemorySearchIndexSource,
    make_holder: Callable[[], SearchIndexHolder],
    first_index: PublishedIndex,
) -> None:
    bucket.publish(first_index)
    holder = make_holder()

    with holder.lease() as search:
        card = search.card(OPEN.caselist, OPEN.cluster_id)
        source = search.card_source(OPEN.caselist, OPEN.cluster_id)
    with holder.lease() as search:
        again = search.card(OPEN.caselist, OPEN.cluster_id)

    assert card is not None and source is not None and again == card
    assert bucket.reads.count(first_index.card_object_key) == 1
    assert directory_of(tmp_path) == ["cards", "search"]


def test_the_card_half_is_logged_on_its_own_line_which_the_first_search_report_does_not_read(
    bucket: InMemorySearchIndexSource,
    make_holder: Callable[[], SearchIndexHolder],
    first_index: PublishedIndex,
    caplog: pytest.LogCaptureFixture,
) -> None:
    bucket.publish(first_index)
    holder = make_holder()

    with caplog.at_level(logging.INFO, logger="debate_core.application.search_index_holder"):
        with holder.lease() as search:
            search.search(WORD)
        caplog.clear()
        with holder.lease() as search:
            search.card(OPEN.caselist, OPEN.cluster_id)

    lines = [record.getMessage() for record in caplog.records]
    card_lines = [line for line in lines if "card half" in line]
    assert len(card_lines) == 1 and card_lines[0].startswith(
        f"search index {first_index.index_id} card half "
    )
    assert not any(LOADED.search(line) or PARTS.search(line) for line in lines)


@pytest.mark.parametrize("problem", ["damaged", "missing", "cut short"])
def test_a_card_half_that_fails_refuses_the_card_and_search_goes_on(
    tmp_path: Path,
    bucket: InMemorySearchIndexSource,
    make_holder: Callable[[], SearchIndexHolder],
    first_index: PublishedIndex,
    problem: str,
) -> None:
    compressed = first_index.objects[first_index.card_object_key]
    bucket.publish(first_index)
    if problem == "missing":
        del bucket.objects[first_index.card_object_key]
    else:
        bucket.objects[first_index.card_object_key] = (
            compressed[:-1] + bytes([compressed[-1] ^ 1]) if problem == "damaged" else compressed[:-9]
        )
    holder = make_holder()

    with holder.lease() as search:
        with pytest.raises(CardHalfUnavailable):
            search.card(OPEN.caselist, OPEN.cluster_id)
        with pytest.raises(CardHalfUnavailable):
            search.card_source(OPEN.caselist, OPEN.cluster_id)
        assert search.search(WORD).hits

    assert directory_of(tmp_path) == ["search"]


def test_a_failed_card_half_is_tried_again_after_the_recheck_interval_and_not_before(
    bucket: InMemorySearchIndexSource,
    make_holder: Callable[[], SearchIndexHolder],
    first_index: PublishedIndex,
    clock: Clock,
) -> None:
    bucket.publish(first_index)
    good = bucket.objects.pop(first_index.card_object_key)
    holder = make_holder()

    with holder.lease() as search, pytest.raises(CardHalfUnavailable):
        search.card(OPEN.caselist, OPEN.cluster_id)
    bucket.objects[first_index.card_object_key] = good
    with holder.lease() as search, pytest.raises(CardHalfUnavailable):
        search.card(OPEN.caselist, OPEN.cluster_id)
    tries = bucket.reads.count(first_index.card_object_key)
    clock.now += POINTER_RECHECK_INTERVAL
    with holder.lease() as search:
        assert search.card(OPEN.caselist, OPEN.cluster_id) is not None

    assert tries == 1
    assert bucket.reads.count(first_index.card_object_key) == 2


def test_a_card_half_of_another_index_is_refused(
    tmp_path: Path,
    bucket: InMemorySearchIndexSource,
    make_holder: Callable[[], SearchIndexHolder],
    first_pair: tuple[bytes, bytes],
    second_pair: tuple[bytes, bytes],
) -> None:
    """Each object checks out against the pointer, and the pair is still not one index's: the search
    half records its card half's digest, and the pointer names another."""
    mismatched = published_index(first_pair[0], cards=second_pair[1], documents_by_store=stores(DOCUMENTS))
    bucket.publish(mismatched)
    holder = make_holder()

    with holder.lease() as search:
        assert search.search(WORD).hits
        with pytest.raises(CardHalfUnavailable):
            search.card(OPEN.caselist, OPEN.cluster_id)

    assert directory_of(tmp_path) == ["search"]


OBJECT_OPTIONS: Final[Mapping[int, int]] = {
    zstd.CompressionParameter.compression_level: 9,
    zstd.CompressionParameter.checksum_flag: 1,
}
"""How `tub index publish` and :func:`published_index` compress an object."""


def forged_to_its_sizes(cards: bytes, published: bytes) -> bytes:
    """Another card half, one letter of a cite changed, whose object is exactly as long as `published` and
    decompresses to exactly as many bytes: so a valid zstd frame, its checksum right, that only the
    object's digest tells apart. The letter is chosen until the compressed sizes agree."""
    cite = OPEN.cite.encode()
    at = cards.index(cite)
    for offset in range(len(cite)):
        for letter in b"abcdefghijklmnopqrstuvwxyz":
            if cards[at + offset] == letter or not chr(cards[at + offset]).isalpha():
                continue
            forged = cards[: at + offset] + bytes([letter]) + cards[at + offset + 1 :]
            compressed = zstd.compress(forged, options=OBJECT_OPTIONS)
            if len(compressed) == len(published):
                return compressed
    raise AssertionError("no same-size forgery found: change the documents or the search")


def test_a_card_object_forged_to_its_sizes_is_refused_by_its_digest_alone(
    tmp_path: Path,
    bucket: InMemorySearchIndexSource,
    make_holder: Callable[[], SearchIndexHolder],
    first_pair: tuple[bytes, bytes],
    first_index: PublishedIndex,
) -> None:
    """The card half's file is not hashed on the function (the PM's ruling Q3 of 2026-12-19 and Q2 of
    2026-12-21): the object's sha256 against the pointer is what stands between a student and a card
    half nobody published. Sizes, zstd's checksum and the recorded digest all pass this forgery."""
    published = first_index.objects[first_index.card_object_key]
    bucket.publish(first_index.with_card_object(forged_to_its_sizes(first_pair[1], published)))
    holder = make_holder()

    with holder.lease() as search:
        with pytest.raises(CardHalfUnavailable) as refused:
            search.card(OPEN.caselist, OPEN.cluster_id)
        assert search.search(WORD).hits

    assert isinstance(refused.value.__cause__, SearchIndexRefused)
    assert refused.value.__cause__.refusal is SearchIndexRefusal.OBJECT_DIGEST_MISMATCH
    assert directory_of(tmp_path) == ["search"]


def test_a_new_index_replaces_both_halves_and_deletes_the_old_pair(
    tmp_path: Path,
    bucket: InMemorySearchIndexSource,
    make_holder: Callable[[], SearchIndexHolder],
    first_index: PublishedIndex,
    second_index: PublishedIndex,
    clock: Clock,
) -> None:
    bucket.publish(first_index)
    holder = make_holder()
    with holder.lease() as search:
        search.card(OPEN.caselist, OPEN.cluster_id)
    bucket.publish(second_index)
    clock.now += POINTER_RECHECK_INTERVAL + timedelta(seconds=1)

    with holder.lease() as search:
        search.search(WORD)

    assert holder.loaded_index_id == second_index.index_id
    assert directory_of(tmp_path) == ["search"]


def test_a_pair_leased_while_it_is_replaced_keeps_its_card_half_until_the_lease_ends(
    tmp_path: Path,
    bucket: InMemorySearchIndexSource,
    make_holder: Callable[[], SearchIndexHolder],
    first_index: PublishedIndex,
    second_index: PublishedIndex,
    clock: Clock,
) -> None:
    bucket.publish(first_index)
    holder = make_holder()
    with holder.lease() as held:
        bucket.publish(second_index)
        clock.now += POINTER_RECHECK_INTERVAL
        with holder.lease() as newer:
            newer.search(WORD)
        assert held.card(OPEN.caselist, OPEN.cluster_id) is not None
        assert directory_of(tmp_path) == ["cards", "search", "search"]

    assert directory_of(tmp_path) == ["search"]


def test_closing_the_holder_deletes_both_halves(
    tmp_path: Path,
    bucket: InMemorySearchIndexSource,
    make_holder: Callable[[], SearchIndexHolder],
    first_index: PublishedIndex,
) -> None:
    bucket.publish(first_index)
    holder = make_holder()
    with holder.lease() as search:
        search.card(OPEN.caselist, OPEN.cluster_id)

    holder.close()

    assert directory_of(tmp_path) == []


def test_a_card_half_left_by_an_earlier_process_is_cleared(
    tmp_path: Path, make_holder: Callable[[], SearchIndexHolder]
) -> None:
    (tmp_path / "tub-index").mkdir()
    (tmp_path / "tub-index" / f"{'a' * 16}-{'b' * 32}-cards.sqlite").write_bytes(b"left over")

    make_holder()

    assert directory_of(tmp_path) == []


def pointer_with(index: PublishedIndex, **changes: object) -> bytes:
    pointer = SearchIndexPointer.model_validate_json(index.pointer)
    return pointer.model_copy(update=changes).to_json_bytes()


@pytest.mark.parametrize(
    ("changes", "refusal"),
    [
        (
            {"card_object_key": "reports/tub/search/elsewhere/search-index-cards.sqlite.zst"},
            "UNREADABLE_POINTER",
        ),
        ({"card_object_sha256": "0" * 64}, "MANIFEST_DISAGREES"),
        ({"card_sqlite_sha256": "0" * 64}, "MANIFEST_DISAGREES"),
    ],
    ids=["a card object outside its directory", "another card object digest", "another card file digest"],
)
def test_a_pointer_whose_card_half_is_not_its_manifests_is_refused_before_anything_loads(
    bucket: InMemorySearchIndexSource,
    make_holder: Callable[[], SearchIndexHolder],
    first_index: PublishedIndex,
    changes: dict[str, object],
    refusal: str,
) -> None:
    bucket.publish(first_index.with_pointer(pointer_with(first_index, **changes)))
    holder = make_holder()

    with pytest.raises(SearchIndexUnavailable) as raised, holder.lease():
        pass

    assert isinstance(raised.value.__cause__, SearchIndexRefused)
    assert raised.value.__cause__.refusal is SearchIndexRefusal(refusal)
    assert first_index.object_key not in bucket.reads

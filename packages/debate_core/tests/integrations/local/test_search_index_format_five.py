"""Format 5: the index in a search half and a card half, answering as format 4 does (`v1-e39-t35`).

The PM's ruling Q2 of 2026-12-21: what a search reads goes in one file, what only a card page reads in
another, both under one index id; nothing a student sees changes. Each index here is written by the
running writer under `tmp_path` and read by the real reader; the format 4 file it is compared with is
written by :func:`~debate_core.testing.search_index.format_four_index`, the writer of `v1-e39-t33` kept
for tests. The documents are :func:`~debate_core.testing.search_index_proof.synthetic_documents`':
invented words, schools, team codes and digests.
"""

from __future__ import annotations

import dataclasses
import hashlib
import random
import sqlite3
from collections.abc import Sequence
from pathlib import Path
from typing import Any, Final

import pytest

from debate_core.application.evidence_search import EvidenceSearchService
from debate_core.application.ports.search_index import IndexedOccurrence, SearchDocument
from debate_core.application.ports.search_index_reader import CardHalfNotAttached, UnreadableSearchIndex
from debate_core.domain.search_index import (
    CARD_HALF_FORMAT_VERSION,
    SEARCH_INDEX_FORMAT_VERSION,
    card_half_path,
)
from debate_core.integrations.local.search_index import APPLICATION_ID, SqliteSearchIndexWriter
from debate_core.integrations.local.search_index_reader import SqliteSearchIndexReader
from debate_core.testing.search_index import format_four_index
from debate_core.testing.search_index_proof import (
    compare_readers,
    proof_expressions,
    synthetic_documents,
    vocabulary_terms,
)

INDEX_ID: Final = "0123456789abcdef"
CARDS_APPLICATION_ID: Final = 0x54554243
"""`TUBC`: a card half, which no reader opens as an index."""


def write(directory: Path, documents: Sequence[SearchDocument]) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / "search-index.sqlite"
    sink = SqliteSearchIndexWriter().create(path)
    for one in documents:
        sink.add(one)
    sink.finish()
    return path


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def pragma(path: Path, name: str) -> int:
    connection = sqlite3.connect(f"{path.as_uri()}?mode=ro", uri=True)
    try:
        return int(connection.execute(f"PRAGMA {name}").fetchone()[0])
    finally:
        connection.close()


def rows(path: Path, statement: str) -> list[tuple[Any, ...]]:
    connection = sqlite3.connect(f"{path.as_uri()}?mode=ro", uri=True)
    try:
        return connection.execute(statement).fetchall()
    finally:
        connection.close()


@pytest.fixture(scope="module")
def documents() -> tuple[SearchDocument, ...]:
    return synthetic_documents(160)


@pytest.fixture(scope="module")
def pair(tmp_path_factory: pytest.TempPathFactory, documents: tuple[SearchDocument, ...]) -> Path:
    return write(tmp_path_factory.mktemp("pair"), documents)


def test_the_writer_writes_format_five_as_a_search_half_and_a_card_half_beside_it(pair: Path) -> None:
    cards = card_half_path(pair)

    assert SEARCH_INDEX_FORMAT_VERSION == CARD_HALF_FORMAT_VERSION == 5
    assert cards.name == "search-index-cards.sqlite" and cards.is_file()
    assert (pragma(pair, "application_id"), pragma(pair, "user_version")) == (APPLICATION_ID, 5)
    assert (pragma(cards, "application_id"), pragma(cards, "user_version")) == (CARDS_APPLICATION_ID, 5)


def test_the_search_half_holds_nothing_only_a_card_page_reads(pair: Path) -> None:
    columns = [row[1] for row in rows(pair, "PRAGMA table_info(documents)")]
    tables = {row[0] for row in rows(pair, "SELECT name FROM sqlite_schema WHERE type IN ('table', 'view')")}

    assert columns == [
        "doc_id",
        "caselist",
        "cluster_id",
        "event",
        "camp",
        "tag",
        "short_cite",
        "text",
        "sides",
        "first_seen",
        "file_count",
        "team_count",
        "occurrence_count",
    ]
    assert {"documents", "sources", "occurrences", "search", "search_content"} <= tables
    assert "occurrences_by_source" not in {row[0] for row in rows(pair, "SELECT name FROM sqlite_schema")}


def test_the_card_half_holds_each_documents_cite_completeness_formatting_and_last_seen(
    pair: Path, documents: tuple[SearchDocument, ...]
) -> None:
    cards = card_half_path(pair)
    columns = [row[1] for row in rows(cards, "PRAGMA table_info(card_documents)")]

    assert columns == ["doc_id", "cite", "completeness", "formatting_spans", "font_size_spans", "last_seen"]
    assert [row[0] for row in rows(cards, "SELECT doc_id FROM card_documents ORDER BY doc_id")] == [
        one.doc_id for one in documents
    ]


def test_the_search_half_records_the_card_halfs_sha256_so_its_id_names_the_pair(pair: Path) -> None:
    recorded = dict(rows(pair, "SELECT key, value FROM index_info"))

    assert recorded["card_sqlite_sha256"] == sha256(card_half_path(pair))
    assert recorded["format_version"] == "5"


def test_text_and_formatting_are_stored_compressed_one_row_at_a_time(
    pair: Path, documents: tuple[SearchDocument, ...]
) -> None:
    longest = max(documents, key=lambda one: len(one.text))
    stored_text = rows(pair, f"SELECT typeof(text), text FROM documents WHERE doc_id = {longest.doc_id}")[0]
    stored_spans = rows(
        card_half_path(pair),
        "SELECT typeof(formatting_spans) FROM card_documents WHERE formatting_spans <> ''",
    )

    assert stored_text[0] == "blob" and longest.text.encode() not in stored_text[1]
    assert stored_spans and {one for (one,) in stored_spans} == {"blob"}


def test_each_source_and_disclosure_is_stored_once(pair: Path, documents: tuple[SearchDocument, ...]) -> None:
    pairs = {
        (
            held.source_sha256,
            held.disclosure,
            held.caselist,
            held.snapshot,
            held.last_snapshot,
            held.attributed,
        )
        for one in documents
        for held in one.occurrences
    }

    assert rows(pair, "SELECT count(*) FROM sources") == [(len(pairs),)]
    assert rows(pair, "SELECT count(*) FROM occurrences") == [
        (sum(len(one.occurrences) for one in documents),)
    ]


def test_a_format_five_pair_answers_every_search_card_and_occurrence_as_format_four_does(
    tmp_path: Path, pair: Path, documents: tuple[SearchDocument, ...]
) -> None:
    """The proof of the ruling, on invented documents: every answer whole, snippets and ranks included."""
    four = tmp_path / "format-four.sqlite"
    four.write_bytes(format_four_index(documents))
    keys = [(one.caselist, one.cluster_id, one.doc_id) for one in documents]

    with (
        SqliteSearchIndexReader(four, index_id=INDEX_ID) as before,
        SqliteSearchIndexReader(pair, index_id=INDEX_ID, card_half=card_half_path(pair)) as after,
    ):
        counts = compare_readers(before, after, proof_expressions(vocabulary_terms(four)), keys=lambda: keys)

    assert counts.all_same, counts.as_dict()
    assert counts.documents_same == len(documents)
    assert counts.occurrences_same == sum(len(one.occurrences) for one in documents)
    assert counts.searches_same > 40 and counts.rows_compared > 400


def test_a_pair_shows_the_same_card_through_the_search_service_as_format_four(
    tmp_path: Path, pair: Path, documents: tuple[SearchDocument, ...]
) -> None:
    four = tmp_path / "format-four.sqlite"
    four.write_bytes(format_four_index(documents))
    before = EvidenceSearchService(SqliteSearchIndexReader(four, index_id=INDEX_ID))
    after = EvidenceSearchService(
        SqliteSearchIndexReader(pair, index_id=INDEX_ID, card_half=card_half_path(pair))
    )

    for one in documents[:40]:
        assert after.card(one.caselist, one.cluster_id) == before.card(one.caselist, one.cluster_id)
        assert after.card_source(one.caselist, one.cluster_id) == before.card_source(
            one.caselist, one.cluster_id
        )


def test_the_same_documents_in_any_order_give_the_same_two_files(
    tmp_path: Path, pair: Path, documents: tuple[SearchDocument, ...]
) -> None:
    shuffled = list(documents)
    random.Random(7).shuffle(shuffled)

    again = write(tmp_path / "again", shuffled)

    assert again.read_bytes() == pair.read_bytes()
    assert card_half_path(again).read_bytes() == card_half_path(pair).read_bytes()


def test_a_search_needs_no_card_half_and_a_card_refuses_without_it(
    pair: Path, documents: tuple[SearchDocument, ...]
) -> None:
    one = documents[0]
    with SqliteSearchIndexReader(pair, index_id=INDEX_ID) as reader:
        searched = EvidenceSearchService(reader).search(one.text.split()[0])

        assert reader.cards_attached is False
        assert searched.hits
        assert reader.occurrences(one.doc_id)
        with pytest.raises(CardHalfNotAttached):
            reader.document(one.caselist, one.cluster_id)


def test_a_card_half_attached_later_shows_the_card(pair: Path, documents: tuple[SearchDocument, ...]) -> None:
    one = documents[0]
    with SqliteSearchIndexReader(pair, index_id=INDEX_ID) as reader:
        reader.attach_cards(card_half_path(pair), card_sqlite_sha256=sha256(card_half_path(pair)))

        assert reader.cards_attached is True
        assert reader.document(one.caselist, one.cluster_id) is not None


def test_the_reader_refuses_the_card_half_of_another_index(
    tmp_path: Path, pair: Path, documents: tuple[SearchDocument, ...]
) -> None:
    other = write(tmp_path / "other", documents[:-1])
    others_cards = card_half_path(other)

    with pytest.raises(UnreadableSearchIndex):
        SqliteSearchIndexReader(pair, index_id=INDEX_ID, card_half=others_cards)
    with SqliteSearchIndexReader(pair, index_id=INDEX_ID) as reader:
        with pytest.raises(UnreadableSearchIndex):
            reader.attach_cards(others_cards, card_sqlite_sha256=sha256(others_cards))
        with pytest.raises(UnreadableSearchIndex):
            reader.attach_cards(card_half_path(pair), card_sqlite_sha256=sha256(others_cards))
        assert reader.cards_attached is False


def test_the_reader_refuses_a_file_that_is_not_a_card_half_as_one(tmp_path: Path, pair: Path) -> None:
    impostor = tmp_path / "impostor.sqlite"
    impostor.write_bytes(pair.read_bytes())
    with SqliteSearchIndexReader(pair, index_id=INDEX_ID) as reader, pytest.raises(UnreadableSearchIndex):
        reader.attach_cards(impostor, card_sqlite_sha256=sha256(card_half_path(pair)))


def test_the_reader_refuses_a_card_half_opened_as_an_index(pair: Path) -> None:
    with pytest.raises(UnreadableSearchIndex, match="not a search index"):
        SqliteSearchIndexReader(card_half_path(pair), index_id=INDEX_ID)


def occurrence(ordinal: int, *, provenance: bool, school: str | None) -> IndexedOccurrence:
    return IndexedOccurrence(
        ordinal=ordinal,
        caselist="hsld26",
        source_sha256="a" * 64,
        disclosure="b" * 64,
        first_element_index=ordinal,
        last_element_index=ordinal + 1,
        snapshot="2026-09-01",
        last_snapshot="2026-09-08",
        completeness="FULL",
        attributed=True,
        provenance=provenance,
        side="NEG" if provenance else None,
        school=school,
        team_code="QX" if provenance else None,
        tournament="Invented Invitational" if provenance else None,
        round="Round 4" if provenance else None,
    )


def with_occurrences(document: SearchDocument, *held: IndexedOccurrence) -> SearchDocument:
    return dataclasses.replace(document, occurrences=held, caselist="hsld26")


def test_an_occurrence_past_the_provenance_limit_reads_no_provenance_from_its_shared_source(
    tmp_path: Path, documents: tuple[SearchDocument, ...]
) -> None:
    one = with_occurrences(
        documents[0],
        occurrence(0, provenance=True, school="Maple Grove"),
        occurrence(1, provenance=False, school=None),
    )
    path = write(tmp_path / "masked", [one])

    with SqliteSearchIndexReader(path, index_id=INDEX_ID) as reader:
        held = reader.occurrences(one.doc_id)

    assert [(row.provenance, row.school, row.team_code, row.side) for row in held] == [
        (True, "Maple Grove", "QX", "NEG"),
        (False, None, None, None),
    ]


def camp_occurrence(ordinal: int, release: str, year: int, openev_id: int) -> IndexedOccurrence:
    return IndexedOccurrence(
        ordinal=ordinal,
        caselist="openev",
        source_sha256="c" * 64,
        disclosure=None,
        first_element_index=3,
        last_element_index=4,
        snapshot=release,
        last_snapshot=release,
        completeness="FULL",
        attributed=True,
        provenance=True,
        camp="Invented Institute",
        camp_year=year,
        camp_event="Policy",
        camp_file_title="Invented Affirmative",
        openev_id=openev_id,
    )


@pytest.mark.parametrize(
    "held",
    [
        (
            camp_occurrence(0, "2025-invented-policy", 2025, 1001),
            camp_occurrence(1, "2026-invented-policy", 2026, 2002),
        ),
        (
            occurrence(0, provenance=True, school="Maple Grove"),
            dataclasses.replace(
                occurrence(1, provenance=True, school="Maple Grove"), last_snapshot="2026-09-15"
            ),
        ),
    ],
    ids=["one camp file in two releases", "two last snapshots for one disclosure"],
)
def test_occurrences_of_one_source_seen_at_other_snapshots_keep_their_own(
    tmp_path: Path, documents: tuple[SearchDocument, ...], held: tuple[IndexedOccurrence, ...]
) -> None:
    """The parsed store gives a camp file one row per release, with no disclosure, and one disclosure
    rows from other weeks: a `sources` row is one source, disclosure and snapshot, never merged."""
    one = dataclasses.replace(documents[0], occurrences=held, caselist=held[0].caselist)
    path = write(tmp_path / "snapshots", [one])

    with SqliteSearchIndexReader(path, index_id=INDEX_ID) as reader:
        read = reader.occurrences(one.doc_id)

    assert rows(path, "SELECT count(*) FROM sources") == [(2,)]
    assert [(row.snapshot, row.last_snapshot, row.camp_year, row.openev_id, row.school) for row in read] == [
        (row.snapshot, row.last_snapshot, row.camp_year, row.openev_id, row.school) for row in held
    ]


@pytest.mark.parametrize(
    "second",
    [
        occurrence(1, provenance=True, school="Riverbend"),
        occurrence(1, provenance=False, school="Riverbend"),
    ],
    ids=["two schools for one disclosure", "provenance past the limit"],
)
def test_the_writer_refuses_rows_of_one_source_that_a_shared_row_would_change(
    tmp_path: Path, documents: tuple[SearchDocument, ...], second: IndexedOccurrence
) -> None:
    one = with_occurrences(documents[0], occurrence(0, provenance=True, school="Maple Grove"), second)
    sink = SqliteSearchIndexWriter().create(tmp_path / "search-index.sqlite")
    sink.add(one)

    with pytest.raises(ValueError, match="source"):
        sink.finish()


def test_the_writer_refuses_a_read_aloud_text_its_spans_do_not_give(
    tmp_path: Path, documents: tuple[SearchDocument, ...]
) -> None:
    spoken = next(one for one in documents if one.read_aloud)
    sink = SqliteSearchIndexWriter().create(tmp_path / "search-index.sqlite")

    with pytest.raises(ValueError, match="read-aloud"):
        sink.add(dataclasses.replace(spoken, read_aloud=spoken.read_aloud + " more"))
    sink.abandon()


def test_the_writer_refuses_a_card_half_already_there(tmp_path: Path) -> None:
    card_half_path(tmp_path / "search-index.sqlite").write_bytes(b"")

    with pytest.raises(FileExistsError):
        SqliteSearchIndexWriter().create(tmp_path / "search-index.sqlite")

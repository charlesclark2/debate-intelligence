"""The student search pilot's index read with the standard library's `sqlite3`, read-only (`v1-e39-t03`).

:class:`SqliteSearchIndexReader` is the :class:`~debate_core.application.ports.search_index_reader.
SearchIndexReader` the function's composition root wires (`v1-e39-t06`). It opens one `v1-e39-t02`
index file read-only and immutable, refuses a file whose application id or format version it
does not read, and runs the statements of :data:`READER_STATEMENTS` and nothing else: on an index of
format 1 to 4, :data:`MATCH_STATEMENT`, :data:`COUNT_STATEMENT`, their passage forms
:data:`PASSAGE_MATCH_STATEMENT` and :data:`PASSAGE_COUNT_STATEMENT`, :data:`DOCUMENT_STATEMENT`, and
:data:`OCCURRENCES_STATEMENT` or, on an index older than format 3,
:data:`OCCURRENCES_BEFORE_OPENEV_STATEMENT`; on format 5, :data:`FORMAT_FIVE_STATEMENTS`, the same
questions of its two halves. What they mean is decided by
:class:`~debate_core.application.evidence_search.EvidenceSearchService`; every value a student typed
reaches them as a bound parameter.

## SQLite 3.40.0's features and no newer

The function's Lambda image runs SQLite 3.40.0 (ADR-0019 (c) 1), so the reader uses only what that
version has: a read-only, immutable URI open (`mode=ro&immutable=1`, years older than 3.40.0),
`PRAGMA application_id` and `user_version` reads, FTS5's `MATCH`, its per-query
`rank MATCH 'bm25(...)'` with column weights, `snippet()`, and `instr()`; for a passage, a recursive
common table expression (in SQLite since 2014) with `substr()`, `GROUP BY` and `HAVING`. No JSON function: a
document's sides are decoded in Python. The time budget is `sqlite3_progress_handler`, in SQLite
since 3.0: the handler asks the search whether its budget is
spent every :data:`PROGRESS_INSTRUCTIONS` virtual-machine instructions and stops the statement when it
is. :data:`READER_STATEMENTS` lists every statement the reader sends; a test in every run traces the
reader against a hand-written list of their shapes, and a slow test replays the traced statements in
the Lambda image's own SQLite.

## Format 5: two halves (`v1-e39-t35`)

A format 5 index is a search half, opened as any index is, and a card half, attached to the same
connection as the schema `cards` (`ATTACH`, in SQLite since its first version) once a card is asked for:
the holder fetches it then, and passes the sha256 the pointer names for it. The reader checks the card
half's application id and format, and that the search half records that very sha256, so a card half of
another index is refused. Until it is attached a search answers and a card raises
:class:`~debate_core.application.ports.search_index_reader.CardHalfNotAttached`.

The search half stores each document's text as a zstd frame; :data:`~debate_core.integrations.local.
search_index.TEXT_FUNCTION` decompresses it, a deterministic Python function registered on the
connection (`sqlite3_create_function`, in SQLite since 3.0). An occurrence's source fields are read
from `sources`, and its provenance only when the occurrence keeps it. The card's read-aloud text is
recomputed from its text and spans (:func:`~debate_core.domain.search_index.read_aloud_text`), which the
writer checked gives the text it indexed.

## A passage: the documents holding enough of its words (`v1-e39-t13`)

A passage is an OR of its words, ranked by the same weighted BM25, kept to the documents that match
at least :attr:`~debate_core.application.ports.search_index_reader.MatchRequest.minimum_shared` of
them. FTS5 has no such operator, so :data:`_SHARED_WORDS` counts it: it splits the bound `:words`
(each word an FTS5 phrase the parser wrote, each ended by :data:`_PASSAGE_WORD_SEPARATOR`) into rows,
matches each against `search`, and keeps the doc ids found by enough of them. The ranked statement
then lets FTS5 sort every OR match itself and keeps those ids, with `+d.doc_id IN shared`: the `+`
stops SQLite from driving FTS5 one candidate rowid at a time, which recomputes BM25's statistics for
each candidate and took 1.2 s against 35 ms on the dev store's measurement index (the `v1-e39-t13`
session report has the plans and times). Two words with one stem (`grow`, `growing`) each count.

## Nothing to match a person by

The statements match words against the FTS5 table `search` alone, whose columns are the tag, cite,
read-aloud text and text. The `occurrences` table, where school, team code, tournament and round are,
is read only by a document's id, never by a value a student gave.
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
import threading
from collections.abc import Callable
from pathlib import Path
from typing import Any, Final, NamedTuple, Self, cast

from debate_core.application.ports.search_index_reader import (
    CardHalfNotAttached,
    CountBatch,
    CountedRepresentative,
    CountRequest,
    MatchBatch,
    MatchRequest,
    StoredDocument,
    StoredHit,
    StoredOccurrence,
    UnreadableSearchIndex,
)
from debate_core.domain.evidence_search import (
    SNIPPET_CLOSE,
    SNIPPET_ELLIPSIS,
    SNIPPET_OPEN,
    SNIPPET_TOKENS,
    SearchFilters,
)
from debate_core.domain.search_index import (
    CARD_HALF_FORMAT_VERSION,
    OPENEV_ID_FORMAT_VERSION,
    READABLE_SEARCH_INDEX_FORMAT_VERSIONS,
    decode_compact_formatting_spans,
    decode_font_size_spans,
    decode_formatting_spans,
    read_aloud_text,
    readable_formats_sentence,
)
from debate_core.integrations.local.search_index import (
    APPLICATION_ID,
    CARD_HALF_APPLICATION_ID,
    PROVENANCE_COLUMNS,
    TEXT_FUNCTION,
)
from debate_core.integrations.local.search_index_object import decompress_row

__all__ = [
    "COUNT_STATEMENT",
    "DOCUMENT_STATEMENT",
    "FORMAT_FIVE_STATEMENTS",
    "MATCH_STATEMENT",
    "OCCURRENCES_BEFORE_OPENEV_STATEMENT",
    "OCCURRENCES_STATEMENT",
    "PASSAGE_COUNT_STATEMENT",
    "PASSAGE_MATCH_STATEMENT",
    "PROGRESS_INSTRUCTIONS",
    "READER_STATEMENTS",
    "ReaderStatements",
    "SqliteSearchIndexReader",
]

PROGRESS_INSTRUCTIONS: Final = 1000
"""How many SQLite virtual-machine instructions run between two looks at the time budget."""

_OCCURRENCE_COLUMNS: Final = (
    "doc_id",
    "ordinal",
    "caselist",
    "source_sha256",
    "disclosure",
    "snapshot",
    "last_snapshot",
    "completeness",
    "attributed",
    "provenance",
    "side",
    "school",
    "team_code",
    "tournament",
    "round",
    "camp",
    "camp_year",
    "camp_event",
    "camp_file_title",
)

_FILTERS: Final = (
    " AND (:event IS NULL OR d.event = :event)"
    " AND (:caselist IS NULL OR d.caselist = :caselist)"
    " AND (:camp IS NULL OR d.camp = :camp)"
    " AND (:side IS NULL OR instr(d.sides, :side) > 0)"
    " AND (:first_seen IS NULL OR d.first_seen >= :first_seen)"
)
"""The filters, written once for :data:`MATCH_STATEMENT` and :data:`COUNT_STATEMENT` alike, so a count
can never filter differently from the results it counts (`v1-e39-t11`)."""

_SINGLE_FILE_OCCURRENCE: Final = {column: f"o.{column}" for column in _OCCURRENCE_COLUMNS}
"""Format 1 to 4: every occurrence column is the `occurrences` row's own."""

_PROVENANCE_READ: Final = frozenset(PROVENANCE_COLUMNS)
_FORMAT_FIVE_OCCURRENCE: Final = {
    column: (
        f"r.{column}"
        if column in ("doc_id", "ordinal", "completeness", "provenance")
        else f"CASE WHEN r.provenance THEN o.{column} END"
        if column in _PROVENANCE_READ
        else f"o.{column}"
    )
    for column in _OCCURRENCE_COLUMNS
}
"""Format 5: the occurrence's own row `r`, its source's row `o`, and the source's provenance only when the
occurrence keeps it."""


class ReaderStatements(NamedTuple):
    """Every statement the reader sends for one layout of the index."""

    match: str
    result_count: str
    passage_match: str
    passage_count: str
    document: str
    occurrences: str


def _statements(
    *, occurrence: dict[str, str], representative_join: str, document: str, occurrences: str
) -> ReaderStatements:
    match_columns = (
        "SELECT d.doc_id, d.caselist, d.cluster_id, d.event, d.camp, d.tag, d.short_cite, "
        "snippet(search, 3, :open, :close, :ellipsis, :tokens), d.file_count, d.team_count, "
        + ", ".join(occurrence[column] for column in _OCCURRENCE_COLUMNS)
    )
    counted = f"SELECT d.doc_id, {occurrence['source_sha256']}, {occurrence['disclosure']}"
    match = (
        match_columns
        + representative_join
        + " WHERE search MATCH :expression AND rank MATCH :rank"
        + _FILTERS
        + " ORDER BY rank LIMIT :limit OFFSET :offset"
    )
    count = (
        counted
        + representative_join
        + " WHERE search MATCH :expression AND search.rowid > :after"
        + _FILTERS
        + " ORDER BY search.rowid LIMIT :limit"
    )
    return ReaderStatements(
        match=match,
        result_count=count,
        passage_match=_SHARED_WORDS
        + match_columns
        + representative_join
        + " WHERE search MATCH :expression AND rank MATCH :rank AND +d.doc_id IN shared"
        + _FILTERS
        + " ORDER BY rank LIMIT :limit OFFSET :offset",
        passage_count=_SHARED_WORDS
        + counted
        + representative_join
        + " WHERE search MATCH :expression AND search.rowid > :after AND +d.doc_id IN shared"
        + _FILTERS
        + " ORDER BY search.rowid LIMIT :limit",
        document=document,
        occurrences=occurrences,
    )


_PASSAGE_WORD_SEPARATOR: Final = "\x1f"
"""What ends each of a passage's words in `:words`. The parser turns every control character a student
typed into a space, so no word holds one."""

_SHARED_WORDS: Final = (
    "WITH RECURSIVE words (word, rest) AS ("
    "SELECT NULL, :words"
    " UNION ALL "
    "SELECT substr(rest, 1, instr(rest, :separator) - 1), substr(rest, instr(rest, :separator) + 1)"
    " FROM words WHERE rest <> ''"
    "), shared (doc_id) AS ("
    "SELECT search.rowid FROM words JOIN search ON search MATCH words.word"
    " WHERE words.word IS NOT NULL GROUP BY search.rowid HAVING count(*) >= :minimum"
    ") "
)
"""The doc ids matched by at least `:minimum` of a passage's words, as the table `shared`."""

_LOCATION_COLUMNS: Final = ("first_element_index", "last_element_index")

_SINGLE_FILE: Final = _statements(
    occurrence=_SINGLE_FILE_OCCURRENCE,
    representative_join=(
        " FROM search"
        " JOIN documents AS d ON d.doc_id = search.rowid"
        " JOIN occurrences AS o ON o.doc_id = d.doc_id AND o.ordinal = 0"
    ),
    document=(
        "SELECT doc_id, caselist, cluster_id, event, camp, tag, cite, short_cite, read_aloud, text, "
        "completeness, formatting_spans, font_size_spans, sides, first_seen, last_seen, file_count, "
        "team_count FROM documents WHERE caselist = ? AND cluster_id = ?"
    ),
    occurrences=(
        "SELECT "
        + ", ".join((*_OCCURRENCE_COLUMNS, *_LOCATION_COLUMNS, "openev_id"))
        + " FROM occurrences WHERE doc_id = ? ORDER BY ordinal"
    ),
)

MATCH_STATEMENT: Final = _SINGLE_FILE.match
"""One window of a query's ranking, best first: the documents, their snippets and representatives.

Every filter is a parameter that is either `NULL` (no filter) or the value, so the statement is one
shape whatever is asked. A side is matched in `sides`, a JSON array of quoted side names, by `instr`
of the quoted name: the names are a closed set, none inside another. A camp document's `first_seen`
is `NULL`, which no date is on or after."""

COUNT_STATEMENT: Final = _SINGLE_FILE.result_count
"""One batch of the documents a query matches under its filters, by doc id: each one's id and its
representative's digests, which is all a count needs to ask the suppression list. No rank is asked
for, so FTS5 neither scores nor sorts: it walks its matches in rowid order and the statement stops
at the limit."""

PASSAGE_MATCH_STATEMENT: Final = _SINGLE_FILE.passage_match
"""One window of a passage's ranking: :data:`MATCH_STATEMENT` kept to the documents in `shared`."""

PASSAGE_COUNT_STATEMENT: Final = _SINGLE_FILE.passage_count
"""One batch of a passage's count: :data:`COUNT_STATEMENT` kept to the documents in `shared`."""

DOCUMENT_STATEMENT: Final = _SINGLE_FILE.document
"""One cluster's document, by the `(caselist, cluster_id)` key the index holds unique."""

OCCURRENCES_STATEMENT: Final = _SINGLE_FILE.occurrences
"""Every occurrence of one document, by its primary key, with where each is in its source: what a
download reads its card from (`v1-e39-t08`), and a camp occurrence's OpenEv id, which its card page
links to (`v1-e39-t16`). A search's rows leave both out."""

OCCURRENCES_BEFORE_OPENEV_STATEMENT: Final = (
    "SELECT "
    + ", ".join((*_OCCURRENCE_COLUMNS, *_LOCATION_COLUMNS, "NULL"))
    + " FROM occurrences WHERE doc_id = ? ORDER BY ordinal"
)
""":data:`OCCURRENCES_STATEMENT` on a format 1 or 2 index, which has no `openev_id` column: no
occurrence there has an OpenEv id."""

_FORMAT_FIVE_SOURCE_JOIN: Final = " JOIN sources AS o ON o.source_id = r.source_id"

FORMAT_FIVE_STATEMENTS: Final = _statements(
    occurrence=_FORMAT_FIVE_OCCURRENCE,
    representative_join=(
        " FROM search"
        " JOIN documents AS d ON d.doc_id = search.rowid"
        " JOIN occurrences AS r ON r.doc_id = d.doc_id AND r.ordinal = 0" + _FORMAT_FIVE_SOURCE_JOIN
    ),
    document=(
        "SELECT d.doc_id, d.caselist, d.cluster_id, d.event, d.camp, d.tag, c.cite, d.short_cite, NULL, "
        f"{TEXT_FUNCTION}(d.text), c.completeness, {TEXT_FUNCTION}(c.formatting_spans), c.font_size_spans, "
        "d.sides, d.first_seen, c.last_seen, d.file_count, d.team_count "
        "FROM documents AS d JOIN cards.card_documents AS c ON c.doc_id = d.doc_id "
        "WHERE d.caselist = ? AND d.cluster_id = ?"
    ),
    occurrences=(
        "SELECT "
        + ", ".join(_FORMAT_FIVE_OCCURRENCE[column] for column in _OCCURRENCE_COLUMNS)
        + ", r.first_element_index, r.last_element_index, CASE WHEN r.provenance THEN o.openev_id END"
        + " FROM occurrences AS r"
        + _FORMAT_FIVE_SOURCE_JOIN
        + " WHERE r.doc_id = ? ORDER BY r.ordinal"
    ),
)
"""Format 5's statements: the same questions as format 4's, of its two halves. A match or a count reads
the search half alone; a document reads the card half too, attached as `cards`."""

_OPEN_CHECKS: Final = ("PRAGMA application_id", "PRAGMA user_version")

_RECORDED_CARD_HALF: Final = "SELECT value FROM index_info WHERE key = 'card_sqlite_sha256'"

_ATTACH_CARDS: Final = "ATTACH DATABASE ? AS cards"
_CARD_HALF_CHECKS: Final = ("PRAGMA cards.application_id", "PRAGMA cards.user_version")
_DETACH_CARDS: Final = "DETACH DATABASE cards"

READER_STATEMENTS: Final = (
    *_OPEN_CHECKS,
    *_SINGLE_FILE,
    OCCURRENCES_BEFORE_OPENEV_STATEMENT,
    _RECORDED_CARD_HALF,
    _ATTACH_CARDS,
    *_CARD_HALF_CHECKS,
    _DETACH_CARDS,
    *FORMAT_FIVE_STATEMENTS,
)
"""Every statement the reader sends."""


def _occurrence(row: tuple[Any, ...]) -> StoredOccurrence:
    """One occurrence from :data:`_OCCURRENCE_COLUMNS`, and its location and OpenEv id when the row has
    :data:`_LOCATION_COLUMNS` and the id after them."""
    rest: tuple[Any, ...] = row[len(_OCCURRENCE_COLUMNS) :] or (None, None, None)
    first_element_index, last_element_index, openev_id = rest
    (
        doc_id,
        ordinal,
        caselist,
        source_sha256,
        disclosure,
        snapshot,
        last_snapshot,
        completeness,
        attributed,
        provenance,
        side,
        school,
        team_code,
        tournament,
        round_label,
        camp,
        camp_year,
        camp_event,
        camp_file_title,
    ) = row[: len(_OCCURRENCE_COLUMNS)]
    return StoredOccurrence(
        doc_id=doc_id,
        ordinal=ordinal,
        caselist=caselist,
        source_sha256=source_sha256,
        disclosure=disclosure,
        snapshot=snapshot,
        last_snapshot=last_snapshot,
        completeness=completeness,
        attributed=bool(attributed),
        provenance=bool(provenance),
        side=side,
        school=school,
        team_code=team_code,
        tournament=tournament,
        round_label=round_label,
        camp=camp,
        camp_year=camp_year,
        camp_event=camp_event,
        camp_file_title=camp_file_title,
        first_element_index=first_element_index,
        last_element_index=last_element_index,
        openev_id=openev_id,
    )


def _filter_parameters(filters: SearchFilters) -> dict[str, object]:
    """The filters' parameters of :data:`_FILTERS`: each `NULL`, or the value it narrows to."""
    return {
        "event": filters.event.value if filters.event is not None else None,
        "caselist": filters.caselist,
        "camp": filters.camp,
        "side": f'"{filters.side.value}"' if filters.side is not None else None,
        "first_seen": filters.first_seen_on_or_after.isoformat() if filters.first_seen_on_or_after else None,
    }


def _passage_parameters(words: tuple[str, ...], minimum: int) -> dict[str, object]:
    """:data:`_SHARED_WORDS`' parameters: the words, each ended by the separator, and the minimum."""
    if any(_PASSAGE_WORD_SEPARATOR in word for word in words):
        raise ValueError("a passage's word holds the separator, which the parser never writes")
    return {
        "words": "".join(word + _PASSAGE_WORD_SEPARATOR for word in words),
        "separator": _PASSAGE_WORD_SEPARATOR,
        "minimum": minimum,
    }


def _sides(stored: str) -> tuple[str, ...]:
    parsed: object = json.loads(stored)
    if not isinstance(parsed, list) or not all(isinstance(one, str) for one in cast(list[object], parsed)):
        raise UnreadableSearchIndex("a document's sides are a JSON array of side names")
    return tuple(cast(list[str], parsed))


class SqliteSearchIndexReader:
    """One index, open read-only. Safe to share between threads: one statement runs at a time.

    `card_half`, given for a format 5 index, is its card half on disk, attached at once after its sha256
    is taken and checked against what the search half records: what a test or a script opens a pair
    with. The holder attaches the card half later instead, with :meth:`attach_cards`.
    """

    def __init__(self, path: Path, *, index_id: str, card_half: Path | None = None) -> None:
        self._index_id = index_id
        self._lock = threading.Lock()
        self._expired = False
        self._cards_attached = False
        self._recorded_card_half: str | None = None
        uri = f"{path.resolve().as_uri()}?mode=ro&immutable=1"
        try:
            self._connection = sqlite3.connect(uri, uri=True, check_same_thread=False)
            application_id = self._connection.execute(_OPEN_CHECKS[0]).fetchone()[0]
            format_version = self._connection.execute(_OPEN_CHECKS[1]).fetchone()[0]
        except sqlite3.DatabaseError as error:
            raise UnreadableSearchIndex(f"not a readable SQLite file: {error}") from None
        if application_id != APPLICATION_ID:
            self._connection.close()
            raise UnreadableSearchIndex("not a search index: its application id is not TUBS")
        if format_version not in READABLE_SEARCH_INDEX_FORMAT_VERSIONS:
            self._connection.close()
            raise UnreadableSearchIndex(
                f"index format version {format_version}; this build reads {readable_formats_sentence('and')}"
            )
        self._format_version: int = format_version
        self._statements = _SINGLE_FILE
        if format_version >= CARD_HALF_FORMAT_VERSION:
            self._statements = FORMAT_FIVE_STATEMENTS
            self._connection.create_function(TEXT_FUNCTION, 1, decompress_row, deterministic=True)
            try:
                recorded = self._connection.execute(_RECORDED_CARD_HALF).fetchone()
            except sqlite3.DatabaseError as error:
                self._connection.close()
                raise UnreadableSearchIndex(f"not a format 5 search half: {error}") from None
            if recorded is None:
                self._connection.close()
                raise UnreadableSearchIndex("a format 5 search half records its card half's sha256")
            self._recorded_card_half = recorded[0]
        if card_half is not None:
            try:
                self.attach_cards(card_half, card_sqlite_sha256=_sha256_of(card_half))
            except BaseException:
                self._connection.close()
                raise

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def close(self) -> None:
        self._connection.close()

    @property
    def index_id(self) -> str:
        return self._index_id

    @property
    def format_version(self) -> int:
        return self._format_version

    @property
    def cards_attached(self) -> bool:
        """Whether a card can be read: always before format 5, and once its card half is attached since."""
        return self._recorded_card_half is None or self._cards_attached

    def attach_cards(self, path: Path, *, card_sqlite_sha256: str) -> None:
        """Attach a format 5 index's card half at `path`, whose sha256 the caller checked is
        `card_sqlite_sha256`. :class:`UnreadableSearchIndex` unless that is the sha256 the search half
        records, and the file is a card half of this format; nothing is attached then."""
        if self._recorded_card_half is None:
            raise UnreadableSearchIndex(f"a format {self._format_version} index has no card half")
        if card_sqlite_sha256 != self._recorded_card_half:
            raise UnreadableSearchIndex("this card half is not the one the search half records")
        uri = f"{path.resolve().as_uri()}?mode=ro&immutable=1"
        with self._lock:
            if self._cards_attached:
                return
            try:
                self._connection.execute(_ATTACH_CARDS, (uri,))
            except sqlite3.DatabaseError as error:
                raise UnreadableSearchIndex(f"not a readable card half: {error}") from None
            try:
                application_id = self._connection.execute(_CARD_HALF_CHECKS[0]).fetchone()[0]
                format_version = self._connection.execute(_CARD_HALF_CHECKS[1]).fetchone()[0]
            except sqlite3.DatabaseError as error:
                self._connection.execute(_DETACH_CARDS)
                raise UnreadableSearchIndex(f"not a readable card half: {error}") from None
            if (application_id, format_version) != (CARD_HALF_APPLICATION_ID, self._format_version):
                self._connection.execute(_DETACH_CARDS)
                raise UnreadableSearchIndex("not a card half of this format: its application id is not TUBC")
            self._cards_attached = True

    def match(self, request: MatchRequest) -> MatchBatch:
        parameters: dict[str, object] = {
            "open": SNIPPET_OPEN,
            "close": SNIPPET_CLOSE,
            "ellipsis": SNIPPET_ELLIPSIS,
            "tokens": SNIPPET_TOKENS,
            "expression": request.expression,
            "rank": request.rank,
            **_filter_parameters(request.filters),
            "limit": request.limit,
            "offset": request.offset,
        }
        statement = self._statements.match
        if request.passage_words:
            statement = self._statements.passage_match
            parameters.update(_passage_parameters(request.passage_words, request.minimum_shared))
        rows, interrupted = self._run_under_budget(statement, parameters, request.expired)
        hits = tuple(
            StoredHit(
                position=request.offset + index,
                doc_id=row[0],
                caselist=row[1],
                cluster_id=row[2],
                event=row[3],
                camp=row[4],
                tag=row[5],
                short_cite=row[6],
                snippet=row[7] or "",
                file_count=row[8],
                team_count=row[9],
                representative=_occurrence(row[10:]),
            )
            for index, row in enumerate(rows)
        )
        return MatchBatch(
            hits=hits, exhausted=not interrupted and len(hits) < request.limit, interrupted=interrupted
        )

    def count(self, request: CountRequest) -> CountBatch:
        parameters: dict[str, object] = {
            "expression": request.expression,
            "after": request.after,
            **_filter_parameters(request.filters),
            "limit": request.limit,
        }
        statement = self._statements.result_count
        if request.passage_words:
            statement = self._statements.passage_count
            parameters.update(_passage_parameters(request.passage_words, request.minimum_shared))
        rows, interrupted = self._run_under_budget(statement, parameters, request.expired)
        counted = tuple(
            CountedRepresentative(doc_id=row[0], source_sha256=row[1], disclosure=row[2]) for row in rows
        )
        return CountBatch(
            rows=counted, exhausted=not interrupted and len(counted) < request.limit, interrupted=interrupted
        )

    def _run_under_budget(
        self, statement: str, parameters: dict[str, object], expired: Callable[[], bool]
    ) -> tuple[list[tuple[Any, ...]], bool]:
        """The rows `statement` gives, and whether the time budget stopped it before the last."""
        rows: list[tuple[Any, ...]] = []
        interrupted = False
        with self._lock:
            self._expired = False

            def progress() -> int:
                if expired():
                    self._expired = True
                    return 1
                return 0

            self._connection.set_progress_handler(progress, PROGRESS_INSTRUCTIONS)
            try:
                for row in self._connection.execute(statement, parameters):
                    rows.append(row)
            except sqlite3.OperationalError:
                if not self._expired:
                    raise
                interrupted = True
            finally:
                self._connection.set_progress_handler(None, 0)
        return rows, interrupted

    def document(self, caselist: str, cluster_id: str) -> StoredDocument | None:
        if not self.cards_attached:
            raise CardHalfNotAttached(f"search index {self._index_id}'s card half is not attached")
        with self._lock:
            row = self._connection.execute(self._statements.document, (caselist, cluster_id)).fetchone()
        if row is None:
            return None
        if self._recorded_card_half is not None:
            # Format 5 keeps no read-aloud text: it is made again from the text and spans, as the
            # writer checked it would be (`v1-e39-t35`).
            spans = decode_compact_formatting_spans(row[11])
            read_aloud = read_aloud_text(row[9], spans)
        else:
            spans = decode_formatting_spans(row[11])
            read_aloud = row[8]
        return StoredDocument(
            doc_id=row[0],
            caselist=row[1],
            cluster_id=row[2],
            event=row[3],
            camp=row[4],
            tag=row[5],
            cite=row[6],
            short_cite=row[7],
            read_aloud=read_aloud,
            text=row[9],
            completeness=row[10],
            formatting_spans=spans,
            font_size_spans=decode_font_size_spans(row[12]),
            sides=_sides(row[13]),
            first_seen=row[14],
            last_seen=row[15],
            file_count=row[16],
            team_count=row[17],
        )

    def occurrences(self, doc_id: int) -> tuple[StoredOccurrence, ...]:
        statement = (
            self._statements.occurrences
            if self._format_version >= OPENEV_ID_FORMAT_VERSION
            else OCCURRENCES_BEFORE_OPENEV_STATEMENT
        )
        with self._lock:
            rows = self._connection.execute(statement, (doc_id,)).fetchall()
        return tuple(_occurrence(row) for row in rows)


def _sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()

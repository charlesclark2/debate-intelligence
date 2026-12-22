"""The student search pilot's index as two SQLite files with FTS5, by the standard library (`v1-e39-t02`).

:class:`SqliteSearchIndexWriter` is the :class:`~debate_core.application.ports.search_index.
SearchIndexWriter` the composition root wires. What goes in a row is decided by
:class:`~debate_core.application.search_index_build.SearchIndexBuildService`; this module only lays the
rows out, in the schema `docs/data/search-index.md` describes, and compresses the result.

## Two halves (format 5, `v1-e39-t35`)

The PM's ruling Q2 of 2026-12-21: what a search reads is one file, the **search half**, and what only a
card page, Copy card or a download reads is another, the **card half**, written beside it
(:func:`~debate_core.domain.search_index.card_half_path`). The function fetches the search half for its
first search and the card half for its first card. Every search, card and occurrence reads as the
format 4 file of the same documents did (`debate_core.testing.search_index_proof`).

The search half:

* `index_info`: the format version, the SQLite feature ceiling and the card half's sha256, as text.
  `PRAGMA user_version` holds the format version, `PRAGMA application_id` is `TUBS`.
* `documents`: one row per card cluster, `doc_id` its rank in (caselist, cluster id) order: the stored
  fields a results page shows and filters by, and the representative's evidence text as one zstd frame
  (:func:`~debate_core.integrations.local.search_index_object.compress_row`), which a snippet reads.
* `sources`: what occurrences share, once: each source SHA-256 and disclosure digest with a caselist,
  first and last snapshot and attribution (:data:`_SHARED_COLUMNS`), and the provenance the first few
  occurrences of a document keep. One source file is usually one row; a camp file in two releases, or a
  disclosure whose rows were listed in other weeks, is one row for each.
* `occurrences`: every surviving occurrence of every document, `ordinal` 0 the representative: its
  source's row, where it is in the source, its completeness, and whether its provenance is kept. An
  occurrence past the provenance limit reads no provenance, though its source row has it. **Nothing
  in these three tables is searchable**, and no index is on a source's digest: nothing looks one up.
* `search`: the FTS5 table over the four searchable columns, `tag`, `cite`, `read_aloud` and `text`,
  whose content is the view `search_content`. The view gives the tag and the decompressed text, which
  is all a snippet reads; the index holds the cite's and read-aloud text's words too, so a search
  matches and ranks them as before, though neither is stored in this file. School, team code,
  tournament and round are in no FTS5 table and cannot be matched (the data-use policy's E39 gate
  item 8).

The card half, `PRAGMA application_id` `TUBC` so no reader opens it as an index: `index_info`, and
`card_documents`, each document's cite, completeness, formatting spans (compact, then one zstd frame)
and font-size spans, and its last-seen date. The read-aloud text is stored in neither: a card page
recomputes it from the text and its spans, and the writer refuses a document whose read-aloud text is
not what that gives.

## The same rows give the same bytes

The rows may arrive in any order. Documents and cards go in by `doc_id`; occurrences and the
searchable text wait in temporary tables. At the end the card half is written out first, so its
sha256 goes into the search half; then `sources` is filled in its key's order, `occurrences` in key
order, and the full-text index by inserting every document's searchable text in `doc_id` order, as
format 4's `rebuild` read it, merged into one b-tree by `optimize`. `VACUUM` then writes each file in
key order with no free pages. So both files depend on the rows and on the SQLite and zstd libraries,
and on nothing else.

## SQLite 3.40.0's features and no newer

The function's Lambda image runs SQLite 3.40.0 (ADR-0019 (c) 1), so every statement here uses only
what 3.40.0 has: plain tables and a view, a `WITHOUT ROWID` table (in SQLite since 2013), temporary
tables, FTS5 with an external content table, the `porter` tokenizer in front of `unicode61` with
`remove_diacritics 2` (3.27.0), and the `optimize` command. No `STRICT` table, no JSON function, no
`contentless_delete`, no `locale`, no trigram tokenizer. :data:`WRITER_PRAGMAS` and
:data:`CARD_HALF_PRAGMAS` list every pragma the writer sets, and the tests trace every statement it
runs against a list.
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
from pathlib import Path
from typing import Final

from debate_core.application.ports.search_index import IndexedOccurrence, SearchDocument
from debate_core.domain.search_index import (
    SEARCH_INDEX_FORMAT_VERSION,
    SQLITE_FEATURE_CEILING,
    card_half_path,
    encode_compact_formatting_spans,
    encode_font_size_spans,
    read_aloud_text,
)
from debate_core.integrations.local.search_index_object import compress_object, compress_row

__all__ = [
    "APPLICATION_ID",
    "CARD_HALF_APPLICATION_ID",
    "CARD_HALF_PRAGMAS",
    "CARD_HALF_SCHEMA_STATEMENTS",
    "FTS5_TOKENIZER",
    "PROVENANCE_COLUMNS",
    "SCHEMA_STATEMENTS",
    "SEARCHABLE_COLUMNS",
    "TEXT_FUNCTION",
    "WRITER_PRAGMAS",
    "SqliteSearchIndexWriter",
]

APPLICATION_ID: Final = 0x54554253
"""`PRAGMA application_id`: `TUBS` in ASCII, so `file(1)` and a reader can tell this file from others."""

CARD_HALF_APPLICATION_ID: Final = 0x54554243
"""The card half's `PRAGMA application_id`: `TUBC`, which no reader opens as an index."""

SEARCHABLE_COLUMNS: Final = ("tag", "cite", "read_aloud", "text")
"""The FTS5 table's columns, in order: the only text a query is matched against."""

FTS5_TOKENIZER: Final = "porter unicode61 remove_diacritics 2"
"""Case- and accent-folding word tokens, each stemmed: `growing`, `grows` and `grow` are one token.
`porter` is in FTS5 since FTS5 was added, in 2015; `remove_diacritics 2` since 3.27.0. Format 2
(`v1-e39-t13`); format 1 had `unicode61 remove_diacritics 2` alone."""

TEXT_FUNCTION: Final = "search_index_text"
"""The SQL function `search_content` decompresses a document's text with: the reader registers it."""

PROVENANCE_COLUMNS: Final = (
    "side",
    "school",
    "team_code",
    "tournament",
    "round",
    "camp",
    "camp_year",
    "camp_event",
    "camp_file_title",
    "openev_id",
)
"""Who disclosed an occurrence, or which camp file it is in: kept for the first few of a document, and
read as `NULL` for the rest. Stored in `sources`, so read through an occurrence's `provenance`."""

_SHARED_COLUMNS: Final = ("caselist", "snapshot", "last_snapshot", "attributed")
"""What, with the source's digest and disclosure, names one `sources` row: provenance kept or not, every
occurrence of the row has these. The parsed store gives a camp file one row per release, with no
disclosure, so one digest is at several snapshots, and a disclosure's rows may come from other weeks."""

_SOURCE_KEY: Final = ("source_sha256", "disclosure", *_SHARED_COLUMNS)
"""The columns a `sources` row is grouped by: two occurrences share one only when all of these agree."""

WRITER_PRAGMAS: Final = (
    "PRAGMA page_size = 4096",
    "PRAGMA journal_mode = OFF",
    "PRAGMA synchronous = OFF",
    f"PRAGMA application_id = {APPLICATION_ID}",
    f"PRAGMA user_version = {SEARCH_INDEX_FORMAT_VERSION}",
)
"""Every pragma the writer sets on the search half, in order. The page size is SQLite's default, stated
so a library built with another default writes the same file. No journal: a build that stops part-way
leaves a file the build service deletes, never one a reader opens."""

CARD_HALF_PRAGMAS: Final = (
    "PRAGMA page_size = 4096",
    "PRAGMA journal_mode = OFF",
    "PRAGMA synchronous = OFF",
    f"PRAGMA application_id = {CARD_HALF_APPLICATION_ID}",
    f"PRAGMA user_version = {SEARCH_INDEX_FORMAT_VERSION}",
)
"""Every pragma the writer sets on the card half: the search half's, but for the application id."""

_INDEX_INFO: Final = """CREATE TABLE index_info (
  key TEXT PRIMARY KEY NOT NULL,
  value TEXT NOT NULL
)"""

SCHEMA_STATEMENTS: Final = (
    _INDEX_INFO,
    """CREATE TABLE documents (
  doc_id INTEGER PRIMARY KEY,
  caselist TEXT NOT NULL,
  cluster_id TEXT NOT NULL,
  event TEXT NOT NULL,
  camp TEXT,
  tag TEXT,
  short_cite TEXT,
  text BLOB NOT NULL,
  sides TEXT NOT NULL,
  first_seen TEXT,
  file_count INTEGER NOT NULL,
  team_count INTEGER NOT NULL,
  occurrence_count INTEGER NOT NULL,
  UNIQUE (caselist, cluster_id)
)""",
    """CREATE TABLE sources (
  source_id INTEGER PRIMARY KEY,
  source_sha256 TEXT NOT NULL,
  disclosure TEXT,
  caselist TEXT NOT NULL,
  snapshot TEXT NOT NULL,
  last_snapshot TEXT NOT NULL,
  attributed INTEGER NOT NULL,
  side TEXT,
  school TEXT,
  team_code TEXT,
  tournament TEXT,
  round TEXT,
  camp TEXT,
  camp_year INTEGER,
  camp_event TEXT,
  camp_file_title TEXT,
  openev_id INTEGER
)""",
    """CREATE TABLE occurrences (
  doc_id INTEGER NOT NULL REFERENCES documents (doc_id),
  ordinal INTEGER NOT NULL,
  source_id INTEGER NOT NULL REFERENCES sources (source_id),
  first_element_index INTEGER NOT NULL,
  last_element_index INTEGER NOT NULL,
  completeness TEXT NOT NULL,
  provenance INTEGER NOT NULL,
  PRIMARY KEY (doc_id, ordinal)
) WITHOUT ROWID""",
    "CREATE VIEW search_content AS SELECT doc_id, tag, NULL AS cite, NULL AS read_aloud, "
    f"{TEXT_FUNCTION}(text) AS text FROM documents",
    "CREATE VIRTUAL TABLE search USING fts5("
    + ", ".join(SEARCHABLE_COLUMNS)
    + f", content='search_content', content_rowid='doc_id', tokenize='{FTS5_TOKENIZER}')",
)
"""The search half's schema, as written. `docs/data/search-index.md` describes it column by column."""

CARD_HALF_SCHEMA_STATEMENTS: Final = (
    _INDEX_INFO,
    """CREATE TABLE card_documents (
  doc_id INTEGER PRIMARY KEY,
  cite TEXT NOT NULL,
  completeness TEXT NOT NULL,
  formatting_spans BLOB NOT NULL,
  font_size_spans TEXT NOT NULL,
  last_seen TEXT
)""",
)
"""The card half's schema, as written."""

_OCCURRENCE_FIELDS: Final = (
    "doc_id",
    "ordinal",
    "source_sha256",
    "disclosure",
    "first_element_index",
    "last_element_index",
    "completeness",
    "provenance",
    *_SHARED_COLUMNS,
    *PROVENANCE_COLUMNS,
)

_STAGING_STATEMENTS: Final = (
    "CREATE TEMP TABLE pending_search (doc_id INTEGER PRIMARY KEY, tag, cite, read_aloud, text)",
    "CREATE TEMP TABLE pending_occurrences ("
    + ", ".join(_OCCURRENCE_FIELDS)
    + ", PRIMARY KEY (doc_id, ordinal)) WITHOUT ROWID",
)
"""Where the searchable text and the occurrences wait until every document is in."""

_INSERT_DOCUMENT: Final = (
    "INSERT INTO documents (doc_id, caselist, cluster_id, event, camp, tag, short_cite, text, sides, "
    "first_seen, file_count, team_count, occurrence_count) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)"
)

_INSERT_PENDING_SEARCH: Final = (
    "INSERT INTO temp.pending_search (doc_id, tag, cite, read_aloud, text) VALUES (?, ?, ?, ?, ?)"
)

_INSERT_PENDING_OCCURRENCE: Final = (
    "INSERT INTO temp.pending_occurrences ("
    + ", ".join(_OCCURRENCE_FIELDS)
    + ") VALUES ("
    + ", ".join("?" for _ in _OCCURRENCE_FIELDS)
    + ")"
)

_INSERT_CARD: Final = (
    "INSERT INTO card_documents (doc_id, cite, completeness, formatting_spans, font_size_spans, last_seen) "
    "VALUES (?, ?, ?, ?, ?, ?)"
)

_SOURCES_THAT_DISAGREE: Final = tuple(
    (
        column,
        "SELECT count(*) FROM (SELECT 1 FROM temp.pending_occurrences GROUP BY "
        + ", ".join(_SOURCE_KEY)
        + f" HAVING count(DISTINCT CASE WHEN provenance THEN quote({column}) END) > 1)",
    )
    for column in PROVENANCE_COLUMNS
)
"""For each provenance column, how many `sources` rows' occurrences that keep their provenance disagree
on what the one row would hold for them all. The key's columns cannot disagree: they make the row."""

_PROVENANCE_PAST_THE_LIMIT: Final = (
    "SELECT count(*) FROM temp.pending_occurrences WHERE NOT provenance AND ("
    + " OR ".join(f"{column} IS NOT NULL" for column in PROVENANCE_COLUMNS)
    + ")"
)
"""How many occurrences past the provenance limit carry provenance anyway, which the index would drop."""

_FINISH: Final = (
    "INSERT INTO sources ("
    + ", ".join((*_SOURCE_KEY, *PROVENANCE_COLUMNS))
    + ") SELECT "
    + ", ".join(
        (*_SOURCE_KEY, *(f"max(CASE WHEN provenance THEN {column} END)" for column in PROVENANCE_COLUMNS))
    )
    + " FROM temp.pending_occurrences GROUP BY "
    + ", ".join(_SOURCE_KEY)
    + " ORDER BY "
    + ", ".join(_SOURCE_KEY),
    "CREATE INDEX sources_by_digest ON sources (" + ", ".join(_SOURCE_KEY) + ")",
    "INSERT INTO occurrences (doc_id, ordinal, source_id, first_element_index, last_element_index, "
    "completeness, provenance) SELECT o.doc_id, o.ordinal, s.source_id, o.first_element_index, "
    "o.last_element_index, o.completeness, o.provenance FROM temp.pending_occurrences AS o "
    "JOIN sources AS s ON "
    + " AND ".join(f"s.{column} IS o.{column}" for column in _SOURCE_KEY)
    + " ORDER BY o.doc_id, o.ordinal",
    "DROP INDEX sources_by_digest",
    "INSERT INTO search (rowid, "
    + ", ".join(SEARCHABLE_COLUMNS)
    + ") SELECT doc_id, "
    + ", ".join(SEARCHABLE_COLUMNS)
    + " FROM temp.pending_search ORDER BY doc_id",
    "INSERT INTO search (search) VALUES ('optimize')",
    "DROP TABLE temp.pending_search",
    "DROP TABLE temp.pending_occurrences",
)
"""The search half's last steps, after the checks: sources, occurrences, then the full-text index."""


def _occurrence_row(doc_id: int, one: IndexedOccurrence) -> tuple[object, ...]:
    return (
        doc_id,
        one.ordinal,
        one.source_sha256,
        one.disclosure,
        one.first_element_index,
        one.last_element_index,
        one.completeness,
        int(one.provenance),
        one.caselist,
        one.snapshot,
        one.last_snapshot,
        int(one.attributed),
        one.side,
        one.school,
        one.team_code,
        one.tournament,
        one.round,
        one.camp,
        one.camp_year,
        one.camp_event,
        one.camp_file_title,
        one.openev_id,
    )


def _sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _open(path: Path, pragmas: tuple[str, ...], schema: tuple[str, ...]) -> sqlite3.Connection:
    connection = sqlite3.connect(path, isolation_level=None)
    for statement in (*pragmas, "BEGIN", *schema):
        connection.execute(statement)
    connection.executemany(
        "INSERT INTO index_info (key, value) VALUES (?, ?)",
        (
            ("format_version", str(SEARCH_INDEX_FORMAT_VERSION)),
            ("sqlite_feature_ceiling", SQLITE_FEATURE_CEILING),
        ),
    )
    return connection


class _SqliteSink:
    """One index being written, both halves: rows in any order, the shared tables and the full-text
    index built at the end."""

    def __init__(self, destination: Path) -> None:
        cards = card_half_path(destination)
        for path in (destination, cards):
            if path.exists():
                raise FileExistsError(f"an index is already at {path.name}")
        self._cards_path = cards
        self._search = _open(destination, WRITER_PRAGMAS, SCHEMA_STATEMENTS)
        self._cards = _open(cards, CARD_HALF_PRAGMAS, CARD_HALF_SCHEMA_STATEMENTS)
        for statement in _STAGING_STATEMENTS:
            self._search.execute(statement)

    def add(self, document: SearchDocument) -> None:
        if document.read_aloud != read_aloud_text(document.text, document.formatting_spans):
            raise ValueError(
                f"document {document.doc_id}'s read-aloud text is not the one its text and spans give, "
                "which a card page recomputes"
            )
        self._search.execute(
            _INSERT_DOCUMENT,
            (
                document.doc_id,
                document.caselist,
                document.cluster_id,
                document.event,
                document.camp,
                document.tag,
                document.short_cite,
                compress_row(document.text),
                json.dumps(list(document.sides), separators=(",", ":")),
                document.first_seen,
                document.file_count,
                document.team_count,
                len(document.occurrences),
            ),
        )
        self._search.execute(
            _INSERT_PENDING_SEARCH,
            (document.doc_id, document.tag, document.cite, document.read_aloud, document.text),
        )
        self._search.executemany(
            _INSERT_PENDING_OCCURRENCE,
            (_occurrence_row(document.doc_id, one) for one in document.occurrences),
        )
        self._cards.execute(
            _INSERT_CARD,
            (
                document.doc_id,
                document.cite,
                document.completeness,
                compress_row(encode_compact_formatting_spans(document.formatting_spans)),
                encode_font_size_spans(document.font_size_spans),
                document.last_seen,
            ),
        )

    def finish(self) -> None:
        try:
            for statement in ("COMMIT", "VACUUM"):
                self._cards.execute(statement)
            self._cards.close()
            self._search.execute(
                "INSERT INTO index_info (key, value) VALUES (?, ?)",
                ("card_sqlite_sha256", _sha256_of(self._cards_path)),
            )
            disagreeing = [
                column
                for column, statement in _SOURCES_THAT_DISAGREE
                if self._search.execute(statement).fetchone()[0]
            ]
            if disagreeing:
                raise ValueError(
                    "occurrences of one source, disclosure and snapshot disagree on what its one row in "
                    f"`sources` holds: {', '.join(disagreeing)}"
                )
            if self._search.execute(_PROVENANCE_PAST_THE_LIMIT).fetchone()[0]:
                raise ValueError(
                    "an occurrence past the provenance limit carries provenance, "
                    "which its source row would not give back"
                )
            for statement in (*_FINISH, "COMMIT", "VACUUM"):
                self._search.execute(statement)
        finally:
            self.abandon()

    def abandon(self) -> None:
        self._cards.close()
        self._search.close()


class SqliteSearchIndexWriter:
    """Writes the index with the `sqlite3` module this Python was built with."""

    @property
    def sqlite_version(self) -> str:
        return sqlite3.sqlite_version

    def create(self, destination: Path) -> _SqliteSink:
        return _SqliteSink(destination)

    def compress(self, source: Path, destination: Path) -> None:
        compress_object(source, destination)

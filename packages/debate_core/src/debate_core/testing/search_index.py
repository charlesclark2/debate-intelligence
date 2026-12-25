"""A published search index in memory, for tests of the pilot's index holder and pages (`v1-e39-t06`).

:func:`published_index` turns the bytes of an index file a test built (with `v1-e39-t02`'s writer)
into what `tub index publish` would put in the bucket: the compressed object, the manifest and the
pointer, each with the digests the real ones carry. :class:`InMemorySearchIndexSource` serves them
the way the bucket does, entity tags and `304`s included, and records every read, so a test can see
that an unchanged pointer cost no body and that nothing but the three keys was asked for. It also
serves the suppression list beside them, the fourth key the function reads (`v1-e39-t07`), from
:meth:`InMemorySearchIndexSource.write_suppression_list`.

:func:`format_one_index`, :func:`format_two_index` and :func:`format_three_index` turn an index the
running writer wrote into the file the writer wrote before `v1-e39-t13`, `v1-e39-t16` or `v1-e39-t33`,
so a test can show what the function does while it serves one. Published as format 3 or earlier, the
object is gzip, and since format 4 it is zstd, as each format's publish wrote it.

:func:`open_as_one_file` opens a format 5 pair (`v1-e39-t35`) for a test that asks what the index holds
rather than how it lays it out: temporary views named `documents` and `occurrences` give format 4's
columns, each value decoded from where format 5 keeps it.

Every value here is synthetic: invented caselist slugs, versions and counts.
"""

from __future__ import annotations

import gzip
import hashlib
import json
import sqlite3
from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Final

from backports import zstd

from debate_core.application.caselist.suppression import SUPPRESSION_LIST_KEY
from debate_core.application.errors import NotFound, StoreError
from debate_core.application.ports.search_index import SearchDocument
from debate_core.application.ports.search_index_source import SUPPRESSION_LIST_MAX_BYTES, PointerRead
from debate_core.application.ports.suppression import SuppressionEntry
from debate_core.domain.search_index import (
    CARD_HALF_FORMAT_VERSION,
    INDEX_ID_LENGTH,
    SEARCH_INDEX_CARDS_SQLITE_NAME,
    SEARCH_INDEX_CARDS_ZSTD_NAME,
    SEARCH_INDEX_FORMAT_VERSION,
    SEARCH_INDEX_MANIFEST_NAME,
    SEARCH_INDEX_POINTER_KEY,
    SEARCH_INDEX_SQLITE_NAME,
    SQLITE_FEATURE_CEILING,
    ZSTD_OBJECT_FORMAT_VERSION,
    IndexCounts,
    IndexFile,
    SearchIndexManifest,
    SearchIndexPointer,
    StoreState,
    SuppressionListState,
    card_half_path,
    decode_compact_formatting_spans,
    encode_font_size_spans,
    encode_formatting_spans,
    index_object_key,
    index_object_name,
    read_aloud_text,
)

__all__ = [
    "FORMAT_ONE_TOKENIZER",
    "InMemorySearchIndexSource",
    "PublishedIndex",
    "format_four_index",
    "format_four_of_pair",
    "format_one_index",
    "format_three_index",
    "format_two_index",
    "open_as_one_file",
    "published_index",
    "published_pair",
]

FORMAT_ONE_TOKENIZER: Final = "unicode61 remove_diacritics 2"
"""Format 1's full-text tokenizer: format 2's without the `porter` stemmer in front."""

_APPLICATION_ID: Final = 0x54554253
"""`TUBS`, the index's application id: the writer's own constant, which this package may not import."""

_ZERO_DIGEST: Final = "0" * 64
_CHUNK: Final = 4096
_OBJECT_OPTIONS: Final[Mapping[int, int]] = {
    zstd.CompressionParameter.compression_level: 9,
    zstd.CompressionParameter.checksum_flag: 1,
}


@dataclass(frozen=True, slots=True)
class PublishedIndex:
    """One index as the bucket holds it: its manifest and objects by key, the card half's since format 5."""

    index_id: str
    pointer: bytes
    objects: Mapping[str, bytes] = field(repr=False)

    @property
    def manifest(self) -> SearchIndexManifest:
        return SearchIndexManifest.model_validate_json(self.objects[self.manifest_key])

    @property
    def manifest_key(self) -> str:
        return index_object_key(self.index_id, SEARCH_INDEX_MANIFEST_NAME)

    @property
    def object_key(self) -> str:
        """The search half's object: the index's only object before format 5."""
        return next(key for key in self.objects if key not in (self.manifest_key, self.card_object_key))

    @property
    def card_object_key(self) -> str:
        """Where the card half's object is, or would be: an index before format 5 has none."""
        return index_object_key(self.index_id, SEARCH_INDEX_CARDS_ZSTD_NAME)

    @property
    def cards(self) -> bytes:
        """The card half's SQLite file."""
        return zstd.decompress(self.objects[self.card_object_key])

    @property
    def sqlite(self) -> bytes:
        """The SQLite file the object holds, decompressed by neither the holder nor its adapter."""
        compressed = self.objects[self.object_key]
        return (
            zstd.decompress(compressed) if self.object_key.endswith(".zst") else gzip.decompress(compressed)
        )

    def with_object(self, compressed: bytes) -> PublishedIndex:
        """This index with another object in place of its own, the pointer and manifest unchanged."""
        return replace(self, objects={**self.objects, self.object_key: compressed})

    def with_card_object(self, compressed: bytes) -> PublishedIndex:
        """This index with another card half object, the pointer and manifest unchanged."""
        return replace(self, objects={**self.objects, self.card_object_key: compressed})

    def with_pointer(self, pointer: bytes) -> PublishedIndex:
        return replace(self, pointer=pointer)


def published_pair(
    search_half: Path,
    *,
    documents_by_store: Mapping[str, int],
    parser_version: str = "2026.10.18-docx-5",
) -> PublishedIndex:
    """The format 5 pair the running writer wrote at `search_half`, its card half beside it, published
    as :func:`published_index` publishes one."""
    return published_index(
        search_half.read_bytes(),
        cards=card_half_path(search_half).read_bytes(),
        documents_by_store=documents_by_store,
        parser_version=parser_version,
    )


def published_index(
    sqlite: bytes,
    *,
    cards: bytes | None = None,
    documents_by_store: Mapping[str, int],
    format_version: int = SEARCH_INDEX_FORMAT_VERSION,
    manifest_format_version: int | None = None,
    parser_version: str = "2026.10.18-docx-5",
) -> PublishedIndex:
    """`sqlite`, compressed and described as `tub index publish` describes an index it uploads.

    `format_version` is written into the pointer and `manifest_format_version` (the same, unless
    given) into the manifest, so a test can publish an index of a format this build does not read.
    `parser_version` is the manifest's: a download test publishes the running parser's
    (`v1-e39-t08`). `cards` is the card half's file, which a pointer or manifest of format 5 or later
    names, and an earlier one does not (`v1-e39-t35`).
    """
    described_halves = (manifest_format_version or format_version) >= CARD_HALF_FORMAT_VERSION
    if (cards is None) == (described_halves or format_version >= CARD_HALF_FORMAT_VERSION):
        raise ValueError("an index has a card half from format 5, and none before")
    sqlite_sha256 = hashlib.sha256(sqlite).hexdigest()
    index_id = sqlite_sha256[:INDEX_ID_LENGTH]
    described = manifest_format_version if manifest_format_version is not None else format_version
    compressed = (
        zstd.compress(sqlite, options=_OBJECT_OPTIONS)
        if format_version >= ZSTD_OBJECT_FORMAT_VERSION
        else gzip.compress(sqlite, compresslevel=6, mtime=0)
    )
    recorded = IndexFile(
        name=index_object_name(described),
        bytes=len(compressed),
        sha256=hashlib.sha256(compressed).hexdigest(),
    )
    zstd_described = described >= ZSTD_OBJECT_FORMAT_VERSION
    stores = tuple(
        StoreState(
            caselist=caselist,
            version_directory=parser_version,
            latest_snapshot="2026-policy" if caselist == "openev" else "2026-10-13",
            occurrence_rows=count,
            occurrences_sha256=_ZERO_DIGEST,
        )
        for caselist, count in sorted(documents_by_store.items())
    )
    documents = sum(documents_by_store.values())
    card_file = card_object = None
    card_compressed = b""
    if cards is not None:
        card_compressed = zstd.compress(cards, options=_OBJECT_OPTIONS)
        card_file = IndexFile(
            name=SEARCH_INDEX_CARDS_SQLITE_NAME, bytes=len(cards), sha256=hashlib.sha256(cards).hexdigest()
        )
        card_object = IndexFile(
            name=SEARCH_INDEX_CARDS_ZSTD_NAME,
            bytes=len(card_compressed),
            sha256=hashlib.sha256(card_compressed).hexdigest(),
        )
    manifest = SearchIndexManifest(
        format_version=described,
        index_id=index_id,
        parser_version=parser_version,
        fingerprint_version="card-fingerprint-v4",
        sqlite_version="3.50.4",
        sqlite_feature_ceiling=SQLITE_FEATURE_CEILING,
        gzip_level=None if zstd_described else 6,
        zstd_level=9 if zstd_described else None,
        provenance_limit=5,
        stores=stores,
        snapshot="2026-10-13",
        suppression=SuppressionListState(entries=0, path_holds=0, sha256=_ZERO_DIGEST),
        counts=IndexCounts(
            documents=documents,
            documents_by_store=dict(documents_by_store),
            occurrences=documents,
            provenance_rows=documents,
            occurrence_rows_read=documents,
            suppressed_occurrences=0,
            clusters_left_out=0,
            unattributed_representatives=0,
        ),
        sqlite_file=IndexFile(name=SEARCH_INDEX_SQLITE_NAME, bytes=len(sqlite), sha256=sqlite_sha256),
        gzip_object=None if zstd_described else recorded,
        zstd_object=recorded if zstd_described else None,
        card_file=card_file if described_halves else None,
        card_object=card_object if described_halves else None,
    )
    manifest_bytes = manifest.to_json_bytes()
    pointed_halves = format_version >= CARD_HALF_FORMAT_VERSION
    object_key = index_object_key(index_id, index_object_name(format_version))
    pointer = SearchIndexPointer(
        format_version=format_version,
        index_id=index_id,
        manifest_key=index_object_key(index_id, SEARCH_INDEX_MANIFEST_NAME),
        manifest_sha256=hashlib.sha256(manifest_bytes).hexdigest(),
        object_key=object_key,
        object_sha256=recorded.sha256,
        sqlite_sha256=sqlite_sha256,
        card_object_key=index_object_key(index_id, SEARCH_INDEX_CARDS_ZSTD_NAME) if pointed_halves else None,
        card_object_sha256=card_object.sha256 if card_object and pointed_halves else None,
        card_sqlite_sha256=card_file.sha256 if card_file and pointed_halves else None,
    )
    objects = {index_object_key(index_id, SEARCH_INDEX_MANIFEST_NAME): manifest_bytes, object_key: compressed}
    if card_object is not None:
        objects[index_object_key(index_id, SEARCH_INDEX_CARDS_ZSTD_NAME)] = card_compressed
    return PublishedIndex(index_id=index_id, pointer=pointer.to_json_bytes(), objects=objects)


_FORMAT_FOUR_SCHEMA: Final = (
    """CREATE TABLE index_info (
  key TEXT PRIMARY KEY NOT NULL,
  value TEXT NOT NULL
)""",
    """CREATE TABLE documents (
  doc_id INTEGER PRIMARY KEY,
  caselist TEXT NOT NULL,
  cluster_id TEXT NOT NULL,
  event TEXT NOT NULL,
  camp TEXT,
  tag TEXT,
  cite TEXT NOT NULL,
  short_cite TEXT,
  read_aloud TEXT NOT NULL,
  text TEXT NOT NULL,
  completeness TEXT NOT NULL,
  formatting_spans TEXT NOT NULL,
  font_size_spans TEXT NOT NULL,
  sides TEXT NOT NULL,
  first_seen TEXT,
  last_seen TEXT,
  file_count INTEGER NOT NULL,
  team_count INTEGER NOT NULL,
  occurrence_count INTEGER NOT NULL,
  UNIQUE (caselist, cluster_id)
)""",
    """CREATE TABLE occurrences (
  doc_id INTEGER NOT NULL REFERENCES documents (doc_id),
  ordinal INTEGER NOT NULL,
  caselist TEXT NOT NULL,
  source_sha256 TEXT NOT NULL,
  disclosure TEXT,
  first_element_index INTEGER NOT NULL,
  last_element_index INTEGER NOT NULL,
  snapshot TEXT NOT NULL,
  last_snapshot TEXT NOT NULL,
  completeness TEXT NOT NULL,
  attributed INTEGER NOT NULL,
  provenance INTEGER NOT NULL,
  side TEXT,
  school TEXT,
  team_code TEXT,
  tournament TEXT,
  round TEXT,
  camp TEXT,
  camp_year INTEGER,
  camp_event TEXT,
  camp_file_title TEXT,
  openev_id INTEGER,
  PRIMARY KEY (doc_id, ordinal)
) WITHOUT ROWID""",
    "CREATE INDEX occurrences_by_source ON occurrences (source_sha256)",
    "CREATE VIRTUAL TABLE search USING fts5(tag, cite, read_aloud, text, content='documents', "
    "content_rowid='doc_id', tokenize='porter unicode61 remove_diacritics 2')",
)
"""The format 4 writer's schema (`v1-e39-t33`), as it wrote it: one file, every column in it."""


def format_four_index(documents: Iterable[SearchDocument]) -> bytes:
    """The format 4 file of `documents`, written as the writer of `v1-e39-t33` wrote it.

    The writer writes format 5 since `v1-e39-t35`; this is the file the function read before it, and what
    formats 1 to 3 are made from here. Format 4 is format 3's SQLite file under another number.
    """
    held = tuple(documents)
    return _format_four_file(
        (
            (
                one.doc_id,
                one.caselist,
                one.cluster_id,
                one.event,
                one.camp,
                one.tag,
                one.cite,
                one.short_cite,
                one.read_aloud,
                one.text,
                one.completeness,
                encode_formatting_spans(one.formatting_spans),
                encode_font_size_spans(one.font_size_spans),
                json.dumps(list(one.sides), separators=(",", ":")),
                one.first_seen,
                one.last_seen,
                one.file_count,
                one.team_count,
                len(one.occurrences),
            )
            for one in held
        ),
        (
            (
                one.doc_id,
                row.ordinal,
                row.caselist,
                row.source_sha256,
                row.disclosure,
                row.first_element_index,
                row.last_element_index,
                row.snapshot,
                row.last_snapshot,
                row.completeness,
                int(row.attributed),
                int(row.provenance),
                row.side,
                row.school,
                row.team_code,
                row.tournament,
                row.round,
                row.camp,
                row.camp_year,
                row.camp_event,
                row.camp_file_title,
                row.openev_id,
            )
            for one in held
            for row in one.occurrences
        ),
    )


def format_four_of_pair(search_half: Path) -> bytes:
    """The format 4 file holding what the format 5 pair at `search_half` holds: for a test that plants
    an index as an older build published it, from an index the running writer wrote."""
    connection = open_as_one_file(search_half)
    try:
        return _format_four_file(
            connection.execute("SELECT * FROM documents ORDER BY doc_id").fetchall(),
            connection.execute("SELECT * FROM occurrences ORDER BY doc_id, ordinal").fetchall(),
        )
    finally:
        connection.close()


def _format_four_file(
    document_rows: Iterable[tuple[object, ...]], occurrence_rows: Iterable[tuple[object, ...]]
) -> bytes:
    """Format 4's file of its two tables' rows, each in its table's column order."""
    connection = sqlite3.connect(":memory:", isolation_level=None)
    try:
        for statement in (
            "PRAGMA page_size = 4096",
            "PRAGMA journal_mode = OFF",
            f"PRAGMA application_id = {_APPLICATION_ID}",
            f"PRAGMA user_version = {ZSTD_OBJECT_FORMAT_VERSION}",
            "BEGIN",
            *_FORMAT_FOUR_SCHEMA,
        ):
            connection.execute(statement)
        connection.executemany(
            "INSERT INTO index_info (key, value) VALUES (?, ?)",
            (
                ("format_version", str(ZSTD_OBJECT_FORMAT_VERSION)),
                ("sqlite_feature_ceiling", SQLITE_FEATURE_CEILING),
            ),
        )
        connection.executemany("INSERT INTO documents VALUES (" + ", ".join("?" * 19) + ")", document_rows)
        connection.executemany(
            "INSERT INTO occurrences VALUES (" + ", ".join("?" * 22) + ")", occurrence_rows
        )
        for statement in (
            "INSERT INTO search (search) VALUES ('rebuild')",
            "INSERT INTO search (search) VALUES ('optimize')",
            "COMMIT",
            "VACUUM",
        ):
            connection.execute(statement)
        return connection.serialize()
    finally:
        connection.close()


_SOURCE_COLUMNS: Final = ("caselist", "source_sha256", "disclosure")
_SHARED_SOURCE_COLUMNS: Final = ("snapshot", "last_snapshot")
_MASKED_SOURCE_COLUMNS: Final = (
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

_ONE_FILE_VIEWS: Final = (
    "CREATE TEMP VIEW documents AS SELECT d.doc_id, d.caselist, d.cluster_id, d.event, d.camp, d.tag, "
    "c.cite, d.short_cite, one_file_read_aloud(d.text, c.formatting_spans) AS read_aloud, "
    "one_file_text(d.text) AS text, c.completeness, one_file_spans(c.formatting_spans) AS formatting_spans, "
    "c.font_size_spans, d.sides, d.first_seen, c.last_seen, d.file_count, d.team_count, d.occurrence_count "
    "FROM main.documents AS d JOIN cards.card_documents AS c ON c.doc_id = d.doc_id",
    "CREATE TEMP VIEW occurrences AS SELECT r.doc_id, r.ordinal, "
    + ", ".join(f"o.{column}" for column in _SOURCE_COLUMNS)
    + ", r.first_element_index, r.last_element_index, "
    + ", ".join(f"o.{column}" for column in _SHARED_SOURCE_COLUMNS)
    + ", r.completeness, o.attributed, r.provenance, "
    + ", ".join(
        f"CASE WHEN r.provenance THEN o.{column} END AS {column}" for column in _MASKED_SOURCE_COLUMNS
    )
    + " FROM main.occurrences AS r JOIN main.sources AS o ON o.source_id = r.source_id",
)
"""Format 4's two tables as views over a format 5 pair, columns in format 4's order."""


def _row_text(stored: bytes) -> str:
    return zstd.decompress(stored).decode()


def _row_spans(stored: bytes) -> str:
    """Format 5's compact spans as format 4's JSON."""
    return encode_formatting_spans(decode_compact_formatting_spans(_row_text(stored)))


def _row_read_aloud(text: bytes, spans: bytes) -> str:
    """The read-aloud text format 5 leaves out, made from its text and spans as the function makes it."""
    return read_aloud_text(_row_text(text), decode_compact_formatting_spans(_row_text(spans)))


def open_as_one_file(search_half: Path) -> sqlite3.Connection:
    """A read-only connection to the format 5 pair at `search_half`, its card half beside it, where
    `documents` and `occurrences` read as format 4's tables did. `search`, `index_info` and every other
    table are the search half's own; the card half is attached as `cards`.

    The views decode what format 5 compresses or leaves out: each document's text, its spans in
    format 4's JSON, and its read-aloud text, made from those as the function makes it."""
    connection = sqlite3.connect(f"{search_half.as_uri()}?mode=ro", uri=True)
    try:
        connection.execute("ATTACH DATABASE ? AS cards", (f"{card_half_path(search_half).as_uri()}?mode=ro",))
        connection.create_function("one_file_text", 1, _row_text, deterministic=True)
        connection.create_function("one_file_spans", 1, _row_spans, deterministic=True)
        connection.create_function("one_file_read_aloud", 2, _row_read_aloud, deterministic=True)
        for statement in _ONE_FILE_VIEWS:
            connection.execute(statement)
    except BaseException:
        connection.close()
        raise
    return connection


def format_three_index(sqlite: bytes) -> bytes:
    """The format 3 file of the same rows as `sqlite`: only its version differs (`v1-e39-t33`)."""
    connection = sqlite3.connect(":memory:", isolation_level=None)
    try:
        connection.deserialize(sqlite)
        for statement in (
            "BEGIN",
            "UPDATE index_info SET value = '3' WHERE key = 'format_version'",
            "PRAGMA user_version = 3",
            "COMMIT",
            "VACUUM",
        ):
            connection.execute(statement)
        return connection.serialize()
    finally:
        connection.close()


def format_two_index(sqlite: bytes) -> bytes:
    """The format 2 file of the same rows as `sqlite`: no `openev_id` column, its version 2.

    In memory, from bytes to bytes. The writer of `v1-e39-t13` to `v1-e39-t15` wrote the same
    `documents`, `search` table and `occurrences` but for that column (`v1-e39-t16`).
    """
    connection = sqlite3.connect(":memory:", isolation_level=None)
    try:
        connection.deserialize(sqlite)
        for statement in (
            "BEGIN",
            "ALTER TABLE occurrences DROP COLUMN openev_id",
            "UPDATE index_info SET value = '2' WHERE key = 'format_version'",
            "PRAGMA user_version = 2",
            "COMMIT",
            "VACUUM",
        ):
            connection.execute(statement)
        return connection.serialize()
    finally:
        connection.close()


def format_one_index(sqlite: bytes) -> bytes:
    """The format 1 file of the same rows as `sqlite`: its full-text table unstemmed, its version 1.

    In memory, from bytes to bytes. The writer of `v1-e39-t02` to `v1-e39-t12` wrote format 2's
    `documents` and `occurrences`, so it is :func:`format_two_index` with only the `search` table,
    `index_info` and `user_version` changed.
    """
    connection = sqlite3.connect(":memory:", isolation_level=None)
    try:
        connection.deserialize(format_two_index(sqlite))
        for statement in (
            "BEGIN",
            "DROP TABLE search",
            "CREATE VIRTUAL TABLE search USING fts5(tag, cite, read_aloud, text, content='documents', "
            f"content_rowid='doc_id', tokenize='{FORMAT_ONE_TOKENIZER}')",
            "INSERT INTO search (search) VALUES ('rebuild')",
            "INSERT INTO search (search) VALUES ('optimize')",
            "UPDATE index_info SET value = '1' WHERE key = 'format_version'",
            "PRAGMA user_version = 1",
            "COMMIT",
            "VACUUM",
        ):
            connection.execute(statement)
        return connection.serialize()
    finally:
        connection.close()


class InMemorySearchIndexSource:
    """The bucket's `reports/tub/search/` as the function's role reads it, in memory.

    :meth:`publish` writes an index's objects and then its pointer, as `tub index publish` does.
    Each pointer write gets a new entity tag. `reads` lists every key read, in order, and
    `not_modified` counts the pointer reads answered `304`; `suppression_not_modified` counts the
    suppression list's. A list never written has no lines; `suppression_list_failure`, when set, is
    raised by every read of it, as an unreachable bucket would.
    """

    def __init__(self) -> None:
        self.objects: dict[str, bytes] = {}
        self.etag: str | None = None
        self.reads: list[str] = []
        self.not_modified = 0
        self.suppression_etag: str | None = None
        self.suppression_not_modified = 0
        self.suppression_list_failure: StoreError | None = None
        self._writes = 0
        self._suppression_writes = 0

    def publish(self, index: PublishedIndex) -> None:
        self.objects.update(index.objects)
        self.write_pointer(index.pointer)

    def write_pointer(self, pointer: bytes) -> None:
        self._writes += 1
        self.objects[SEARCH_INDEX_POINTER_KEY] = pointer
        self.etag = f'"pointer-{self._writes}"'

    def read_pointer(self, *, if_none_match: str | None) -> PointerRead:
        self.reads.append(SEARCH_INDEX_POINTER_KEY)
        if SEARCH_INDEX_POINTER_KEY not in self.objects:
            raise NotFound("search index object", SEARCH_INDEX_POINTER_KEY)
        if if_none_match is not None and if_none_match == self.etag:
            self.not_modified += 1
            return PointerRead(body=None, etag=if_none_match)
        return PointerRead(body=self.objects[SEARCH_INDEX_POINTER_KEY], etag=self.etag)

    def write_suppression_list(self, body: bytes) -> None:
        """Replace the list's bytes, with a new entity tag."""
        self._suppression_writes += 1
        self.objects[SUPPRESSION_LIST_KEY] = body
        self.suppression_etag = f'"suppression-{self._suppression_writes}"'

    def append_suppression(self, *entries: SuppressionEntry) -> None:
        """Append entries as `caselist remove` does: one canonical line each, newline-terminated."""
        lines = "".join(entry.to_line() + "\n" for entry in entries).encode()
        self.write_suppression_list(self.objects.get(SUPPRESSION_LIST_KEY, b"") + lines)

    def read_suppression_list(self, *, if_none_match: str | None) -> PointerRead:
        self.reads.append(SUPPRESSION_LIST_KEY)
        if self.suppression_list_failure is not None:
            raise self.suppression_list_failure
        if SUPPRESSION_LIST_KEY not in self.objects:
            return PointerRead(body=b"", etag=None)
        if if_none_match is not None and if_none_match == self.suppression_etag:
            self.suppression_not_modified += 1
            return PointerRead(body=None, etag=if_none_match)
        body = self.objects[SUPPRESSION_LIST_KEY]
        if len(body) > SUPPRESSION_LIST_MAX_BYTES:
            raise ValueError(f"the object is longer than {SUPPRESSION_LIST_MAX_BYTES} bytes")
        return PointerRead(body=body, etag=self.suppression_etag)

    def read_object(self, key: str, *, max_bytes: int) -> bytes:
        data = self._get(key)
        if len(data) > max_bytes:
            raise ValueError(f"the object is longer than {max_bytes} bytes")
        return data

    def stream_object(self, key: str) -> Iterator[bytes]:
        data = self._get(key)
        for start in range(0, len(data), _CHUNK):
            yield data[start : start + _CHUNK]

    def _get(self, key: str) -> bytes:
        self.reads.append(key)
        if key not in self.objects:
            raise NotFound("search index object", key)
        return self.objects[key]

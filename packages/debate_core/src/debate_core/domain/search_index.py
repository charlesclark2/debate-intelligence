"""The student search pilot's index: what one build is, as its manifest and its pointer say (`v1-e39-t02`).

`debate-research tub index build` turns the operator's parsed store into one SQLite file with FTS5,
one document per card cluster, and this module's :class:`SearchIndexManifest` beside it.
`tub index publish` uploads the file compressed and the manifest under
`reports/tub/search/<index id>/` and writes :class:`SearchIndexPointer` to
`reports/tub/search/current.json` last, so the pilot's function (ADR-0019 (c)) never meets half an
index.

## The same store gives the same bytes

Nothing here records a time, a host or a path. The manifest holds what the index was built from
(each store's version directory and a digest of its occurrence rows, the suppression list's digest),
the versions of everything that shaped it, its counts, and the sha256 of the SQLite file and of the
compressed object. Built twice from one store, by one SQLite and one zstd library, every byte is the
same, and so is the index id, which is the start of the SQLite file's digest.

## What a reader may rely on

:data:`SEARCH_INDEX_FORMAT_VERSION` names the SQLite schema the writer creates and the compression
its object is published in (`docs/data/search-index.md`). A reader refuses an index whose format
version is not one of :data:`READABLE_SEARCH_INDEX_FORMAT_VERSIONS`, and the publisher refuses one
whose parser, fingerprint or format version is not the running build's.
The index uses no SQLite or FTS5 feature newer than :data:`SQLITE_FEATURE_CEILING`, the version
the function's Lambda image is built against; the manifest says which SQLite built it.

## No person in it

The manifest holds counts, versions, digests and caselist slugs, nothing else: no school, team
code, tournament, round, path or text (data-use policy, "What a report may show").
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterable, Sequence
from pathlib import Path
from typing import Any, Final, Literal, NamedTuple, Self, cast

from pydantic import Field, model_validator

from debate_core.domain.base import DomainModel, NonEmptyText, Sha256Hex
from debate_core.domain.debate_files import FontSizeSpan, FormattingSpan
from debate_core.domain.schema_export import JSON_SCHEMA_DIALECT
from debate_core.domain.style_profile import RunEmphasis

__all__ = [
    "DEFAULT_PROVENANCE_LIMIT",
    "CARD_HALF_FORMAT_VERSION",
    "EMPHASIS_CODES",
    "INDEX_ID_LENGTH",
    "SEARCH_INDEX_CARDS_SQLITE_NAME",
    "SEARCH_INDEX_CARDS_ZSTD_NAME",
    "SEARCH_INDEX_FORMAT_VERSION",
    "SEARCH_INDEX_GZIP_NAME",
    "SEARCH_INDEX_MANIFEST_NAME",
    "SEARCH_INDEX_MANIFEST_SCHEMA_FILENAME",
    "SEARCH_INDEX_POINTER_KEY",
    "READABLE_SEARCH_INDEX_FORMAT_VERSIONS",
    "SEARCH_INDEX_PREFIX",
    "SEARCH_INDEX_SQLITE_NAME",
    "SEARCH_INDEX_ZSTD_NAME",
    "SQLITE_FEATURE_CEILING",
    "OPENEV_ID_FORMAT_VERSION",
    "STEMMED_FORMAT_VERSION",
    "ZSTD_OBJECT_FORMAT_VERSION",
    "IndexCounts",
    "IndexFile",
    "IndexHalf",
    "IndexedFontSizeSpan",
    "IndexedFormattingSpan",
    "SearchIndexManifest",
    "SearchIndexPointer",
    "StoreState",
    "SuppressionListState",
    "card_half_path",
    "card_object_name",
    "decode_compact_formatting_spans",
    "decode_font_size_spans",
    "decode_formatting_spans",
    "encode_compact_formatting_spans",
    "encode_font_size_spans",
    "encode_formatting_spans",
    "index_object_key",
    "index_object_name",
    "read_aloud_text",
    "readable_formats_sentence",
    "render_search_index_manifest_schema",
]

SEARCH_INDEX_FORMAT_VERSION: Final = 5
"""The index the writer creates: its SQLite schema, and the compression its object is published in.
Bumped by any change a reader would break on.

2 since `v1-e39-t13`: the full-text table's tokenizer puts FTS5's `porter` stemmer in front of
`unicode61`, so a word matches its other forms. 3 since `v1-e39-t16`: `occurrences` has an
`openev_id` column, the OpenEv id of a camp occurrence's file, which no full-text table holds.
Nothing else in the file changed either time. 4 since `v1-e39-t33`: the object is zstd and not gzip,
and the SQLite file is format 3's but for this number. 5 since `v1-e39-t35`: two files, a search half
and a card half, each with its object, laid out smaller (:data:`CARD_HALF_FORMAT_VERSION`)."""

STEMMED_FORMAT_VERSION: Final = 2
"""The first format whose words are stemmed, and so the first passage search runs on."""

OPENEV_ID_FORMAT_VERSION: Final = 3
"""The first format whose occurrences hold a camp file's OpenEv id, kept for a later per-file link.
A camp card's link is built from its camp and year in every format since `v1-e39-t28`."""

ZSTD_OBJECT_FORMAT_VERSION: Final = 4
"""The first format whose object is zstd, the PM's rulings Q1 and Q2 of 2026-12-19: today's index
decompresses in about a third of gzip's time, from an object a sixth smaller. Earlier ones are gzip."""

CARD_HALF_FORMAT_VERSION: Final = 5
"""The first format in two halves, the PM's ruling Q2 of 2026-12-21 (`v1-e39-t35`): the search half holds
what a search reads, and the card half what only a card page, Copy card and a download read, so the
first search after a cold start waits for the search half alone. Each half is a SQLite file with its
own zstd object; the search half records the card half's sha256, so the index id, the start of the
search half's sha256, names the pair. The text and the formatting are compressed a row at a time, a
source's provenance is stored once for its occurrences, and the read-aloud text is not stored but
recomputed from the text and its spans: every search, card and occurrence reads as format 4's
(`docs/data/search-index.md`)."""

READABLE_SEARCH_INDEX_FORMAT_VERSIONS: Final = frozenset(
    {
        1,
        STEMMED_FORMAT_VERSION,
        OPENEV_ID_FORMAT_VERSION,
        ZSTD_OBJECT_FORMAT_VERSION,
        SEARCH_INDEX_FORMAT_VERSION,
    }
)
"""The formats this build reads: the one it writes, and formats 1 to 4, so the function can be
deployed before the first weekly update after it builds the format it writes. On format 1 a search
matches words as written and passage search is off, and the page says both (the PM's ruling of
2026-10-23). On formats 1 and 2 no camp card has an OpenEv link."""


def readable_formats_sentence(conjunction: str) -> str:
    """The readable formats in words, `1, 2, 3, 4 or 5`: what a refusal names as the formats it reads."""
    *rest, last = (str(one) for one in sorted(READABLE_SEARCH_INDEX_FORMAT_VERSIONS))
    return f"{', '.join(rest)} {conjunction} {last}" if rest else last


SQLITE_FEATURE_CEILING: Final = "3.40.0"
"""The newest SQLite whose features the index may use: the Lambda image's (ADR-0019 (c) 1)."""

DEFAULT_PROVENANCE_LIMIT: Final = 5
"""How many occurrences of a cluster keep their provenance, unless the build is told otherwise."""

INDEX_ID_LENGTH: Final = 16
"""Hex characters of the SQLite file's sha256 that name an index: its directory in the bucket."""

SEARCH_INDEX_PREFIX: Final = "reports/tub/search/"
"""Where published indexes live in an evidence bucket (`docs/architecture/evidence-store-layout.md`)."""

SEARCH_INDEX_POINTER_KEY: Final = f"{SEARCH_INDEX_PREFIX}current.json"
"""The pointer the function reads: written last, after the object and the manifest."""

SEARCH_INDEX_SQLITE_NAME: Final = "search-index.sqlite"
SEARCH_INDEX_GZIP_NAME: Final = f"{SEARCH_INDEX_SQLITE_NAME}.gz"
SEARCH_INDEX_ZSTD_NAME: Final = f"{SEARCH_INDEX_SQLITE_NAME}.zst"
SEARCH_INDEX_MANIFEST_NAME: Final = "manifest.json"
SEARCH_INDEX_CARDS_SQLITE_NAME: Final = "search-index-cards.sqlite"
SEARCH_INDEX_CARDS_ZSTD_NAME: Final = f"{SEARCH_INDEX_CARDS_SQLITE_NAME}.zst"

SEARCH_INDEX_MANIFEST_SCHEMA_FILENAME: Final = "search-index-manifest.schema.json"
"""The published schema's file name, under `docs/data/`."""

_INDEX_ID = re.compile(rf"^[0-9a-f]{{{INDEX_ID_LENGTH}}}$")


def index_object_name(format_version: int) -> str:
    """The published object's file name for an index of `format_version`: zstd since format 4."""
    return SEARCH_INDEX_ZSTD_NAME if format_version >= ZSTD_OBJECT_FORMAT_VERSION else SEARCH_INDEX_GZIP_NAME


def card_object_name() -> str:
    """The card half's published object's file name, since format 5."""
    return SEARCH_INDEX_CARDS_ZSTD_NAME


def card_half_path(search_half: Path) -> Path:
    """Where a writer puts the card half of the index it writes at `search_half`: beside it, as
    `<stem>-cards<suffix>`, so `search-index.sqlite`'s is `search-index-cards.sqlite`."""
    return search_half.with_name(f"{search_half.stem}-cards{search_half.suffix}")


def index_object_key(index_id: str, name: str) -> str:
    """`reports/tub/search/<index id>/<name>`: where one published index's file lives."""
    if _INDEX_ID.match(index_id) is None:
        raise ValueError(f"an index id is {INDEX_ID_LENGTH} lowercase hex characters; got {index_id!r}")
    return f"{SEARCH_INDEX_PREFIX}{index_id}/{name}"


class StoreState(DomainModel):
    """One store an index was built from: which directory, and a digest of the rows read in it."""

    caselist: NonEmptyText = Field(description="Caselist slug, or `openev` for camp files.")
    version_directory: NonEmptyText = Field(description="The parsed store's version directory read.")
    latest_snapshot: NonEmptyText = Field(
        description="The latest `last_snapshot` among its rows: a date, or a release for `openev`."
    )
    occurrence_rows: int = Field(ge=0, description="How many occurrence rows the directory held.")
    occurrences_sha256: Sha256Hex = Field(
        description="SHA-256 of the rows as sorted canonical JSON lines, whatever order they are listed in."
    )


class SuppressionListState(DomainModel):
    """The suppression list the build applied, as a digest: its entries are not repeated here."""

    entries: int = Field(ge=0, description="Suppression entries read, every action included.")
    path_holds: int = Field(ge=0, description="Path-hold entries read, lifted or not.")
    sha256: Sha256Hex = Field(description="SHA-256 of the entries and holds as canonical lines, sorted.")


class IndexCounts(DomainModel):
    """What the build read, kept and left out. Counts only."""

    documents: int = Field(
        ge=0, description="Documents in the index: one per cluster with a surviving occurrence."
    )
    documents_by_store: dict[str, int] = Field(description="Documents per caselist slug or `openev`.")
    occurrences: int = Field(ge=0, description="Occurrences indexed: every surviving row of every document.")
    provenance_rows: int = Field(ge=0, description="Occurrences whose provenance the index keeps.")
    occurrence_rows_read: int = Field(ge=0, description="Occurrence rows read from the stores.")
    suppressed_occurrences: int = Field(
        ge=0, description="Rows the suppression list or a path hold stops, left out."
    )
    clusters_left_out: int = Field(ge=0, description="Clusters with no surviving occurrence, left out.")
    unattributed_representatives: int = Field(
        ge=0, description="Documents whose representative has no disclosure or release record on record."
    )


class IndexFile(DomainModel):
    """One file of a built index: its name, size and sha256."""

    name: NonEmptyText = Field(description="File name, the same locally and in the bucket.")
    bytes: int = Field(ge=0, description="Size in bytes.")
    sha256: Sha256Hex = Field(description="SHA-256 of the file's bytes.")


class IndexHalf(NamedTuple):
    """One half of an index as it is published: the object's file name, the object, and the SQLite file
    it holds. The name is this build's own for the half, never the manifest's, so a manifest cannot name
    a path or key of its choosing."""

    object_name: str
    published_object: IndexFile
    sqlite_file: IndexFile


def _not_recorded(value: object) -> bool:
    return value is None


class SearchIndexManifest(DomainModel):
    """`manifest.json`: what one index is, what built it and what it was built from.

    Its format's object and level are recorded and the other compression's keys are left out, so a
    format 3 manifest has the bytes it has always had (`v1-e39-t33`).
    """

    manifest_version: Literal[1] = Field(default=1, description="This manifest's own shape: 1.")
    format_version: int = Field(ge=1, description="The index format's version (`docs/data/search-index.md`).")
    index_id: NonEmptyText = Field(description="The first 16 hex characters of the SQLite file's sha256.")
    parser_version: NonEmptyText = Field(description="The parser version every store read was parsed by.")
    fingerprint_version: NonEmptyText = Field(
        description="The fingerprint version every cluster id is under."
    )
    sqlite_version: NonEmptyText = Field(description="The SQLite library that wrote the file.")
    sqlite_feature_ceiling: NonEmptyText = Field(
        description="The newest SQLite whose features the file may use: the function's image's."
    )
    gzip_level: Literal[6] | None = Field(
        default=None,
        exclude_if=_not_recorded,
        description="The gzip object's compression level, for formats 1 to 3.",
    )
    zstd_level: Literal[9] | None = Field(
        default=None,
        exclude_if=_not_recorded,
        description="The zstd object's compression level, since format 4.",
    )
    provenance_limit: int = Field(
        ge=1, description="How many occurrences of a document keep their provenance."
    )
    stores: tuple[StoreState, ...] = Field(description="Every store read, by caselist slug.")
    snapshot: NonEmptyText = Field(
        description="The latest caselist snapshot among the stores read; a release when only `openev` is."
    )
    suppression: SuppressionListState = Field(description="The suppression list the build applied.")
    counts: IndexCounts
    sqlite_file: IndexFile = Field(description="The SQLite file, as built.")
    gzip_object: IndexFile | None = Field(
        default=None,
        exclude_if=_not_recorded,
        description="The gzip object: what is published and downloaded, for formats 1 to 3.",
    )
    zstd_object: IndexFile | None = Field(
        default=None,
        exclude_if=_not_recorded,
        description="The zstd object: what is published and downloaded, since format 4.",
    )
    card_file: IndexFile | None = Field(
        default=None,
        exclude_if=_not_recorded,
        description="The card half's SQLite file, since format 5.",
    )
    card_object: IndexFile | None = Field(
        default=None,
        exclude_if=_not_recorded,
        description="The card half's zstd object, since format 5.",
    )

    @model_validator(mode="after")
    def _check_manifest(self) -> Self:
        if self.index_id != self.sqlite_file.sha256[:INDEX_ID_LENGTH]:
            raise ValueError("an index id is the start of its SQLite file's sha256")
        caselists = [store.caselist for store in self.stores]
        if not caselists or caselists != sorted(set(caselists)):
            raise ValueError("an index names each store it read once, in order")
        if sum(self.counts.documents_by_store.values()) != self.counts.documents:
            raise ValueError("the documents of each store add up to the documents of the index")
        recorded = tuple(
            one is not None for one in (self.gzip_level, self.gzip_object, self.zstd_level, self.zstd_object)
        )
        zstd = self.format_version >= ZSTD_OBJECT_FORMAT_VERSION
        if recorded != (not zstd, not zstd, zstd, zstd):
            raise ValueError("a manifest records its format's object and level, and no other")
        halves = self.format_version >= CARD_HALF_FORMAT_VERSION
        if (self.card_file is not None, self.card_object is not None) != (halves, halves):
            raise ValueError(
                "a manifest records a card half, file and object, from format 5 and never before"
            )
        return self

    @property
    def published_object(self) -> IndexFile:
        """The compressed object: what is published and downloaded, whichever compression it is."""
        published = (
            self.zstd_object if self.format_version >= ZSTD_OBJECT_FORMAT_VERSION else self.gzip_object
        )
        if published is None:  # `_check_manifest` refuses one; `model_copy` does not run it
            raise ValueError("this manifest does not record its format's object")
        return published

    @property
    def halves(self) -> tuple[IndexHalf, ...]:
        """Each half's object and file, the search half first: one half before format 5."""
        search = IndexHalf(index_object_name(self.format_version), self.published_object, self.sqlite_file)
        if self.card_file is None or self.card_object is None:
            return (search,)
        return (search, IndexHalf(SEARCH_INDEX_CARDS_ZSTD_NAME, self.card_object, self.card_file))

    @property
    def sqlite_bytes(self) -> int:
        """The SQLite bytes of every half: what the function holds on `/tmp` for this index."""
        return sum(half.sqlite_file.bytes for half in self.halves)

    @property
    def object_bytes(self) -> int:
        """The bytes of every half's object: what is published and downloaded for this index."""
        return sum(half.published_object.bytes for half in self.halves)

    def to_json_bytes(self) -> bytes:
        """The manifest's bytes: two-space indented JSON, keys in model order, UTF-8, a final newline."""
        return (json.dumps(self.model_dump(mode="json"), indent=2, ensure_ascii=False) + "\n").encode("utf-8")


class SearchIndexPointer(DomainModel):
    """`reports/tub/search/current.json`: which index is current, and how to check what was fetched."""

    pointer_version: Literal[1] = Field(default=1, description="This pointer's own shape: 1.")
    format_version: int = Field(ge=1, description="The current index's format version.")
    index_id: NonEmptyText = Field(description="The current index's id.")
    manifest_key: NonEmptyText = Field(description="The current index's manifest, by bucket key.")
    manifest_sha256: Sha256Hex = Field(description="SHA-256 of that manifest's bytes.")
    object_key: NonEmptyText = Field(description="The current index's compressed object, by bucket key.")
    object_sha256: Sha256Hex = Field(description="SHA-256 of that object's bytes.")
    sqlite_sha256: Sha256Hex = Field(description="SHA-256 of the SQLite file the object holds.")
    card_object_key: NonEmptyText | None = Field(
        default=None,
        exclude_if=_not_recorded,
        description="The card half's object, by bucket key, since format 5.",
    )
    card_object_sha256: Sha256Hex | None = Field(
        default=None, exclude_if=_not_recorded, description="SHA-256 of the card half's object's bytes."
    )
    card_sqlite_sha256: Sha256Hex | None = Field(
        default=None,
        exclude_if=_not_recorded,
        description="SHA-256 of the SQLite file the card half's object holds.",
    )

    @model_validator(mode="after")
    def _check_pointer(self) -> Self:
        recorded = (self.card_object_key, self.card_object_sha256, self.card_sqlite_sha256)
        halves = self.format_version >= CARD_HALF_FORMAT_VERSION
        if tuple(one is not None for one in recorded) != (halves, halves, halves):
            raise ValueError(
                "a pointer names a card half, its key and both digests, from format 5 and never before"
            )
        return self

    def to_json_bytes(self) -> bytes:
        """The pointer's bytes, written the way the manifest's are."""
        return (json.dumps(self.model_dump(mode="json"), indent=2, ensure_ascii=False) + "\n").encode("utf-8")


class IndexedFormattingSpan(NamedTuple):
    """A formatting span as the index stores it: a parser span without its rule id and match source."""

    emphasis: RunEmphasis
    start_offset: int
    end_offset: int
    highlight_color: str | None = None


class IndexedFontSizeSpan(NamedTuple):
    """A font-size span as the index stores it."""

    start_offset: int
    end_offset: int
    half_points: int


def encode_formatting_spans(spans: Sequence[FormattingSpan | IndexedFormattingSpan]) -> str:
    """`documents.formatting_spans`: each span as `[emphasis, start, end]`, and a colour after a highlight's.

    In the parser's order, as compact JSON: `[["UNDERLINE",0,15],["HIGHLIGHT",9,22,"cyan"]]`. The
    parser's `rule_id` and `match_source` say how a span was found, not what it looks like, so they
    are left out: neither the card page nor `formatting_sha256`'s coverage reads them, and they were
    more than half the index (PM review 2026-10-20, question 4).
    """
    return _compact(
        [span.emphasis.value, span.start_offset, span.end_offset]
        + ([span.highlight_color] if span.highlight_color is not None else [])
        for span in spans
    )


def decode_formatting_spans(stored: str) -> tuple[IndexedFormattingSpan, ...]:
    """The spans :func:`encode_formatting_spans` wrote, in order. `ValueError` for anything else."""
    decoded: list[IndexedFormattingSpan] = []
    for item in _items(stored):
        if len(item) not in (3, 4) or not isinstance(item[0], str):
            raise ValueError(
                "a stored formatting span is [emphasis, start, end] or [emphasis, start, end, colour]"
            )
        try:
            emphasis = RunEmphasis(item[0])
        except ValueError:
            raise ValueError(f"not an emphasis: {item[0]!r}") from None
        start, end = _offsets(item[1], item[2])
        colour = item[3] if len(item) == 4 else None
        if not isinstance(colour, str | None) or (emphasis is RunEmphasis.HIGHLIGHT) != (colour is not None):
            raise ValueError("a highlight span names its colour, and only a highlight span does")
        decoded.append(IndexedFormattingSpan(emphasis, start, end, colour))
    return tuple(decoded)


def encode_font_size_spans(spans: Sequence[FontSizeSpan | IndexedFontSizeSpan]) -> str:
    """`documents.font_size_spans`: each span as `[start, end, half_points]`, in order, as compact JSON."""
    return _compact([span.start_offset, span.end_offset, span.half_points] for span in spans)


def decode_font_size_spans(stored: str) -> tuple[IndexedFontSizeSpan, ...]:
    """The spans :func:`encode_font_size_spans` wrote, in order. `ValueError` for anything else."""
    decoded: list[IndexedFontSizeSpan] = []
    for item in _items(stored):
        if len(item) != 3:
            raise ValueError("a stored font-size span is [start, end, half_points]")
        start, end = _offsets(item[0], item[1])
        half_points = _integer(item[2])
        if half_points <= 0:
            raise ValueError("a stored font size is a positive number of half-points")
        decoded.append(IndexedFontSizeSpan(start, end, half_points))
    return tuple(decoded)


def _compact(items: Iterable[list[Any]]) -> str:
    return json.dumps(list(items), separators=(",", ":"), ensure_ascii=False)


def _items(stored: str) -> list[list[object]]:
    try:
        parsed: object = json.loads(stored)
    except json.JSONDecodeError:
        raise ValueError("stored spans are not JSON") from None
    if not isinstance(parsed, list):
        raise ValueError("stored spans are a JSON array of arrays")
    items: list[list[object]] = []
    for item in cast(list[object], parsed):
        if not isinstance(item, list):
            raise ValueError("stored spans are a JSON array of arrays")
        items.append(cast(list[object], item))
    return items


def _integer(value: object) -> int:
    if not isinstance(value, int) or isinstance(value, bool):
        raise ValueError("a stored span's offsets and sizes are integers")
    return value


def _offsets(start: object, end: object) -> tuple[int, int]:
    first, last = _integer(start), _integer(end)
    if not 0 <= first < last:
        raise ValueError("a stored span starts before it ends, at an offset of 0 or more")
    return first, last


EMPHASIS_CODES: Final = {
    RunEmphasis.UNDERLINE: "U",
    RunEmphasis.EMPHASIS: "E",
    RunEmphasis.CITE: "C",
    RunEmphasis.UNDERTAG: "T",
    RunEmphasis.ANALYTIC: "A",
    RunEmphasis.HIGHLIGHT: "H",
    RunEmphasis.BOLD: "B",
    RunEmphasis.SHRUNK: "S",
    RunEmphasis.HEADING: "G",
}
"""Each emphasis's one letter in format 5's compact spans: every member, each letter once. A member added
to :class:`~debate_core.domain.style_profile.RunEmphasis` needs a letter here, or no index is written."""


_EMPHASES_BY_CODE: Final = {code: emphasis for emphasis, code in EMPHASIS_CODES.items()}
_SPAN_SEPARATOR: Final = ";"
_FIELD_SEPARATOR: Final = ","


def encode_compact_formatting_spans(spans: Sequence[FormattingSpan | IndexedFormattingSpan]) -> str:
    """Format 5's `card_documents.formatting_spans`, before its row is compressed: format 4's spans in
    a third of the characters.

    Each span is its emphasis's letter (:data:`EMPHASIS_CODES`), its start as a step from the start
    before it (the first from 0, and negative when the parser's order goes back), a comma, its length,
    and a comma and the colour after a highlight's; spans are joined by `;`, in the parser's order:
    `U0,15;H9,13,cyan;B-6,1`. A colour holding either separator, or none at all, could not be read back,
    so it is refused.
    """
    pieces: list[str] = []
    previous = 0
    for span in spans:
        piece = f"{EMPHASIS_CODES[span.emphasis]}{span.start_offset - previous}{_FIELD_SEPARATOR}"
        piece += str(span.end_offset - span.start_offset)
        colour = span.highlight_color
        if colour is not None:
            if not colour or _FIELD_SEPARATOR in colour or _SPAN_SEPARATOR in colour:
                raise ValueError(
                    f"a highlight colour is not empty and holds no {_FIELD_SEPARATOR!r} "
                    f"or {_SPAN_SEPARATOR!r}"
                )
            piece += _FIELD_SEPARATOR + colour
        pieces.append(piece)
        previous = span.start_offset
    return _SPAN_SEPARATOR.join(pieces)


def decode_compact_formatting_spans(stored: str) -> tuple[IndexedFormattingSpan, ...]:
    """The spans :func:`encode_compact_formatting_spans` wrote, in order. `ValueError` for anything else."""
    if not stored:
        return ()
    decoded: list[IndexedFormattingSpan] = []
    previous = 0
    for piece in stored.split(_SPAN_SEPARATOR):
        emphasis = _EMPHASES_BY_CODE.get(piece[:1])
        fields = piece[1:].split(_FIELD_SEPARATOR)
        if emphasis is None or len(fields) not in (2, 3):
            raise ValueError(
                "a compact span is a letter, a step and a length, and a colour after a highlight's"
            )
        try:
            start = previous + int(fields[0])
            end = start + int(fields[1])
        except ValueError:
            raise ValueError("a compact span's step and length are integers") from None
        start, end = _offsets(start, end)
        colour = fields[2] if len(fields) == 3 else None
        if colour == "" or (emphasis is RunEmphasis.HIGHLIGHT) != (colour is not None):
            raise ValueError("a highlight span names its colour, and only a highlight span does")
        decoded.append(IndexedFormattingSpan(emphasis, start, end, colour))
        previous = start
    return tuple(decoded)


def read_aloud_text(text: str, spans: Iterable[FormattingSpan | IndexedFormattingSpan]) -> str:
    """The stretches of `text` that are underlined or highlighted, in order, joined by a space.

    Touching or overlapping spans are one stretch, so an underline and the highlight inside it give
    the words once. Takes the parser's spans or the index's, which read the same here.
    """
    intervals = sorted((span.start_offset, span.end_offset) for span in spans if span.emphasis in _READ_ALOUD)
    merged: list[list[int]] = []
    for start, end in intervals:
        if merged and start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    stretches = (text[start:end].strip() for start, end in merged)
    return " ".join(stretch for stretch in stretches if stretch)


_READ_ALOUD: Final = frozenset({RunEmphasis.UNDERLINE, RunEmphasis.HIGHLIGHT})


def render_search_index_manifest_schema() -> dict[str, Any]:
    """The manifest's JSON Schema, for `docs/data/search-index-manifest.schema.json`."""
    return {"$schema": JSON_SCHEMA_DIALECT, **SearchIndexManifest.model_json_schema(mode="serialization")}

"""Which compressed object an index of each format has, and how its manifest records it (`v1-e39-t33`).

Since format 5 an index is two halves, each with its object, and the manifest and the pointer name
both (`v1-e39-t35`, the PM's ruling Q2 of 2026-12-21). Format 5's card spans are written compactly, and
read back to the same spans.

Formats 1 to 3 are published as a gzip object and format 4 as a zstd one (the PM's rulings Q1 and Q2 of
2026-12-19). The format 3 manifest below is written by hand in the shape `v1-e39-t02` to `v1-e39-t32`
published it: the function must go on reading those bytes, and a publish compares with them. Every
value is invented.
"""

from __future__ import annotations

import json
from typing import Any, Final

import pytest
from pydantic import ValidationError

from debate_core.domain.search_index import (
    EMPHASIS_CODES,
    READABLE_SEARCH_INDEX_FORMAT_VERSIONS,
    SEARCH_INDEX_FORMAT_VERSION,
    IndexedFormattingSpan,
    SearchIndexManifest,
    SearchIndexPointer,
    decode_compact_formatting_spans,
    encode_compact_formatting_spans,
    index_object_name,
)
from debate_core.domain.style_profile import RunEmphasis

GZIP_OBJECT: Final = {"name": "search-index.sqlite.gz", "bytes": 40, "sha256": "b" * 64}
ZSTD_OBJECT: Final = {"name": "search-index.sqlite.zst", "bytes": 30, "sha256": "c" * 64}
CARD_FILE: Final = {"name": "search-index-cards.sqlite", "bytes": 20, "sha256": "d" * 64}
CARD_OBJECT: Final = {"name": "search-index-cards.sqlite.zst", "bytes": 9, "sha256": "e" * 64}


def manifest_of(format_version: int, *, level: dict[str, int], published: dict[str, Any]) -> dict[str, Any]:
    """A manifest's JSON, its keys in the order a build writes them."""
    return {
        "manifest_version": 1,
        "format_version": format_version,
        "index_id": "a" * 16,
        "parser_version": "2026.10.18-docx-5",
        "fingerprint_version": "card-fingerprint-v4",
        "sqlite_version": "3.50.4",
        "sqlite_feature_ceiling": "3.40.0",
        **level,
        "provenance_limit": 5,
        "stores": [
            {
                "caselist": "hsld26",
                "version_directory": "2026.10.18-docx-5",
                "latest_snapshot": "2026-10-13",
                "occurrence_rows": 2,
                "occurrences_sha256": "0" * 64,
            }
        ],
        "snapshot": "2026-10-13",
        "suppression": {"entries": 0, "path_holds": 0, "sha256": "0" * 64},
        "counts": {
            "documents": 2,
            "documents_by_store": {"hsld26": 2},
            "occurrences": 2,
            "provenance_rows": 2,
            "occurrence_rows_read": 2,
            "suppressed_occurrences": 0,
            "clusters_left_out": 0,
            "unattributed_representatives": 0,
        },
        "sqlite_file": {"name": "search-index.sqlite", "bytes": 100, "sha256": "a" * 64},
        **published,
    }


FORMAT_THREE: Final = manifest_of(3, level={"gzip_level": 6}, published={"gzip_object": GZIP_OBJECT})
FORMAT_FOUR: Final = manifest_of(4, level={"zstd_level": 9}, published={"zstd_object": ZSTD_OBJECT})
FORMAT_FIVE: Final = manifest_of(
    5,
    level={"zstd_level": 9},
    published={"zstd_object": ZSTD_OBJECT, "card_file": CARD_FILE, "card_object": CARD_OBJECT},
)


def written(document: dict[str, Any]) -> bytes:
    return (json.dumps(document, indent=2) + "\n").encode()


def test_this_build_writes_format_five_and_reads_the_four_before_it() -> None:
    assert SEARCH_INDEX_FORMAT_VERSION == 5
    assert frozenset({1, 2, 3, 4, 5}) == READABLE_SEARCH_INDEX_FORMAT_VERSIONS


@pytest.mark.parametrize(
    ("format_version", "name"),
    [
        (1, "search-index.sqlite.gz"),
        (2, "search-index.sqlite.gz"),
        (3, "search-index.sqlite.gz"),
        (4, "search-index.sqlite.zst"),
        (5, "search-index.sqlite.zst"),
    ],
)
def test_the_objects_name_follows_the_format(format_version: int, name: str) -> None:
    assert index_object_name(format_version) == name


@pytest.mark.parametrize(
    ("document", "published"),
    [(FORMAT_THREE, GZIP_OBJECT), (FORMAT_FOUR, ZSTD_OBJECT), (FORMAT_FIVE, ZSTD_OBJECT)],
    ids=["format 3, gzip", "format 4, zstd", "format 5, two halves"],
)
def test_a_manifest_reads_and_is_written_back_byte_for_byte(
    document: dict[str, Any], published: dict[str, Any]
) -> None:
    """Neither manifest gains the other's keys: an older build refuses a key it does not know, and the
    pointer's digest is of these bytes."""
    manifest = SearchIndexManifest.model_validate_json(written(document))

    assert manifest.published_object.model_dump() == published
    assert manifest.to_json_bytes() == written(document)


@pytest.mark.parametrize(
    "document",
    [
        manifest_of(3, level={"zstd_level": 9}, published={"zstd_object": ZSTD_OBJECT}),
        manifest_of(4, level={"gzip_level": 6}, published={"gzip_object": GZIP_OBJECT}),
        manifest_of(4, level={"zstd_level": 9}, published={}),
        manifest_of(4, level={}, published={"zstd_object": ZSTD_OBJECT}),
        manifest_of(3, level={"gzip_level": 6}, published={}),
        manifest_of(3, level={}, published={"gzip_object": GZIP_OBJECT}),
        manifest_of(
            4, level={"zstd_level": 9}, published={"gzip_object": GZIP_OBJECT, "zstd_object": ZSTD_OBJECT}
        ),
        manifest_of(
            3, level={"gzip_level": 6}, published={"gzip_object": GZIP_OBJECT, "zstd_object": ZSTD_OBJECT}
        ),
        manifest_of(4, level={"gzip_level": 6, "zstd_level": 9}, published={"zstd_object": ZSTD_OBJECT}),
    ],
    ids=[
        "format 3 with a zstd object",
        "format 4 with a gzip object",
        "format 4 with no object",
        "format 4 with no level",
        "format 3 with no object",
        "format 3 with no level",
        "format 4 with both objects",
        "format 3 with both objects",
        "format 4 with both levels",
    ],
)
def test_a_manifest_records_its_own_formats_object_and_no_other(document: dict[str, Any]) -> None:
    with pytest.raises(ValidationError, match="its format's object and level, and no other"):
        SearchIndexManifest.model_validate_json(written(document))


def test_a_format_five_manifest_has_two_halves_and_adds_their_bytes() -> None:
    manifest = SearchIndexManifest.model_validate_json(written(FORMAT_FIVE))

    assert [
        (half.object_name, half.published_object.bytes, half.sqlite_file.bytes) for half in manifest.halves
    ] == [
        ("search-index.sqlite.zst", 30, 100),
        ("search-index-cards.sqlite.zst", 9, 20),
    ]
    assert (manifest.sqlite_bytes, manifest.object_bytes) == (120, 39)


def test_a_format_four_manifest_has_one_half() -> None:
    manifest = SearchIndexManifest.model_validate_json(written(FORMAT_FOUR))

    assert [half.object_name for half in manifest.halves] == ["search-index.sqlite.zst"]
    assert (manifest.sqlite_bytes, manifest.object_bytes) == (100, 30)


@pytest.mark.parametrize(
    "document",
    [
        manifest_of(5, level={"zstd_level": 9}, published={"zstd_object": ZSTD_OBJECT}),
        manifest_of(
            5, level={"zstd_level": 9}, published={"zstd_object": ZSTD_OBJECT, "card_file": CARD_FILE}
        ),
        manifest_of(
            5, level={"zstd_level": 9}, published={"zstd_object": ZSTD_OBJECT, "card_object": CARD_OBJECT}
        ),
        manifest_of(
            4,
            level={"zstd_level": 9},
            published={"zstd_object": ZSTD_OBJECT, "card_file": CARD_FILE, "card_object": CARD_OBJECT},
        ),
    ],
    ids=[
        "format 5 with no card half",
        "format 5 with no card object",
        "format 5 with no card file",
        "format 4 with a card half",
    ],
)
def test_a_manifest_records_a_card_half_from_format_five_and_never_before(document: dict[str, Any]) -> None:
    with pytest.raises(ValidationError, match="card half"):
        SearchIndexManifest.model_validate_json(written(document))


POINTER: Final = {
    "pointer_version": 1,
    "format_version": 5,
    "index_id": "a" * 16,
    "manifest_key": f"reports/tub/search/{'a' * 16}/manifest.json",
    "manifest_sha256": "f" * 64,
    "object_key": f"reports/tub/search/{'a' * 16}/search-index.sqlite.zst",
    "object_sha256": "c" * 64,
    "sqlite_sha256": "a" * 64,
    "card_object_key": f"reports/tub/search/{'a' * 16}/search-index-cards.sqlite.zst",
    "card_object_sha256": "e" * 64,
    "card_sqlite_sha256": "d" * 64,
}
CARD_KEYS: Final = ("card_object_key", "card_object_sha256", "card_sqlite_sha256")


def test_a_format_five_pointer_names_its_card_half_and_is_written_back_byte_for_byte() -> None:
    pointer = SearchIndexPointer.model_validate_json(written(POINTER))

    assert pointer.card_object_sha256 == "e" * 64
    assert pointer.to_json_bytes() == written(POINTER)


def test_a_format_four_pointer_is_written_without_card_keys() -> None:
    four = {key: value for key, value in POINTER.items() if key not in CARD_KEYS} | {"format_version": 4}

    assert SearchIndexPointer.model_validate_json(written(four)).to_json_bytes() == written(four)


@pytest.mark.parametrize(
    "document",
    [
        *({key: value for key, value in POINTER.items() if key != missing} for missing in CARD_KEYS),
        POINTER | {"format_version": 4},
    ],
    ids=["no card object key", "no card object digest", "no card file digest", "format 4 with a card half"],
)
def test_a_pointer_names_a_card_half_from_format_five_and_never_before(document: dict[str, Any]) -> None:
    with pytest.raises(ValidationError, match="card half"):
        SearchIndexPointer.model_validate_json(written(document))


SPANS: Final = (
    IndexedFormattingSpan(RunEmphasis.UNDERLINE, 0, 15),
    IndexedFormattingSpan(RunEmphasis.HIGHLIGHT, 9, 22, "cyan"),
    IndexedFormattingSpan(RunEmphasis.BOLD, 3, 4),
    IndexedFormattingSpan(RunEmphasis.SHRUNK, 120, 400),
    IndexedFormattingSpan(RunEmphasis.HIGHLIGHT, 130, 131, "dark yellow"),
    *(
        IndexedFormattingSpan(emphasis, 500, 501)
        for emphasis in RunEmphasis
        if emphasis is not RunEmphasis.HIGHLIGHT
    ),
)


def test_every_emphasis_has_its_own_letter() -> None:
    assert set(EMPHASIS_CODES) == set(RunEmphasis)
    assert len(set(EMPHASIS_CODES.values())) == len(EMPHASIS_CODES)
    assert all(len(code) == 1 and code.isalpha() for code in EMPHASIS_CODES.values())


def test_compact_spans_are_a_letter_a_step_from_the_last_start_and_a_length() -> None:
    assert encode_compact_formatting_spans(SPANS[:3]) == "U0,15;H9,13,cyan;B-6,1"


def test_compact_spans_read_back_to_the_same_spans_in_the_same_order() -> None:
    assert decode_compact_formatting_spans(encode_compact_formatting_spans(SPANS)) == SPANS
    assert decode_compact_formatting_spans(encode_compact_formatting_spans(())) == ()


@pytest.mark.parametrize("colour", ["dark,yellow", "cyan;", ""])
def test_compact_spans_refuse_a_colour_they_could_not_read_back(colour: str) -> None:
    with pytest.raises(ValueError, match="colour"):
        encode_compact_formatting_spans((IndexedFormattingSpan(RunEmphasis.HIGHLIGHT, 0, 4, colour),))


@pytest.mark.parametrize(
    "stored",
    ["X0,4", "U0", "U0,0", "U-1,4", "H0,4", "U0,4,cyan", "U0,4;", "U0,x", "U0,4,,"],
    ids=[
        "an unknown letter",
        "no length",
        "an empty span",
        "a start before the text",
        "a highlight with no colour",
        "a colour on an underline",
        "an empty span after a separator",
        "a length that is no number",
        "an empty colour",
    ],
)
def test_compact_spans_refuse_what_the_encoder_never_writes(stored: str) -> None:
    with pytest.raises(ValueError):
        decode_compact_formatting_spans(stored)

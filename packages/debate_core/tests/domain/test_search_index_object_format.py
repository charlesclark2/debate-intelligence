"""Which compressed object an index of each format has, and how its manifest records it (`v1-e39-t33`).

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
    READABLE_SEARCH_INDEX_FORMAT_VERSIONS,
    SEARCH_INDEX_FORMAT_VERSION,
    SearchIndexManifest,
    index_object_name,
)

GZIP_OBJECT: Final = {"name": "search-index.sqlite.gz", "bytes": 40, "sha256": "b" * 64}
ZSTD_OBJECT: Final = {"name": "search-index.sqlite.zst", "bytes": 30, "sha256": "c" * 64}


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


def written(document: dict[str, Any]) -> bytes:
    return (json.dumps(document, indent=2) + "\n").encode()


def test_this_build_writes_format_four_and_reads_the_three_before_it() -> None:
    assert SEARCH_INDEX_FORMAT_VERSION == 4
    assert frozenset({1, 2, 3, 4}) == READABLE_SEARCH_INDEX_FORMAT_VERSIONS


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
    [(FORMAT_THREE, GZIP_OBJECT), (FORMAT_FOUR, ZSTD_OBJECT)],
    ids=["format 3, gzip", "format 4, zstd"],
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

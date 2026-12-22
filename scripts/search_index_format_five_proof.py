"""The repeatable proof that format 5 answers as the index it was made from (`v1-e39-t35`).

    uv run scripts/search_index_format_five_proof.py INDEX_SQLITE WORK_DIRECTORY

The PM's ruling Q2 of 2026-12-21 keeps format 5 on the condition that no search result and no card a
student sees changes, and keeps the proposal's proof, 798 searches, 81,944 cards and 678,171
occurrences on dev's index of 2026-12-16, as a check anyone can run again. This is it:

1. `INDEX_SQLITE` is a decompressed index of format 1 to 4, the one file the function served before
   format 5. Its documents are read back out as the build handed them to the writer
   (:func:`~debate_core.testing.search_index_proof.documents_of_index`).
2. The running writer writes them as format 5 into `WORK_DIRECTORY`, which must be empty or missing:
   `search-index.sqlite` and `search-index-cards.sqlite` beside it.
3. The real reader asks both the same questions
   (:func:`~debate_core.testing.search_index_proof.compare_readers`): 200 of the index's own terms
   alone, in pairs and as phrases, each with no filter and with three filters at once, every hit of the
   first sixty and every row of the count; then every document's card and every one of its
   occurrences.
4. Each of the three files, the one given and the two halves, is compressed as `tub index publish`
   compresses it, into `WORK_DIRECTORY`, and decompressed again with the CPU time it took.

It prints one JSON object of counts and sizes, and no term, tag, cite or card: `proof` (the counts,
`all_same` among them) and `sizes` (`published`, `search_half`, `card_half`: each one's SQLite bytes,
zstd bytes and decode CPU seconds). It exits 0 when every answer is the same, 1 when one differs, and
2 when it refuses its arguments, saying why on standard error. It reads no network and writes only
inside `WORK_DIRECTORY`, which it leaves for the operator to delete.
"""

from __future__ import annotations

import json
import sqlite3
import sys
import time
from pathlib import Path
from typing import Final

from debate_core.domain.search_index import (
    READABLE_SEARCH_INDEX_FORMAT_VERSIONS,
    SEARCH_INDEX_CARDS_SQLITE_NAME,
    SEARCH_INDEX_FORMAT_VERSION,
    SEARCH_INDEX_SQLITE_NAME,
    card_half_path,
)
from debate_core.integrations.local.search_index import APPLICATION_ID, SqliteSearchIndexWriter
from debate_core.integrations.local.search_index_object import compress_object, object_decoder
from debate_core.integrations.local.search_index_reader import SqliteSearchIndexReader
from debate_core.testing.search_index_proof import (
    compare_readers,
    documents_of_index,
    proof_expressions,
    vocabulary_terms,
)

USAGE: Final = "usage: search_index_format_five_proof.py INDEX_SQLITE WORK_DIRECTORY"
REFUSED: Final = 2
_LABEL: Final = "0" * 16
"""The readers' index id: a label in their messages, which the proof never checks."""
_CHUNK: Final = 1 << 20


def _refuse(message: str) -> int:
    print(f"search_index_format_five_proof: {message}", file=sys.stderr)
    return REFUSED


def _format_of(path: Path) -> int | None:
    """The index format of the file at `path`, or `None` when it is not a search index at all."""
    try:
        connection = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro&immutable=1", uri=True)
    except sqlite3.DatabaseError:
        return None
    try:
        application_id = connection.execute("PRAGMA application_id").fetchone()[0]
        version = connection.execute("PRAGMA user_version").fetchone()[0]
    except sqlite3.DatabaseError:
        return None
    finally:
        connection.close()
    return int(version) if application_id == APPLICATION_ID else None


def _keys(path: Path) -> list[tuple[str, str, int]]:
    """Every document of the given index as `(caselist, cluster id, doc id)`, in doc id order."""
    connection = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro&immutable=1", uri=True)
    try:
        return [
            (str(caselist), str(cluster_id), int(doc_id))
            for caselist, cluster_id, doc_id in connection.execute(
                "SELECT caselist, cluster_id, doc_id FROM documents ORDER BY doc_id"
            )
        ]
    finally:
        connection.close()


def _size(path: Path, work: Path, name: str) -> dict[str, int | float]:
    """`path`'s bytes, its zstd object's as publish writes it, and the CPU seconds decoding that took."""
    compressed = work / f"{name}.zst"
    compress_object(path, compressed)
    decoder = object_decoder(SEARCH_INDEX_FORMAT_VERSION)
    started = time.process_time()
    with compressed.open("rb") as source:
        for chunk in iter(lambda: source.read(_CHUNK), b""):
            for _ in decoder.decode(chunk):
                pass
    seconds = time.process_time() - started
    if not decoder.finished:
        raise RuntimeError(f"{compressed.name} did not decode whole")
    return {
        "sqlite_bytes": path.stat().st_size,
        "zstd_bytes": compressed.stat().st_size,
        "decode_cpu_seconds": round(seconds, 3),
    }


def main(argv: list[str] | None = None) -> int:
    arguments = sys.argv[1:] if argv is None else argv
    if len(arguments) != 2:
        return _refuse(USAGE)
    index, work = Path(arguments[0]), Path(arguments[1])
    if not index.is_file():
        return _refuse(f"{index} is not a file")
    if work.exists() and (not work.is_dir() or any(work.iterdir())):
        return _refuse(f"{work} must be an empty directory or not exist yet; nothing was written")
    found = _format_of(index)
    readable_before = sorted(one for one in READABLE_SEARCH_INDEX_FORMAT_VERSIONS if one < 5)
    if found not in readable_before:
        return _refuse(
            "this proof reads an index of format 1 to 4, the one file format 5 is made from; "
            f"{index} is {'not a search index' if found is None else f'format {found}'}"
        )

    work.mkdir(parents=True, exist_ok=True)
    pair = work / SEARCH_INDEX_SQLITE_NAME
    sink = SqliteSearchIndexWriter().create(pair)
    try:
        for document in documents_of_index(index):
            sink.add(document)
    except BaseException:
        sink.abandon()
        raise
    sink.finish()

    with (
        SqliteSearchIndexReader(index, index_id=_LABEL) as before,
        SqliteSearchIndexReader(pair, index_id=_LABEL, card_half=card_half_path(pair)) as after,
    ):
        counts = compare_readers(
            before, after, proof_expressions(vocabulary_terms(index)), keys=lambda: _keys(index)
        )

    sizes = {
        "published": _size(index, work, "published.sqlite"),
        "search_half": _size(pair, work, SEARCH_INDEX_SQLITE_NAME),
        "card_half": _size(work / SEARCH_INDEX_CARDS_SQLITE_NAME, work, SEARCH_INDEX_CARDS_SQLITE_NAME),
    }
    print(json.dumps({"proof": counts.as_dict(), "sizes": sizes}, indent=2, sort_keys=True))
    return 0 if counts.all_same else 1


if __name__ == "__main__":
    sys.exit(main())

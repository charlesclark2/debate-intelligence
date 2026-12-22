"""The search index uses no SQLite or FTS5 feature newer than 3.40.0, the Lambda image's (`v1-e39-t02` ac7).

Two checks, and the report names both:

* **In every run** (`test_search_index_writer_runs_only_statements_sqlite_3_40_has` and
  `test_search_index_file_is_the_schema_written_by_hand`): every statement the writer sends is traced
  and must be one of the statements this file lists, each a feature SQLite 3.40.0 has; and the file's
  schema and header are compared with a hand-written list. The machine running them has a newer SQLite
  (3.50.4 on the operator's Mac), so this is a check of what the writer asks for, not of what an old
  library accepts.
* **Marked slow** (`test_search_index_opens_in_the_lambda_image_sqlite`): a built index is opened by the
  SQLite inside the function's base image itself, which is 3.40.0, by `docker run` with no network. It
  runs `integrity_check` on both halves, FTS5's own `integrity-check`, and a `MATCH` with `bm25`,
  `highlight` and `snippet`. It skips when Docker or the image is not on the machine, and never pulls one.

Since format 5 (`v1-e39-t35`) the full-text table's content is a view that leaves cite and read-aloud
empty, so FTS5's integrity check, which compares the index with its content, runs on a copy whose
content holds every column (:func:`with_full_content`): the index must be exactly the one that content
builds (`test_search_index_full_text_index_is_the_one_its_full_content_builds`).
"""

from __future__ import annotations

import gzip
import json
import re
import shutil
import sqlite3
import subprocess
import tomllib
from collections.abc import Iterator
from pathlib import Path
from typing import Any, Final

import pytest

from debate_core.application.ports.search_index import IndexedOccurrence, SearchDocument
from debate_core.domain.search_index import (
    SEARCH_INDEX_FORMAT_VERSION,
    IndexedFormattingSpan,
    card_half_path,
)
from debate_core.domain.style_profile import RunEmphasis
from debate_core.integrations.local.search_index import (
    APPLICATION_ID,
    CARD_HALF_APPLICATION_ID,
    SCHEMA_STATEMENTS,
    SqliteSearchIndexWriter,
)
from debate_core.integrations.local.search_index_object import decompress_row

REPO_ROOT: Final = Path(__file__).resolve().parents[5]

#: Every statement the writer may send, each a feature SQLite 3.40.0 has. Written by hand, never read
#: from the writer: a pragma or an option added there fails here until it is added here on purpose.
#: Since format 5 (`v1-e39-t35`) two files are written, the search half and the card half, and the
#: search half's last tables are filled from temporary ones.
_GROUPED_BY_SOURCE: Final = (
    r"GROUP BY source_sha256, disclosure, caselist, snapshot, last_snapshot, attributed"
)
ALLOWED_STATEMENTS: Final = (
    r"PRAGMA page_size = 4096",
    r"PRAGMA journal_mode = OFF",
    r"PRAGMA synchronous = OFF",
    rf"PRAGMA application_id = {0x54554253}",
    rf"PRAGMA application_id = {0x54554243}",
    rf"PRAGMA user_version = {SEARCH_INDEX_FORMAT_VERSION}",
    r"BEGIN",
    r"COMMIT",
    r"VACUUM",
    r"CREATE TABLE (index_info|documents|sources|card_documents) "
    r"\((\n  [a-z_0-9]+ (TEXT|INTEGER|BLOB)[A-Z ]*,)+\n  [^\n]+\n\)",
    r"CREATE TABLE occurrences \((\n  [a-z_0-9]+ (TEXT|INTEGER)[A-Z ()_a-z]*,)+"
    r"\n  PRIMARY KEY \(doc_id, ordinal\)\n\) WITHOUT ROWID",
    r"CREATE VIEW search_content AS SELECT doc_id, tag, NULL AS cite, NULL AS read_aloud, "
    r"search_index_text\(text\) AS text FROM documents",
    r"CREATE VIRTUAL TABLE search USING fts5\(tag, cite, read_aloud, text, content='search_content', "
    r"content_rowid='doc_id', tokenize='porter unicode61 remove_diacritics 2'\)",
    r"CREATE TEMP TABLE pending_search \(doc_id INTEGER PRIMARY KEY, tag, cite, read_aloud, text\)",
    r"CREATE TEMP TABLE pending_occurrences \(([a-z_0-9]+, )+PRIMARY KEY \(doc_id, ordinal\)\) "
    r"WITHOUT ROWID",
    r"INSERT INTO index_info \(key, value\) VALUES \(.*\)",
    r"INSERT INTO documents \(doc_id, .*\) VALUES \(.*\)",
    r"INSERT INTO card_documents \(doc_id, .*\) VALUES \(.*\)",
    r"INSERT INTO temp\.pending_search \(doc_id, .*\) VALUES \(.*\)",
    r"INSERT INTO temp\.pending_occurrences \(doc_id, .*\) VALUES \(.*\)",
    r"SELECT count\(\*\) FROM \(SELECT 1 FROM temp\.pending_occurrences "
    + _GROUPED_BY_SOURCE
    + r" HAVING count\(DISTINCT CASE WHEN provenance THEN quote\([a-z_]+\) END\) > 1\)",
    r"SELECT count\(\*\) FROM temp\.pending_occurrences WHERE NOT provenance AND "
    r"\(([a-z_]+ IS NOT NULL( OR )?)+\)",
    r"INSERT INTO sources \(source_sha256, [a-z_, ]+\) SELECT source_sha256, disclosure, caselist, snapshot, "
    r"last_snapshot, attributed, (max\(CASE WHEN provenance THEN [a-z_]+ END\)(, )?)+ "
    r"FROM temp\.pending_occurrences "
    + _GROUPED_BY_SOURCE
    + r" ORDER BY source_sha256, disclosure, caselist, snapshot, last_snapshot, attributed",
    r"CREATE INDEX sources_by_digest ON sources "
    r"\(source_sha256, disclosure, caselist, snapshot, last_snapshot, attributed\)",
    r"INSERT INTO occurrences \(doc_id, ordinal, source_id, first_element_index, last_element_index, "
    r"completeness, provenance\) SELECT o\.doc_id, o\.ordinal, s\.source_id, o\.first_element_index, "
    r"o\.last_element_index, o\.completeness, o\.provenance FROM temp\.pending_occurrences AS o "
    r"JOIN sources AS s "
    r"ON (s\.[a-z_0-9]+ IS o\.[a-z_0-9]+( AND )?)+ ORDER BY o\.doc_id, o\.ordinal",
    r"DROP INDEX sources_by_digest",
    r"INSERT INTO search \(rowid, tag, cite, read_aloud, text\) SELECT doc_id, tag, cite, read_aloud, text "
    r"FROM temp\.pending_search ORDER BY doc_id",
    r"INSERT INTO search \(search\) VALUES \('optimize'\)",
    r"DROP TABLE temp\.pending_search",
    r"DROP TABLE temp\.pending_occurrences",
)

#: Words for features SQLite added after 3.40.0, or that the index has no business using.
NEWER_FEATURES: Final = (
    "STRICT",
    "json",
    "GENERATED",
    "contentless_delete",
    "locale",
    "trigram",
    "unixepoch",
)

#: The FTS5 options the index's table is created with, each in FTS5 well before 3.40.0.
ALLOWED_FTS5_OPTIONS: Final = {
    "content='search_content'",
    "content_rowid='doc_id'",
    "tokenize='porter unicode61 remove_diacritics 2'",
}

#: `sqlite_master` of a built search half, written by hand from the schema in `docs/data/search-index.md`.
#: No index on occurrences by source: format 5 reads an occurrence by its document alone.
EXPECTED_SCHEMA: Final = [
    ("index", "sqlite_autoindex_documents_1", "documents"),
    ("index", "sqlite_autoindex_index_info_1", "index_info"),
    ("table", "documents", "documents"),
    ("table", "index_info", "index_info"),
    ("table", "occurrences", "occurrences"),
    ("table", "search", "search"),
    ("table", "search_config", "search_config"),
    ("table", "search_data", "search_data"),
    ("table", "search_docsize", "search_docsize"),
    ("table", "search_idx", "search_idx"),
    ("table", "sources", "sources"),
    ("view", "search_content", "search_content"),
]

#: `sqlite_master` of a built card half.
EXPECTED_CARD_HALF_SCHEMA: Final = [
    ("index", "sqlite_autoindex_index_info_1", "index_info"),
    ("table", "card_documents", "card_documents"),
    ("table", "index_info", "index_info"),
]


def documents() -> Iterator[SearchDocument]:
    for doc_id in (3, 1, 2):
        yield SearchDocument(
            doc_id=doc_id,
            caselist="hsld26",
            cluster_id=f"{doc_id:064x}",
            event="LD",
            camp=None,
            tag=f"Invented growth claim {doc_id}",
            cite="Okonkwo 26, Invented Journal",
            short_cite="Okonkwo 26",
            read_aloud="Invented growth",
            text=f"Invented growth always ends badly, case {doc_id}",
            completeness="FULL",
            formatting_spans=(IndexedFormattingSpan(RunEmphasis.UNDERLINE, 0, 15),),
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
                    source_sha256=f"{doc_id}" * 64,
                    disclosure="a" * 64,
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
                ),
            ),
        )


def write(path: Path) -> Path:
    sink = SqliteSearchIndexWriter().create(path)
    for document in documents():
        sink.add(document)
    sink.finish()
    return path


def test_search_index_writer_runs_only_statements_sqlite_3_40_has(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    traced: list[str] = []
    connect = sqlite3.connect

    def tracing_connect(*args: Any, **kwargs: Any) -> sqlite3.Connection:
        connection = connect(*args, **kwargs)
        connection.set_trace_callback(traced.append)
        return connection

    monkeypatch.setattr(sqlite3, "connect", tracing_connect)
    write(tmp_path / "index.sqlite")

    sent = [statement for statement in traced if not statement.startswith("--")]
    assert f"PRAGMA application_id = {CARD_HALF_APPLICATION_ID}" in sent, "both halves were traced"
    allowed = [re.compile(rf"^{shape}$", re.DOTALL) for shape in ALLOWED_STATEMENTS]
    refused = [statement for statement in sent if not any(shape.match(statement) for shape in allowed)]
    assert sent, "the trace saw the writer's statements"
    assert refused == []
    assert [word for word in NEWER_FEATURES if any(word in statement for statement in sent)] == []
    assert any("fts5" in statement for statement in sent)


def test_search_index_fts5_table_takes_only_options_3_40_has() -> None:
    created = next(statement for statement in SCHEMA_STATEMENTS if "fts5(" in statement)
    arguments = created.split("fts5(", 1)[1].rstrip(")")
    options = {part.strip() for part in arguments.split(", ") if "=" in part}
    assert options == ALLOWED_FTS5_OPTIONS


@pytest.mark.parametrize(
    ("half", "schema", "application_id"),
    [
        ("search", EXPECTED_SCHEMA, APPLICATION_ID),
        ("card", EXPECTED_CARD_HALF_SCHEMA, CARD_HALF_APPLICATION_ID),
    ],
    ids=["the search half", "the card half"],
)
def test_search_index_file_is_the_schema_written_by_hand(
    tmp_path: Path, half: str, schema: list[tuple[str, str, str]], application_id: int
) -> None:
    written = write(tmp_path / "index.sqlite")
    path = written if half == "search" else card_half_path(written)
    with sqlite3.connect(path) as connection:
        found = connection.execute(
            "SELECT type, name, tbl_name FROM sqlite_master ORDER BY type, name"
        ).fetchall()
        assert found == schema
        assert connection.execute("PRAGMA user_version").fetchone() == (SEARCH_INDEX_FORMAT_VERSION,)
        assert connection.execute("PRAGMA application_id").fetchone() == (application_id,)
        assert connection.execute("PRAGMA freelist_count").fetchone() == (0,)
    header = path.read_bytes()[:100]
    assert header[:16] == b"SQLite format 3\x00"
    assert int.from_bytes(header[16:18], "big") == 4096, "page size"
    assert (header[18], header[19]) == (1, 1), "rollback journal file format, never WAL"
    assert int.from_bytes(header[44:48], "big") == 4, "schema format 4, read by every SQLite since 3.3.0"
    assert int.from_bytes(header[56:60], "big") == 1, "UTF-8"


def with_full_content(path: Path, destination: Path) -> Path:
    """A copy of the search half at `path` whose full-text content is a table holding every column in
    full, as format 4's was, in place of format 5's view: FTS5's own integrity check then compares the
    index with the content it was built from, which the view, leaving cite and read-aloud empty, cannot
    give it. The copy is the check's alone; the index never holds it."""
    shutil.copy(path, destination)
    full = {one.doc_id: one for one in documents()}
    with sqlite3.connect(destination) as connection:
        connection.execute("DROP VIEW search_content")
        connection.execute(
            "CREATE TABLE search_content (doc_id INTEGER PRIMARY KEY, tag, cite, read_aloud, text)"
        )
        connection.executemany(
            "INSERT INTO search_content VALUES (?, ?, ?, ?, ?)",
            [(one.doc_id, one.tag, one.cite, one.read_aloud, one.text) for one in full.values()],
        )
    return destination


def test_search_index_full_text_index_is_the_one_its_full_content_builds(tmp_path: Path) -> None:
    """FTS5's integrity check against every column's content, `rank` 1 so that SQLite since 3.44 also
    compares with the content table (`v1-e39-t35`): the view's empty columns lose nothing searchable."""
    path = write(tmp_path / "index.sqlite")
    with sqlite3.connect(path) as connection:
        connection.create_function("search_index_text", 1, decompress_row, deterministic=True)
        connection.execute("INSERT INTO search (search, rank) VALUES ('integrity-check', 0)")
    with sqlite3.connect(with_full_content(path, tmp_path / "full.sqlite")) as connection:
        connection.execute("INSERT INTO search (search, rank) VALUES ('integrity-check', 1)")
        tampered = connection.execute("SELECT max(doc_id) FROM search_content").fetchone()[0]
        connection.execute("UPDATE search_content SET cite = 'Lindqvist 26' WHERE doc_id = ?", (tampered,))
        with pytest.raises(sqlite3.DatabaseError, match="malformed"):
            connection.execute("INSERT INTO search (search, rank) VALUES ('integrity-check', 1)")


def _lambda_image() -> str:
    """The base image `scripts/tub_deploy.sh` builds from: the one Python `requires-python` allows."""
    declared = tomllib.loads((REPO_ROOT / "packages" / "debate_core" / "pyproject.toml").read_text())
    match = re.fullmatch(r">=(\d+\.\d+),<\d+\.\d+", declared["project"]["requires-python"])
    assert match is not None
    return f"public.ecr.aws/lambda/python:{match.group(1)}"


_CHECK_IN_THE_IMAGE: Final = """
import json
import shutil
import sqlite3
connection = sqlite3.connect("file:/index/index.sqlite?mode=ro", uri=True)
texts = json.load(open("/index/texts.json", encoding="utf-8"))
connection.create_function("search_index_text", 1, lambda stored: texts[stored.hex()], deterministic=True)
print("sqlite", sqlite3.sqlite_version)
print("integrity", connection.execute("PRAGMA integrity_check").fetchone()[0])
cards = sqlite3.connect("file:/index/index-cards.sqlite?mode=ro", uri=True)
print("cards", cards.execute("PRAGMA integrity_check").fetchone()[0])
shutil.copy("/index/full.sqlite", "/tmp/writable.sqlite")
with sqlite3.connect("/tmp/writable.sqlite") as writable:
    writable.execute("INSERT INTO search (search) VALUES ('integrity-check')")
print("fts5", "ok")
rows = connection.execute(
    "SELECT rowid, bm25(search, 4.0, 2.0, 2.0, 1.0), highlight(search, 3, '[', ']'), "
    "snippet(search, 3, '[', ']', '...', 4) FROM search WHERE search MATCH 'growth' ORDER BY rank"
).fetchall()
print("matches", len(rows), rows[0][2])
school = connection.execute("SELECT count(*) FROM search WHERE search MATCH '\\"Maple Grove\\"'")
print("school", school.fetchone()[0])
"""


@pytest.mark.slow
def test_search_index_opens_in_the_lambda_image_sqlite(tmp_path: Path) -> None:
    docker = shutil.which("docker")
    if docker is None:
        pytest.skip("Docker is not installed on this machine")
    image = _lambda_image()
    present = subprocess.run(
        [docker, "image", "inspect", image], capture_output=True, check=False, timeout=30
    )
    if present.returncode != 0:
        pytest.skip(f"{image} is not on this machine; `scripts/tub_deploy.sh dev --dry-run` pulls it")
    mounted = tmp_path / "mounted"
    mounted.mkdir()
    written = write(tmp_path / "index.sqlite")
    # The function opens the decompressed objects, so the check opens what the round trip gives. SQLite
    # 3.40.0's FTS5 integrity check compares with the content table, so it is run on the copy whose
    # content holds every column; the image has no zstd, so its text function reads from here.
    (mounted / "index.sqlite").write_bytes(gzip.decompress(gzip.compress(written.read_bytes())))
    (mounted / "index-cards.sqlite").write_bytes(
        gzip.decompress(gzip.compress(card_half_path(written).read_bytes()))
    )
    with_full_content(written, mounted / "full.sqlite")
    with sqlite3.connect(written) as connection:
        stored = connection.execute("SELECT text FROM documents").fetchall()
    (mounted / "texts.json").write_text(
        json.dumps({blob.hex(): decompress_row(blob) for (blob,) in stored}), encoding="utf-8"
    )
    (mounted / "check.py").write_text(_CHECK_IN_THE_IMAGE, encoding="utf-8")
    run = subprocess.run(
        [
            docker,
            "run",
            "--rm",
            "--pull",
            "never",
            "--network",
            "none",
            "--platform",
            "linux/arm64",
            "--entrypoint",
            "python3",
            "-v",
            f"{mounted}:/index:ro",
            image,
            "/index/check.py",
        ],
        capture_output=True,
        text=True,
        check=False,
        timeout=90,
    )
    assert run.returncode == 0, run.stderr
    lines = dict(line.split(" ", 1) for line in run.stdout.strip().splitlines())
    assert lines["sqlite"] == "3.40.0"
    assert lines["integrity"] == "ok"
    assert lines["cards"] == "ok"
    assert lines["fts5"] == "ok"
    assert lines["matches"].startswith("3 ")
    assert "[growth]" in lines["matches"]
    assert lines["school"] == "0"

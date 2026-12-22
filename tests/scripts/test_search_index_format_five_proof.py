"""`scripts/search_index_format_five_proof.py`: the PM's repeatable proof, on an invented index (`v1-e39-t35`).

The script reads an index of format 1 to 4, writes the same documents as format 5 with the running
writer, and compares the two through the real reader: searches, cards and occurrences. Here the index
is :func:`~debate_core.testing.search_index.format_four_index` of invented documents, so the run takes
seconds; on dev's index it is the operator's (its runbook section says how).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import pytest

from debate_core.testing.search_index import format_four_index, format_three_index
from debate_core.testing.search_index_proof import synthetic_documents

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import search_index_format_five_proof as proof  # noqa: E402


def run(capsys: pytest.CaptureFixture[str], *argv: str) -> tuple[int, dict[str, Any]]:
    code = proof.main(list(argv))
    out = capsys.readouterr().out
    return code, json.loads(out) if out.strip() else {}


@pytest.mark.parametrize("make", [format_four_index, lambda one: format_three_index(format_four_index(one))])
def test_the_proof_finds_every_answer_the_same_and_prints_counts_and_sizes_only(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], make: Any
) -> None:
    documents = synthetic_documents(90)
    index = tmp_path / "published.sqlite"
    index.write_bytes(make(documents))

    code, printed = run(capsys, str(index), str(tmp_path / "work"))

    assert code == 0
    assert printed["proof"]["all_same"] is True
    assert printed["proof"]["documents_same"] == 90
    assert printed["proof"]["occurrences_same"] == sum(len(one.occurrences) for one in documents)
    assert printed["proof"]["searches_same"] > 0
    assert set(printed["sizes"]) == {"published", "search_half", "card_half"}
    for one in printed["sizes"].values():
        assert set(one) == {"sqlite_bytes", "zstd_bytes", "decode_cpu_seconds"}
        assert one["sqlite_bytes"] > one["zstd_bytes"] > 0
    words = {word for one in documents for word in one.text.split()}
    assert not any(word in json.dumps(printed) for word in words)


def test_the_proof_refuses_an_index_that_is_already_format_five(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    documents = synthetic_documents(10)
    index = tmp_path / "published.sqlite"
    index.write_bytes(format_four_index(documents))
    assert run(capsys, str(index), str(tmp_path / "work"))[0] == 0

    code = proof.main([str(tmp_path / "work" / "search-index.sqlite"), str(tmp_path / "again")])

    assert code == 2
    assert "format 1 to 4" in capsys.readouterr().err


def test_the_proof_will_not_write_into_a_work_directory_that_holds_files(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    index = tmp_path / "published.sqlite"
    index.write_bytes(format_four_index(synthetic_documents(10)))
    (tmp_path / "work").mkdir()
    (tmp_path / "work" / "something").write_text("kept")

    assert proof.main([str(index), str(tmp_path / "work")]) == 2
    assert "empty" in capsys.readouterr().err
    assert (tmp_path / "work" / "something").read_text() == "kept"

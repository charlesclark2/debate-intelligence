"""The find test set's split, and what its committed files may hold (v1-e43-t01, rulings 1 and 10)."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Final

import pytest
from tests.evals.find_set.invented_set import sentences_file
from tests.evals.find_set.split import (
    HELD_OUT,
    TUNING,
    check_digests,
    read_sentences,
    split_document,
)
from tests.evals.find_set.stopping import Stop

FOLDER: Final = Path(__file__).resolve().parent
SECRET: Final = b"s" * 32


@pytest.mark.parametrize(
    ("count", "held_out", "tuning"),
    [
        (20, [2, 3, 8, 12, 15, 20], [1, 4, 5, 6, 7, 9, 10, 11, 13, 14, 16, 17, 18, 19]),
        (15, [2, 3, 8, 12, 14, 15], [1, 4, 5, 6, 7, 9, 10, 11, 13]),
    ],
)
def test_the_rule_gives_the_split_the_pm_ruled(count: int, held_out: list[int], tuning: list[int]) -> None:
    """Both lists are the PM's, from the ruling of 2026-12-29."""
    split = split_document(read_sentences(sentences_file(count)), SECRET)

    of = {
        part: [row["number"] for row in split["sentences"] if row["part"] == part]
        for part in (HELD_OUT, TUNING)
    }
    assert of == {HELD_OUT: held_out, TUNING: tuning}


@pytest.mark.parametrize(
    ("changed", "said"),
    [
        ({"doubtful": False}, "sentence 4's doubtful mark"),
        ({"event": "PF"}, "sentence 4 is not LD"),
        ({"topic_id": "policy-2026-27-nhi"}, "sentence 4 does not have the topic"),
        ({"sentence": " "}, "entry 4 of the sentences file has an empty sentence"),
    ],
)
def test_a_sentences_file_that_is_not_as_ruled_is_refused_by_number(
    changed: dict[str, Any], said: str
) -> None:
    with pytest.raises(Stop, match=said):
        read_sentences(sentences_file(20, **changed))


def test_a_changed_sentence_or_random_value_is_not_the_committed_one() -> None:
    sentences = read_sentences(sentences_file(20))
    split = split_document(sentences, SECRET)
    check_digests(sentences, SECRET, split)

    with pytest.raises(Stop, match="not the committed ones: 4$"):
        check_digests(read_sentences(sentences_file(20, sentence="Another one")), SECRET, split)
    with pytest.raises(Stop, match=r"1, 2, .*20$"):
        check_digests(sentences, b"t" * 32, split)


# ------------------------------------------------------------------------------------------------
# What the committed files may hold (ac4)
# ------------------------------------------------------------------------------------------------

KEYS: Final = {
    "format", "sentences", "number", "event", "part", "doubtful", "digest",
    "grades", "version", "count", "ranking_sha256", "searches", "scores", "scored", "nothing_to_find",
    "recall_20", "ndcg_10", "ungraded_top_10", "ungraded_top_20", "completed", "as it ran",
}  # fmt: skip
WORDS: Final = {"LD", "POLICY", "all", "tuning", "held-out", "find-set-split/1", "find-set-baseline/1"}
DIGEST: Final = re.compile(r"[0-9a-f]{64}")


def not_allowed(document: Any) -> int:
    """How many keys and texts of a committed file are not on the lists above."""
    if isinstance(document, dict):
        keys = sum(not (key in KEYS | WORDS or re.fullmatch(r"\d{1,2}", key)) for key in document)
        return keys + sum(not_allowed(value) for value in document.values())
    if isinstance(document, list):
        return sum(not_allowed(value) for value in document)
    return int(isinstance(document, str) and document not in WORDS and not DIGEST.fullmatch(document))


def test_the_committed_find_set_files_hold_numbers_parts_and_digests_alone() -> None:
    """The failure names the file and a count, never what it holds."""
    split = split_document(read_sentences(sentences_file(20)), SECRET)
    assert not_allowed(split) == 0
    split["sentences"][0]["sentence"] = "Kettles whistle"
    assert not_allowed(split) == 2, "a sentence and its key are both seen"

    files = [path for path in FOLDER.iterdir() if path.suffix not in {".py", ".html"} and path.is_file()]
    bad = {path.name: not_allowed(json.loads(path.read_bytes())) for path in files if path.suffix == ".json"}
    assert {path.name for path in files} <= {"split.json", "baseline.json"}, "a file of another name"
    assert not any(bad.values()), f"texts or keys not allowed, by file: {bad}"

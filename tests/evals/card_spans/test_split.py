"""The fixed dev/held-out split (v1-e09-t03; the PM's ruling of 2026-12-02, item 3).

The table below is copied by hand from the ruling, not from `split.json` or from the rule, so the file
and the rule are each checked against what was ruled. Held-out cases are never used to tune a prompt.

The ruling was on version 1 of the golden set, which is frozen (v1-e09-t37). Version 2's split is the same
with `ld-011` retired and `ld-019`, its replacement, held-out by the PM's decision of 2026-12-22. Version 3
adds eleven cards, split by the rule the PM approved on 2026-12-26 before any score on them (v1-e09-t39).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Final

import pytest
from tests.evals.card_spans.golden_set import golden_set_files
from tests.evals.card_spans.split import (
    DEV,
    HELD_OUT,
    SPLIT_FILE,
    SplitCase,
    SplitError,
    assign_split,
    check_covers,
    in_split,
    read_split,
)

REPO_ROOT: Final = Path(__file__).resolve().parents[3]
GOLDEN: Final = REPO_ROOT / "tests" / "fixtures" / "golden_cards"

RULED_HELD_OUT: Final = frozenset(
    {
        "ld-007",
        "ld-011",
        "ld-015",
        "pf-001",
        "pf-003",
        "pf-014",
        "pf-021",
        "pf-035",
        "policy-002",
        "policy-016",
        "policy-005",
    }
)
RULED_DEV: Final = frozenset(
    {
        "ld-003",
        "ld-006",
        "ld-009",
        "ld-013",
        "ld-016",
        "ld-017",
        "pf-004",
        "pf-008",
        "pf-010",
        "pf-011",
        "pf-022",
        "pf-024",
        "pf-026",
        "pf-027",
        "pf-033",
        "policy-003",
        "policy-006",
        "policy-011",
        "policy-014",
        "policy-015",
    }
)

ADDED_HELD_OUT: Final = frozenset({"ld-022", "ld-025", "policy-020", "policy-022"})
ADDED_DEV: Final = frozenset(
    {"ld-020", "ld-021", "ld-023", "ld-024", "policy-018", "policy-019", "policy-021"}
)


def _corpus() -> list[SplitCase]:
    cases = []
    for path in sorted(GOLDEN.glob("*/case.json")):
        case = json.loads(path.read_text(encoding="utf-8"))
        cases.append(
            SplitCase(
                case_id=case["case_id"],
                event=case["event"],
                source_type=case["source_type"],
                snapshot=case["snapshot"]["normalized_text_sha256"],
            )
        )
    return cases


def test_the_frozen_split_is_the_ruled_one() -> None:
    assignments = read_split(golden_set_files(1).split)
    assert {case for case, split in assignments.items() if split == HELD_OUT} == RULED_HELD_OUT
    assert {case for case, split in assignments.items() if split == DEV} == RULED_DEV


def test_the_committed_split_moves_no_case_and_adds_the_new_ones_where_they_were_put() -> None:
    assignments = read_split()
    held_out = {case for case, split in assignments.items() if split == HELD_OUT}
    assert held_out == (RULED_HELD_OUT - {"ld-011"}) | {"ld-019"} | ADDED_HELD_OUT
    assert {case for case, split in assignments.items() if split == DEV} == RULED_DEV | ADDED_DEV


def test_the_rule_gives_the_ruled_split_over_the_corpus_it_was_ruled_on() -> None:
    corpus = [
        SplitCase(case.case_id, case.event, case.source_type, case.record.normalized_text_sha256)
        for case in golden_set_files(1).cases()
    ]
    assert len(corpus) == 31
    assignments = assign_split(corpus)
    assert {case for case, split in assignments.items() if split == HELD_OUT} == RULED_HELD_OUT
    assert {case for case, split in assignments.items() if split == DEV} == RULED_DEV


def test_every_case_in_the_corpus_is_in_exactly_one_split() -> None:
    case_ids = [case.case_id for case in _corpus()]
    check_covers(read_split(), case_ids)
    assert len(case_ids) == len(set(case_ids)) == 42


def test_a_new_case_with_no_split_fails() -> None:
    with pytest.raises(SplitError, match="policy-099"):
        check_covers(read_split(), [*read_split(), "policy-099"])


def test_a_split_naming_a_case_the_corpus_lacks_fails() -> None:
    with pytest.raises(SplitError, match="ld-003"):
        check_covers(read_split(), [case for case in read_split() if case != "ld-003"])


def test_cases_sharing_a_snapshot_go_to_the_same_split() -> None:
    cases = [
        SplitCase("policy-901", "Policy", "news", "one"),
        SplitCase("policy-902", "Policy", "news", "one"),
        SplitCase("policy-903", "Policy", "news", "two"),
        SplitCase("policy-904", "Policy", "news", "three"),
    ]
    assignments = assign_split(cases)
    assert assignments["policy-901"] == assignments["policy-902"]
    assert sorted(assignments.values()).count(HELD_OUT) in (1, 2)


def test_the_duplicate_pair_is_held_out_together() -> None:
    assignments = read_split()
    assert assignments["policy-002"] == assignments["policy-016"] == HELD_OUT


def test_a_split_file_with_an_unknown_split_name_is_refused(tmp_path: Path) -> None:
    document = json.loads(SPLIT_FILE.read_text(encoding="utf-8"))
    document["cases"]["ld-003"] = "tuning"
    bad = tmp_path / "split.json"
    bad.write_text(json.dumps(document), encoding="utf-8")
    with pytest.raises(SplitError, match="ld-003"):
        read_split(bad)


def test_the_dev_run_takes_dev_cases_only_and_all_takes_both() -> None:
    assert in_split(DEV, "dev") and not in_split(HELD_OUT, "dev")
    assert in_split(HELD_OUT, "held-out") and not in_split(DEV, "held-out")
    assert in_split(DEV, "all") and in_split(HELD_OUT, "all")

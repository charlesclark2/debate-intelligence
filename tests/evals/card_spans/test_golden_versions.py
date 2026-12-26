"""The golden set's versions: the earlier ones frozen, `versions.json`, and which files a set is read from
(v1-e09-t37, the PM's rulings Q1 A and Q2 A of 2026-12-22; version 2 frozen by v1-e09-t39).

Each frozen version's two digests are written out here as they were on dev before a card was repaired, so
neither the frozen files nor `versions.json` can move without a failure in this file.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import pytest
from tests.evals.card_spans.card_types import read_card_types
from tests.evals.card_spans.corpus import (
    FIXTURES_DIR,
    TOOL_CUT,
    SetupError,
    group_cases,
    read_corpus,
    read_frozen_corpus,
)
from tests.evals.card_spans.golden_set import (
    CURRENT_VERSION,
    GOLDEN_SETS,
    SPLIT_DIGESTS,
    VERSIONS_FILE,
    GoldenSetError,
    golden_set_digest,
    golden_set_files,
    golden_set_version,
    read_versions,
)
from tests.evals.card_spans.metrics import REPO_ROOT
from tests.evals.card_spans.split import HELD_OUT, read_split, split_digest

VERSION_1 = "7c53dca5eab9522f07df703e98dd21c2fe2e20f79c0e5c52b68217debed54b59"
VERSION_1_SPLIT = "0ed2ad971d5bd4c76bc61a5c8f01149ee04c7856fb4049d3cbaafd9d11105821"
VERSION_2 = "0000ac5592da3bb73bf688ac281e1334f4fa0f04e9e39d4d27e83ebb9bbc5212"
VERSION_2_SPLIT = "7b4716615bf5c2c0eb1fcc995addb62b7ffddff40257bf7861cdbd52cd8b9b4f"
FROZEN = {
    version: REPO_ROOT / "tests" / "evals" / "card_spans" / "golden_sets" / f"version-{version}"
    for version in (1, 2)
}
FROZEN_FILES = {
    1: {
        "cases.json": "75875968d4257d5e5afd0937747039fa8b723784dab7eabc205dffb134e023aa",
        "split.json": VERSION_1_SPLIT,
        "card_types.json": "1d58b3fbc1af9d181203e305444e8344102757a37086c1070171dd3d4f7573f9",
    },
    2: {
        "cases.json": "5f322baf86aded078b2748e6a0e24df077460944f2301613ffa14d5129b98324",
        "split.json": VERSION_2_SPLIT,
        "card_types.json": "e956c297f186e2404c216a50aac2eb373a9993be7fbfa6f7c77cc3276af76955",
    },
}
"""The frozen files byte for byte: the two digests above do not cover the highlighting or the strata."""
REPORTS = REPO_ROOT / "tests" / "evals" / "baselines" / "card_spans"
CASE_KEYS = {
    "case_id",
    "event",
    "source_type",
    "research_need",
    "snapshot",
    "segments",
    "underline",
    "highlight",
}


@pytest.mark.parametrize(
    ("version", "digest", "split"), [(1, VERSION_1, VERSION_1_SPLIT), (2, VERSION_2, VERSION_2_SPLIT)]
)
def test_a_frozen_version_is_the_set_its_reports_were_scored_on(
    version: int, digest: str, split: str
) -> None:
    """Never edit these files: a changed offset, need, type or split fails here. Read from the folder itself,
    since a version is frozen before the next one is current."""
    cases = read_frozen_corpus(FROZEN[version] / "cases.json")

    assert golden_set_digest(cases, read_card_types(FROZEN[version] / "card_types.json")) == digest
    assert split_digest(FROZEN[version] / "split.json") == split
    assert (GOLDEN_SETS[version], SPLIT_DIGESTS[version]) == (digest, split)
    assert (len(cases), len(group_cases(cases))) == (31, 30)
    assert set(read_split(FROZEN[version] / "split.json")) == {case.case_id for case in cases}


@pytest.mark.parametrize("version", FROZEN)
def test_no_byte_of_a_frozen_version_has_changed(version: int) -> None:
    assert {
        path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in FROZEN[version].iterdir()
    } == FROZEN_FILES[version]


@pytest.mark.parametrize(("version", "tool_cuts"), [(1, set()), (2, {"ld-019"})])
def test_a_frozen_version_holds_no_evidence_text_and_no_cite_and_keeps_its_tool_cuts(
    version: int, tool_cuts: set[str]
) -> None:
    """Version 2's reports print held-out selection F1 without `ld-019`: a replay needs to know why."""
    document = json.loads((FROZEN[version] / "cases.json").read_text(encoding="utf-8"))
    cases = read_frozen_corpus(FROZEN[version] / "cases.json")

    assert {frozenset(set(case) - {"selection_origin"}) for case in document["cases"]} == {
        frozenset(CASE_KEYS)
    }
    assert all(case.cite == {} for case in cases)
    assert {case.case_id for case in cases if case.selection_origin == TOOL_CUT} == tool_cuts


def test_the_current_version_is_the_corpus_and_split_of_this_checkout() -> None:
    files = golden_set_files(CURRENT_VERSION)

    assert max(GOLDEN_SETS) == CURRENT_VERSION
    assert [case.case_id for case in files.cases()] == [case.case_id for case in read_corpus(FIXTURES_DIR)]
    assert golden_set_digest(files.cases(), read_card_types(files.card_types)) == GOLDEN_SETS[CURRENT_VERSION]
    assert split_digest(files.split) == SPLIT_DIGESTS[CURRENT_VERSION]


def test_version_2_is_version_1_with_five_held_out_cards_changed_and_no_case_moved() -> None:
    first, second = golden_set_files(1), golden_set_files(2)
    before, after = read_split(first.split), read_split(second.split)
    old = {case.case_id: case for case in first.cases()}
    new = {case.case_id: case for case in second.cases()}

    assert set(old) - set(new) == {"ld-011"}
    assert set(new) - set(old) == {"ld-019"}
    assert after == {case: split for case, split in before.items() if case != "ld-011"} | {"ld-019": HELD_OUT}
    changed = {
        case_id
        for case_id in set(old) & set(new)
        if (old[case_id].research_need, old[case_id].record, old[case_id].coach)
        != (new[case_id].research_need, new[case_id].record, new[case_id].coach)
    }
    assert changed == {"ld-007", "pf-001", "pf-003", "pf-021"}
    assert {before[case_id] for case_id in changed} == {HELD_OUT}
    assert read_card_types(second.card_types)["ld-019"].card_type == "uniqueness"


def test_version_3_is_version_2_with_eight_cards_repaired_eleven_added_and_no_case_moved() -> None:
    second, third = golden_set_files(2), golden_set_files(3)
    before, after = read_split(second.split), read_split(third.split)
    old = {case.case_id: case for case in second.cases()}
    new = {case.case_id: case for case in third.cases()}
    types_before, types_after = read_card_types(second.card_types), read_card_types(third.card_types)

    assert {case_id: after[case_id] for case_id in before} == before
    assert {case_id: types_after[case_id] for case_id in types_before} == types_before
    assert len(set(new) - set(old)) == 11
    assert all(new[case_id].selection_origin != TOOL_CUT for case_id in set(new) - set(old))
    asked_again = {case_id for case_id in old if old[case_id].research_need != new[case_id].research_need}
    relabelled = {case_id for case_id in old if old[case_id].coach != new[case_id].coach}
    assert asked_again == {"ld-003", "ld-013", "pf-022"}
    assert asked_again | relabelled == asked_again | {"ld-016", "ld-017", "pf-001", "pf-010", "pf-026"}
    assert {case_id for case_id in old if old[case_id].record != new[case_id].record} == set()


def test_every_committed_report_was_scored_on_a_listed_version_and_its_split() -> None:
    """What CI did not see before: a label changed with no new version leaves a report no set to replay on."""
    unlisted = []
    for path in sorted(REPORTS.glob("*.json")):
        run = json.loads(path.read_text(encoding="utf-8"))["run"]
        version = golden_set_version(run.get("golden_set") or VERSION_1)
        if version is None or run["split_digest"] != SPLIT_DIGESTS[version]:
            unlisted.append(path.name)

    assert unlisted == []


def _versions(**changes: Any) -> dict[str, Any]:
    document: dict[str, Any] = {
        "format": "card-span-golden-sets/1",
        "current": 2,
        "versions": {
            "1": {"golden_set": "a" * 64, "split_digest": "b" * 64},
            "2": {"golden_set": "c" * 64, "split_digest": "d" * 64},
        },
    }
    return document | changes


def _written(tmp_path: Path, document: object) -> Path:
    path = tmp_path / "versions.json"
    path.write_text(json.dumps(document), encoding="utf-8")
    return path


def test_the_versions_file_is_read_by_number(tmp_path: Path) -> None:
    versions = read_versions(_written(tmp_path, _versions()))

    assert versions.current == 2
    assert versions.golden_sets == {1: "a" * 64, 2: "c" * 64}
    assert versions.split_digests == {1: "b" * 64, 2: "d" * 64}
    assert read_versions(VERSIONS_FILE).golden_sets == dict(GOLDEN_SETS)


@pytest.mark.parametrize(
    "document",
    [
        pytest.param([], id="not-an-object"),
        pytest.param(_versions(format="other/1"), id="another-format"),
        pytest.param(_versions(current=3), id="current-not-listed"),
        pytest.param(_versions(current=1), id="current-not-the-last"),
        pytest.param(_versions(versions={"2": _versions()["versions"]["2"]}), id="a-gap"),
        pytest.param(
            _versions(versions={"1": {"golden_set": "a" * 64}, "2": _versions()["versions"]["2"]}),
            id="no-split-digest",
        ),
        pytest.param(
            _versions(versions=dict.fromkeys(("1", "2"), _versions()["versions"]["1"])), id="one-digest-twice"
        ),
        pytest.param(
            _versions(
                versions={"1": _versions()["versions"]["1"], "2": {"golden_set": "c", "split_digest": "d"}}
            ),
            id="not-a-digest",
        ),
    ],
)
def test_a_versions_file_that_does_not_say_which_set_is_which_is_refused(
    tmp_path: Path, document: object
) -> None:
    with pytest.raises(GoldenSetError):
        read_versions(_written(tmp_path, document))


def test_a_missing_versions_file_and_an_unknown_version_are_refused(tmp_path: Path) -> None:
    with pytest.raises(GoldenSetError, match="versions.json"):
        read_versions(tmp_path / "versions.json")
    with pytest.raises(GoldenSetError, match="version 9"):
        golden_set_files(9)
    assert golden_set_version("f" * 64) is None


def test_a_frozen_file_that_is_not_one_is_refused(tmp_path: Path) -> None:
    path = tmp_path / "cases.json"
    path.write_text(json.dumps({"format": "card-span-golden-cases/1", "cases": [{"case_id": "ld-901"}]}))
    with pytest.raises(SetupError, match="cases.json"):
        read_frozen_corpus(path)
    path.write_text(json.dumps({"format": "other/1", "cases": []}))
    with pytest.raises(SetupError, match="cases.json"):
        read_frozen_corpus(path)

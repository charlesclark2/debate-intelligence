"""The cite gold file: read strictly, and matching the golden corpus case for case (v1-e09-t20).

Every expected value below is written by hand from the entries the tests write.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from tests.evals.card_spans.corpus import group_cases
from tests.evals.card_spans.golden_set import golden_set_files
from tests.evals.cites.gold import (
    CITE_GOLDEN_VERSION,
    GOLD_FILE,
    GOLD_FORMAT,
    CiteGold,
    CiteGoldError,
    check_cards,
    check_covers,
    read_gold,
)

VALID: dict[str, Any] = {
    "authors": ["Dana Whitfield", "Ravi Okafor"],
    "date": "2026-03",
    "title": "Tidal power and the grid",
    "publication": ["Coastal Review", "The Coastal Review"],
    "quals_keys": [["senior fellow", "fellow"], ["harbor institute"]],
    "note": "Invented.",
    "confirmed": True,
}


def write(tmp_path: Path, cases: dict[str, Any], document_format: str = GOLD_FORMAT) -> Path:
    path = tmp_path / "cite_gold.json"
    path.write_text(json.dumps({"format": document_format, "cases": cases}), encoding="utf-8")
    return path


def test_an_entry_is_read_into_its_fields(tmp_path: Path) -> None:
    gold = read_gold(write(tmp_path, {"ld-901": VALID}))
    assert gold == {
        "ld-901": CiteGold(
            case_id="ld-901",
            authors=("Dana Whitfield", "Ravi Okafor"),
            date="2026-03",
            title="Tidal power and the grid",
            publication=("Coastal Review", "The Coastal Review"),
            quals_keys=(("senior fellow", "fellow"), ("harbor institute",)),
            note="Invented.",
            confirmed=True,
        )
    }


def test_an_organization_author_with_its_other_names_and_no_quals_is_read(tmp_path: Path) -> None:
    entry = {
        **VALID,
        "authors": ["Harbor Institute"],
        "organization": True,
        "author_aliases": ["HI"],
        "quals_keys": [],
        "confirmed": False,
    }
    gold = read_gold(write(tmp_path, {"pf-901": entry}))["pf-901"]
    assert (gold.organization, gold.author_aliases, gold.quals_keys, gold.confirmed) == (
        True,
        ("HI",),
        (),
        False,
    )


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"date": "2026-13"}, "not a calendar date"),
        ({"date": "2026-02-30"}, "not a calendar date"),
        ({"date": "2026-3-5"}, "YYYY, YYYY-MM or YYYY-MM-DD"),
        ({"date": "Fall 2024"}, "YYYY, YYYY-MM or YYYY-MM-DD"),
        ({"authors": []}, "authors must be a non-empty list"),
        ({"authors": ["  "]}, "every authors entry must be non-empty text"),
        ({"publication": []}, "publication must be a non-empty list"),
        ({"title": ""}, "title must be non-empty text"),
        ({"quals_keys": "senior fellow"}, "quals_keys must be a list"),
        ({"quals_keys": [[]]}, "quals_keys wording must be a non-empty list"),
        ({"author_aliases": ["DW"]}, "only an organization author has aliases"),
        ({"confirmed": "yes"}, "must be true or false"),
        ({"shortcite": "Whitfield 26"}, "unknown keys shortcite"),
    ],
)
def test_a_malformed_entry_is_refused_naming_its_case(
    tmp_path: Path, change: dict[str, Any], message: str
) -> None:
    with pytest.raises(CiteGoldError) as caught:
        read_gold(write(tmp_path, {"ld-901": {**VALID, **change}}))
    assert "ld-901" in str(caught.value)
    assert message in str(caught.value)


def test_a_file_of_another_format_is_refused(tmp_path: Path) -> None:
    with pytest.raises(CiteGoldError):
        read_gold(write(tmp_path, {"ld-901": VALID}, document_format="card-span-split/1"))


def test_the_gold_must_name_exactly_the_corpus_cases() -> None:
    gold = {"ld-901": CiteGold("ld-901", ("A B",), "2026", "T", ("P",), ())}
    check_covers(gold, ["ld-901"])
    with pytest.raises(CiteGoldError) as caught:
        check_covers(gold, ["ld-901", "pf-901"])
    assert "missing pf-901" in str(caught.value)
    with pytest.raises(CiteGoldError) as caught:
        check_covers(gold, [])
    assert "not in the corpus ld-901" in str(caught.value)


def test_the_cases_of_one_card_must_carry_the_same_gold() -> None:
    first = CiteGold("policy-901", ("A B",), "2026", "T", ("P",), (("x",),), note="one card")
    same_but_its_note = CiteGold("policy-902", ("A B",), "2026", "T", ("P",), (("x",),), note="the other")
    other_date = CiteGold("policy-902", ("A B",), "2025", "T", ("P",), (("x",),))
    check_cards({"policy-901": first, "policy-902": same_but_its_note}, [("policy-901", "policy-902")])
    with pytest.raises(CiteGoldError) as caught:
        check_cards({"policy-901": first, "policy-902": other_date}, [("policy-901", "policy-902")])
    assert "policy-901, policy-902" in str(caught.value)


def test_the_committed_gold_names_every_case_of_version_1_and_no_other_each_confirmed() -> None:
    """The cite set stays on version 1 of the golden set (the PM's ruling Q9 A of 2026-12-22), and says so."""
    cases = golden_set_files(CITE_GOLDEN_VERSION).cases()
    assert json.loads(GOLD_FILE.read_text(encoding="utf-8"))["golden_set_version"] == CITE_GOLDEN_VERSION == 1
    gold = read_gold()
    check_covers(gold, [case.case_id for case in cases])
    check_cards(gold, [[case.case_id for case in group.cases] for group in group_cases(cases)])
    assert len(gold) == 31
    assert [case_id for case_id, entry in gold.items() if not entry.confirmed] == []

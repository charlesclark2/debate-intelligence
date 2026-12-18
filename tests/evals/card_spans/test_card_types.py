"""Each golden case's card type: the committed file, and how it is read (v1-e09-t15)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from tests.evals.card_spans.card_types import (
    CARD_TYPES,
    ROLE_OF_TYPE,
    CardType,
    CardTypeError,
    check_covers,
    read_card_types,
    type_of_card,
)
from tests.evals.card_spans.corpus import FIXTURES_DIR, group_cases, read_corpus

from debate_core.evidence.selection_contract import ArgumentRole


def test_the_six_types_are_the_research_s_and_four_have_a_role_the_model_can_name() -> None:
    assert CARD_TYPES == ("uniqueness", "link", "internal-link", "impact", "answers", "kritik")
    assert sorted(ROLE_OF_TYPE.values()) == sorted(role.value for role in ArgumentRole)
    assert set(ROLE_OF_TYPE) == {"uniqueness", "link", "internal-link", "impact"}


def test_the_committed_file_types_every_golden_case_and_no_other() -> None:
    types = read_card_types()
    cases = read_corpus(FIXTURES_DIR)

    check_covers(types, [case.case_id for case in cases])
    assert {entry.card_type for entry in types.values()} <= set(CARD_TYPES)
    for group in group_cases(cases):
        type_of_card(group.case_ids, types)


def _write(tmp_path: Path, document: dict[str, Any]) -> Path:
    path = tmp_path / "card_types.json"
    path.write_text(json.dumps(document), encoding="utf-8")
    return path


def _document(**cases: Any) -> dict[str, Any]:
    return {"format": "card-span-card-types/1", "cases": cases}


def test_a_file_is_read_as_each_case_s_type_and_whether_the_coach_confirmed_it(tmp_path: Path) -> None:
    path = _write(
        tmp_path,
        _document(
            **{
                "ld-1": {"card_type": "link", "confirmed": True},
                "pf-1": {"card_type": "kritik", "confirmed": False},
            }
        ),
    )
    assert read_card_types(path) == {"ld-1": CardType("link", True), "pf-1": CardType("kritik", False)}


@pytest.mark.parametrize(
    ("document", "named"),
    [
        ({"format": "card-span-split/1", "cases": {}}, "card-span-card-types/1"),
        (_document(**{"ld-1": {"card_type": "warrant", "confirmed": False}}), "ld-1"),
        (_document(**{"ld-1": {"card_type": "link", "confirmed": "yes"}}), "ld-1"),
        (_document(**{"ld-1": {"card_type": "link"}}), "ld-1"),
        (_document(**{"ld-1": "link"}), "ld-1"),
    ],
)
def test_a_file_that_is_not_a_card_types_file_is_refused_naming_what_is_wrong(
    tmp_path: Path, document: dict[str, Any], named: str
) -> None:
    with pytest.raises(CardTypeError, match=named):
        read_card_types(_write(tmp_path, document))


def test_an_unreadable_file_is_refused(tmp_path: Path) -> None:
    with pytest.raises(CardTypeError):
        read_card_types(tmp_path / "missing.json")


def test_the_file_must_name_exactly_the_corpus_s_cases() -> None:
    types = {"ld-1": CardType("link", False), "ld-2": CardType("impact", False)}

    check_covers(types, ["ld-1", "ld-2"])
    with pytest.raises(CardTypeError, match="pf-3"):
        check_covers(types, ["ld-1", "ld-2", "pf-3"])
    with pytest.raises(CardTypeError, match="ld-2"):
        check_covers(types, ["ld-1"])


def test_a_duplicate_pair_is_one_card_of_one_type_confirmed_only_when_both_are() -> None:
    types = {
        "policy-1": CardType("impact", True),
        "policy-2": CardType("impact", False),
        "policy-3": CardType("link", True),
    }

    assert type_of_card(("policy-1",), types) == CardType("impact", True)
    assert type_of_card(("policy-1", "policy-2"), types) == CardType("impact", False)
    with pytest.raises(CardTypeError, match="policy-1, policy-3"):
        type_of_card(("policy-1", "policy-3"), types)

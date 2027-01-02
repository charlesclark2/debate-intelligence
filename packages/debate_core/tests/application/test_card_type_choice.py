"""The card type a cut is cut for, from what the debater gives: never guessed (v1-e09-t17, Q19 A).

The PM's ruling Q19 A (2026-12-17):

* `search --auto-cut`: an argument of the kritik family gives kritik, whatever the need. Otherwise a need
  named for a card type gives that type (answers in any family). Any other need gives none.
* `cut`: `--type` gives the type. An `--argument` the taxonomy resolves to a kritik-family argument, by id
  or alias, gives kritik. Free-text `--need` gives none. A `--type` that contradicts a kritik `--argument`
  is refused.
* `daily --auto-cut` stays untyped: `batch_need`, which daily's digest shares, gives no type.

The rules run on the committed taxonomy, so a family or need it renames shows here.
"""

from __future__ import annotations

from pathlib import Path
from typing import Final

import pytest

from debate_core.application.batch_cut_service import batch_need, typed_batch_need
from debate_core.application.card_type_choice import (
    CardTypeContradiction,
    cut_card_type,
    find_card_type,
    search_card_type,
)
from debate_core.application.query_expansion import ARGUMENT_TAXONOMY_PATH, load_argument_taxonomy
from debate_core.domain.argument_taxonomy import ArgumentTaxonomy
from debate_core.domain.search import ExpandedQuery, QueryOrigin, SearchExpansion, WindowSource
from debate_core.evidence.card_types import CardType

REPOSITORY_ROOT: Final = Path(__file__).resolve().parents[4]


@pytest.fixture(scope="module")
def taxonomy() -> ArgumentTaxonomy:
    return load_argument_taxonomy(REPOSITORY_ROOT / ARGUMENT_TAXONOMY_PATH)


def expansion(taxonomy: ArgumentTaxonomy, argument: str, need: str) -> SearchExpansion:
    return SearchExpansion(
        taxonomy_version=taxonomy.taxonomy_version,
        argument=argument,
        need=need,
        variables={"query": "health insurance", "topic": "health insurance"},
        queries=(
            ExpandedQuery(
                query="health insurance",
                origin=QueryOrigin.TEMPLATE,
                template_id=f"{argument}/{need}/1",
                template="{query}",
                window=WindowSource.NEED,
            ),
        ),
    )


# --------------------------------------------------------------------------------------------
# search --auto-cut: from --argument and --need, the taxonomy's ids
# --------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("argument", "need", "card_type"),
    [
        ("politics-da", "uniqueness", CardType.UNIQUENESS),
        ("politics-da", "link", CardType.LINK),
        ("politics-da", "internal-link", CardType.INTERNAL_LINK),
        ("politics-da", "impact", CardType.IMPACT),
        ("politics-da", "answers", CardType.ANSWERS),
        ("heg", "impact", CardType.IMPACT),
        ("util", "answers", CardType.ANSWERS),
        ("theory", "answers", CardType.ANSWERS),
    ],
)
def test_a_search_need_named_for_a_card_type_gives_that_card_type(
    taxonomy: ArgumentTaxonomy, argument: str, need: str, card_type: CardType
) -> None:
    assert search_card_type(taxonomy, expansion(taxonomy, argument, need)) is card_type


@pytest.mark.parametrize("need", ["link", "impact", "alternative", "framework", "answers"])
@pytest.mark.parametrize("argument", ["cap-k", "security-k"])
def test_a_kritik_family_argument_gives_kritik_card_type_whatever_the_need(
    taxonomy: ArgumentTaxonomy, argument: str, need: str
) -> None:
    assert search_card_type(taxonomy, expansion(taxonomy, argument, need)) is CardType.KRITIK


@pytest.mark.parametrize(
    ("argument", "need"),
    [
        ("util", "framework-good"),
        ("theory", "interpretation"),
        ("theory", "standards"),
        ("theory", "voters"),
    ],
)
def test_a_search_need_that_is_no_card_type_gives_no_card_type(
    taxonomy: ArgumentTaxonomy, argument: str, need: str
) -> None:
    assert search_card_type(taxonomy, expansion(taxonomy, argument, need)) is None


def test_every_counterplan_need_but_answers_gives_no_card_type(taxonomy: ArgumentTaxonomy) -> None:
    counterplan = next(argument for argument in taxonomy.arguments if argument.kind.value == "cp")
    needs = [need.id for need in taxonomy.family_of(counterplan).needs]

    typed = {need: search_card_type(taxonomy, expansion(taxonomy, counterplan.id, need)) for need in needs}

    assert typed == {
        "solvency": None,
        "net-benefit": None,
        "competition": None,
        "answers": CardType.ANSWERS,
    }


def test_auto_cut_s_need_carries_the_card_type_and_is_otherwise_the_untyped_need(
    taxonomy: ArgumentTaxonomy,
) -> None:
    searched = expansion(taxonomy, "politics-da", "link")

    typed = typed_batch_need(taxonomy, searched, "health insurance")
    untyped = batch_need(taxonomy, searched, "health insurance")

    assert typed.card_type is CardType.LINK
    assert (typed.argument, typed.need, typed.heading) == (untyped.argument, untyped.need, untyped.heading)


def test_the_need_daily_shares_with_search_carries_no_card_type(taxonomy: ArgumentTaxonomy) -> None:
    """`daily --auto-cut` stays untyped (Q19 A): its digest builds its needs with `batch_need`."""
    assert (
        batch_need(taxonomy, expansion(taxonomy, "politics-da", "link"), "health insurance").card_type is None
    )


def test_a_find_s_reading_gives_the_card_type_a_search_gives_and_none_when_it_names_nothing(
    taxonomy: ArgumentTaxonomy,
) -> None:
    """One rule for both (v1-e43-t09, the PM's ruling 1 of 2026-12-31), over every pair a reading may name."""
    pairs = [(one.id, need.id) for one in taxonomy.arguments for need in taxonomy.family_of(one).needs]

    found = {pair: find_card_type(taxonomy, *pair) for pair in pairs}

    assert found == {pair: search_card_type(taxonomy, expansion(taxonomy, *pair)) for pair in pairs}
    assert set(found.values()) == {None, *CardType}
    for missing in ((None, None), ("cap-k", None), (None, "link")):
        assert find_card_type(taxonomy, *missing) is None


# --------------------------------------------------------------------------------------------
# cut: from --type and --argument, free text
# --------------------------------------------------------------------------------------------


@pytest.mark.parametrize("given", [None, *CardType])
def test_cut_with_an_argument_the_taxonomy_does_not_know_keeps_the_card_type_given(
    taxonomy: ArgumentTaxonomy, given: CardType | None
) -> None:
    assert cut_card_type(taxonomy, "De-extinction DA", given) is given


@pytest.mark.parametrize("given", [None, *CardType])
def test_cut_with_no_argument_keeps_the_card_type_given(
    taxonomy: ArgumentTaxonomy, given: CardType | None
) -> None:
    assert cut_card_type(taxonomy, None, given) is given


@pytest.mark.parametrize("argument", ["politics-da", "Politics DA", "heg"])
def test_cut_with_an_argument_outside_the_kritik_family_keeps_the_card_type_given(
    taxonomy: ArgumentTaxonomy, argument: str
) -> None:
    assert cut_card_type(taxonomy, argument, None) is None
    assert cut_card_type(taxonomy, argument, CardType.IMPACT) is CardType.IMPACT


@pytest.mark.parametrize("argument", ["cap-k", "Cap K", "security-k"])
@pytest.mark.parametrize("given", [None, CardType.KRITIK])
def test_cut_with_a_kritik_argument_gives_kritik_card_type(
    taxonomy: ArgumentTaxonomy, argument: str, given: CardType | None
) -> None:
    assert cut_card_type(taxonomy, argument, given) is CardType.KRITIK


def test_cut_finds_a_kritik_argument_by_its_alias(taxonomy: ArgumentTaxonomy) -> None:
    aliased = next(
        argument for argument in taxonomy.arguments if argument.kind.value == "k" and argument.aliases
    )

    assert cut_card_type(taxonomy, aliased.aliases[0], None) is CardType.KRITIK


@pytest.mark.parametrize("given", [card_type for card_type in CardType if card_type is not CardType.KRITIK])
def test_cut_refuses_a_card_type_a_kritik_argument_contradicts(
    taxonomy: ArgumentTaxonomy, given: CardType
) -> None:
    with pytest.raises(CardTypeContradiction) as refused:
        cut_card_type(taxonomy, "cap-k", given)

    message = str(refused.value)
    assert f"--type {given.value}" in message
    assert "cap-k" in message
    assert "kritik" in message

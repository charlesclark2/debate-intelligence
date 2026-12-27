"""The pass rule for card.markup 2.3.0, fixed before its recordings (v1-e09-t54).

The cards are invented positions. No golden card's text is read.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Any

import pytest
from tests.evals.card_spans import split as splits
from tests.evals.card_spans.corpus import SetupError
from tests.evals.card_spans.sentence_choice_rule import (
    LONGER_CARDS,
    TODAY,
    CardMarks,
    Figures,
    figures_of,
    judge,
    listed_sentences,
)

JUST_PASSES = Figures(
    precision=0.497,
    recall=0.580,
    f1=0.485,
    longer_recall_in_cut=0.632,
    longer_precision=0.441,
    shorter_precision=0.525,
    shorter_recall=0.718,
    share=0.473,
    cards_above=("ld-006", "ld-016", "ld-017", "ld-003", "ld-009", "pf-026", "pf-027"),
)
"""Every figure on its limit, as the report prints the limits."""

LONGER, SHORTER = "ld-016", "ld-003"


def failed(figures: Figures) -> list[int]:
    return [one.number for one in judge(figures) if not one.holds]


def positions(start: int, end: int) -> frozenset[int]:
    return frozenset(range(start, end))


def test_an_arm_on_every_limit_passes_and_today_s_pair_does_not() -> None:
    assert failed(JUST_PASSES) == []
    assert failed(TODAY) == [1, 4, 6]


@pytest.mark.parametrize(
    ("change", "condition"),
    [
        ({"precision": 0.496}, 1),
        ({"recall": 0.579}, 2),
        ({"f1": 0.484}, 2),
        ({"longer_recall_in_cut": 0.631}, 3),
        ({"longer_precision": 0.440}, 3),
        ({"shorter_precision": 0.524}, 4),
        ({"shorter_recall": 0.717}, 4),
        ({"share": 0.474}, 5),
        ({"cards_above": (*JUST_PASSES.cards_above, "pf-033")}, 6),
        ({"cards_above": ("ld-006", "ld-016", "ld-017", "ld-020")}, 6),
        ({"whole_cuts": 1}, 7),
        ({"lost_cards": 1}, 7),
    ],
)
def test_one_figure_past_its_limit_fails_that_condition_alone(change: dict[str, Any], condition: int) -> None:
    assert failed(replace(JUST_PASSES, **change)) == [condition]


def test_a_low_share_is_no_failure() -> None:
    assert failed(replace(JUST_PASSES, share=0.200)) == []


def test_a_listed_sentence_counts_neither_for_nor_against_and_only_in_conditions_1_to_4() -> None:
    """The coach marks 0 to 40 of a cut of 100, and 30 to 40 is a listed sentence."""
    listed = positions(30, 40)
    card = CardMarks(positions(0, 100), positions(0, 20) | positions(40, 60), positions(0, 40), listed)
    marks_it = replace(card, tool=card.tool | listed)

    without, with_it = (figures_of({LONGER: [one] * 3, SHORTER: [one] * 3}) for one in (card, marks_it))
    plain = figures_of({LONGER: [marks_it] * 3, SHORTER: [marks_it] * 3}, leave_out=False)

    assert (without.precision, without.recall, without.longer_recall_in_cut) == (0.5, 0.667, 0.667)
    assert replace(with_it, share=without.share) == without
    assert (without.share, with_it.share) == (0.4, 0.5)
    assert (plain.precision, plain.recall) == (0.6, 0.75)


def test_each_card_counts_once_and_its_samples_are_averaged() -> None:
    cut, coach = positions(0, 100), positions(0, 50)
    right, wrong = CardMarks(cut, coach, coach), CardMarks(cut, positions(50, 100), coach)
    whole, lost = CardMarks(cut, cut, coach), CardMarks(frozenset(), frozenset(), coach, lost=True)

    figures = figures_of({LONGER: [right, right, wrong], SHORTER: [whole, whole, lost]})

    assert (figures.longer_precision, figures.shorter_precision) == (0.667, 0.333)
    assert figures.precision == 0.5
    assert (figures.cards_above, figures.whole_cuts, figures.lost_cards) == ((SHORTER,), 2, 1)


def test_an_arm_with_a_missing_sample_is_refused() -> None:
    card = CardMarks(positions(0, 10), positions(0, 5), positions(0, 5))

    with pytest.raises(SetupError, match="ld-003 has 2 samples, not 3"):
        figures_of({LONGER: [card] * 3, SHORTER: [card] * 2})


def test_the_longer_cards_and_the_listed_sentences_are_all_on_dev() -> None:
    """A held-out card in either would be a held-out label read before its recording."""
    split = splits.read_split()

    assert {split[case_id] for case_id in (*LONGER_CARDS, *listed_sentences())} == {"dev"}
    assert sum(len(places) for places in listed_sentences().values()) == 28

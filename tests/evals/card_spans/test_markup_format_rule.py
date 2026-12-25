"""The six conditions for bringing a new markup format to the PM, each at its edge (v1-e09-t18, ruling Q6)."""

from __future__ import annotations

from dataclasses import replace

import pytest
from tests.evals.card_spans.markup_format_rule import (
    MAXIMUM_LONG_STRETCHES_MID_SENTENCE,
    MAXIMUM_REFUSED_CUTS,
    MINIMUM_HELD_OUT_DIFFERENCE,
    SAMPLES_PER_CARD,
    FormatFigures,
    judge,
    verdict,
)
from tests.evals.card_spans.paired_comparison import PairedResult


def _paired(difference: float, low: float, high: float) -> PairedResult:
    return PairedResult(30, 30, (3, 3), (3, 3), 0.4, 0.4 + difference, difference, low, high)


GOOD = FormatFigures(
    underline_f1=_paired(0.08, 0.02, 0.14),
    against_finished=_paired(0.03, -0.02, 0.08),
    underline_recall=_paired(0.05, -0.01, 0.11),
    held_out_underline_f1=_paired(0.01, -0.09, 0.11),
    long_mid_sentence=0.40,
    refused_cuts=2,
    cards_with_unsupported_text=0,
)


def _failed(figures: FormatFigures) -> list[int]:
    return [clause.number for clause in judge(figures) if not clause.holds]


def test_the_thresholds_are_the_ones_the_pm_ruled_on_2026_12_22() -> None:
    assert (
        SAMPLES_PER_CARD,
        MINIMUM_HELD_OUT_DIFFERENCE,
        MAXIMUM_LONG_STRETCHES_MID_SENTENCE,
        MAXIMUM_REFUSED_CUTS,
    ) == (3, 0.0, 0.55, 3)


def test_all_six_hold_and_the_move_is_still_the_pm_s() -> None:
    assert _failed(GOOD) == []
    assert [clause.number for clause in judge(GOOD)] == [1, 2, 3, 4, 5, 6]
    assert verdict(GOOD) == "All six clauses hold: the dev move may be put to the PM."


@pytest.mark.parametrize(
    ("figures", "failed"),
    [
        pytest.param(replace(GOOD, underline_f1=_paired(0.05, 0.0, 0.1)), [1], id="1-touches-zero"),
        pytest.param(replace(GOOD, against_finished=_paired(0.0, -0.05, 0.05)), [2], id="2-no-higher"),
        pytest.param(replace(GOOD, against_finished=_paired(0.001, -0.05, 0.05)), [], id="2-just-higher"),
        pytest.param(replace(GOOD, underline_recall=_paired(-0.05, -0.1, -0.001)), [3], id="3-worse"),
        pytest.param(replace(GOOD, underline_recall=_paired(-0.05, -0.1, 0.0)), [], id="3-not-resolved"),
        pytest.param(replace(GOOD, held_out_underline_f1=_paired(-0.001, -0.1, 0.1)), [4], id="4-below-zero"),
        pytest.param(replace(GOOD, held_out_underline_f1=_paired(0.0, -0.1, 0.1)), [], id="4-at-zero"),
        pytest.param(replace(GOOD, long_mid_sentence=0.551), [5], id="5-over"),
        pytest.param(replace(GOOD, long_mid_sentence=0.55), [], id="5-at-the-limit"),
        pytest.param(replace(GOOD, long_mid_sentence=None), [5], id="5-no-long-stretch"),
        pytest.param(replace(GOOD, refused_cuts=4), [6], id="6-one-too-many"),
        pytest.param(replace(GOOD, refused_cuts=3), [], id="6-at-the-limit"),
        pytest.param(replace(GOOD, cards_with_unsupported_text=1), [6], id="6-unsupported-text"),
    ],
)
def test_each_clause_fails_just_past_its_edge(figures: FormatFigures, failed: list[int]) -> None:
    assert _failed(figures) == failed


def test_losing_to_the_free_fix_names_it_as_the_fallback() -> None:
    assert verdict(replace(GOOD, against_finished=_paired(-0.02, -0.06, 0.02))) == (
        "Not met: clause 2. The fallback to put to the PM is finishing each sentence in code."
    )


def test_an_unresolved_gain_alone_goes_to_the_pm_and_a_loss_does_not() -> None:
    unresolved = replace(GOOD, underline_f1=_paired(0.02, -0.01, 0.05))
    worse = replace(GOOD, underline_f1=_paired(-0.05, -0.09, -0.01))

    assert verdict(unresolved) == (
        "Not met: clause 1. Only the interval of clause 1 spans zero, so the figures go to the PM."
    )
    assert verdict(worse) == "Not met: clause 1."
    assert verdict(replace(unresolved, refused_cuts=9)) == "Not met: clause 1, 6."

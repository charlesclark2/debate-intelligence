"""Token-level scores, underline F1 and ratio, extraction miss, role agreement and the type breakdown.

v1-e09-t15. Every text here is invented and every expected value worked out by hand
(`docs/process/working-agreements.md` §6). The word positions of the main sentence:

    "alpha beta gamma delta epsilon"
     0-5   6-10 11-16 17-22 23-30
"""

from __future__ import annotations

from typing import Any, Final

import pytest
from tests.evals.card_spans.card_diagnostics import (
    MINIMUM_RUN_WORDS,
    TOKEN_METRICS,
    ExtractionMiss,
    TokenCounts,
    breakdown_by_type,
    extraction_miss,
    role_agreement,
    token_counts,
    token_scores,
    underline_f1,
    underline_ratio,
    word_ranges,
)
from tests.evals.card_spans.metrics import CaseCounts, CoachMarks, ModelMarks, snapshots

SENTENCE: Final = "alpha beta gamma delta epsilon"
COACH: Final = CoachMarks(segments=((0, 22),), underline=((6, 16),), highlight=())
"""The coach selects alpha to delta (4 words) and underlines beta and gamma (2)."""


def _model(passages: tuple[tuple[int, int], ...], underline: tuple[tuple[int, int], ...]) -> ModelMarks:
    return ModelMarks(passages=passages, underline=underline, highlight=(), need_alignment="direct")


# --------------------------------------------------------------------------------------------
# Words and token-level scores
# --------------------------------------------------------------------------------------------


def test_a_word_is_a_maximal_run_between_spaces_newlines_and_pilcrows() -> None:
    """T0 h1 e2, c4 a5 t6, s9 a10 t11 .12, then two newlines, a pilcrow and a space, o17 n18."""
    assert word_ranges("The cat  sat.\n\n¶ on") == ((0, 3), (4, 7), (9, 13), (17, 19))
    assert word_ranges("") == ()


def test_a_word_counts_as_marked_when_at_least_half_its_characters_are() -> None:
    """Passage 8-30 holds "ta" of beta (2 of 4: half) and the rest whole: beta, gamma, delta, epsilon.
    Underline 12-22 holds "amma" of gamma (4 of 5) and delta whole."""
    counts = token_counts(SENTENCE, COACH, _model(((8, 30),), ((12, 22),)))

    assert counts == TokenCounts(
        selection_both=3,  # beta, gamma, delta
        selection_model=4,
        selection_coach=4,
        underline_both=1,  # gamma
        underline_model=2,
        underline_coach=2,
    )


def test_a_word_less_than_half_marked_is_not() -> None:
    """Passage 9-30 holds only "a" of beta (1 of 4)."""
    counts = token_counts(SENTENCE, COACH, _model(((9, 30),), ()))
    assert (counts.selection_both, counts.selection_model) == (2, 3)


def test_token_scores_are_precision_recall_and_f1_over_words() -> None:
    scores = token_scores(token_counts(SENTENCE, COACH, _model(((8, 30),), ((12, 22),))))

    assert scores == {
        "token_selection_precision": pytest.approx(3 / 4),
        "token_selection_recall": pytest.approx(3 / 4),
        "token_selection_f1": pytest.approx(3 / 4),
        "token_underline_precision": pytest.approx(1 / 2),
        "token_underline_recall": pytest.approx(1 / 2),
        "token_underline_f1": pytest.approx(1 / 2),
    }


def test_a_refused_card_counts_the_coach_s_words_and_scores_zero() -> None:
    counts = token_counts(SENTENCE, COACH, None)

    assert counts == TokenCounts(selection_coach=4, underline_coach=2, refused=True)
    assert token_scores(counts) == dict.fromkeys(TOKEN_METRICS, 0.0)


# --------------------------------------------------------------------------------------------
# Underline F1 and the underline ratio, from the report counts
# --------------------------------------------------------------------------------------------


def test_underline_f1_is_the_harmonic_mean_of_the_existing_underline_precision_and_recall() -> None:
    """P = 30/60 = 0.5, R = 30/40 = 0.75: F1 = 2 * 0.5 * 0.75 / 1.25 = 0.6."""
    assert underline_f1(
        CaseCounts(underline_both=30, underline_model=60, underline_coach=40)
    ) == pytest.approx(0.6)
    assert underline_f1(CaseCounts(underline_coach=40, refused=True)) == 0.0
    assert underline_f1(CaseCounts(underline_coach=40)) == 0.0


def test_the_underline_ratio_is_the_model_s_underline_share_over_the_coach_s() -> None:
    """The model underlines 50 of its 200 (0.25), the coach 50 of 100 (0.5): half as densely."""
    counts = CaseCounts(selection_model=200, underline_model=50, selection_coach=100, underline_coach=50)
    assert underline_ratio(counts) == {
        "model_share": pytest.approx(0.25),
        "coach_share": pytest.approx(0.5),
        "ratio": pytest.approx(0.5),
    }


@pytest.mark.parametrize(
    ("counts", "expected"),
    [
        (
            CaseCounts(selection_model=0, selection_coach=100, underline_coach=50),
            {"model_share": None, "coach_share": 0.5, "ratio": None},
        ),
        (
            CaseCounts(selection_model=80, underline_model=20, selection_coach=100, underline_coach=0),
            {"model_share": 0.25, "coach_share": 0.0, "ratio": None},
        ),
        (
            CaseCounts(selection_coach=100, underline_coach=50, refused=True),
            {"model_share": None, "coach_share": 0.5, "ratio": None},
        ),
    ],
)
def test_the_underline_ratio_is_none_where_there_is_nothing_to_divide_by(
    counts: CaseCounts, expected: dict[str, float | None]
) -> None:
    assert underline_ratio(counts) == expected


# --------------------------------------------------------------------------------------------
# Extraction miss
# --------------------------------------------------------------------------------------------

PAGE: Final = snapshots.comparison_view("the river rose overnight and the farms flooded by morning")


def _miss(*stretches: str) -> ExtractionMiss:
    return extraction_miss(PAGE, [snapshots.comparison_view(stretch) for stretch in stretches])


def test_the_minimum_run_is_the_labeller_s() -> None:
    import label_golden_card

    assert MINIMUM_RUN_WORDS == label_golden_card.MINIMUM_UNMARKED_WORDS


def test_a_card_whose_text_the_page_holds_misses_nothing() -> None:
    """Compared in the matching form, so case does not count; 'theriverroseovernight' is 21 characters."""
    assert _miss("The River rose overnight") == ExtractionMiss(coach_characters=21, missing_characters=0)


def test_text_the_page_lacks_is_missed_word_by_word_and_the_rest_found_after_it() -> None:
    """The card adds "officials closed the bridge" (9 + 6 + 3 + 6 = 24 characters) to the page's
    sentence; "the river rose overnight" (4 words) and "and the farms flooded by morning" (6) are
    found. The card's 14 words hold 72 characters: a third missed."""
    miss = _miss("the river rose overnight officials closed the bridge and the farms flooded by morning")

    assert miss == ExtractionMiss(coach_characters=72, missing_characters=24)
    assert miss.share == pytest.approx(1 / 3)


def test_a_short_run_after_a_miss_counts_as_missing_even_where_the_page_holds_it() -> None:
    """After "zebra" (5) is missed, "farms flooded" (2 words, 12) is too short to count as found, as the
    labeller refuses a tail that short: 17 of 38 characters."""
    assert _miss("the river rose overnight zebra farms flooded") == ExtractionMiss(38, 17)


def test_a_short_stretch_of_its_own_is_found_whole_and_in_any_order() -> None:
    """Two stretches either side of an omission, 21 and 8 characters: the second, "the river" (2 words),
    stands alone and is found whole, though the page holds it before the first. Order is not asked."""
    assert _miss("farms flooded by morning", "the river") == ExtractionMiss(29, 0)


def test_a_card_with_no_text_misses_nothing_and_its_share_is_zero() -> None:
    assert _miss().share == 0.0


# --------------------------------------------------------------------------------------------
# Argument-role agreement and the breakdown by type
# --------------------------------------------------------------------------------------------


def test_the_model_s_role_is_scored_only_where_it_can_name_the_card_s_type() -> None:
    agreement = role_agreement(
        [
            ("link", "link"),
            ("impact", "link"),
            ("internal-link", "internal_link"),
            ("answers", "link"),
            ("kritik", "impact"),
            ("uniqueness", None),
        ]
    )

    assert agreement == {
        "agreed": 2,
        "nameable": 3,
        "not_nameable": 2,
        "no_guess": 1,
        "rate": pytest.approx(2 / 3),
        "confusion": {
            "link": {"link": 1},
            "impact": {"link": 1},
            "internal-link": {"internal_link": 1},
            "answers": {"link": 1},
            "kritik": {"impact": 1},
        },
    }


def test_no_nameable_card_has_no_rate() -> None:
    assert role_agreement([("answers", "link")])["rate"] is None


def _typed(card_type: str, confirmed: bool, role: str | None, **scores: float | None) -> dict[str, Any]:
    return {"card_type": card_type, "confirmed": confirmed, "argument_role": role, "scores": scores}


def test_the_breakdown_averages_each_type_s_cards_in_the_research_s_order() -> None:
    cards = [
        _typed("impact", False, "impact", selection_f1=0.4, underline_f1=None),
        _typed("link", True, "link", selection_f1=0.2, underline_f1=0.5),
        _typed("link", False, "impact", selection_f1=0.6, underline_f1=0.3),
    ]
    breakdown = breakdown_by_type(cards)

    assert list(breakdown) == ["link", "impact"]
    link, impact = breakdown["link"], breakdown["impact"]
    assert (link["n"], link["confirmed"]) == (2, 1)
    assert link["selection_f1"] == pytest.approx(0.4)
    assert link["underline_f1"] == pytest.approx(0.4)
    assert (link["roles"]["agreed"], link["roles"]["nameable"]) == (1, 2)
    assert (impact["n"], impact["confirmed"]) == (1, 0)
    assert impact["selection_f1"] == pytest.approx(0.4)
    assert impact["underline_f1"] is None
    assert "token_selection_f1" not in link

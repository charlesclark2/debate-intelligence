"""The span metrics, on invented text with every expected value worked out by hand (v1-e09-t03).

The definitions are the PM's ruling of 2026-12-02 (items 1 and 4). A character counts only when it is
not a word break: a space, a newline, or Verbatim's pilcrow. Every count below is written out from
the strings, never taken from a run.
"""

from __future__ import annotations

from typing import Final

import pytest
from tests.evals.card_spans.metrics import (
    EVIDENCE_NOT_SNAPSHOT_TEXT,
    SPAN_OUTSIDE_EVIDENCE,
    CaseCounts,
    CoachMarks,
    ModelMarks,
    case_scores,
    count_case,
    evidence_problems,
    f1,
    is_covered,
    ratio,
    read_stretches,
    scored_characters,
)

# --------------------------------------------------------------------------------------------
# Scored characters: word breaks never count
# --------------------------------------------------------------------------------------------

#: a0 b1 _2 c3 d4 \n5 \n6 e7 f8 _9 g10 h11
SHORT: Final = "ab cd\n\nef gh"


def test_a_range_scores_only_the_characters_that_are_not_word_breaks() -> None:
    assert scored_characters(SHORT, [(0, 12)]) == {0, 1, 3, 4, 7, 8, 10, 11}
    assert scored_characters(SHORT, [(1, 4)]) == {1, 3}


def test_overlapping_ranges_count_each_character_once() -> None:
    assert scored_characters(SHORT, [(0, 2), (1, 4)]) == {0, 1, 3}


def test_the_pilcrow_is_a_word_break() -> None:
    assert scored_characters("ab¶cd", [(0, 5)]) == {0, 1, 3, 4}


def test_a_selection_that_runs_on_over_a_paragraph_break_loses_no_precision() -> None:
    """The coach's segment is "ab cd"; the model's runs on over the blank line to "ef"'s start.

    Only word breaks separate them, so the model chose exactly the coach's scored characters.
    Counting the space and the two newlines would give a precision of 5/7, not 1.
    """
    coach = CoachMarks(segments=((0, 5),), underline=((0, 2),), highlight=())
    model = ModelMarks(passages=((0, 7),), underline=((0, 2),), highlight=(), need_alignment="direct")
    counts = count_case(SHORT, coach, model)
    assert (counts.selection_both, counts.selection_model, counts.selection_coach) == (4, 4, 4)
    assert case_scores(counts)["selection_precision"] == 1.0


def test_ratio_and_f1_are_zero_when_there_is_nothing_to_divide() -> None:
    assert ratio(0, 0) == 0.0
    assert ratio(1, 4) == 0.25
    assert f1(0.0, 0.0) == 0.0
    assert f1(0.5, 1.0) == pytest.approx(2 / 3)


# --------------------------------------------------------------------------------------------
# Read stretches and read-text completeness
# --------------------------------------------------------------------------------------------

#: o0 n1 e2 _3 t4 w5 o6 _7 t8 h9 r10 e11 e12 _13 f14 o15 u16 r17
WORDS: Final = "one two three four"


def test_highlights_separated_only_by_a_word_break_are_one_read_stretch() -> None:
    assert read_stretches(WORDS, [(0, 3), (4, 7)]) == ((0, 7),)


def test_highlights_separated_by_an_unhighlighted_word_are_two_read_stretches() -> None:
    assert read_stretches(WORDS, [(0, 3), (8, 13)]) == ((0, 3), (8, 13))


def test_read_stretches_come_out_in_order_whatever_order_the_spans_came_in() -> None:
    """ "one" and "two" join across a space; "four" is a stretch of its own, "three" lying between."""
    assert read_stretches(WORDS, [(14, 18), (0, 3), (4, 7)]) == ((0, 7), (14, 18))


def test_a_stretch_is_covered_at_eighty_percent_and_not_below() -> None:
    """ "abcde" is 5 scored characters: 4 underlined is 80%, covered; 3 is 60%, not."""
    assert is_covered("abcde", (0, 5), frozenset({0, 1, 2, 3}))
    assert not is_covered("abcde", (0, 5), frozenset({0, 1, 2}))


def test_coverage_counts_scored_characters_only() -> None:
    """Stretch "one two" has 6 scored characters; "one tw" underlined covers 5 of them, 83%."""
    assert is_covered(WORDS, (0, 7), scored_characters(WORDS, [(0, 6)]))
    assert not is_covered(WORDS, (0, 7), scored_characters(WORDS, [(0, 5)]))


# --------------------------------------------------------------------------------------------
# One case, counted and scored
# --------------------------------------------------------------------------------------------

#: "Alpha beta gamma delta." is 0-22 (spaces at 5, 10, 16), newlines 23-24, then
#: "Epsilon zeta eta theta." is 25-47 (spaces at 32, 37, 41).
TEXT: Final = "Alpha beta gamma delta.\n\nEpsilon zeta eta theta."

COACH: Final = CoachMarks(segments=((0, 23),), underline=((6, 16),), highlight=((11, 16),))
"""The first sentence; "beta gamma" underlined (9 scored); "gamma" highlighted (5)."""

MODEL: Final = ModelMarks(
    passages=((0, 48),), underline=((6, 10), (25, 32)), highlight=((6, 10),), need_alignment="partial"
)
"""All of it (40 scored); "beta" and "Epsilon" underlined (4 + 7); "beta" highlighted."""


def test_a_case_is_counted_in_scored_characters() -> None:
    assert count_case(TEXT, COACH, MODEL) == CaseCounts(
        selection_both=20,
        selection_model=40,
        selection_coach=20,
        underline_both=4,
        underline_model=11,
        underline_coach=9,
        underline_coach_in_selection=9,
        highlight_both=0,
        highlight_model=4,
        highlight_coach=5,
        read_stretches=1,
        read_stretches_covered=0,
        need_alignment_direct=False,
        refused=False,
    )


def test_a_case_is_scored_from_its_counts() -> None:
    scores = case_scores(count_case(TEXT, COACH, MODEL))
    assert scores == {
        "selection_precision": 0.5,
        "selection_recall": 1.0,
        "selection_f1": pytest.approx(2 / 3),
        "underline_precision": pytest.approx(4 / 11),
        "underline_recall": pytest.approx(4 / 9),
        "read_text_completeness": 0.0,
        "need_alignment_direct": 0.0,
        "underline_recall_within_selection": pytest.approx(4 / 9),
        "highlight_precision": 0.0,
        "highlight_recall": 0.0,
    }


def test_the_read_stretch_is_covered_when_the_model_underlines_it_and_direct_counts() -> None:
    model = ModelMarks(passages=((0, 48),), underline=((6, 16),), highlight=(), need_alignment="direct")
    scores = case_scores(count_case(TEXT, COACH, model))
    assert (scores["read_text_completeness"], scores["need_alignment_direct"]) == (1.0, 1.0)
    assert (scores["underline_precision"], scores["underline_recall"]) == (1.0, 1.0)


def test_a_refused_case_scores_zero_on_every_metric_and_is_counted_as_refused() -> None:
    counts = count_case(TEXT, COACH, None)
    assert counts == CaseCounts(
        selection_coach=20, underline_coach=9, highlight_coach=5, read_stretches=1, refused=True
    )
    assert set(case_scores(counts).values()) == {0.0}


def test_a_case_with_no_highlight_has_no_read_text_completeness() -> None:
    coach = CoachMarks(segments=((0, 23),), underline=((6, 16),), highlight=())
    scores = case_scores(count_case(TEXT, coach, MODEL))
    assert scores["read_text_completeness"] is None
    assert (scores["highlight_precision"], scores["highlight_recall"]) == (None, None)


def test_within_selection_recall_is_not_applicable_when_the_selection_holds_no_coach_underline() -> None:
    model = ModelMarks(passages=((25, 48),), underline=((25, 32),), highlight=(), need_alignment="direct")
    scores = case_scores(count_case(TEXT, COACH, model))
    assert scores["underline_recall_within_selection"] is None
    assert (scores["selection_precision"], scores["selection_recall"]) == (0.0, 0.0)


# --------------------------------------------------------------------------------------------
# Unsupported evidence text: code-point equality with the snapshot, never the matching form
# --------------------------------------------------------------------------------------------

PASSAGES: Final = ((0, 5), (25, 32))
""""Alpha" and "Epsilon": the card's evidence is "AlphaEpsilon", joined with nothing."""


def test_evidence_that_is_the_snapshot_at_the_model_offsets_has_no_problem() -> None:
    assert (
        evidence_problems(TEXT, PASSAGES, "AlphaEpsilon", [(0, 5)], ["CITATION_UNVERIFIED"], refused=False)
        == ()
    )


def test_one_changed_character_is_unsupported_text() -> None:
    assert evidence_problems(TEXT, PASSAGES, "AlphaEpsilom", [], [], refused=False) == (
        EVIDENCE_NOT_SNAPSHOT_TEXT,
    )


def test_a_difference_the_matching_form_would_forgive_is_still_unsupported() -> None:
    """Case folding makes "alphaEpsilon" match in the fingerprint form; the evidence must be exact."""
    assert evidence_problems(TEXT, PASSAGES, "alphaEpsilon", [], [], refused=False) == (
        EVIDENCE_NOT_SNAPSHOT_TEXT,
    )


def test_a_span_past_the_end_of_the_evidence_is_a_problem() -> None:
    assert evidence_problems(TEXT, PASSAGES, "AlphaEpsilon", [(5, 13)], [], refused=False) == (
        SPAN_OUTSIDE_EVIDENCE,
    )


def test_any_verifier_reason_but_the_cite_is_a_problem() -> None:
    assert evidence_problems(
        TEXT, PASSAGES, "AlphaEpsilon", [], ["CITATION_UNVERIFIED", "TEXT_MISMATCH"], refused=False
    ) == ("VERIFIER_TEXT_MISMATCH",)


def test_an_incomplete_card_is_a_problem_unless_a_model_answer_was_refused() -> None:
    assert evidence_problems(TEXT, PASSAGES, "AlphaEpsilon", [], ["CARD_INCOMPLETE"], refused=False) == (
        "VERIFIER_CARD_INCOMPLETE",
    )
    assert evidence_problems(TEXT, PASSAGES, "AlphaEpsilon", [], ["CARD_INCOMPLETE"], refused=True) == ()


def test_a_card_that_quotes_nothing_holds_no_unsupported_text() -> None:
    assert evidence_problems(TEXT, (), "", [], ["CARD_INCOMPLETE", "CITATION_UNVERIFIED"], refused=True) == ()

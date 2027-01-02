"""What the count of card types calls right, wrong and missing, and the two ways it passes (v1-e43-t09, the
PM's rulings 2, 4 and 5 of 2026-12-31, made before any count)."""

from __future__ import annotations

from tests.evals.find_set.card_types import TypedSentence, ways_passed

from debate_core.evidence.card_types import CardType


def test_the_nine_rows_say_which_find_card_type_is_right_wrong_or_missing() -> None:
    link, impact, kritik = CardType.LINK, CardType.IMPACT, CardType.KRITIK
    rows = {
        (link, link): "right",
        (link, impact): "wrong",
        (link, None): "missing",
        (link, kritik): "missing",
        (kritik, kritik): "right",
        (kritik, link): "wrong",
        (kritik, None): "missing",
        (None, None): "right",
        (None, link): "wrong",
        (None, kritik): "missing",
    }

    assert {pair: TypedSentence(1, "LD", *pair).match.value for pair in rows} == rows


def test_the_find_card_type_bar_is_85_percent_right_or_60_percent_told_with_one_wrong_at_most() -> None:
    """Sentences, right, told a type and wrong, against whether the first way passes and the second does."""
    counts = {
        (20, 17, 20, 3): (True, False),
        (20, 16, 20, 2): (False, False),
        (20, 17, 12, 1): (True, True),
        (20, 11, 12, 1): (False, True),
        (20, 11, 11, 0): (False, False),
        (20, 10, 12, 2): (False, False),
        (18, 16, 16, 2): (True, False),
        (18, 15, 11, 1): (False, True),
        (18, 15, 10, 0): (False, False),
    }

    assert {
        one: ways_passed(sentences=one[0], right=one[1], told=one[2], wrong=one[3]) for one in counts
    } == counts

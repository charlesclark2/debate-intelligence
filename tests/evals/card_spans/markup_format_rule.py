"""When a new `card.markup` format may be brought to the PM as a dev move (v1-e09-t18, the PM's ruling Q6).

Fixed on 2026-12-22, before any answer in the new format was recorded. All six must hold over the golden
set's cards, with three samples of each card in each arm. Then the PM rules; nothing here moves dev.

1. Underline F1 is higher than the baseline's, and the difference's 95% interval is above zero.
2. Underline F1 is higher than the baseline's with every stretch run on to its sentence's end in code, the
   free fix, on the same cards. The point estimate must be higher; the interval is reported beside it.
3. Underline recall is not resolved worse than the baseline's: its interval is not wholly below zero.
4. On the held-out split, the difference in underline F1 is not below zero.
5. Of the stretches of 15 words or more, at most 0.55 end mid-sentence. The tool's are at 0.85 and the
   coach's at 0.29, on version 1 of the golden set.
6. At most 3 of the 90 cuts are refused, as many as the baseline had, and no card holds text its source does
   not.

Selection and highlighting are reported and never judged: both arms mark up the same cuts, and the format is
not there to change the highlighting. When clause 2 fails, the free fix is the fallback to put to the PM.
When only clause 1 fails, and its interval spans zero, the figures go to the PM.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from tests.evals.card_spans.paired_comparison import PairedResult

__all__ = [
    "MAXIMUM_LONG_STRETCHES_MID_SENTENCE",
    "MAXIMUM_REFUSED_CUTS",
    "MINIMUM_HELD_OUT_DIFFERENCE",
    "SAMPLES_PER_CARD",
    "Clause",
    "FormatFigures",
    "judge",
    "verdict",
]

SAMPLES_PER_CARD: Final = 3
MINIMUM_HELD_OUT_DIFFERENCE: Final = 0.0
MAXIMUM_LONG_STRETCHES_MID_SENTENCE: Final = 0.55
MAXIMUM_REFUSED_CUTS: Final = 3
"""Of 90: 30 cards, three samples each. v1-e09-t17's guided samples had 3."""


@dataclass(frozen=True)
class FormatFigures:
    """What the six clauses read, the candidate against the baseline on the same cards."""

    underline_f1: PairedResult
    against_finished: PairedResult
    """The candidate's underline F1 against the baseline's finished in code."""
    underline_recall: PairedResult
    held_out_underline_f1: PairedResult
    long_mid_sentence: float | None
    """The candidate's share of long stretches that end mid-sentence; None when it has no long one."""
    refused_cuts: int
    cards_with_unsupported_text: int


@dataclass(frozen=True)
class Clause:
    """One clause: its number, what it asks, the figure it read, and whether it holds."""

    number: int
    asks: str
    figure: str
    holds: bool


def _difference(result: PairedResult) -> str:
    return f"{result.difference:+.3f} ({result.low:+.3f} to {result.high:+.3f})"


def judge(figures: FormatFigures) -> tuple[Clause, ...]:
    """The six clauses, each with its figure."""
    overall, held_out = figures.underline_f1, figures.held_out_underline_f1
    long_share = figures.long_mid_sentence
    return (
        Clause(
            1,
            "Underline F1 up, its interval above zero",
            _difference(overall),
            overall.difference > 0 and overall.low > 0,
        ),
        Clause(
            2,
            "Underline F1 above the baseline's finished in code",
            _difference(figures.against_finished),
            figures.against_finished.difference > 0,
        ),
        Clause(
            3,
            "Underline recall not resolved worse",
            _difference(figures.underline_recall),
            figures.underline_recall.high >= 0,
        ),
        Clause(
            4,
            "Held-out underline F1 difference not below zero",
            _difference(held_out),
            held_out.difference >= MINIMUM_HELD_OUT_DIFFERENCE,
        ),
        Clause(
            5,
            f"At most {MAXIMUM_LONG_STRETCHES_MID_SENTENCE:.2f} of long stretches end mid-sentence",
            "no long stretch" if long_share is None else f"{long_share:.3f}",
            long_share is not None and long_share <= MAXIMUM_LONG_STRETCHES_MID_SENTENCE,
        ),
        Clause(
            6,
            f"At most {MAXIMUM_REFUSED_CUTS} cuts refused, and no unsupported text",
            f"{figures.refused_cuts} refused, {figures.cards_with_unsupported_text} with unsupported text",
            figures.refused_cuts <= MAXIMUM_REFUSED_CUTS and figures.cards_with_unsupported_text == 0,
        ),
    )


def verdict(figures: FormatFigures) -> str:
    """What the clauses come to, in a sentence or two. It is never a move: that is the PM's."""
    failed = [clause.number for clause in judge(figures) if not clause.holds]
    if not failed:
        return "All six clauses hold: the dev move may be put to the PM."
    said = f"Not met: clause {', '.join(map(str, failed))}."
    if 2 in failed:
        said += " The fallback to put to the PM is finishing each sentence in code."
    if failed == [1] and figures.underline_f1.low <= 0 <= figures.underline_f1.high:
        said += " Only the interval of clause 1 spans zero, so the figures go to the PM."
    return said

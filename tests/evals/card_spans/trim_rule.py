"""Whether a trim of prod's joined cuts (`card.trim`) makes better cards, not only shorter (v1-e09-t56).

The PM's ruling of 2026-12-25, fixed before anything was recorded and never changed after. Every sample starts
from the same saved cuts, `card.select` 1.1.0's on Sonnet 4.6, and is read on the average of three samples of
each card. **On dev the trim must meet all six:**

1. Selection F1 over the 20 cards is up by at least 0.03.
2. Selection F1 over the 6 LD cards is down by at most 0.02.
3. The text outside the coach's cards in the 8 joined cuts is at least halved.
4. The share of the coach's underlining inside the 8 joined cuts is down by at most 0.05.
5. Every cut is one unbroken run of whole paragraphs inside the first cut, no card holds text its source does
   not, and none is refused.
6. Underline recall over the 20 cards, marked up with `card.markup` 2.0.0, is down by at most 0.02.

**In what order.** Conditions 1 to 4, and the passage part of 5, are read from *cuts reports*, which hold no
markup (`scripts/run_card_span_eval.py --trim-version V --cuts-only`). The cuts are marked up only when those
hold, and the rest of 5 and 6 are read from the ordinary reports.

**Reported, and deciding nothing** (the PM's addition of 2026-12-25): the change in F1 with and without
`pf-033` and `pf-027`, which hold most of the text a trim could remove, and how often an answer could not be
used or was cut off at the token limit, which leaves the cut whole.

**On held-out** the promotion gate judges (`scripts/compare_evals.py`), not this.

Counts, scores and case ids only:

    .venv/bin/python -m tests.evals.card_spans.trim_rule --cuts <cuts 1.json> <cuts 2.json> <cuts 3.json> \\
        --marked <1.json> <2.json> <3.json> --marked-baseline <1.1.0 with card.markup 2.0.0.json>
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Final

from tests.evals.card_spans.corpus import SetupError
from tests.evals.card_spans.cuts_reports import (
    BASELINE,
    SAMPLES,
    MarkedFigures,
    Report,
    Row,
    averaged,
    card_of,
    check_from_the_saved_cuts,
    check_samples,
    condition_table,
    every_row,
    f1_of,
    inside_of,
    marked_figures,
    read_report,
)
from tests.evals.card_spans.second_look_rule import Condition, Figure

__all__ = [
    "BASELINE",
    "HOLD_MOST_OF_THE_TEXT",
    "JOINED",
    "SAMPLES",
    "CutFigures",
    "MarkedFigures",
    "cut_figures",
    "judge_cuts",
    "judge_marked",
    "marked_figures",
]

JOINED: Final = frozenset({"ld-006", "ld-009", "ld-017", "pf-008", "pf-024", "pf-026", "pf-027", "pf-033"})
"""The dev cards whose saved 1.1.0 answer names several passages: the only ones a trim is asked about."""

HOLD_MOST_OF_THE_TEXT: Final = frozenset({"pf-027", "pf-033"})
"""The two joined cards the gain is also given without, and never judged without."""

F1_RISE: Final = 0.03
LD_F1_FALL: Final = 0.02
OUTSIDE_LEFT: Final = 0.5
INSIDE_FALL: Final = 0.05
UNDERLINE_RECALL_FALL: Final = 0.02


@dataclass(frozen=True)
class CutFigures:
    """What conditions 1 to 4 and the passage part of 5 read, before any markup."""

    f1: Figure
    ld_f1: Figure
    joined_outside: Figure
    """Scored characters outside the coach's cards, summed over the joined cuts of one sample."""
    joined_inside: Figure
    broken_cuts: int


def judge_cuts(cuts: CutFigures) -> tuple[Condition, ...]:
    """Conditions 1 to 4 and the passage part of 5, which decide whether the cuts are marked up."""
    return (
        Condition("1", f"Selection F1 up by {F1_RISE:.2f} or more", str(cuts.f1), cuts.f1.change >= F1_RISE),
        Condition(
            "2",
            f"LD: selection F1 down by at most {LD_F1_FALL:.2f}",
            str(cuts.ld_f1),
            cuts.ld_f1.change >= -LD_F1_FALL,
        ),
        Condition(
            "3",
            "Joined cuts: text outside the coach's cards at least halved",
            f"{cuts.joined_outside.before:,.0f} to {cuts.joined_outside.after:,.0f} characters",
            round(cuts.joined_outside.after, 9) <= cuts.joined_outside.before * OUTSIDE_LEFT,
        ),
        Condition(
            "4",
            f"Joined cuts: underlining inside down by at most {INSIDE_FALL:.2f}",
            str(cuts.joined_inside),
            cuts.joined_inside.change >= -INSIDE_FALL,
        ),
        Condition(
            "5, passages",
            "Every cut one unbroken run of whole paragraphs inside the first cut",
            f"{cuts.broken_cuts} that are not",
            cuts.broken_cuts == 0,
        ),
    )


def judge_marked(marked: MarkedFigures) -> tuple[Condition, ...]:
    """The rest of condition 5, and condition 6."""
    return (
        Condition(
            "5, cards",
            "No unsupported text and no refusal",
            f"{marked.unsupported_cards} with unsupported text, {marked.refused_cards} refused",
            marked.unsupported_cards == 0 and marked.refused_cards == 0,
        ),
        Condition(
            "6",
            f"Underline recall down by at most {UNDERLINE_RECALL_FALL:.2f}",
            str(marked.underline_recall),
            marked.underline_recall.change >= -UNDERLINE_RECALL_FALL,
        ),
    )


# --------------------------------------------------------------------------------------------
# From reports to figures
# --------------------------------------------------------------------------------------------


def _outside(counts: Mapping[str, int]) -> int:
    return counts["selection_model"] - counts["selection_both"]


def _joined(row: Row) -> bool:
    return card_of(row) in JOINED


def cut_figures(baseline: Report, cuts: Mapping[str, Report]) -> CutFigures:
    """Three dev cuts reports, as what the conditions read."""
    check_samples(cuts, "cuts reports")
    check_from_the_saved_cuts(baseline, cuts, JOINED, "joined cuts")
    rows = every_row(cuts)
    outside = averaged(rows, _outside, _joined)
    return CutFigures(
        f1=averaged(rows, f1_of, lambda _: True),
        ld_f1=averaged(rows, f1_of, lambda row: row["event"] == "LD"),
        joined_outside=Figure(outside.before * len(JOINED), outside.after * len(JOINED)),
        joined_inside=averaged(rows, inside_of, _joined),
        broken_cuts=sum(1 for row in rows if not row["one_passage"]),
    )


# --------------------------------------------------------------------------------------------
# What is printed, and only reported
# --------------------------------------------------------------------------------------------


def reported(cuts: Mapping[str, Report]) -> list[str]:
    """The gain with and without the two cards that hold most of the text, each joined card, and the answers
    that could not be used. None is judged."""
    rows = every_row(cuts)
    named = " and ".join(sorted(HOLD_MOST_OF_THE_TEXT))
    without = averaged(rows, f1_of, lambda row: card_of(row) not in HOLD_MOST_OF_THE_TEXT)
    lines = [
        "| Reported, not judged | Selection F1 |",
        "|---|---|",
        f"| All 20 cards | {averaged(rows, f1_of, lambda _: True)} |",
        f"| Without {named} | {without} |",
        "",
        "| Joined card | Words | Inside | F1 |",
        "|---|---|---|---|",
    ]
    for card in sorted(JOINED):
        held = [row for row in rows if card_of(row) == card]
        words = "/".join(str(row["cut"]["words"]) for row in held)
        lines.append(
            f"| `{card}` | {held[0]['first_cut']['words']} to {words} | "
            f"{averaged(held, inside_of, lambda _: True)} | {averaged(held, f1_of, lambda _: True)} |"
        )
    asked = [row for row in rows if row["asked"]]
    unusable = sum(1 for row in asked if not row["usable"])
    costs = [report["totals"]["cost_usd"] for report in cuts.values()]
    lines += [
        "",
        f"{unusable} of {len(asked)} cuts were left whole because the answer could not be used or was cut "
        f"off at the token limit. {sum(row['repairs'] for row in asked)} answers were repaired. "
        "The trims cost " + ("an unknown amount" if None in costs else f"${sum(costs):.4f}") + ".",
    ]
    return lines


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n", 1)[0] if __doc__ else None)
    parser.add_argument("--cuts", nargs="+", type=Path, required=True, metavar="CUTS-REPORT")
    parser.add_argument("--marked", nargs="+", type=Path, default=[], metavar="REPORT")
    parser.add_argument("--marked-baseline", type=Path, metavar="REPORT")
    arguments = parser.parse_args(argv)
    try:
        if bool(arguments.marked) != (arguments.marked_baseline is not None):
            raise SetupError("--marked and --marked-baseline are given together")
        cuts = {str(path): read_report(path) for path in arguments.cuts}
        conditions = judge_cuts(cut_figures(read_report(BASELINE), cuts))
        if arguments.marked:
            marked = {str(path): read_report(path) for path in arguments.marked}
            figures = marked_figures(read_report(arguments.marked_baseline), cuts, marked)
            conditions = (*conditions, *judge_marked(figures))
    except (OSError, SetupError, ValueError) as problem:
        print(f"trim_rule: {problem}", file=sys.stderr)
        return 2
    holds = "yes" if all(one.holds for one in conditions) else "no"
    print(condition_table(conditions))
    print(f"\n{'Passes on dev' if arguments.marked else 'To be marked up'}: {holds}\n")
    print("\n".join(reported(cuts)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

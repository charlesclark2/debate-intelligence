"""Whether `card.select` 1.4.0, given each card's type, mends prod's long cuts and short ones (v1-e09-t56).

The PM's ruling of 2026-12-26: 1.4.0 on Sonnet 4.6 on Bedrock, prod's own route, over the 20 dev cards, cuts
only, three samples. This was written before any such answer existed and is never changed after one does. One
prompt would take the place of `card.trim` and `card.extend`, so it is asked for what their two rules asked.
Each figure is the average of three samples against 1.1.0's saved cuts on the same model (:data:`BASELINE`).
**It must meet all nine:**

1. Selection F1 over the 20 cards is up by at least 0.09: the trim's rule asked 0.03 over the 20, and the
   look's asked 0.10 over 12 of them, which is 0.06 over the 20.
2. Selection F1 over the 12 cards 1.1.0 cut as one passage is up by at least 0.10, as the look's rule asked.
3. Selection F1 over the 8 cards whose passages were joined is down by at most 0.02, the promotion gate's own
   allowance. Their fault is text that should not be there, which 4 reads, and any gain counts in 1.
4. The text outside the coach's cards in those 8 cuts is at least halved, as the trim's rule asked.
5. The share of the coach's underlining inside those 8 cuts is down by at most 0.05, as the trim's rule asked.
6. At most 3 of the 12 cuts hold less than half of the coach's underlining, as the look's rule asked.
7. `ld-013` and `pf-011`, which are right today, each lose at most 0.05 of F1, and at most 0.10 in any one
   sample, as the look's rule asked.
8. Every cut is one unbroken run of whole paragraphs that holds every passage the answer named.
9. No card is refused in any sample. A refused card has no cut and scores 0.

A cut is paragraph numbers, and its text is sliced from the stored article, so a cuts report has no text its
source lacks. The verifier's own check needs a finished card, which held-out has.

**Reported, and deciding nothing:** the LD, PF and Policy cards apart; how many answers named several
passages; `ld-016` at its committed label and at the end the coach has since given it; every card; repairs and
cost.

**On held-out** the promotion gate judges (`scripts/compare_evals.py`), once, and not this.

Counts, scores and case ids only:

    .venv/bin/python -m tests.evals.card_spans.typed_selection_rule <cuts 1.json> <cuts 2.json> <cuts 3.json>
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Callable, Mapping, Sequence, Set
from dataclasses import dataclass
from pathlib import Path
from statistics import fmean
from typing import Final

from tests.evals.card_spans.corpus import SetupError
from tests.evals.card_spans.cuts_reports import (
    BASELINE,
    Report,
    Row,
    check_samples,
    condition_table,
    dev_rows,
    f1_of,
    inside_of,
    read_report,
    version_of,
)
from tests.evals.card_spans.golden_set import golden_set_of
from tests.evals.card_spans.second_look_rule import CUTS_FORMAT, Condition, Figure
from tests.evals.card_spans.short_cut_rule import ONE_PASSAGE, RIGHT_TODAY
from tests.evals.card_spans.trim_rule import JOINED

__all__ = ["SelectionFigures", "judge", "reported", "selection_figures"]

SELECT: Final = "1.4.0"
MODEL: Final = "anthropic.claude-sonnet-4-6"

F1_RISE: Final = 0.09
ONE_PASSAGE_F1_RISE: Final = 0.10
JOINED_F1_FALL: Final = 0.02
OUTSIDE_LEFT: Final = 0.5
JOINED_INSIDE_FALL: Final = 0.05
HALF: Final = 0.5
CUTS_UNDER_HALF: Final = 3
RIGHT_CUT_FALL: Final = 0.05
RIGHT_CUT_FALL_IN_ONE_SAMPLE: Final = 0.10

type Counts = Mapping[str, int]


@dataclass(frozen=True)
class SelectionFigures:
    """What the nine conditions read."""

    f1: Figure
    one_passage_f1: Figure
    joined_f1: Figure
    joined_outside: Figure
    """Scored characters outside the coach's cards, summed over the 8 cuts of one sample."""
    joined_inside: Figure
    under_half: int
    right_cut_change: float
    """The worse of the two cards' average changes in F1."""
    right_cut_change_in_one_sample: float
    broken_cuts: int
    refused: int


def judge(cuts: SelectionFigures) -> tuple[Condition, ...]:
    return (
        Condition("1", f"All 20: F1 up by {F1_RISE:.2f} or more", str(cuts.f1), cuts.f1.change >= F1_RISE),
        Condition(
            "2",
            f"The 12 cut as one passage today: F1 up by {ONE_PASSAGE_F1_RISE:.2f} or more",
            str(cuts.one_passage_f1),
            cuts.one_passage_f1.change >= ONE_PASSAGE_F1_RISE,
        ),
        Condition(
            "3",
            f"The 8 joined today: F1 down by at most {JOINED_F1_FALL:.2f}",
            str(cuts.joined_f1),
            cuts.joined_f1.change >= -JOINED_F1_FALL,
        ),
        Condition(
            "4",
            "The 8 joined today: text outside the coach's cards at least halved",
            f"{cuts.joined_outside.before:,.0f} to {cuts.joined_outside.after:,.0f} characters",
            round(cuts.joined_outside.after, 9) <= cuts.joined_outside.before * OUTSIDE_LEFT,
        ),
        Condition(
            "5",
            f"The 8 joined today: underlining inside down by at most {JOINED_INSIDE_FALL:.2f}",
            str(cuts.joined_inside),
            cuts.joined_inside.change >= -JOINED_INSIDE_FALL,
        ),
        Condition(
            "6",
            f"At most {CUTS_UNDER_HALF} of the 12 with under half of the coach's underlining",
            str(cuts.under_half),
            cuts.under_half <= CUTS_UNDER_HALF,
        ),
        Condition(
            "7, average",
            f"ld-013 and pf-011: F1 down by at most {RIGHT_CUT_FALL:.2f} each",
            f"{cuts.right_cut_change:+.3f} at worst",
            cuts.right_cut_change >= -RIGHT_CUT_FALL,
        ),
        Condition(
            "7, one sample",
            f"The same two: F1 down by at most {RIGHT_CUT_FALL_IN_ONE_SAMPLE:.2f} in any one sample",
            f"{cuts.right_cut_change_in_one_sample:+.3f} at worst",
            cuts.right_cut_change_in_one_sample >= -RIGHT_CUT_FALL_IN_ONE_SAMPLE,
        ),
        Condition(
            "8",
            "Every cut one unbroken run of whole paragraphs that holds what the answer named",
            f"{cuts.broken_cuts} that are not",
            cuts.broken_cuts == 0,
        ),
        Condition("9", "No card refused", f"{cuts.refused} refused", cuts.refused == 0),
    )


def _check(baseline: Report, cuts: Mapping[str, Report]) -> None:
    """Refuse a report of anything but 1.4.0, typed, on prod's model, over the same dev cards."""
    check_samples(cuts, "cuts reports")
    for name, report in cuts.items():
        if report.get("format") != CUTS_FORMAT or not all("passages_named" in row for row in report["cards"]):
            raise SetupError(f"{name} is not a cuts report of a selection alone")
        if version_of(report, "card.select") != SELECT:
            raise SetupError(f"{name} is of card.select {version_of(report, 'card.select')}, not {SELECT}")
        if report["run"].get("card_types") is not None:
            raise SetupError(f"{name} was cut with no card type")
        if list(report["answered_by"]) != [MODEL]:
            raise SetupError(f"{name} was answered by {', '.join(report['answered_by'])}, not {MODEL}")
        if golden_set_of(report) != golden_set_of(baseline):
            raise SetupError(f"{name} was scored on another golden set than the saved cuts")
        if dev_rows(report).keys() != dev_rows(baseline).keys():
            raise SetupError(f"{name} does not hold every dev card")


def _by_card(cuts: Mapping[str, Report]) -> dict[str, list[Row]]:
    first = next(iter(cuts.values()))
    return {card: [dev_rows(report)[card] for report in cuts.values()] for card in dev_rows(first)}


def _outside(counts: Counts) -> int:
    return counts["selection_model"] - counts["selection_both"]


def selection_figures(baseline: Report, cuts: Mapping[str, Report]) -> SelectionFigures:
    """Three dev cuts reports, as what the conditions read."""
    _check(baseline, cuts)
    today = {card: row["counts"] for card, row in dev_rows(baseline).items()}
    held = _by_card(cuts)

    def averaged(score: Callable[[Counts], float], cards: Set[str]) -> Figure:
        return Figure(
            fmean(score(today[card]) for card in cards),
            fmean(score(row["cut"]) for card in cards for row in held[card]),
        )

    def changes(card: str) -> list[float]:
        """How far each sample moved the card's F1, without the noise of the last binary digits."""
        return [round(f1_of(row["cut"]) - f1_of(today[card]), 9) for row in held[card]]

    outside = averaged(_outside, JOINED)
    rows = [row for one in held.values() for row in one]
    return SelectionFigures(
        f1=averaged(f1_of, today.keys()),
        one_passage_f1=averaged(f1_of, ONE_PASSAGE),
        joined_f1=averaged(f1_of, JOINED),
        joined_outside=Figure(outside.before * len(JOINED), outside.after * len(JOINED)),
        joined_inside=averaged(inside_of, JOINED),
        under_half=sum(
            1 for card in ONE_PASSAGE if round(fmean(inside_of(row["cut"]) for row in held[card]), 9) < HALF
        ),
        right_cut_change=min(round(fmean(changes(card)), 9) for card in RIGHT_TODAY),
        right_cut_change_in_one_sample=min(moved for card in RIGHT_TODAY for moved in changes(card)),
        broken_cuts=sum(1 for row in rows if not row["one_passage"]),
        refused=sum(1 for row in rows if row["refused"]),
    )


def reported(baseline: Report, cuts: Mapping[str, Report]) -> list[str]:
    """What the PM asked to see and no condition reads."""
    today, held = dev_rows(baseline), _by_card(cuts)
    lines = ["| Event, not judged | Cards | F1 |", "|---|---|---|"]
    for event in ("LD", "PF", "Policy"):
        cards = [card for card, row in today.items() if row["event"] == event]
        moved = Figure(
            fmean(f1_of(today[card]["counts"]) for card in cards),
            fmean(f1_of(row["cut"]) for card in cards for row in held[card]),
        )
        lines.append(f"| {event} | {len(cards)} | {moved} |")
    lines += [
        "",
        "| Card, not judged | Today | F1 | F1 in each sample | Inside | Passages named |",
        "|---|---|---|---|---|---|",
    ]
    for card, rows in sorted(held.items()):
        before = today[card]["counts"]
        f1 = Figure(f1_of(before), fmean(f1_of(row["cut"]) for row in rows))
        inside = Figure(inside_of(before), fmean(inside_of(row["cut"]) for row in rows))
        lines.append(
            f"| `{card}` | {'joined' if card in JOINED else 'one passage'} | {f1} | "
            f"{'/'.join('refused' if row['refused'] else f'{f1_of(row["cut"]):.3f}' for row in rows)} | "
            f"{inside} | {'/'.join(str(row['passages_named']) for row in rows)} |"
        )
    for card, rows in held.items():
        ends = [row["at_the_coachs_new_end"] for row in rows if "at_the_coachs_new_end" in row]
        if ends:
            lines += [
                "",
                f"`{card}`: F1 {fmean(f1_of(row['cut']) for row in rows):.3f} at its committed label, and "
                f"{fmean(f1_of(one) for one in ends):.3f} at the end the coach has since given it, "
                f"{ends[0]['selection_coach']} scored characters.",
            ]
    every = [row for rows in held.values() for row in rows]
    totals = [report["totals"]["cost_usd"] for report in cuts.values()]
    cost = "an unknown amount" if None in totals else f"${sum(totals):.4f}"
    lines += [
        "",
        f"{sum(1 for row in every if row['passages_named'] > 1)} of {len(every)} answers named several "
        f"passages, which were joined. {sum(row['repairs'] for row in every)} were repaired. "
        f"They cost {cost}.",
    ]
    return lines


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n", 1)[0] if __doc__ else None)
    parser.add_argument("cuts", nargs="+", type=Path, metavar="CUTS-REPORT")
    arguments = parser.parse_args(argv)
    try:
        baseline = read_report(BASELINE)
        cuts = {str(path): read_report(path) for path in arguments.cuts}
        conditions = judge(selection_figures(baseline, cuts))
    except (OSError, SetupError, ValueError) as problem:
        print(f"typed_selection_rule: {problem}", file=sys.stderr)
        return 2
    print(condition_table(conditions))
    print(f"\nPasses on dev: {'yes' if all(one.holds for one in conditions) else 'no'}\n")
    print("\n".join(reported(baseline, cuts)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

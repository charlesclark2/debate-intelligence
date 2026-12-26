"""Whether a second look (`card.extend` 2.0.0) mends prod's short cuts and leaves the right ones alone
(v1-e09-t56).

The PM's ruling of 2026-12-26, fixed before anything was recorded and never changed after. The look is asked
only about the 12 dev cards whose saved cut, `card.select` 1.1.0's on Sonnet 4.6, was one passage. Every
sample starts from those saved cuts and is read on the average of three samples of each card, but where a
condition says otherwise. **On dev the look must meet all nine:**

1. Selection F1 over the 12 cuts is up by at least 0.10.
2. The share of the coach's underlining inside the 12 cuts is up by at least 0.15.
3. Selection precision over the 12 cuts is down by at most 0.05.
4. Without the card that gains most, F1 over the rest is still up by at least 0.05.
5. At most 3 of the 12 cuts hold less than half of the coach's underlining.
6. `ld-013` and `pf-011`, which are right today, each lose at most 0.05 of F1, and at most 0.10 in any one
   sample. No other cut of the 12 loses more than 0.10.
7. Given the 20 dev cards cut where the coach cut them, one sample: F1 falls by at most 0.03 on average, and
   by more than 0.10 on at most 2 of them.
8. Every cut is one unbroken run of whole paragraphs that holds the first cut, no card holds text its source
   does not, and none is refused.
9. Underline recall over the 20 cards, marked up with `card.markup` 2.0.0, is not below today's.

**In what order.** Conditions 1 to 6, and the passage part of 8, are read from the three cuts reports
(`scripts/run_card_span_eval.py --extend-version 2.0.0 --cuts-only`). The coach's own cuts are looked at
only when those hold (`--from-coachs-cuts`), for 7. The cuts are marked up only when 7 holds too, for 9 and
the rest of 8.

**Reported, and deciding nothing:** `ld-016`, `policy-014` and `policy-003` by name; `ld-016` against the end
the coach has since given it, 808 words, while the rule reads its committed label; how often an answer could
not be used; how often the labels and not the model's numbers set an end of the card, by kind; and the cost.

**On held-out** the promotion gate judges (`scripts/compare_evals.py`), once, with the trim, and not this.

Counts, scores and case ids only:

    .venv/bin/python -m tests.evals.card_spans.short_cut_rule \\
        --cuts <cuts 1.json> <cuts 2.json> <cuts 3.json> --coachs-cuts <coachs-cuts.json> \\
        --marked <1.json> <2.json> <3.json> --marked-baseline <1.1.0 with card.markup 2.0.0.json>
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from statistics import fmean
from typing import Final

from tests.evals.card_spans.corpus import SetupError
from tests.evals.card_spans.cuts_reports import (
    BASELINE,
    MarkedFigures,
    Report,
    Row,
    averaged,
    card_of,
    check_from_the_saved_cuts,
    check_samples,
    condition_table,
    dev_rows,
    every_row,
    f1_of,
    inside_of,
    marked_figures,
    read_report,
    version_of,
)
from tests.evals.card_spans.golden_set import golden_set_of
from tests.evals.card_spans.metrics import ratio
from tests.evals.card_spans.second_look_rule import CUTS_FORMAT, THE_COACHS, Condition, Figure

from debate_core.evidence.selection_contract import OverruledNumber

__all__ = [
    "ONE_PASSAGE",
    "RIGHT_TODAY",
    "CoachsCutFigures",
    "ShortCutFigures",
    "coachs_cut_figures",
    "judge_coachs_cuts",
    "judge_cuts",
    "judge_marked",
    "reported",
    "short_cut_figures",
]

RIGHT_TODAY: Final = frozenset({"ld-013", "pf-011"})
"""The two cuts that hold the coach's whole card already, and can only lose."""

ONE_PASSAGE: Final = RIGHT_TODAY | {
    "ld-003",
    "ld-016",
    "pf-004",
    "pf-010",
    "pf-022",
    "policy-003",
    "policy-006",
    "policy-011",
    "policy-014",
    "policy-015",
}
"""The dev cards whose saved 1.1.0 answer names one passage: the only ones the look is asked about."""

NAMED: Final = ("ld-016", "policy-014", "policy-003")
"""The cards the PM asked to see by name: the coach was asked about the first two, and v1-e09-t46's look
started the third too far back."""

F1_RISE: Final = 0.10
INSIDE_RISE: Final = 0.15
PRECISION_FALL: Final = 0.05
RISE_WITHOUT_THE_BEST_CARD: Final = 0.05
HALF: Final = 0.5
KINDS: Final[Mapping[OverruledNumber, str]] = {
    OverruledNumber.REPEATS_OR_ELSEWHERE: "repeats or elsewhere",
    OverruledNumber.ASIDE: "aside",
    OverruledNumber.NO_LABEL: "no label",
    OverruledNumber.SHORT_OF_ITS_LABELS: "short of its own labels",
}
CUTS_UNDER_HALF: Final = 3
RIGHT_CUT_FALL: Final = 0.05
RIGHT_CUT_FALL_IN_ONE_SAMPLE: Final = 0.10
OTHER_CUT_FALL: Final = 0.10
COACHS_CUTS_FALL: Final = 0.03
BIG_FALL: Final = 0.10
COACHS_CUTS_WITH_A_BIG_FALL: Final = 2


@dataclass(frozen=True)
class ShortCutFigures:
    """What conditions 1 to 6 and the passage part of 8 read, before any markup. A fall is below zero."""

    f1: Figure
    inside: Figure
    precision: Figure
    rise_without_the_best_card: float
    under_half: int
    right_cut_change: float
    """The worse of :data:`RIGHT_TODAY`'s two changes in F1, each the average of its samples."""
    right_cut_change_in_one_sample: float
    """The worst change in F1 of either in any one sample."""
    other_cut_change: float
    """The worst change in F1 of any other of the 12, the average of its samples."""
    broken_cuts: int


@dataclass(frozen=True)
class CoachsCutFigures:
    """What condition 7, and the passage part of 8, read of the looks at the coach's own cuts."""

    change: float
    big_falls: tuple[str, ...]
    """The cards that lose more than :data:`BIG_FALL`."""
    broken_cuts: int


def judge_cuts(cuts: ShortCutFigures) -> tuple[Condition, ...]:
    """Conditions 1 to 6 and the passage part of 8, which decide whether the coach's cuts are looked at."""
    return (
        Condition(
            "1", f"The 12 cuts: F1 up by {F1_RISE:.2f} or more", str(cuts.f1), cuts.f1.change >= F1_RISE
        ),
        Condition(
            "2",
            f"The 12 cuts: underlining inside up by {INSIDE_RISE:.2f} or more",
            str(cuts.inside),
            cuts.inside.change >= INSIDE_RISE,
        ),
        Condition(
            "3",
            f"The 12 cuts: precision down by at most {PRECISION_FALL:.2f}",
            str(cuts.precision),
            cuts.precision.change >= -PRECISION_FALL,
        ),
        Condition(
            "4",
            f"Without the card that gains most, F1 up by {RISE_WITHOUT_THE_BEST_CARD:.2f} or more",
            f"{cuts.rise_without_the_best_card:+.3f}",
            cuts.rise_without_the_best_card >= RISE_WITHOUT_THE_BEST_CARD,
        ),
        Condition(
            "5",
            f"At most {CUTS_UNDER_HALF} cuts with under half of the coach's underlining",
            str(cuts.under_half),
            cuts.under_half <= CUTS_UNDER_HALF,
        ),
        Condition(
            "6, right today",
            f"{' and '.join(sorted(RIGHT_TODAY))}: F1 down by at most {RIGHT_CUT_FALL:.2f} each",
            f"{cuts.right_cut_change:+.3f} at worst",
            cuts.right_cut_change >= -RIGHT_CUT_FALL,
        ),
        Condition(
            "6, one sample",
            f"The same two: F1 down by at most {RIGHT_CUT_FALL_IN_ONE_SAMPLE:.2f} in any one sample",
            f"{cuts.right_cut_change_in_one_sample:+.3f} at worst",
            cuts.right_cut_change_in_one_sample >= -RIGHT_CUT_FALL_IN_ONE_SAMPLE,
        ),
        Condition(
            "6, the others",
            f"Every other cut: F1 down by at most {OTHER_CUT_FALL:.2f}",
            f"{cuts.other_cut_change:+.3f} at worst",
            cuts.other_cut_change >= -OTHER_CUT_FALL,
        ),
        _unbroken("8, passages", cuts.broken_cuts),
    )


def judge_coachs_cuts(looks: CoachsCutFigures) -> tuple[Condition, ...]:
    """Condition 7 and the passage part of 8 for the same looks, which decide whether to mark up."""
    return (
        Condition(
            "7, average",
            f"The coach's own cuts: F1 down by at most {COACHS_CUTS_FALL:.2f}",
            f"{looks.change:+.3f}",
            looks.change >= -COACHS_CUTS_FALL,
        ),
        Condition(
            "7, cards",
            f"At most {COACHS_CUTS_WITH_A_BIG_FALL} of them down by more than {BIG_FALL:.2f}",
            f"{len(looks.big_falls)}{': ' if looks.big_falls else ''}{', '.join(looks.big_falls)}",
            len(looks.big_falls) <= COACHS_CUTS_WITH_A_BIG_FALL,
        ),
        _unbroken("8, the coach's cuts", looks.broken_cuts),
    )


def judge_marked(marked: MarkedFigures) -> tuple[Condition, ...]:
    """The rest of condition 8, and condition 9."""
    return (
        Condition(
            "8, cards",
            "No unsupported text and no refusal",
            f"{marked.unsupported_cards} with unsupported text, {marked.refused_cards} refused",
            marked.unsupported_cards == 0 and marked.refused_cards == 0,
        ),
        Condition(
            "9",
            "Underline recall not below today's",
            str(marked.underline_recall),
            marked.underline_recall.change >= 0,
        ),
    )


def _unbroken(number: str, broken: int) -> Condition:
    asks = "Every cut one unbroken run of whole paragraphs that holds the first cut"
    return Condition(number, asks, f"{broken} that are not", broken == 0)


# --------------------------------------------------------------------------------------------
# From reports to figures
# --------------------------------------------------------------------------------------------


def _precision(counts: Mapping[str, int]) -> float:
    return ratio(counts["selection_both"], counts["selection_model"])


def _change(row: Row) -> float:
    """How far one look moved its card's F1, without the noise of the last binary digits."""
    return round(f1_of(row["cut"]) - f1_of(row["first_cut"]), 9)


def _looked_at(row: Row) -> bool:
    return card_of(row) in ONE_PASSAGE


def _by_card(cuts: Mapping[str, Report]) -> dict[str, list[Row]]:
    rows = every_row(cuts)
    return {card: [row for row in rows if card_of(row) == card] for card in sorted(ONE_PASSAGE)}


def _mean_change(rows: Sequence[Row]) -> float:
    return round(fmean(_change(row) for row in rows), 9)


def short_cut_figures(baseline: Report, cuts: Mapping[str, Report]) -> ShortCutFigures:
    """Three dev cuts reports, as what the conditions read."""
    check_samples(cuts, "cuts reports")
    check_from_the_saved_cuts(baseline, cuts, ONE_PASSAGE, "cuts of one passage")
    _one_version(cuts)
    rows, by_card = every_row(cuts), _by_card(cuts)
    changes = {card: _mean_change(held) for card, held in by_card.items()}
    best = max(changes, key=lambda card: changes[card])
    return ShortCutFigures(
        f1=averaged(rows, f1_of, _looked_at),
        inside=averaged(rows, inside_of, _looked_at),
        precision=averaged(rows, _precision, _looked_at),
        rise_without_the_best_card=round(fmean(moved for card, moved in changes.items() if card != best), 9),
        under_half=sum(
            1 for held in by_card.values() if round(fmean(inside_of(row["cut"]) for row in held), 9) < HALF
        ),
        right_cut_change=min(changes[card] for card in RIGHT_TODAY),
        right_cut_change_in_one_sample=min(_change(row) for card in RIGHT_TODAY for row in by_card[card]),
        other_cut_change=min(changes[card] for card in ONE_PASSAGE - RIGHT_TODAY),
        broken_cuts=sum(1 for row in rows if not row["one_passage"]),
    )


def coachs_cut_figures(cuts: Mapping[str, Report], name: str, looks: Report) -> CoachsCutFigures:
    """The report of looks at the coach's own cuts, by the same version of the look as `cuts`."""
    one = next(iter(cuts.values()))
    if looks.get("format") != CUTS_FORMAT or looks["run"].get("first_cuts") != THE_COACHS:
        raise SetupError(f"{name} is not a report of looks at the coach's own cuts")
    if golden_set_of(looks) != golden_set_of(one):
        raise SetupError(f"{name} was scored on another golden set than the cuts reports")
    _one_version({**cuts, name: looks})
    rows = dev_rows(looks)
    if rows.keys() != dev_rows(one).keys() or not all(row["asked"] for row in rows.values()):
        raise SetupError(f"{name} does not hold a look at every dev card")
    changes = {card: _change(row) for card, row in rows.items()}
    return CoachsCutFigures(
        change=round(fmean(changes.values()), 9),
        big_falls=tuple(sorted(card for card, moved in changes.items() if moved < -BIG_FALL)),
        broken_cuts=sum(1 for row in rows.values() if not row["one_passage"]),
    )


def _one_version(cuts: Mapping[str, Report]) -> None:
    asked = {version_of(report, "card.extend") for report in cuts.values()}
    if len(asked) != 1:
        raise SetupError(f"the reports are of card.extend {', '.join(sorted(asked))}, not of one version")


# --------------------------------------------------------------------------------------------
# What is only reported
# --------------------------------------------------------------------------------------------


def reported(cuts: Mapping[str, Report], looks: Report | None = None) -> list[str]:
    """Each card, `ld-016` against the coach's new end, and what the answers did. None is judged."""
    rows, by_card = every_row(cuts), _by_card(cuts)
    lines = [
        f"Dev F1 over all 20 cards, not judged: {averaged(rows, f1_of, lambda _: True)}",
        "",
        "| Card, not judged | Words | Inside | F1 | F1 in each sample |",
        "|---|---|---|---|---|",
    ]
    for card, held in sorted(by_card.items(), key=lambda one: (one[0] not in NAMED, one[0])):
        words = "/".join(str(row["cut"]["words"]) for row in held)
        name = f"**`{card}`**" if card in NAMED else f"`{card}`"
        lines.append(
            f"| {name} | {held[0]['first_cut']['words']} to {words} | "
            f"{averaged(held, inside_of, lambda _: True)} | {averaged(held, f1_of, lambda _: True)} | "
            f"{'/'.join(f'{f1_of(row["cut"]):.3f}' for row in held)} |"
        )
    for card, held in by_card.items():
        ends = [row["at_the_coachs_new_end"] for row in held if "at_the_coachs_new_end" in row]
        if ends:
            lines += [
                "",
                f"`{card}` against the coach's new end, {ends[0]['cut']['selection_coach']} scored "
                f"characters, for information only: F1 {averaged(ends, f1_of, lambda _: True)}, "
                f"inside {averaged(ends, inside_of, lambda _: True)}",
            ]
    lines += ["", _answers("the 12 cuts", [row for row in rows if row["asked"]], cuts.values())]
    if looks is not None:
        lines += ["", _answers("the coach's own cuts", list(dev_rows(looks).values()), [looks])]
    return lines


def _answers(what: str, asked: Sequence[Row], reports: Iterable[Report]) -> str:
    kinds = [kind for row in asked for kind in row["overruled"]]
    totals = [report["totals"]["cost_usd"] for report in reports]
    cost = "an unknown amount" if None in totals else f"${sum(totals):.4f}"
    return (
        f"{len(asked)} looks at {what}: {sum(1 for row in asked if not row['usable'])} left the cut as it "
        "was because the answer could not be used or was cut off at the token limit; "
        f"in {sum(1 for row in asked if row['overruled'])} the labels set an end and not the model's number, "
        f"by kind of end: {', '.join(f'{said} {kinds.count(kind.value)}' for kind, said in KINDS.items())}; "
        f"{sum(row['repairs'] for row in asked)} answers were repaired. They cost {cost}."
    )


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n", 1)[0] if __doc__ else None)
    parser.add_argument("--cuts", nargs="+", type=Path, required=True, metavar="CUTS-REPORT")
    parser.add_argument("--coachs-cuts", type=Path, metavar="COACHS-CUTS-REPORT")
    parser.add_argument("--marked", nargs="+", type=Path, default=[], metavar="REPORT")
    parser.add_argument("--marked-baseline", type=Path, metavar="REPORT")
    arguments = parser.parse_args(argv)
    looks: Report | None = None
    try:
        if bool(arguments.marked) != (arguments.marked_baseline is not None):
            raise SetupError("--marked and --marked-baseline are given together")
        if arguments.marked and arguments.coachs_cuts is None:
            raise SetupError("--marked needs --coachs-cuts: nothing is marked up before condition 7 is read")
        cuts = {str(path): read_report(path) for path in arguments.cuts}
        conditions = judge_cuts(short_cut_figures(read_report(BASELINE), cuts))
        if arguments.coachs_cuts is not None:
            looks = read_report(arguments.coachs_cuts)
            conditions += judge_coachs_cuts(coachs_cut_figures(cuts, str(arguments.coachs_cuts), looks))
        if arguments.marked:
            marked = {str(path): read_report(path) for path in arguments.marked}
            figures = marked_figures(read_report(arguments.marked_baseline), cuts, marked)
            conditions += judge_marked(figures)
    except (OSError, SetupError, ValueError) as problem:
        print(f"short_cut_rule: {problem}", file=sys.stderr)
        return 2
    if arguments.marked:
        decides = "Passes on dev"
    elif looks is not None:
        decides = "To be marked up"
    else:
        decides = "The coach's own cuts to be looked at"
    print(condition_table(conditions))
    print(f"\n{decides}: {'yes' if all(one.holds for one in conditions) else 'no'}\n")
    print("\n".join(reported(cuts, looks)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

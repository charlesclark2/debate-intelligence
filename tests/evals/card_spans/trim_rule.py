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
import json
import sys
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from statistics import fmean
from typing import Any, Final

from tests.evals.card_spans.corpus import SetupError
from tests.evals.card_spans.golden_set import golden_set_of
from tests.evals.card_spans.metrics import f1, ratio
from tests.evals.card_spans.second_look_rule import CUTS_FORMAT, Condition, Figure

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

BASELINE: Final = (
    Path(__file__).resolve().parents[1]
    / "baselines"
    / "card_spans"
    / "card.select-1.1.0+card.markup-1.1.0__anthropic.claude-sonnet-4-6__golden-2.json"
)
"""The committed report of the saved cuts every sample starts from."""

JOINED: Final = frozenset({"ld-006", "ld-009", "ld-017", "pf-008", "pf-024", "pf-026", "pf-027", "pf-033"})
"""The dev cards whose saved 1.1.0 answer names several passages: the only ones a trim is asked about."""

HOLD_MOST_OF_THE_TEXT: Final = frozenset({"pf-027", "pf-033"})
"""The two joined cards the gain is also given without, and never judged without."""

SAMPLES: Final = 3
F1_RISE: Final = 0.03
LD_F1_FALL: Final = 0.02
OUTSIDE_LEFT: Final = 0.5
INSIDE_FALL: Final = 0.05
UNDERLINE_RECALL_FALL: Final = 0.02

type Row = Mapping[str, Any]
type Report = Mapping[str, Any]


@dataclass(frozen=True)
class CutFigures:
    """What conditions 1 to 4 and the passage part of 5 read, before any markup."""

    f1: Figure
    ld_f1: Figure
    joined_outside: Figure
    """Scored characters outside the coach's cards, summed over the joined cuts of one sample."""
    joined_inside: Figure
    broken_cuts: int


@dataclass(frozen=True)
class MarkedFigures:
    """What the rest of 5, and 6, read once the cuts are marked up."""

    underline_recall: Figure
    refused_cards: int
    unsupported_cards: int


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


def _card(row: Row) -> str:
    return "/".join(row["case_ids"])


def _f1(counts: Mapping[str, int]) -> float:
    both = counts["selection_both"]
    return f1(ratio(both, counts["selection_model"]), ratio(both, counts["selection_coach"]))


def _inside(counts: Mapping[str, int]) -> float:
    return ratio(counts["underline_coach_in_selection"], counts["underline_coach"])


def _outside(counts: Mapping[str, int]) -> int:
    return counts["selection_model"] - counts["selection_both"]


def _dev_rows(report: Report) -> dict[str, Row]:
    return {_card(row): row for row in report["cards"] if row["split"] == "dev"}


def _samples(reports: Mapping[str, Report], what: str) -> None:
    """Refuse anything but three recordings: one report given twice would be averaged as two samples."""
    numbers = [report["run"].get("sample") for report in reports.values()]
    if len(reports) != SAMPLES or None in numbers or len(set(numbers)) != SAMPLES:
        raise SetupError(f"the rule reads {SAMPLES} {what} of different samples, not samples {numbers}")


def _check_from_the_saved_cuts(baseline: Report, cuts: Mapping[str, Report]) -> None:
    """Refuse a report that did not start from the saved cuts, on the same cards and golden set."""
    saved = _dev_rows(baseline)
    for name, report in cuts.items():
        if report.get("format") != CUTS_FORMAT:
            raise SetupError(f"{name} is not a cuts report")
        if golden_set_of(report) != golden_set_of(baseline):
            raise SetupError(f"{name} was scored on another golden set than the saved cuts")
        rows = _dev_rows(report)
        if rows.keys() != saved.keys():
            raise SetupError(f"{name} does not hold every dev card")
        moved = sorted(
            card
            for card, row in rows.items()
            if any(
                row["first_cut"][count] != saved[card]["counts"][count]
                for count in ("selection_both", "selection_model", "underline_coach_in_selection")
            )
        )
        if moved:
            raise SetupError(f"{name} did not start from the saved cuts: {', '.join(moved)}")
        asked = {card for card, row in rows.items() if row.get("asked")}
        if asked != JOINED:
            raise SetupError(
                f"{name} asked about {', '.join(sorted(asked)) or 'no cut'}, not the "
                f"{len(JOINED)} joined cuts"
            )


def _rows(cuts: Mapping[str, Report]) -> list[Row]:
    return [row for report in cuts.values() for row in _dev_rows(report).values()]


def _figure(
    rows: Sequence[Row], score: Callable[[Mapping[str, int]], float], chosen: Callable[[Row], bool]
) -> Figure:
    held = [row for row in rows if chosen(row)]
    return Figure(fmean(score(row["first_cut"]) for row in held), fmean(score(row["cut"]) for row in held))


def _joined(row: Row) -> bool:
    return _card(row) in JOINED


def cut_figures(baseline: Report, cuts: Mapping[str, Report]) -> CutFigures:
    """Three dev cuts reports, as what the conditions read."""
    _samples(cuts, "cuts reports")
    _check_from_the_saved_cuts(baseline, cuts)
    rows = _rows(cuts)
    outside = _figure(rows, _outside, _joined)
    return CutFigures(
        f1=_figure(rows, _f1, lambda _: True),
        ld_f1=_figure(rows, _f1, lambda row: row["event"] == "LD"),
        joined_outside=Figure(outside.before * len(JOINED), outside.after * len(JOINED)),
        joined_inside=_figure(rows, _inside, _joined),
        broken_cuts=sum(1 for row in rows if not row["one_passage"]),
    )


def marked_figures(
    marked_baseline: Report, cuts: Mapping[str, Report], marked: Mapping[str, Report]
) -> MarkedFigures:
    """The ordinary reports of the same three samples, which must mark up exactly the cuts trimmed."""
    _samples(marked, "marked reports")
    pinned = _markup(marked_baseline)
    held = {
        (report["run"]["sample"], card): row
        for report in cuts.values()
        for card, row in _dev_rows(report).items()
    }
    rows: dict[tuple[Any, str], Row] = {}
    for name, report in marked.items():
        if _markup(report) != pinned:
            raise SetupError(f"{name} was marked up with card.markup {_markup(report)}, not {pinned}")
        rows |= {(report["run"]["sample"], card): row for card, row in _dev_rows(report).items()}
    other = sorted(
        f"{card} sample {sample}"
        for (sample, card), row in rows.items()
        if (sample, card) not in held
        or (
            not row["refused"]
            and row["counts"]["selection_model"] != held[sample, card]["cut"]["selection_model"]
        )
    )
    if other or rows.keys() != held.keys():
        raise SetupError(f"the marked reports are not of the cuts that were trimmed: {', '.join(other)}")
    before = _dev_rows(marked_baseline).values()
    return MarkedFigures(
        underline_recall=Figure(
            fmean(row["scores"]["underline_recall"] for row in before),
            fmean(row["scores"]["underline_recall"] for row in rows.values()),
        ),
        refused_cards=sum(1 for row in rows.values() if row["refused"]),
        unsupported_cards=sum(1 for row in rows.values() if row["unsupported"]),
    )


def _markup(report: Report) -> str:
    return next(str(one["version"]) for one in report["prompts"] if one["prompt_id"] == "card.markup")


# --------------------------------------------------------------------------------------------
# What is printed, and only reported
# --------------------------------------------------------------------------------------------


def reported(cuts: Mapping[str, Report]) -> list[str]:
    """The gain with and without the two cards that hold most of the text, each joined card, and the answers
    that could not be used. None is judged."""
    rows = _rows(cuts)
    named = " and ".join(sorted(HOLD_MOST_OF_THE_TEXT))
    without = _figure(rows, _f1, lambda row: _card(row) not in HOLD_MOST_OF_THE_TEXT)
    lines = [
        "| Reported, not judged | Selection F1 |",
        "|---|---|",
        f"| All 20 cards | {_figure(rows, _f1, lambda _: True)} |",
        f"| Without {named} | {without} |",
        "",
        "| Joined card | Words | Inside | F1 |",
        "|---|---|---|---|",
    ]
    for card in sorted(JOINED):
        held = [row for row in rows if _card(row) == card]
        words = "/".join(str(row["cut"]["words"]) for row in held)
        lines.append(
            f"| `{card}` | {held[0]['first_cut']['words']} to {words} | "
            f"{_figure(held, _inside, lambda _: True)} | {_figure(held, _f1, lambda _: True)} |"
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


def _table(conditions: Sequence[Condition]) -> str:
    return "\n".join(
        [
            "| | Asks | Figure | Holds |",
            "|---|---|---|---|",
            *(
                f"| {one.number} | {one.asks} | {one.figure} | {'yes' if one.holds else 'no'} |"
                for one in conditions
            ),
        ]
    )


def _read(path: Path) -> dict[str, Any]:
    return json.loads(path.expanduser().read_text(encoding="utf-8"))


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n", 1)[0] if __doc__ else None)
    parser.add_argument("--cuts", nargs="+", type=Path, required=True, metavar="CUTS-REPORT")
    parser.add_argument("--marked", nargs="+", type=Path, default=[], metavar="REPORT")
    parser.add_argument("--marked-baseline", type=Path, metavar="REPORT")
    arguments = parser.parse_args(argv)
    try:
        if bool(arguments.marked) != (arguments.marked_baseline is not None):
            raise SetupError("--marked and --marked-baseline are given together")
        cuts = {str(path): _read(path) for path in arguments.cuts}
        conditions = judge_cuts(cut_figures(_read(BASELINE), cuts))
        if arguments.marked:
            marked = {str(path): _read(path) for path in arguments.marked}
            figures = marked_figures(_read(arguments.marked_baseline), cuts, marked)
            conditions = (*conditions, *judge_marked(figures))
    except (OSError, SetupError, ValueError) as problem:
        print(f"trim_rule: {problem}", file=sys.stderr)
        return 2
    holds = "yes" if all(one.holds for one in conditions) else "no"
    print(_table(conditions))
    print(f"\n{'Passes on dev' if arguments.marked else 'To be marked up'}: {holds}\n")
    print("\n".join(reported(cuts)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

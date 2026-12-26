"""Whether a second look (`card.extend`) makes longer cards better and not only longer (v1-e09-t46).

The PM's ruling of 2026-12-25, fixed before anything was recorded and never changed after. Every arm starts
from the baseline's own cuts, v1-e09-t18's samples 4 to 6, and is read on the average of three samples of each
card. **On dev an arm must meet all seven:**

1. Longer cards: the share of the coach's underlining inside the cut is up by at least 0.10.
2. Longer cards: selection precision is down by at most 0.05.
3. Longer cards: selection F1 is up by at least 0.05.
4. Shorter cards: selection F1 is down by at most 0.02, and precision by at most 0.03.
5. Without the longer card that gains most, condition 1's gain is still at least 0.05.
6. Every cut is one unbroken passage of whole paragraphs that holds the first cut; no card holds text its
   source does not; and at most 2 of the 60 cuts are refused.
7. Underline F1 over the 20 cards, marked up with `card.markup` 2.0.0, is not below the baseline's.

The longer and the shorter ten are the task's own groups, by the letters in the coach's cut (:data:`LONGER`
and :data:`SHORTER`). A cut that is simply longer raises 1 and 3, which is what 2 and 4 are for.

**In what order.** Conditions 1 to 5, and the passage part of 6, are read from *cuts reports*, which hold no
markup (`scripts/run_card_span_eval.py --cuts-only`). Only an arm that meets those is marked up, and 7 and the
rest of 6 are read from its ordinary reports.

**Which arm goes to held-out.** Of the arms that meet all seven, the highest selection F1 on the longer cards,
or Sonnet 5.5 when it is within 0.02 of that. When none does, nothing goes.

**On held-out,** over all ten cards together: the share inside and selection F1 are not below the baseline's,
precision is down by at most 0.05, and condition 6 holds with at most 1 of the 30 cuts refused. A win there
comes to the PM: nothing here moves dev or prod.

Counts, scores, card types and case ids only:

    .venv/bin/python -m tests.evals.card_spans.second_look_rule \\
        --arm "Sonnet 5.5" <cuts 4.json> <cuts 5.json> <cuts 6.json> --arm "Sonnet 5.6" ... \\
        --marked "Sonnet 5.5" <sample 4.json> <sample 5.json> <sample 6.json>
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from statistics import fmean, median
from typing import Any, Final

from tests.evals.card_spans.card_diagnostics import underline_f1
from tests.evals.card_spans.card_types import read_card_types
from tests.evals.card_spans.corpus import SetupError
from tests.evals.card_spans.golden_set import golden_set_of
from tests.evals.card_spans.markup_choice_rule import BASELINE
from tests.evals.card_spans.metrics import CaseCounts, f1, ratio
from tests.evals.card_spans.paired_comparison import PairedResult, compare, pair_reports

__all__ = [
    "CUTS_FORMAT",
    "LONGER",
    "SHORTER",
    "THE_COACHS",
    "Condition",
    "CutFigures",
    "Figure",
    "MarkedFigures",
    "arm_for_held_out",
    "cut_figures",
    "judge_cuts",
    "judge_held_out",
    "judge_marked",
    "marked_figures",
]

CUTS_FORMAT: Final = "card-span-cuts-report/1"
THE_COACHS: Final = "the coach's"
"""What a cuts report's run names as its `first_cuts` when they were the coach's own (v1-e09-t56)."""

LONGER: Final = frozenset(
    {
        "ld-003",
        "ld-006",
        "ld-016",
        "ld-017",
        "pf-004",
        "pf-008",
        "pf-010",
        "pf-011",
        "pf-024",
        "policy-003",
    }
)
SHORTER: Final = frozenset(
    {
        "ld-009",
        "ld-013",
        "pf-022",
        "pf-026",
        "pf-027",
        "pf-033",
        "policy-006",
        "policy-011",
        "policy-014",
        "policy-015",
    }
)
SET_APART: Final = frozenset({"ld-003", "ld-016", "pf-010"})
"""Longer cards the figures are also given without, and never judged without: two run on into text their tag
does not claim, and one has a single underlined sentence for half its marks."""

SAMPLES: Final = (4, 5, 6)
LONGER_INSIDE_RISE: Final = 0.10
LONGER_PRECISION_FALL: Final = 0.05
LONGER_F1_RISE: Final = 0.05
SHORTER_F1_FALL: Final = 0.02
SHORTER_PRECISION_FALL: Final = 0.03
RISE_WITHOUT_THE_BEST_CARD: Final = 0.05
REFUSED_ON_DEV: Final = 2
REFUSED_ON_HELD_OUT: Final = 1
HELD_OUT_PRECISION_FALL: Final = 0.05
CLOSE_F1: Final = 0.02
CHEAPER_MODEL: Final = "claude-sonnet-5-5"

type Row = Mapping[str, Any]
type Reports = Mapping[str, Mapping[str, Any]]


@dataclass(frozen=True)
class Figure:
    """One average, before the second look and after it."""

    before: float
    after: float

    @property
    def change(self) -> float:
        """How far it moved, without the noise of the last binary digits at a ruled edge."""
        return round(self.after - self.before, 9)

    def __str__(self) -> str:
        return f"{self.before:.3f} to {self.after:.3f}: {self.change:+.3f}"


@dataclass(frozen=True)
class CutFigures:
    """What the conditions read of one arm's cuts, before any markup."""

    longer_inside: Figure
    longer_precision: Figure
    longer_f1: Figure
    shorter_precision: Figure
    shorter_f1: Figure
    longer_inside_rise_without_the_best_card: float
    broken_cuts: int
    model: str = ""


@dataclass(frozen=True)
class MarkedFigures:
    """What the conditions read of one arm once its cuts are marked up."""

    underline_f1: Figure
    refused_cuts: int
    unsupported_cards: int


@dataclass(frozen=True)
class Condition:
    """One condition: its number, what it asks, the figure it read, and whether it holds."""

    number: str
    asks: str
    figure: str
    holds: bool


def judge_cuts(cuts: CutFigures) -> tuple[Condition, ...]:
    """Conditions 1 to 5 and the passage part of 6, which decide whether an arm is marked up."""
    return (
        Condition(
            "1",
            f"Longer: underlining inside up by {LONGER_INSIDE_RISE:.2f} or more",
            str(cuts.longer_inside),
            cuts.longer_inside.change >= LONGER_INSIDE_RISE,
        ),
        Condition(
            "2",
            f"Longer: precision down by at most {LONGER_PRECISION_FALL:.2f}",
            str(cuts.longer_precision),
            cuts.longer_precision.change >= -LONGER_PRECISION_FALL,
        ),
        Condition(
            "3",
            f"Longer: F1 up by {LONGER_F1_RISE:.2f} or more",
            str(cuts.longer_f1),
            cuts.longer_f1.change >= LONGER_F1_RISE,
        ),
        Condition(
            "4",
            f"Shorter: F1 down by at most {SHORTER_F1_FALL:.2f}, precision by {SHORTER_PRECISION_FALL:.2f}",
            f"F1 {cuts.shorter_f1}; precision {cuts.shorter_precision}",
            cuts.shorter_f1.change >= -SHORTER_F1_FALL
            and cuts.shorter_precision.change >= -SHORTER_PRECISION_FALL,
        ),
        Condition(
            "5",
            f"Without the card that gains most, inside still up by {RISE_WITHOUT_THE_BEST_CARD:.2f} or more",
            f"{cuts.longer_inside_rise_without_the_best_card:+.3f}",
            round(cuts.longer_inside_rise_without_the_best_card, 9) >= RISE_WITHOUT_THE_BEST_CARD,
        ),
        _passages(cuts.broken_cuts),
    )


def _passages(broken: int) -> Condition:
    return Condition(
        "6, passages",
        "Every cut one unbroken passage of whole paragraphs that holds the first cut",
        f"{broken} that are not",
        broken == 0,
    )


def _cards(marked: MarkedFigures, most_refused: int) -> Condition:
    return Condition(
        "6, cards",
        f"No unsupported text, and at most {most_refused} cuts refused",
        f"{marked.unsupported_cards} with unsupported text, {marked.refused_cuts} refused",
        marked.unsupported_cards == 0 and marked.refused_cuts <= most_refused,
    )


def judge_marked(marked: MarkedFigures) -> tuple[Condition, ...]:
    """The rest of condition 6, and condition 7."""
    return (
        _cards(marked, REFUSED_ON_DEV),
        Condition("7", "Underline F1 not below", str(marked.underline_f1), marked.underline_f1.change >= 0),
    )


def judge_held_out(
    inside: Figure, precision: Figure, selection_f1: Figure, broken_cuts: int, marked: MarkedFigures
) -> tuple[Condition, ...]:
    """The held-out conditions, over all ten cards together."""
    return (
        Condition("held-out 1", "Underlining inside not below", str(inside), inside.change >= 0),
        Condition("held-out 2", "Selection F1 not below", str(selection_f1), selection_f1.change >= 0),
        Condition(
            "held-out 3",
            f"Precision down by at most {HELD_OUT_PRECISION_FALL:.2f}",
            str(precision),
            precision.change >= -HELD_OUT_PRECISION_FALL,
        ),
        _passages(broken_cuts),
        _cards(marked, REFUSED_ON_HELD_OUT),
    )


def arm_for_held_out(arms: Mapping[str, tuple[CutFigures, MarkedFigures | None]]) -> str | None:
    """The arm dev sends to held-out, or None. An arm that was not marked up has not met all seven."""
    met = {
        name: cuts
        for name, (cuts, marked) in arms.items()
        if marked is not None and all(one.holds for one in (*judge_cuts(cuts), *judge_marked(marked)))
    }
    if not met:
        return None
    best = max(cuts.longer_f1.after for cuts in met.values())
    close = [name for name, cuts in met.items() if round(best - cuts.longer_f1.after, 9) <= CLOSE_F1]
    return min(close, key=lambda name: (met[name].model != CHEAPER_MODEL, -met[name].longer_f1.after))


# --------------------------------------------------------------------------------------------
# From reports to figures
# --------------------------------------------------------------------------------------------


def _inside(counts: Mapping[str, int]) -> float:
    return ratio(counts["underline_coach_in_selection"], counts["underline_coach"])


def _precision(counts: Mapping[str, int]) -> float:
    return ratio(counts["selection_both"], counts["selection_model"])


def _f1(counts: Mapping[str, int]) -> float:
    return f1(_precision(counts), ratio(counts["selection_both"], counts["selection_coach"]))


def _rows(reports: Reports) -> list[tuple[int, Row]]:
    return [(report["run"]["sample"], row) for report in reports.values() for row in report["cards"]]


def _is_one_of(cards: frozenset[str]) -> Callable[[Row], bool]:
    return lambda row: not cards.isdisjoint(row["case_ids"])


def _figure(
    rows: Sequence[Row], score: Callable[[Mapping[str, int]], float], chosen: Callable[[Row], bool]
) -> Figure:
    held = [row for row in rows if chosen(row)]
    return Figure(fmean(score(row["first_cut"]) for row in held), fmean(score(row["cut"]) for row in held))


def _card_rises(rows: Sequence[Row], chosen: Callable[[Row], bool]) -> dict[str, float]:
    rises: dict[str, list[float]] = {}
    for row in rows:
        if chosen(row):
            rises.setdefault("/".join(row["case_ids"]), []).append(
                _inside(row["cut"]) - _inside(row["first_cut"])
            )
    return {card: fmean(values) for card, values in rises.items()}


def _check_from_the_baseline(baseline: Reports, cuts: Reports, name: str, split: str) -> None:
    """Refuse an arm that did not start from the baseline's own cuts: three samples of every card, on its
    golden set, each first cut the size the baseline's report gives it. A cut the baseline refused at
    markup has no size there, and is left out of the last."""
    first = next(iter(baseline.values()))
    theirs = {
        (tuple(row["case_ids"]), sample): row for sample, row in _rows(baseline) if row["split"] == split
    }
    ours: dict[tuple[tuple[str, ...], int], Row] = {}
    for report_name, report in cuts.items():
        if report.get("format") != CUTS_FORMAT:
            raise SetupError(f"{report_name} is not a cuts report")
        if golden_set_of(report) != golden_set_of(first):
            raise SetupError(f"{report_name} was scored on another golden set than the baseline")
        for row in report["cards"]:
            key = (tuple(row["case_ids"]), report["run"]["sample"])
            if key in ours:
                raise SetupError(f"{name}: {', '.join(key[0])} is held twice as sample {key[1]}")
            ours[key] = row
    if ours.keys() != theirs.keys():
        raise SetupError(f"{name} does not hold the baseline's samples of every {split} card")
    moved = sorted(
        f"{'/'.join(key[0])} sample {key[1]}"
        for key, row in ours.items()
        if not theirs[key]["refused"]
        and any(
            row["first_cut"][count] != theirs[key]["counts"][count]
            for count in ("selection_both", "selection_model", "underline_coach_in_selection")
        )
    )
    if moved:
        raise SetupError(f"{name} did not start from the baseline's cuts: {', '.join(moved)}")


def _model(report: Mapping[str, Any]) -> str:
    return str((report.get("prompt_routes", {}).get("card.extend") or report["route"])["model_id"])


def cut_figures(baseline: Reports, cuts: Reports, name: str) -> CutFigures:
    """One arm's dev cuts reports, as what the conditions read."""
    _check_from_the_baseline(baseline, cuts, name, "dev")
    rows = [row for _, row in _rows(cuts)]
    longer, shorter = _is_one_of(LONGER), _is_one_of(SHORTER)
    rises = sorted(_card_rises(rows, longer).values())
    return CutFigures(
        longer_inside=_figure(rows, _inside, longer),
        longer_precision=_figure(rows, _precision, longer),
        longer_f1=_figure(rows, _f1, longer),
        shorter_precision=_figure(rows, _precision, shorter),
        shorter_f1=_figure(rows, _f1, shorter),
        longer_inside_rise_without_the_best_card=fmean(rises[:-1]),
        broken_cuts=sum(1 for row in rows if not row["one_passage"]),
        model=_model(next(iter(cuts.values()))),
    )


def marked_figures(baseline: Reports, cuts: Reports, marked: Reports, name: str, split: str) -> MarkedFigures:
    """One arm's ordinary reports, which must mark up exactly the cuts its cuts reports hold."""
    held = {(tuple(row["case_ids"]), sample): row for sample, row in _rows(cuts)}
    rows = {(tuple(row["case_ids"]), sample): row for sample, row in _rows(marked)}
    if rows.keys() != held.keys():
        raise SetupError(f"{name} was not marked up on every cut it made")
    other = sorted(
        f"{'/'.join(key[0])} sample {key[1]}"
        for key, row in rows.items()
        if not row["refused"] and row["counts"]["selection_model"] != held[key]["cut"]["selection_model"]
    )
    if other:
        raise SetupError(f"{name} marked up other cuts than it made: {', '.join(other)}")
    before = [row for _, row in _rows(baseline) if row["split"] == split]
    return MarkedFigures(
        underline_f1=Figure(
            fmean(underline_f1(CaseCounts(**row["counts"])) for row in before),
            fmean(underline_f1(CaseCounts(**row["counts"])) for row in rows.values()),
        ),
        refused_cuts=sum(1 for row in rows.values() if row["refused"]),
        unsupported_cards=sum(1 for row in rows.values() if row["unsupported"]),
    )


# --------------------------------------------------------------------------------------------
# What is printed, and only reported
# --------------------------------------------------------------------------------------------


def _interval(
    cuts: Reports, score: Callable[[Mapping[str, int]], float], chosen: Callable[[Row], bool]
) -> str:
    """The change's 95% interval, over the cards. Reported, never judged."""

    def arm(which: str) -> dict[str, Any]:
        return {
            name: {"cards": [{**row, "scored": row[which]} for row in report["cards"] if chosen(row)]}
            for name, report in cuts.items()
        }

    result: PairedResult = compare(
        pair_reports(arm("first_cut"), arm("cut"), lambda row: score(row["scored"])).cards
    )
    return f"{result.low:+.3f} to {result.high:+.3f}"


def _reported(cuts: Reports, split: str) -> list[str]:
    """Each group, each card type, how long the cuts got, and what the second look cost. None is judged."""
    rows = [row for _, row in _rows(cuts)]
    types = read_card_types()
    groups: list[tuple[str, Callable[[Row], bool]]] = [("All cards", lambda _: True)]
    if split == "dev":
        without = LONGER - SET_APART
        groups += [
            ("Longer", _is_one_of(LONGER)),
            (f"Longer without {', '.join(sorted(SET_APART))}", _is_one_of(without)),
            ("Shorter", _is_one_of(SHORTER)),
        ]
    for kind in sorted({types[row["case_ids"][0]].card_type for row in rows}):
        groups.append((kind, lambda row, kind=kind: types[row["case_ids"][0]].card_type == kind))  # type: ignore[misc]
    lines = [
        "| Reported, not judged | Cards | Inside | 95% | Precision | 95% | F1 | 95% |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for title, chosen in groups:
        cards = len({tuple(row["case_ids"]) for row in rows if chosen(row)})
        cells = [
            cell
            for score in (_inside, _precision, _f1)
            for cell in (str(_figure(rows, score, chosen)), _interval(cuts, score, chosen))
        ]
        lines.append(f"| {title} | {cards} | {' | '.join(cells)} |")
    words = [(row["first_cut"]["words"], row["cut"]["words"]) for row in rows]
    changed = sum(1 for row in rows if row["paragraphs_before"] or row["paragraphs_after"])
    unusable = sum(1 for row in rows if not row["usable"])
    cost = [row["cost_usd"] for row in rows]
    lines += [
        "",
        f"{changed} of {len(rows)} cuts lengthened, {unusable} left alone after an unusable answer. "
        f"Words: median {median(a for a, _ in words):.0f} to {median(b for _, b in words):.0f}, longest "
        f"{max(a for a, _ in words)} to {max(b for _, b in words)}. The second look cost "
        + ("an unknown amount" if None in cost else f"${fmean(cost):.4f} a card"),
    ]
    return lines


def _table(conditions: Sequence[Condition]) -> list[str]:
    return [
        "| | Asks | Figure | Holds |",
        "|---|---|---|---|",
        *(
            f"| {one.number} | {one.asks} | {one.figure} | {'yes' if one.holds else 'no'} |"
            for one in conditions
        ),
    ]


def _read(paths: Sequence[str]) -> dict[str, Any]:
    return {
        Path(path).name: json.loads(Path(path).expanduser().read_text(encoding="utf-8")) for path in paths
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n", 1)[0] if __doc__ else None)
    parser.add_argument("--split", choices=("dev", "held-out"), default="dev")
    parser.add_argument("--arm", nargs="+", action="append", required=True, metavar="NAME CUTS-REPORT...")
    parser.add_argument("--marked", nargs="+", action="append", default=[], metavar="NAME REPORT...")
    arguments = parser.parse_args(argv)
    try:
        baseline = _read([str(path) for path in BASELINE])
        arms = {name: _read(paths) for name, *paths in arguments.arm}
        marked = {name: _read(paths) for name, *paths in arguments.marked}
        if not marked.keys() <= arms.keys():
            raise SetupError("--marked names an arm that --arm does not")
        judged: dict[str, tuple[CutFigures, MarkedFigures | None]] = {}
        for name, cuts in arms.items():
            print(f"\n{name}\n")
            if arguments.split == "dev":
                figures = cut_figures(baseline, cuts, name)
                conditions = judge_cuts(figures)
                after = marked_figures(baseline, cuts, marked[name], name, "dev") if name in marked else None
                judged[name] = (figures, after)
                print("\n".join(_table((*conditions, *(judge_marked(after) if after else ())))))
                if after is None:
                    print(f"\nTo be marked up: {'yes' if all(one.holds for one in conditions) else 'no'}")
            else:
                _check_from_the_baseline(baseline, cuts, name, "held-out")
                rows = [row for _, row in _rows(cuts)]
                if name not in marked:
                    raise SetupError(f"the held-out conditions need {name} marked up")
                conditions = judge_held_out(
                    *(_figure(rows, score, lambda _: True) for score in (_inside, _precision, _f1)),
                    broken_cuts=sum(1 for row in rows if not row["one_passage"]),
                    marked=marked_figures(baseline, cuts, marked[name], name, "held-out"),
                )
                print("\n".join(_table(conditions)))
            print("\n" + "\n".join(_reported(cuts, arguments.split)))
    except (OSError, SetupError, ValueError) as problem:
        print(f"second_look_rule: {problem}", file=sys.stderr)
        return 2
    if marked and arguments.split == "dev":
        print(f"\nTo held-out: {arm_for_held_out(judged) or 'none. No arm meets all seven conditions'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

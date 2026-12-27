"""Whether 1.9.0's line on length makes `card.select` stop where the argument does (v1-e09-t61).

The PM's ruling of 2026-12-27, fixed before 1.9.0 was recorded and never changed after. 1.9.0 is 1.4.0 with
one line changed for the five guided types. It is read from three new samples of the dev cards on Sonnet 5.5
at effort high (:data:`SAMPLES`), as *cuts reports*, against 1.4.0's saved samples 4, 5 and 6
(:data:`BASE_CUTS`), all on version 3 of the golden set. A figure is the average of the three samples, but
where a condition says otherwise. **All must hold:**

1. Too short (:data:`TOO_SHORT`, 8 cards): selection recall is up by 0.10 or more.
2. Too short, without `ld-017`: selection recall does not fall.
3. By forecast for all 40 cards, on the average and again in sample 7 alone: LD's underline recall is 0.53 or
   more, and selection F1 is 0.68 for Policy, 0.70 for LD and 0.50 for PF. **It is never the gate:** prod's
   held-out figures stand in for the ones nobody has recorded.
3b. The cuts of the ten LD dev cards hold 0.80 or more of the coach's underlining.
4. Right today (:data:`RIGHT_TODAY`, 11 cards): none loses over 0.05 of selection F1 on average, or is over
   0.10 below 1.4.0's own lowest sample in any one. A card whose F1 varies by more than 0.10 on 1.4.0 itself
   (:data:`VARY_ON_THEIR_OWN`) is read by its lowest sample alone.
5. The other 8 cards (:data:`THE_OTHERS`): selection recall is in no sample over 0.10 below 1.4.0's lowest.
6. Too long (:data:`TOO_LONG`, 7 cards): at most 1,683 words a sample lie outside the coach's cards,
   1.4.0's own average as these reports count it (1,682.67).
6b. Too short: selection precision is 0.90 or more.
6c. All 27: selection precision is 0.848 or more, and selection F1 is above 0.746.

A condition on the real cuts, 7, is read later and elsewhere.

**`ld-020`,** the one kritik, is not asked: 1.9.0 sends a kritik exactly what 1.4.0 does, so its answers in
samples 4, 5 and 6 stand as samples 7, 8 and 9. The gain in condition 1 has to come from the other seven.

**The forecast of underline recall.** Cuts alone have no underlining. A cut with the same counts as one of
1.4.0's marked cuts of that card takes that cut's own recall, or the average where several match. Any other
takes the share of the coach's underlining inside it, times the lower of two rates at which such underlining
is found on that card: prod's, and 1.4.0's average.

A refused cut finds nothing: it scores 0 everywhere, and is counted in the line under the table.

This asks no model and reads no held-out card. It prints counts, scores and case ids only:

    .venv/bin/python -m tests.evals.card_spans.length_line_rule \\
        <sample 7.json> <sample 8.json> <sample 9.json>
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Callable, Collection, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from statistics import fmean
from typing import Any, Final

from tests.evals.card_spans.corpus import SetupError
from tests.evals.card_spans.cuts_reports import (
    Report,
    Row,
    condition_table,
    dev_rows,
    f1_of,
    inside_of,
    read_report,
    version_of,
)
from tests.evals.card_spans.golden_set import golden_set_of
from tests.evals.card_spans.metrics import ratio
from tests.evals.card_spans.newer_model_rule import FLOORS, PROD, PRODS_HELD_OUT
from tests.evals.card_spans.second_look_rule import Condition, Figure
from tests.evals.card_spans.worked_examples_rule import SELECT_CUTS_FORMAT

__all__ = [
    "BASE_CUTS",
    "BASE_MARKED",
    "NOT_ASKED",
    "RIGHT_TODAY",
    "SAMPLES",
    "THE_OTHERS",
    "TOO_LONG",
    "TOO_SHORT",
    "VARY_ON_THEIR_OWN",
    "LengthLineFigures",
    "judge",
    "length_line_figures",
    "main",
]

VERSION: Final = "1.9.0"
SAMPLES: Final = (7, 8, 9)
THE_NAMED_SAMPLE: Final = 7
"""The first new sample, named before it was recorded, whose figures must hold on their own in condition 3."""
NOT_ASKED: Final = "ld-020"
ROUTE: Final = ("anthropic_api", "claude-sonnet-5-5", "high", 16384)
"""Provider, model, effort and output limit: dev's route, so v1-e09-t78 can use the same answers."""

BASELINES: Final = Path(__file__).resolve().parents[1] / "baselines"
BASE_CUTS: Final = tuple(
    BASELINES
    / "card_cuts"
    / f"card.select-1.4.0__claude-sonnet-5-5@high__dev__golden-3__sample-{sample}__cuts.json"
    for sample in (4, 5, 6)
)
BASE_MARKED: Final = tuple(
    BASELINES
    / "card_spans"
    / (
        "card.select-1.4.0+card.markup-2.2.0+card.mark_again-1.0.0__claude-sonnet-5-5@high+claude-sonnet-5-6"
        f"__dev__golden-3__whole-sentences__sample-{sample}.json"
    )
    for sample in (4, 5, 6)
)
"""The same cuts, marked up as v1-e09-t78's candidate marks up."""

LEAD: Final = "ld-017"
TOO_SHORT: Final = frozenset(
    {"ld-006", "ld-017", "ld-020", "ld-021", "pf-008", "pf-010", "pf-024", "policy-014"}
)
"""The dev cards whose cuts by 1.4.0 hold under 0.70 of the coach's card."""
RIGHT_TODAY: Final = frozenset(
    {
        "ld-009",
        "ld-016",
        "ld-023",
        "ld-024",
        "pf-004",
        "pf-011",
        "pf-022",
        "policy-006",
        "policy-011",
        "policy-018",
        "policy-021",
    }
)
"""The dev cards 1.4.0 cuts with a selection F1 of 0.90 or more."""
VARY_ON_THEIR_OWN: Final = frozenset({"ld-009", "ld-024"})
"""Those of them whose F1 differs by more than 0.10 between 1.4.0's own three samples."""
THE_OTHERS: Final = frozenset(
    {"ld-003", "ld-013", "pf-026", "pf-027", "pf-033", "policy-003", "policy-015", "policy-019"}
)
TOO_LONG: Final = frozenset(
    {"ld-003", "ld-024", "pf-026", "pf-027", "policy-003", "policy-015", "policy-019"}
)
"""The cards that ran long on 1.4.0, as the PM named them."""

SHORT_RECALL_RISE: Final = 0.10
LD_UNDERLINING_HELD: Final = 0.80
RIGHT_CARD_FALL: Final = 0.05
BELOW_THE_LOWEST: Final = 0.10
LONG_WORDS_OUTSIDE: Final = 1683
SHORT_PRECISION: Final = 0.90
PRECISION: Final = 0.848
F1_ABOVE: Final = 0.746


@dataclass(frozen=True)
class Forecast:
    """One measure of one event over all its cards, with prod's held-out figures standing in."""

    average: float
    named_sample: float


@dataclass(frozen=True)
class LengthLineFigures:
    """What the conditions read."""

    short_recall: Figure
    short_recall_without_the_lead: Figure
    ld_underline_recall: Forecast
    f1_by_event: Mapping[str, Forecast]
    ld_underlining_held: Figure
    right_average: Mapping[str, float]
    """Each right card's change in F1 on average, without the cards that vary on their own."""
    right_below_lowest: Mapping[str, float]
    """Each right card's worst sample, from 1.4.0's lowest."""
    others_below_lowest: Mapping[str, float]
    """The same of the other cards' recall."""
    long_words_outside: Figure
    """Words a sample, over the seven cards."""
    short_precision: Figure
    precision: Figure
    f1: Figure


def judge(figures: LengthLineFigures) -> tuple[Condition, ...]:
    """Every condition, a line for each limit."""
    recall_floor = FLOORS["LD"].recall
    return (
        Condition(
            "1",
            f"Too short: recall up by {SHORT_RECALL_RISE:.2f} or more",
            str(figures.short_recall),
            figures.short_recall.change >= SHORT_RECALL_RISE,
        ),
        Condition(
            "2",
            f"Too short without {LEAD}: recall does not fall",
            str(figures.short_recall_without_the_lead),
            figures.short_recall_without_the_lead.change >= 0,
        ),
        *_over("3", "LD underline recall", figures.ld_underline_recall, recall_floor),
        *(
            condition
            for event, forecast in figures.f1_by_event.items()
            for condition in _over("3", f"{event} selection F1", forecast, FLOORS[event].f1)
        ),
        Condition(
            "3b",
            f"LD dev cuts hold {LD_UNDERLINING_HELD:.2f} or more of the coach's underlining",
            str(figures.ld_underlining_held),
            round(figures.ld_underlining_held.after, 9) >= LD_UNDERLINING_HELD,
        ),
        _each_card(
            "4, average",
            "Right today: no F1 down by over",
            RIGHT_CARD_FALL,
            figures.right_average,
            "on average",
        ),
        _each_card(
            "4, one sample",
            "Right today: no F1 below 1.4.0's lowest by over",
            BELOW_THE_LOWEST,
            figures.right_below_lowest,
            "in any sample",
        ),
        _each_card(
            "5",
            "The other 8: no recall below 1.4.0's lowest by over",
            BELOW_THE_LOWEST,
            figures.others_below_lowest,
            "in any sample",
        ),
        Condition(
            "6",
            f"Too long: at most {LONG_WORDS_OUTSIDE:,} words a sample outside the coach's cards",
            f"{figures.long_words_outside.before:,.0f} to {figures.long_words_outside.after:,.0f}",
            figures.long_words_outside.after <= LONG_WORDS_OUTSIDE,
        ),
        Condition(
            "6b",
            f"Too short: precision {SHORT_PRECISION:.2f} or more",
            str(figures.short_precision),
            round(figures.short_precision.after, 9) >= SHORT_PRECISION,
        ),
        Condition(
            "6c",
            f"All 27: precision {PRECISION:.3f} or more",
            f"{figures.precision.before:.4f} to {figures.precision.after:.4f}",
            round(figures.precision.after, 9) >= PRECISION,
        ),
        Condition(
            "6c",
            f"All 27: F1 above {F1_ABOVE:.3f}",
            f"{figures.f1.before:.4f} to {figures.f1.after:.4f}",
            round(figures.f1.after, 9) > F1_ABOVE,
        ),
    )


def _over(number: str, measure: str, forecast: Forecast, floor: float) -> tuple[Condition, Condition]:
    asks = f"{measure} on all, by forecast, {floor:.2f} or more"
    return (
        Condition(f"{number}, average", asks, f"{forecast.average:.3f}", round(forecast.average, 9) >= floor),
        Condition(
            f"{number}, sample {THE_NAMED_SAMPLE}",
            asks,
            f"{forecast.named_sample:.3f}",
            round(forecast.named_sample, 9) >= floor,
        ),
    )


def _each_card(number: str, asks: str, fall: float, changes: Mapping[str, float], when: str) -> Condition:
    past = {card: change for card, change in changes.items() if change < -fall}
    worst = min(changes, key=lambda card: (changes[card], card))
    figure = ", ".join(f"{card} {change:+.3f}" for card, change in sorted(past.items()))
    return Condition(
        number, f"{asks} {fall:.2f} {when}", figure or f"lowest is {worst} {changes[worst]:+.3f}", not past
    )


# --------------------------------------------------------------------------------------------
# From reports to figures
# --------------------------------------------------------------------------------------------

type Samples = tuple[Mapping[str, Row], ...]
"""Each sample's rows, by card."""


def length_line_figures(
    prod: Report, base: Sequence[Report], marked: Sequence[Report], new: Mapping[str, Report]
) -> LengthLineFigures:
    """The new cuts beside 1.4.0's, as what the conditions read."""
    before: Samples = tuple(dev_rows(report) for report in base)
    after = _the_new_rows(base, new)
    underlining = _UnderliningForecast(prod, marked)

    def averaged(score: Callable[[Row], float], cards: Collection[str]) -> Figure:
        return Figure(_mean(before, score, cards), _mean(after, score, cards))

    def from_the_lowest(score: Callable[[Row], float], cards: Collection[str]) -> dict[str, float]:
        return {
            card: round(
                min(score(rows[card]) for rows in after) - min(score(rows[card]) for rows in before), 9
            )
            for card in sorted(cards)
        }

    every, ld = set(before[0]), {card for card, row in before[0].items() if row["event"] == "LD"}
    outside = averaged(lambda row: row["cut"]["words_outside"], TOO_LONG)
    return LengthLineFigures(
        short_recall=averaged(_recall, TOO_SHORT),
        short_recall_without_the_lead=averaged(_recall, TOO_SHORT - {LEAD}),
        ld_underline_recall=_forecast(after, underlining, "LD", PRODS_HELD_OUT["LD"][1].recall),
        f1_by_event={
            event: _forecast(after, _f1, event, held_out.f1)
            for event, (_, held_out) in PRODS_HELD_OUT.items()
        },
        ld_underlining_held=averaged(_inside, ld),
        right_average={
            card: averaged(_f1, {card}).change for card in sorted(RIGHT_TODAY - VARY_ON_THEIR_OWN)
        },
        right_below_lowest=from_the_lowest(_f1, RIGHT_TODAY),
        others_below_lowest=from_the_lowest(_recall, THE_OTHERS),
        long_words_outside=Figure(outside.before * len(TOO_LONG), outside.after * len(TOO_LONG)),
        short_precision=averaged(_precision, TOO_SHORT),
        precision=averaged(_precision, every),
        f1=averaged(_f1, every),
    )


def _mean(samples: Samples, score: Callable[[Row], float], cards: Collection[str]) -> float:
    return fmean(score(rows[card]) for rows in samples for card in sorted(cards))


def _the_new_rows(base: Sequence[Report], new: Mapping[str, Report]) -> Samples:
    """Each new sample's rows, 7, 8 and 9 in order, with `ld-020`'s from 1.4.0's 4, 5 and 6. A report of
    anything else is refused, never averaged in."""
    samples: dict[int, dict[str, Row]] = {}
    asked = dev_rows(base[0]).keys() - {NOT_ASKED}
    for name, report in new.items():
        run = report["run"]
        if report.get("format") != SELECT_CUTS_FORMAT:
            raise SetupError(f"{name} is not a report of card.select's cuts alone")
        if version_of(report, "card.select") != VERSION:
            raise SetupError(f"{name} was cut with card.select {version_of(report, 'card.select')}")
        route = report["prompt_routes"].get("card.select", {})
        if tuple(route.get(field) for field in ("provider", "model_id", "effort", "max_tokens")) != ROUTE:
            raise SetupError(f"{name} was not answered on dev's route for card.select")
        if golden_set_of(report) != golden_set_of(base[0]):
            raise SetupError(f"{name} was scored on another golden set than 1.4.0's cuts")
        if run.get("card_types") is not None:
            raise SetupError(f"{name} was made without the cards' types")
        rows = dev_rows(report)
        if run["split"] != "dev" or run.get("left_out") != [NOT_ASKED] or rows.keys() != asked:
            raise SetupError(f"{name} does not hold every dev card but {NOT_ASKED}, and dev cards alone")
        samples[run.get("sample")] = rows
    if len(new) != len(SAMPLES) or samples.keys() != set(SAMPLES):
        raise SetupError(f"the rule reads samples {SAMPLES}, once each")
    return tuple(
        {**samples[sample], NOT_ASKED: dev_rows(saved)[NOT_ASKED]}
        for sample, saved in zip(SAMPLES, base, strict=True)
    )


class _UnderliningForecast:
    """The underline recall a cut is likely to end with; the module says how."""

    def __init__(self, prod: Report, marked: Sequence[Report]) -> None:
        self._marked = [dev_rows(report) for report in marked]
        self._prod = dev_rows(prod)

    def __call__(self, row: Row) -> float:
        card, cut = row["case_ids"][0], row["cut"]
        saved = [rows[card] for rows in self._marked]
        same = [one["scores"]["underline_recall"] for one in saved if _places(one["counts"]) == _places(cut)]
        if same:
            return fmean(same)
        rates = [one["scores"]["underline_recall_within_selection"] or 0.0 for one in saved]
        return inside_of(cut) * min(
            fmean(rates), self._prod[card]["scores"]["underline_recall_within_selection"] or 0.0
        )


def _places(counts: Mapping[str, int]) -> tuple[int, ...]:
    return tuple(
        counts[name] for name in ("selection_both", "selection_model", "underline_coach_in_selection")
    )


def _forecast(samples: Samples, score: Callable[[Row], float], event: str, held_out: float) -> Forecast:
    count = PRODS_HELD_OUT[event][0]
    by_sample: list[float] = []
    for rows in samples:
        dev = [score(row) for row in rows.values() if row["event"] == event]
        by_sample.append((sum(dev) + count * held_out) / (len(dev) + count))
    return Forecast(fmean(by_sample), by_sample[SAMPLES.index(THE_NAMED_SAMPLE)])


def _f1(row: Row) -> float:
    return f1_of(row["cut"])


def _recall(row: Row) -> float:
    return ratio(row["cut"]["selection_both"], row["cut"]["selection_coach"])


def _precision(row: Row) -> float:
    return ratio(row["cut"]["selection_both"], row["cut"]["selection_model"])


def _inside(row: Row) -> float:
    return inside_of(row["cut"])


# --------------------------------------------------------------------------------------------
# What is only reported
# --------------------------------------------------------------------------------------------


def each_card(base: Sequence[Report], new: Mapping[str, Report]) -> str:
    """Every dev card's recall, precision and words, 1.4.0's average and the new one's. None is judged."""
    before: Samples = tuple(dev_rows(report) for report in base)
    after = _the_new_rows(base, new)
    lines = [
        "| Card, not judged | Recall: 1.4.0 | 1.9.0 | Precision: 1.4.0 | 1.9.0 | Words cut: 1.4.0 | 1.9.0, "
        "each sample |",
        "|---|---|---|---|---|---|---|",
    ]
    for card in sorted(before[0]):
        shares = " | ".join(
            f"{_mean(samples, score, {card}):.2f}"
            for score in (_recall, _precision)
            for samples in (before, after)
        )
        words = "/".join(str(rows[card]["cut"]["words"]) for rows in after)
        lines.append(f"| `{card}` | {shares} | {_mean(before, _words, {card}):.0f} | {words} |")
    refused = sum(1 for rows in after for row in rows.values() if row["refused"])
    broken = sum(
        1 for rows in after for row in rows.values() if not row["refused"] and not row["one_passage"]
    )
    return "\n".join([*lines, "", f"Refused: {refused}. Not one unbroken passage: {broken}."])


def _words(row: Row) -> float:
    return row["cut"]["words"]


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n", 1)[0] if __doc__ else None)
    parser.add_argument("reports", nargs="+", type=Path, metavar="CUTS-REPORT")
    arguments = parser.parse_args(argv)
    try:
        base: list[dict[str, Any]] = [read_report(path) for path in BASE_CUTS]
        new = {str(path): read_report(path) for path in arguments.reports}
        figures = length_line_figures(
            read_report(PROD), base, [read_report(path) for path in BASE_MARKED], new
        )
        conditions, cards = judge(figures), each_card(base, new)
    except (OSError, SetupError, ValueError) as problem:
        print(f"length_line_rule: {problem}", file=sys.stderr)
        return 2
    print(condition_table(conditions))
    print(f"\n{cards}\n")
    missed = [one.number for one in conditions if not one.holds]
    print(f"Verdict on dev: {'MISSES ' + '; '.join(missed) if missed else 'PASSES conditions 1 to 6c'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

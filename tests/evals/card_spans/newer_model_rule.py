"""Whether the newer models' typed cuts are good enough on dev to be recorded on held-out (v1-e09-t63).

The PM's ruling of 2026-12-26, fixed before the candidate's dev answers were replayed with the second question
on, and never changed after. Most of the candidate's dev figures were already known from v1-e09-t39's reports,
and said that it misses.

**The candidate** cuts a card that has a type: `card.select` 1.4.0 on Sonnet 5.5 at high, `card.markup` 2.2.0
on Sonnet 5.6 at medium, underlining grown to whole sentences, `card.mark_again` 1.0.0. It is read from
v1-e09-t39's samples 4, 5 and 6 on golden set version 3's 27 dev cards, against prod's sample 1. A figure is
the average of the three samples, but where a condition says otherwise. **It must meet all twelve:**

1. No card holds text its source does not, in any sample.
2. No card is refused, in any sample.
3. Underline recall is at most 0.02 below prod's.
4. Each event clears its floors on all 40 cards, on the average and again in sample 4 alone, the sample that
   would go to the gate. **This is a forecast of the gate and not the gate:** prod's own held-out figures
   stand in for the candidate's, which nobody has recorded.
5. Selection F1 is up by at least 0.09.
6. Too short today (18 cards): F1 is up by at least 0.10.
7. Too short today: at most 2 cards hold less than half of the coach's underlining, where prod has 5.
8. Too long today (9 cards): F1 is down by at most 0.02.
9. Too long today: the characters outside the coach's cards are at least halved.
10. Too long today: the share of the coach's underlining inside the cut is down by at most 0.05.
11. No card that is right today (F1 of 0.90 or more) loses more than 0.05 of F1, or 0.10 in any one sample.
12. Every cut is one unbroken run of whole paragraphs.

**A miss on any one ends the try.** Held-out is not recorded, and nothing is pinned.

**Reported, and deciding nothing:** for each LD card, how much of the coach's underlining the cut left out and
how much the underlining left out of what the cut held.

This asks no model and reads no held-out card. It prints counts, scores and case ids only:

    .venv/bin/python -m tests.evals.card_spans.newer_model_rule \\
        <sample 4.json> <sample 5.json> <sample 6.json>
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from statistics import fmean
from typing import Any, Final

from tests.evals.card_spans.corpus import SetupError
from tests.evals.card_spans.cuts_reports import Report, Row, condition_table, dev_rows, inside_of, read_report
from tests.evals.card_spans.golden_set import golden_set_of
from tests.evals.card_spans.second_look_rule import Condition, Figure

__all__ = [
    "FLOORS",
    "PROD",
    "PRODS_HELD_OUT",
    "RIGHT_TODAY",
    "SAMPLES",
    "TOO_LONG",
    "EventScores",
    "NewerModelFigures",
    "judge",
    "main",
    "newer_model_figures",
    "where_recall_is_lost",
]

PROD: Final = (
    Path(__file__).resolve().parents[1]
    / "baselines"
    / "card_spans"
    / (
        "card.select-1.1.0+card.markup-2.0.0__anthropic.claude-sonnet-4-6"
        "__golden-3__explanations-shortened__sample-1.json"
    )
)
"""Prod's committed sample 1, the promotion gate's baseline. Only its dev rows are read."""

SAMPLES: Final = (4, 5, 6)
THE_GATES_SAMPLE: Final = 4
"""The sample whose dev answers would join the held-out ones in the report for the gate."""

VERSIONS: Final = {
    "card.select": "1.4.0",
    "card.markup": "2.2.0",
    "card.mark_again": "1.0.0",
    "model.repair": "1.0.0",
}
ROUTES: Final = {
    "card.select": ("anthropic_api", "claude-sonnet-5-5", "high", 16384),
    "card.markup": ("anthropic_api", "claude-sonnet-5-6", "medium", 16384),
}
"""Provider, model, effort and output limit. The second question goes on `card.markup`'s route."""

TOO_LONG: Final = frozenset(
    {
        "ld-003",
        "ld-009",
        "ld-017",
        "pf-011",
        "pf-026",
        "pf-027",
        "pf-033",
        "policy-003",
        "policy-021",
    }
)
"""The dev cards where prod's sample 1 has more text outside the coach's card than it misses of it. The other
18 are too short today."""

RIGHT_TODAY: Final = frozenset({"ld-009", "ld-017", "pf-011", "pf-024", "policy-019"})
"""The dev cards prod's sample 1 cuts with a selection F1 of 0.90 or more."""


@dataclass(frozen=True)
class EventScores:
    f1: float
    recall: float


FLOORS: Final[Mapping[str, EventScores]] = {
    "Policy": EventScores(0.68, 0.52),
    "LD": EventScores(0.70, 0.53),
    "PF": EventScores(0.50, 0.48),
}
"""The promotion gate's floors for golden set version 3 (`config/eval_thresholds.yaml`)."""

PRODS_HELD_OUT: Final[Mapping[str, tuple[int, EventScores]]] = {
    "Policy": (4, EventScores(0.828, 0.639)),
    "LD": (4, EventScores(0.682, 0.711)),
    "PF": (5, EventScores(0.684, 0.657)),
}
"""Prod's published held-out averages, sample 1 (`docs/data/golden-set-versions.md`), and how many cards each
is of. They stand in for the candidate's in condition 4."""

RECALL_FALL: Final = 0.02
F1_RISE: Final = 0.09
SHORT_F1_RISE: Final = 0.10
HALF: Final = 0.5
SHORT_UNDER_HALF: Final = 2
LONG_F1_FALL: Final = 0.02
LONG_OUTSIDE_LEFT: Final = 0.5
LONG_INSIDE_FALL: Final = 0.05
RIGHT_CARD_FALL: Final = 0.05
RIGHT_CARD_FALL_IN_ONE_SAMPLE: Final = 0.10


@dataclass(frozen=True)
class NewerModelFigures:
    """What the twelve conditions read. A fall is below zero."""

    unsupported_cards: int
    refused_cards: int
    underline_recall: Figure
    events_on_average: Mapping[str, EventScores]
    events_in_the_gates_sample: Mapping[str, EventScores]
    f1: Figure
    short_f1: Figure
    short_under_half: tuple[str, ...]
    long_f1: Figure
    long_outside: Figure
    """Characters, over the nine cards."""
    long_inside: Figure
    right_today: Mapping[str, tuple[float, float]]
    """Each right card's change in F1, on average and in its worst sample."""
    broken_cuts: int


def judge(figures: NewerModelFigures) -> tuple[Condition, ...]:
    """The twelve conditions, a line for each limit."""
    average = {card: change for card, (change, _) in figures.right_today.items()}
    worst = {card: change for card, (_, change) in figures.right_today.items()}
    outside = figures.long_outside
    return (
        Condition(
            "1",
            "No unsupported text in any sample",
            f"{figures.unsupported_cards} cards",
            figures.unsupported_cards == 0,
        ),
        Condition(
            "2", "No card refused in any sample", f"{figures.refused_cards} cards", figures.refused_cards == 0
        ),
        Condition(
            "3",
            f"Underline recall down by at most {RECALL_FALL:.2f}",
            str(figures.underline_recall),
            figures.underline_recall.change >= -RECALL_FALL,
        ),
        *_over_the_floors("4, average", figures.events_on_average),
        *_over_the_floors(f"4, sample {THE_GATES_SAMPLE}", figures.events_in_the_gates_sample),
        Condition(
            "5",
            f"All 27: F1 up by {F1_RISE:.2f} or more",
            _to_four_places(figures.f1),
            figures.f1.change >= F1_RISE,
        ),
        Condition(
            "6",
            f"Too short: F1 up by {SHORT_F1_RISE:.2f} or more",
            _to_four_places(figures.short_f1),
            figures.short_f1.change >= SHORT_F1_RISE,
        ),
        Condition(
            "7",
            f"Too short: at most {SHORT_UNDER_HALF} cards with under half of the coach's underlining",
            _named(figures.short_under_half),
            len(figures.short_under_half) <= SHORT_UNDER_HALF,
        ),
        Condition(
            "8",
            f"Too long: F1 down by at most {LONG_F1_FALL:.2f}",
            str(figures.long_f1),
            figures.long_f1.change >= -LONG_F1_FALL,
        ),
        Condition(
            "9",
            "Too long: characters outside at least halved",
            f"{outside.before:,.0f} to {outside.after:,.0f}",
            outside.after <= outside.before * LONG_OUTSIDE_LEFT,
        ),
        Condition(
            "10",
            f"Too long: underlining inside down by at most {LONG_INSIDE_FALL:.2f}",
            str(figures.long_inside),
            figures.long_inside.change >= -LONG_INSIDE_FALL,
        ),
        _right_cards("11, average", "on average", RIGHT_CARD_FALL, average),
        _right_cards("11, one sample", "in any one sample", RIGHT_CARD_FALL_IN_ONE_SAMPLE, worst),
        Condition(
            "12",
            "Every cut one unbroken run of whole paragraphs",
            f"{figures.broken_cuts} that are not",
            figures.broken_cuts == 0,
        ),
    )


def _over_the_floors(number: str, events: Mapping[str, EventScores]) -> list[Condition]:
    return [
        Condition(
            number,
            f"{event} {measure} on all, by forecast, {floor:.2f} or more",
            f"{score:.3f}",
            round(score, 9) >= floor,
        )
        for event, floors in FLOORS.items()
        for measure, score, floor in (
            ("F1", events[event].f1, floors.f1),
            ("underline recall", events[event].recall, floors.recall),
        )
    ]


def _right_cards(number: str, when: str, fall: float, changes: Mapping[str, float]) -> Condition:
    return Condition(
        number,
        f"Right today: no card's F1 down by over {fall:.2f} {when}",
        ", ".join(f"{card} {change:+.3f}" for card, change in sorted(changes.items())),
        all(change >= -fall for change in changes.values()),
    )


def _to_four_places(figure: Figure) -> str:
    return f"{figure.before:.4f} to {figure.after:.4f}: {figure.change:+.4f}"


def _named(cards: Sequence[str]) -> str:
    return f"{len(cards)}{': ' if cards else ''}{', '.join(cards)}"


# --------------------------------------------------------------------------------------------
# From reports to figures
# --------------------------------------------------------------------------------------------


def newer_model_figures(prod: Report, candidate: Mapping[str, Report]) -> NewerModelFigures:
    """The candidate's three dev reports beside prod's sample 1, as what the conditions read."""
    before = dev_rows(prod)
    samples = _the_candidates_rows(prod, candidate)
    reports, short = list(candidate.values()), before.keys() - TOO_LONG

    def averaged(score: Callable[[Row], float], cards: Sequence[str] | set[str] | frozenset[str]) -> Figure:
        return Figure(
            fmean(score(before[card]) for card in cards),
            fmean(score(rows[card]) for rows in samples.values() for card in cards),
        )

    def inside_on_average(card: str) -> float:
        return round(fmean(_inside(rows[card]) for rows in samples.values()), 9)

    changes = {
        card: [round(_f1(rows[card]) - _f1(before[card]), 9) for rows in samples.values()]
        for card in sorted(RIGHT_TODAY)
    }
    every = [row for rows in samples.values() for row in rows.values()]
    by_sample = {sample: _on_all_by_forecast(rows) for sample, rows in samples.items()}
    outside = averaged(_outside, TOO_LONG)
    return NewerModelFigures(
        unsupported_cards=sum(1 for row in every if row["unsupported"]),
        refused_cards=sum(1 for row in every if row["refused"]),
        underline_recall=averaged(_recall, list(before)),
        events_on_average={
            event: EventScores(
                fmean(events[event].f1 for events in by_sample.values()),
                fmean(events[event].recall for events in by_sample.values()),
            )
            for event in FLOORS
        },
        events_in_the_gates_sample=by_sample[THE_GATES_SAMPLE],
        f1=averaged(_f1, list(before)),
        short_f1=averaged(_f1, short),
        short_under_half=tuple(card for card in sorted(short) if inside_on_average(card) < HALF),
        long_f1=averaged(_f1, TOO_LONG),
        long_outside=Figure(outside.before * len(TOO_LONG), outside.after * len(TOO_LONG)),
        long_inside=averaged(_inside, TOO_LONG),
        right_today={card: (round(fmean(moved), 9), min(moved)) for card, moved in changes.items()},
        broken_cuts=sum(
            int(report["run"].get(key) or 0)
            for report in reports
            for key in ("cards_cut_as_several_passages", "cards_cut_partway_through_a_paragraph")
        ),
    )


def _the_candidates_rows(prod: Report, candidate: Mapping[str, Report]) -> dict[int, dict[str, Row]]:
    """Each sample's dev rows. A report of anything but the candidate is refused, never averaged in."""
    samples: dict[int, dict[str, Row]] = {}
    for name, report in candidate.items():
        run = report["run"]
        versions = {one["prompt_id"]: one["version"] for one in report["prompts"]}
        if versions != VERSIONS:
            raise SetupError(f"{name} is of {versions}, not the candidate's prompts")
        if {step: _route(route) for step, route in report["prompt_routes"].items()} != ROUTES:
            raise SetupError(f"{name} was not answered on the candidate's routes")
        if run.get("whole_sentences") is not True:
            raise SetupError(f"{name} was made without whole sentences")
        if run.get("card_types") is not None:
            raise SetupError(f"{name} was made without the cards' types")
        if golden_set_of(report) != golden_set_of(prod):
            raise SetupError(f"{name} was scored on another golden set than prod's")
        rows = dev_rows(report)
        if run["split"] != "dev" or rows.keys() != dev_rows(prod).keys():
            raise SetupError(f"{name} does not hold every dev card, and dev cards alone")
        samples[run.get("sample")] = rows
    if len(candidate) != len(SAMPLES) or samples.keys() != set(SAMPLES):
        raise SetupError(f"the rule reads samples {SAMPLES}, once each")
    return samples


def _route(route: Mapping[str, Any]) -> tuple[Any, ...]:
    return tuple(route.get(field) for field in ("provider", "model_id", "effort", "max_tokens"))


def _on_all_by_forecast(rows: Mapping[str, Row]) -> dict[str, EventScores]:
    """One sample's dev cards and prod's held-out averages, as each event's average over all its cards."""
    events: dict[str, EventScores] = {}
    for event, (count, held_out) in PRODS_HELD_OUT.items():
        dev = [row for row in rows.values() if row["event"] == event]
        cards = len(dev) + count
        events[event] = EventScores(
            (sum(map(_f1, dev)) + count * held_out.f1) / cards,
            (sum(map(_recall, dev)) + count * held_out.recall) / cards,
        )
    return events


def _f1(row: Row) -> float:
    return row["scores"]["selection_f1"]


def _recall(row: Row) -> float:
    return row["scores"]["underline_recall"]


def _inside(row: Row) -> float:
    return inside_of(row["counts"])


def _outside(row: Row) -> float:
    return row["counts"]["selection_model"] - row["counts"]["selection_both"]


# --------------------------------------------------------------------------------------------
# What is only reported
# --------------------------------------------------------------------------------------------


def where_recall_is_lost(prod: Report, candidate: Mapping[str, Report]) -> list[str]:
    """Each LD card's underline recall, and the two places the rest of it went. None is judged."""
    samples = _the_candidates_rows(prod, candidate)
    lines = [
        "| LD card, not judged | Prod: recall | Lost in the cut | Lost in the underlining "
        "| Candidate: recall | Lost in the cut | Lost in the underlining | Recall in each sample |",
        "|---|---|---|---|---|---|---|---|",
    ]
    kept: dict[str, tuple[list[float], list[float]]] = {}
    for card, row in sorted(dev_rows(prod).items()):
        if row["event"] == "LD":
            held = [samples[sample][card] for sample in SAMPLES]
            now = [fmean(parts) for parts in zip(*map(_shares, held), strict=True)]
            kept[f"`{card}`"] = (_shares(row), now)
            each = "/".join(f"{_recall(one):.3f}" for one in held)
            lines.append(_shares_line(f"`{card}`", _shares(row), now, each))
    averages = [
        [fmean(parts) for parts in zip(*side, strict=True)] for side in zip(*kept.values(), strict=True)
    ]
    lines.append(_shares_line(f"Average of {len(kept)}", averages[0], averages[1], ""))
    return lines


def _shares(row: Row) -> list[float]:
    """Of the coach's underlining: what is underlined, what the cut left out, and what it held unmarked."""
    counts = row["counts"]
    coach, inside, both = (
        counts[name] for name in ("underline_coach", "underline_coach_in_selection", "underline_both")
    )
    return [both / coach, (coach - inside) / coach, (inside - both) / coach]


def _shares_line(name: str, before: Sequence[float], after: Sequence[float], each: str) -> str:
    return f"| {name} | {' | '.join(f'{share:.3f}' for share in (*before, *after))} | {each} |"


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n", 1)[0] if __doc__ else None)
    parser.add_argument("reports", nargs="+", type=Path, metavar="REPORT")
    arguments = parser.parse_args(argv)
    try:
        prod = read_report(PROD)
        candidate = {str(path): read_report(path) for path in arguments.reports}
        conditions = judge(newer_model_figures(prod, candidate))
        lost = where_recall_is_lost(prod, candidate)
    except (OSError, SetupError, ValueError) as problem:
        print(f"newer_model_rule: {problem}", file=sys.stderr)
        return 2
    print(condition_table(conditions))
    print(f"\nPasses on dev: {'yes' if all(one.holds for one in conditions) else 'no'}\n")
    print("\n".join(lost))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

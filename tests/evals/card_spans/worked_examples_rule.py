"""Whether worked examples make `card.select` stop, as well as reach, where the coach does (v1-e09-t19).

The PM's ruling of 2026-12-26, fixed before anything was recorded and never changed after. Two arms, both on
Sonnet 5.5 at effort high: 1.7.0 adds three worked examples to a typed card's prompt, and 1.8.0 also changes
the line on a card's usual length. Each is read on the average of three samples of the 20 dev cards, against
`card.select` 1.4.0's (:data:`BASELINE_CUTS`). **On dev an arm must meet all eight:**

1. Longer cards: the share of the coach's underlining inside the cut is up by at least 0.10.
2. Longer cards: selection precision is down by at most 0.05.
3. Longer cards: selection F1 is up by at least 0.05.
4. Shorter cards: selection precision is up by at least 0.08, and selection F1 is not below the baseline's.
5. Without the longer card that gains most, condition 1's gain is still at least 0.05.
6. Every cut is one unbroken passage of whole paragraphs that holds all the answer named; no card holds text
   its source does not; and at most 2 of the 60 cuts are refused.
7. Underline F1 over the 20 cards, marked up as dev marks up (`card.markup` 2.2.0 on Sonnet 5.6 at effort
   medium, grown to whole sentences), is not below the baseline's (:data:`MARKED_BASELINE`).
8. The six cards cut right today (:data:`RIGHT_TODAY`) each lose at most 0.10 of selection F1 on average, and
   at most 0.20 in any one sample.

**`ld-016`, on both ends.** The coach ruled on 2026-12-26 that it ends at paragraph 16 (:data:`RULED_ENDS`).
Its label ran to 20 on version 2, the version this rule was read on. So conditions 1, 3 and 5 had to hold on
that label, and again with this card counted against the ruled end. Condition 8 reads it at the ruled end
alone, where today's cut is right.

**In what order.** Conditions 1 to 5 and 8, and the passages and refusals of 6, are read from *cuts reports*
(`scripts/run_card_span_eval.py --cuts-only`). Of the arms that meet them, one is marked up: the higher
selection F1 over the 20 cards on the committed labels, or 1.7.0 when it is within 0.02 of that. Condition 7
and the rest of 6 are read from its ordinary reports. If only the longer or only the shorter cards improve,
that is not a pass.

**On held-out,** once, for that arm, over all ten cards together: the share inside and selection F1 are not
below the baseline's, precision is down by at most 0.02, and condition 6 holds with at most 1 of the 30 cuts
refused. A pass there comes to the PM: nothing here moves dev or prod.

**Reported, and never judged:** the longer, shorter, uniqueness and answers cards apart, every other type,
words outside the coach's card, the cuts' lengths, 95% intervals, the cost, and `pf-027` on 1.6.0, which is
1.4.0 with the uniqueness paragraph alone.

Counts, scores, card types and case ids only:

    .venv/bin/python -m tests.evals.card_spans.worked_examples_rule \\
        --arm <1.7.0 cuts 1.json> <cuts 2.json> <cuts 3.json> --arm <1.8.0 ...> \\
        --uniqueness-alone <1.6.0 cuts 1.json> <cuts 2.json> <cuts 3.json> \\
        --marked <sample 1.json> <sample 2.json> <sample 3.json>
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from statistics import fmean, median
from typing import Any, Final

from tests.evals.card_spans.card_diagnostics import underline_f1
from tests.evals.card_spans.card_types import read_card_types
from tests.evals.card_spans.corpus import SetupError
from tests.evals.card_spans.golden_set import golden_set_of
from tests.evals.card_spans.metrics import CaseCounts, f1, ratio
from tests.evals.card_spans.paired_comparison import ComparisonError, compare, pair_reports
from tests.evals.card_spans.second_look_rule import LONGER, SHORTER, Condition, Figure

__all__ = [
    "BASELINE_CUTS",
    "MARKED_BASELINE",
    "RIGHT_TODAY",
    "RULED_ENDS",
    "SELECT_CUTS_FORMAT",
    "CutFigures",
    "MarkedFigures",
    "RightCard",
    "arm_to_mark_up",
    "cut_figures",
    "judge_cuts",
    "judge_held_out",
    "judge_marked",
    "marked_figures",
]

SELECT_CUTS_FORMAT: Final = "card-span-select-cuts-report/1"

RULED_ENDS: Final[Mapping[str, int]] = {}
"""The last paragraph of a card the coach has since ruled ends sooner than its committed label does. None
today: `ld-016`'s, paragraph 16, was retired when version 3 of the golden set took its new label
(v1-e09-t39). The reports this rule judged are on version 2 and hold their own counts at it."""
RIGHT_TODAY: Final = ("ld-013", "ld-016", "pf-004", "pf-011", "policy-006", "policy-011")
"""The dev cards 1.4.0 cuts right, `ld-016` at its ruled end: each cut is made afresh and can be lost."""

SAMPLES: Final = 3
LONGER_INSIDE_RISE: Final = 0.10
LONGER_PRECISION_FALL: Final = 0.05
LONGER_F1_RISE: Final = 0.05
SHORTER_PRECISION_RISE: Final = 0.08
RISE_WITHOUT_THE_BEST_CARD: Final = 0.05
RIGHT_CARD_FALL: Final = 0.10
RIGHT_CARD_FALL_IN_ONE_SAMPLE: Final = 0.20
REFUSED_ON_DEV: Final = 2
REFUSED_ON_HELD_OUT: Final = 1
HELD_OUT_PRECISION_FALL: Final = 0.02
CLOSE_F1: Final = 0.02
SIMPLER_ARM: Final = "1.7.0"
ARMS: Final = ("1.7.0", "1.8.0")
BASELINE_VERSION: Final = "1.4.0"
UNIQUENESS_ALONE: Final = "1.6.0"
FAR_OUTSIDE: Final = 100

BASELINES: Final = Path(__file__).resolve().parents[1] / "baselines"
BASELINE_CUTS: Final = tuple(
    BASELINES
    / "card_cuts"
    / f"card.select-1.4.0__claude-sonnet-5-5@high__dev__golden-2__sample-{sample}__cuts.json"
    for sample in (4, 5, 6)
)
MARKED_BASELINE: Final = {
    split: tuple(
        BASELINES
        / "card_spans"
        / (
            "card.select-1.4.0+card.markup-2.2.0__claude-sonnet-5-5@high+claude-sonnet-5-6"
            f"__{split}__golden-2__whole-sentences__sample-{sample}.json"
        )
        for sample in (4, 5, 6)
    )
    for split in ("dev", "held-out")
}
"""v1-e09-t45's recordings: the same cuts, marked up as dev marks up now. Held-out is judged against these."""

type Row = Mapping[str, Any]
type Counts = Mapping[str, int]
type Reports = Mapping[str, Mapping[str, Any]]


@dataclass(frozen=True)
class RightCard:
    """One card cut right today: its F1 before and after on average, and its worst sample after."""

    average: Figure
    worst: float

    @property
    def held(self) -> bool:
        worst = Figure(self.average.before, self.worst)
        return self.average.change >= -RIGHT_CARD_FALL and worst.change >= -RIGHT_CARD_FALL_IN_ONE_SAMPLE


@dataclass(frozen=True)
class OneLabel:
    """What conditions 1, 3 and 5 read, with `ld-016` counted on one of its two ends."""

    inside: Figure
    f1: Figure
    inside_rise_without_the_best_card: float


@dataclass(frozen=True)
class CutFigures:
    """What the conditions read of one arm's cuts, before any markup."""

    committed: OneLabel
    ruled: OneLabel
    longer_precision: Figure
    shorter_precision: Figure
    shorter_f1: Figure
    right_today: Mapping[str, RightCard]
    broken_cuts: int
    refused_cuts: int
    f1_of_all: float


@dataclass(frozen=True)
class MarkedFigures:
    """What the conditions read of one arm once its cuts are marked up."""

    underline_f1: Figure
    refused_cuts: int
    unsupported_cards: int


def judge_cuts(cuts: CutFigures) -> tuple[Condition, ...]:
    """Conditions 1 to 5 and 8, and what of 6 a cut shows, which decide whether an arm is marked up."""
    conditions: list[Condition] = []
    for end, label in (("", cuts.committed), (", ruled end", cuts.ruled)):
        rise = label.inside_rise_without_the_best_card
        conditions += [
            Condition(
                f"1{end}",
                f"Longer: underlining inside up by {LONGER_INSIDE_RISE:.2f} or more",
                str(label.inside),
                label.inside.change >= LONGER_INSIDE_RISE,
            ),
            Condition(
                f"3{end}",
                f"Longer: F1 up by {LONGER_F1_RISE:.2f} or more",
                str(label.f1),
                label.f1.change >= LONGER_F1_RISE,
            ),
            Condition(
                f"5{end}",
                f"Without the card that gains most, inside up by {RISE_WITHOUT_THE_BEST_CARD:.2f} or more",
                f"{rise:+.3f}",
                round(rise, 9) >= RISE_WITHOUT_THE_BEST_CARD,
            ),
        ]
    conditions += [
        Condition(
            "2",
            f"Longer: precision down by at most {LONGER_PRECISION_FALL:.2f}",
            str(cuts.longer_precision),
            cuts.longer_precision.change >= -LONGER_PRECISION_FALL,
        ),
        Condition(
            "4",
            f"Shorter: precision up by {SHORTER_PRECISION_RISE:.2f} or more, and F1 not below",
            f"precision {cuts.shorter_precision}; F1 {cuts.shorter_f1}",
            cuts.shorter_precision.change >= SHORTER_PRECISION_RISE and cuts.shorter_f1.change >= 0,
        ),
        _passages(cuts.broken_cuts),
        _refusals(cuts.refused_cuts, REFUSED_ON_DEV),
        Condition(
            "8",
            f"Each card right today: F1 down by at most {RIGHT_CARD_FALL:.2f} on average and "
            f"{RIGHT_CARD_FALL_IN_ONE_SAMPLE:.2f} in one sample",
            "; ".join(
                f"{card} {one.average}, worst {one.worst:.3f}" for card, one in cuts.right_today.items()
            ),
            all(one.held for one in cuts.right_today.values()),
        ),
    ]
    return tuple(sorted(conditions, key=lambda one: one.number))


def _passages(broken: int) -> Condition:
    return Condition(
        "6, passages",
        "Every cut one unbroken passage of whole paragraphs, holding all the answer named",
        f"{broken} that are not",
        broken == 0,
    )


def _refusals(refused: int, most: int) -> Condition:
    return Condition("6, refusals", f"At most {most} cuts refused", f"{refused} refused", refused <= most)


def _unsupported(cards: int) -> Condition:
    return Condition("6, text", "No card holds text its source does not", f"{cards} that do", cards == 0)


def judge_marked(marked: MarkedFigures) -> tuple[Condition, ...]:
    """The rest of condition 6, counting a refused markup too, and condition 7."""
    return (
        _refusals(marked.refused_cuts, REFUSED_ON_DEV),
        _unsupported(marked.unsupported_cards),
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
        _refusals(marked.refused_cuts, REFUSED_ON_HELD_OUT),
        _unsupported(marked.unsupported_cards),
    )


def arm_to_mark_up(arms: Mapping[str, CutFigures]) -> str | None:
    """The one arm, by its version, whose cuts are marked up; None when none meets every condition on them."""
    met = {version: cuts for version, cuts in arms.items() if all(one.holds for one in judge_cuts(cuts))}
    if not met:
        return None
    best = max(met, key=lambda version: met[version].f1_of_all)
    simpler = met.get(SIMPLER_ARM)
    if simpler is not None and round(met[best].f1_of_all - simpler.f1_of_all, 9) <= CLOSE_F1:
        return SIMPLER_ARM
    return best


# --------------------------------------------------------------------------------------------
# From reports to figures
# --------------------------------------------------------------------------------------------


def _committed(row: Row) -> Counts:
    """A cuts report's counts, or an ordinary report's."""
    return row["cut"] if "cut" in row else row["counts"]


def _ruled(row: Row) -> Counts:
    """The same, with a card whose end the coach has since ruled on counted against that end."""
    return row.get("at_the_ruled_end") or _committed(row)


def _inside(counts: Counts) -> float:
    return ratio(counts["underline_coach_in_selection"], counts["underline_coach"])


def _precision(counts: Counts) -> float:
    return ratio(counts["selection_both"], counts["selection_model"])


def _f1(counts: Counts) -> float:
    return f1(_precision(counts), ratio(counts["selection_both"], counts["selection_coach"]))


def _card(row: Row) -> str:
    return "/".join(row["case_ids"])


def _rows(reports: Reports) -> list[Row]:
    return [row for report in reports.values() for row in report["cards"]]


def _is_one_of(cards: Iterable[str]) -> Callable[[Row], bool]:
    held = frozenset(cards)
    return lambda row: not held.isdisjoint(row["case_ids"])


def _mean(
    reports: Reports,
    score: Callable[[Counts], float],
    chosen: Callable[[Row], bool],
    label: Callable[[Row], Counts] = _committed,
) -> float:
    return fmean(score(label(row)) for row in _rows(reports) if chosen(row))


def _one_label(baseline: Reports, arm: Reports, label: Callable[[Row], Counts]) -> OneLabel:
    longer = _is_one_of(LONGER)

    def figure(score: Callable[[Counts], float]) -> Figure:
        return Figure(_mean(baseline, score, longer, label), _mean(arm, score, longer, label))

    cards = {_card(row) for row in _rows(arm) if longer(row)}
    rises = sorted(
        _mean(arm, _inside, _is_one_of(card.split("/")), label)
        - _mean(baseline, _inside, _is_one_of(card.split("/")), label)
        for card in cards
    )
    return OneLabel(figure(_inside), figure(_f1), fmean(rises[:-1]))


def _right_card(baseline: Reports, arm: Reports, card: str) -> RightCard:
    this = _is_one_of([card])
    scores = [_f1(_ruled(row)) for row in _rows(arm) if this(row)]
    return RightCard(Figure(_mean(baseline, _f1, this, _ruled), fmean(scores)), min(scores))


def _version(report: Mapping[str, Any]) -> str:
    [version] = [one["version"] for one in report["prompts"] if one["prompt_id"] == "card.select"]
    return str(version)


def _select_route(report: Mapping[str, Any]) -> tuple[Any, Any]:
    route = report["prompt_routes"].get("card.select") or report["route"]
    return route["model_id"], route["effort"]


def _check_arm(baseline: Reports, arm: Reports, *, split: str, versions: Sequence[str]) -> str:
    """The one `card.select` version `arm`'s reports hold, or a refusal: three different samples of every
    card the baseline holds of `split`, on its golden set, its model and its effort."""
    first = next(iter(baseline.values()))
    found = {_version(report) for report in arm.values()}
    if len(found) != 1 or not found <= set(versions):
        raise SetupError(
            f"an arm is one of card.select {' or '.join(versions)}, not {', '.join(sorted(found))}"
        )
    samples = [report["run"].get("sample") for report in arm.values()]
    if len(samples) != SAMPLES or None in samples or len(set(samples)) != SAMPLES:
        raise SetupError(f"an arm is {SAMPLES} reports of different samples, not samples {samples}")
    cards = sorted(_card(row) for row in first["cards"] if row["split"] == split)
    for name, report in arm.items():
        if golden_set_of(report) != golden_set_of(first):
            raise SetupError(f"{name} was scored on another golden set than the baseline")
        if _select_route(report) != _select_route(first):
            raise SetupError(f"{name} was not cut by the baseline's model at its effort")
        if sorted(_card(row) for row in report["cards"]) != cards:
            raise SetupError(f"{name} does not hold every {split} card once")
    return found.pop()


def _check_cuts(reports: Reports) -> None:
    for name, report in reports.items():
        if report.get("format") != SELECT_CUTS_FORMAT:
            raise SetupError(f"{name} is not a report of card.select's cuts alone")


def _broken(reports: Reports) -> int:
    return sum(1 for row in _rows(reports) if not row["refused"] and not row["one_passage"])


def cut_figures(baseline: Reports, arm: Reports) -> tuple[str, CutFigures]:
    """One arm's version, and its dev cuts reports as what the conditions read."""
    _check_cuts({**baseline, **arm})
    version = _check_arm(baseline, arm, split="dev", versions=ARMS)
    longer, shorter = _is_one_of(LONGER), _is_one_of(SHORTER)

    def figure(score: Callable[[Counts], float], chosen: Callable[[Row], bool]) -> Figure:
        return Figure(_mean(baseline, score, chosen), _mean(arm, score, chosen))

    return version, CutFigures(
        committed=_one_label(baseline, arm, _committed),
        ruled=_one_label(baseline, arm, _ruled),
        longer_precision=figure(_precision, longer),
        shorter_precision=figure(_precision, shorter),
        shorter_f1=figure(_f1, shorter),
        right_today={card: _right_card(baseline, arm, card) for card in RIGHT_TODAY},
        broken_cuts=_broken(arm),
        refused_cuts=sum(1 for row in _rows(arm) if row["refused"]),
        f1_of_all=_mean(arm, _f1, lambda _: True),
    )


def marked_figures(baseline: Reports, cuts: Reports, marked: Reports) -> MarkedFigures:
    """One arm's ordinary reports, which must mark up exactly the cuts its cuts reports hold, as the baseline
    was marked up."""
    first = next(iter(baseline.values()))

    def how(report: Mapping[str, Any]) -> tuple[Any, ...]:
        [version] = [one["version"] for one in report["prompts"] if one["prompt_id"] == "card.markup"]
        route = report["prompt_routes"].get("card.markup") or report["route"]
        return version, route["model_id"], route["effort"], report["run"].get("whole_sentences") is True

    for name, report in marked.items():
        if how(report) != how(first):
            raise SetupError(f"{name} was not marked up as the baseline was")

    def by_sample(reports: Reports) -> dict[tuple[str, int], Row]:
        return {
            (_card(row), report["run"]["sample"]): row
            for report in reports.values()
            for row in report["cards"]
        }

    held, rows = by_sample(cuts), by_sample(marked)
    if rows.keys() != held.keys():
        raise SetupError("the marked reports are not of every cut the arm made")
    other = sorted(
        f"{card} sample {sample}"
        for (card, sample), row in rows.items()
        if not row["refused"]
        and any(
            row["counts"][one] != held[card, sample]["cut"][one]
            for one in ("selection_both", "selection_model")
        )
    )
    if other:
        raise SetupError(f"the marked reports hold other cuts than the arm made: {', '.join(other)}")

    def underlined(reports: Reports) -> float:
        return fmean(underline_f1(CaseCounts(**row["counts"])) for row in _rows(reports))

    return MarkedFigures(
        underline_f1=Figure(underlined(baseline), underlined(marked)),
        refused_cuts=sum(1 for row in rows.values() if row["refused"]),
        unsupported_cards=sum(1 for row in rows.values() if row["unsupported"]),
    )


# --------------------------------------------------------------------------------------------
# What is printed, and only reported
# --------------------------------------------------------------------------------------------


def _moved(
    baseline: Reports, arm: Reports, score: Callable[[Counts], float], chosen: Callable[[Row], bool]
) -> str:
    """An average before and after, and its change's 95% interval over the cards."""

    def of(reports: Reports) -> dict[str, Any]:
        return {
            name: {"cards": [row for row in report["cards"] if chosen(row)]}
            for name, report in reports.items()
        }

    result = compare(pair_reports(of(baseline), of(arm), lambda row: score(_committed(row))).cards)
    figure = Figure(_mean(baseline, score, chosen), _mean(arm, score, chosen))
    return f"{figure} ({result.low:+.3f} to {result.high:+.3f})"


def _reported(baseline: Reports, arm: Reports, split: str) -> list[str]:
    """Each group and card type apart. The uniqueness and answers cards' own paragraphs changed too."""
    types = read_card_types()
    groups: list[tuple[str, Callable[[Row], bool]]] = [("All cards", lambda _: True)]
    if split == "dev":
        groups += [("Longer", _is_one_of(LONGER)), ("Shorter", _is_one_of(SHORTER))]
    by_type: dict[str, list[str]] = {}
    for card in sorted({row["case_ids"][0] for row in _rows(arm)}):
        by_type.setdefault(types[card].card_type, []).append(card)
    groups += [(kind, _is_one_of(cards)) for kind, cards in sorted(by_type.items())]
    lines = [
        "| Reported, not judged | Cards | Inside (95%) | Precision (95%) | F1 (95%) |",
        "|---|---|---|---|---|",
    ]
    for title, chosen in groups:
        cards = len({_card(row) for row in _rows(arm) if chosen(row)})
        cells = [_moved(baseline, arm, score, chosen) for score in (_inside, _precision, _f1)]
        lines.append(f"| {title} | {cards} | {' | '.join(cells)} |")
    return lines


def _lengths(title: str, reports: Reports) -> str:
    rows = [row for row in _rows(reports) if not row["refused"]]
    words = [row["cut"]["words"] for row in rows]
    outside = [row["cut"]["words_outside"] for row in rows]
    cost = [row["cost_usd"] for row in _rows(reports)]
    return (
        f"{title}: {len(rows)} cuts, median {median(words):.0f} words, longest {max(words)}; "
        f"{fmean(outside):.0f} words a cut outside the coach's card, {FAR_OUTSIDE} or more in "
        f"{sum(1 for one in outside if one >= FAR_OUTSIDE)}; "
        + ("cost unknown" if None in cost else f"${fmean(cost):.4f} a card")
    )


def _ladder(steps: Mapping[str, Reports], card: str) -> list[str]:
    """One card on each version that changed it in turn: what each step did."""
    lines = [f"| {card} on card.select | Precision | F1 | Words, each sample |", "|---|---|---|---|"]
    this = _is_one_of([card])
    for version, reports in steps.items():
        words = ", ".join(str(row["cut"]["words"]) for row in _rows(reports) if this(row))
        precision, score = _mean(reports, _precision, this), _mean(reports, _f1, this)
        lines.append(f"| {version} | {precision:.3f} | {score:.3f} | {words} |")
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


def _read(paths: Iterable[str | Path]) -> dict[str, Any]:
    names = Counter(str(path) for path in paths)
    twice = [name for name, count in names.items() if count > 1]
    if twice:
        raise SetupError(f"{', '.join(twice)} is given twice")
    return {name: json.loads(Path(name).expanduser().read_text(encoding="utf-8")) for name in names}


def _judge_dev(arguments: argparse.Namespace) -> None:
    baseline = _read(BASELINE_CUTS)
    arms: dict[str, tuple[Reports, CutFigures]] = {}
    for paths in arguments.arm:
        reports = _read(paths)
        version, figures = cut_figures(baseline, reports)
        if version in arms:
            raise SetupError(f"card.select {version} is given as two arms")
        arms[version] = (reports, figures)
        print(f"\ncard.select {version}\n")
        print("\n".join([*_table(judge_cuts(figures)), "", *_reported(baseline, reports, "dev"), ""]))
        print(_lengths("Baseline", baseline))
        print(_lengths(version, reports))
    if arguments.uniqueness_alone:
        alone = _read(arguments.uniqueness_alone)
        _check_cuts(alone)
        if {_version(report) for report in alone.values()} != {UNIQUENESS_ALONE}:
            raise SetupError(f"--uniqueness-alone takes reports of card.select {UNIQUENESS_ALONE}")
        steps = {BASELINE_VERSION: baseline, UNIQUENESS_ALONE: alone}
        steps |= {version: reports for version, (reports, _) in arms.items()}
        for card in sorted({_card(row) for row in _rows(alone)}):
            print("\n" + "\n".join(_ladder(steps, card)))
    chosen = arm_to_mark_up({version: figures for version, (_, figures) in arms.items()})
    print(f"\nTo be marked up: {chosen or 'none. No arm meets every condition on its cuts'}")
    if arguments.marked:
        if chosen is None:
            raise SetupError("no arm's cuts were to be marked up")
        marked = _read(arguments.marked)
        conditions = judge_marked(marked_figures(_read(MARKED_BASELINE["dev"]), arms[chosen][0], marked))
        print("\n" + "\n".join(_table(conditions)))
        passed = all(one.holds for one in conditions)
        print(f"\nTo held-out: {chosen if passed else 'none. The arm fails a condition once marked up'}")


def _judge_held_out(arguments: argparse.Namespace) -> None:
    if len(arguments.arm) != 1 or not arguments.marked:
        raise SetupError("held-out reads one arm, its cuts and its marked reports together")
    baseline, cuts = _read(MARKED_BASELINE["held-out"]), _read(arguments.arm[0])
    _check_cuts(cuts)
    version = _check_arm(baseline, cuts, split="held-out", versions=ARMS)

    def figure(score: Callable[[Counts], float]) -> Figure:
        return Figure(_mean(baseline, score, lambda _: True), _mean(cuts, score, lambda _: True))

    conditions = judge_held_out(
        figure(_inside),
        figure(_precision),
        figure(_f1),
        _broken(cuts),
        marked_figures(baseline, cuts, _read(arguments.marked)),
    )
    print(f"\ncard.select {version}, held-out\n")
    print("\n".join([*_table(conditions), "", *_reported(baseline, cuts, "held-out")]))
    print("\n" + _lengths(version, cuts))


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n", 1)[0] if __doc__ else None)
    parser.add_argument("--split", choices=("dev", "held-out"), default="dev")
    parser.add_argument("--arm", nargs="+", action="append", required=True, metavar="CUTS-REPORT")
    parser.add_argument("--uniqueness-alone", nargs="+", default=[], metavar="CUTS-REPORT")
    parser.add_argument("--marked", nargs="+", default=[], metavar="REPORT")
    arguments = parser.parse_args(argv)
    try:
        (_judge_dev if arguments.split == "dev" else _judge_held_out)(arguments)
    except (OSError, ComparisonError, SetupError, ValueError) as problem:
        print(f"worked_examples_rule: {problem}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

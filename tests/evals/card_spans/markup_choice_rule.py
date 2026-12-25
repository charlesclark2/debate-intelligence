"""Whether a `card.markup` candidate underlines the right sentences, against 2.0.0 (v1-e09-t26).

The PM's rulings of 2026-12-23, fixed before any candidate was recorded. 2.0.0 underlines about as much as
the coach says a good card has ("usually around 50% of the selection"), but often not the coach's sentences.
So the rule rests on precision, which underlining less at random does not move. All seven conditions must
hold over the 30 golden cards, three samples of each in each arm, and then the PM rules: nothing here moves
dev.

1. Underline precision is up, and its 95% interval is above zero.
2. Underline F1 is not below the baseline's.
3. Underline recall falls by at most 0.05.
4. The mean share of a cut underlined is 0.35 to 0.55.
5. At most 2 of the 30 cards are over three quarters underlined, on the mean of their samples.
6. On held-out, neither underline precision nor F1 is below the baseline's.
7. At most 3 of the 90 cuts are refused, and no card holds text its source does not.

**On dev,** which arm goes to held-out is read from conditions 1 to 5 on the means alone: precision is up,
with no interval asked, and at most 1 of the 20 cards is over three quarters underlined. Of the arms that
meet them, the highest F1 goes. When others are within 0.02 of it, Sonnet 4.6 goes if it is one of them, and
otherwise the one whose recording cost least a card. When none meets them, nothing goes to held-out.

It reads reports alone, so it needs no saved answer and prints counts, scores and case ids only:

    .venv/bin/python -m tests.evals.card_spans.markup_choice_rule --split dev \\
        --arm "Sonnet 4.6" <sample 4.json> <sample 5.json> <sample 6.json> --arm ...

Without `--split` it judges one arm by the seven conditions, from its dev and held-out reports together.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from statistics import fmean
from typing import Any, Final

from tests.evals.card_spans.card_diagnostics import underline_f1
from tests.evals.card_spans.corpus import SetupError
from tests.evals.card_spans.golden_set import golden_set_of
from tests.evals.card_spans.metrics import CaseCounts
from tests.evals.card_spans.paired_comparison import ComparisonError, PairedResult, compare, pair_reports

__all__ = ["ArmFigures", "Condition", "arm_for_held_out", "judge", "judge_dev"]

SAMPLES_PER_CARD: Final = 3
MAXIMUM_RECALL_FALL: Final = 0.05
SHARE_BAND: Final = (0.35, 0.55)
COACH_SHARE: Final = 0.50
"""What the coach calls usual for a good card, printed beside the share and never judged."""
FULL_CARD_SHARE: Final = 0.75
MAXIMUM_FULL_CARDS: Final = 2
MAXIMUM_FULL_CARDS_ON_DEV: Final = 1
MAXIMUM_REFUSED_CUTS: Final = 3
CLOSE_F1: Final = 0.02
MODEL_IN_USE: Final = "anthropic.claude-sonnet-4-6"

BASELINES: Final = Path(__file__).resolve().parents[1] / "baselines" / "card_spans"
BASELINE: Final = tuple(
    BASELINES
    / (
        "card.select-1.4.0+card.markup-2.0.0__claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6"
        f"__golden-2__sample-{sample}.json"
    )
    for sample in (4, 5, 6)
)

type Row = Mapping[str, Any]
type Reports = Mapping[str, Mapping[str, Any]]


@dataclass(frozen=True)
class ArmFigures:
    """What the conditions read of one candidate, paired with the baseline on the same cards."""

    precision: PairedResult
    f1: PairedResult
    recall: PairedResult
    share: float
    """The mean over the cards of the share of its cut underlined; a refused cut is left out."""
    full_cards: int
    refused_cuts: int
    unsupported_cards: int
    held_out_precision: PairedResult | None = None
    held_out_f1: PairedResult | None = None
    model: str = ""
    cost_per_card: float = 0.0


@dataclass(frozen=True)
class Condition:
    """One condition: its number, what it asks, the figure it read, and whether it holds."""

    number: int
    asks: str
    figure: str
    holds: bool


def _difference(result: PairedResult) -> str:
    return (
        f"{result.baseline_mean:.3f} to {result.candidate_mean:.3f}: {result.difference:+.3f} "
        f"({result.low:+.3f} to {result.high:+.3f})"
    )


def _shared(figures: ArmFigures, precision_holds: bool, asks: str, full_cards: int) -> list[Condition]:
    low, high = SHARE_BAND
    return [
        Condition(1, asks, _difference(figures.precision), precision_holds),
        Condition(2, "Underline F1 not below", _difference(figures.f1), figures.f1.difference >= 0),
        Condition(
            3,
            f"Underline recall down by at most {MAXIMUM_RECALL_FALL:.2f}",
            _difference(figures.recall),
            figures.recall.difference >= -MAXIMUM_RECALL_FALL,
        ),
        Condition(
            4,
            f"Mean share underlined {low:.2f} to {high:.2f}",
            f"{figures.share:.3f}, where the coach says around {COACH_SHARE:.2f}",
            low <= figures.share <= high,
        ),
        Condition(
            5,
            f"At most {full_cards} cards over {FULL_CARD_SHARE:.2f} underlined",
            str(figures.full_cards),
            figures.full_cards <= full_cards,
        ),
    ]


def judge_dev(figures: ArmFigures) -> tuple[Condition, ...]:
    """Conditions 1 to 5 as read on dev, where no interval is asked."""
    up = figures.precision.difference > 0
    return tuple(_shared(figures, up, "Underline precision up", MAXIMUM_FULL_CARDS_ON_DEV))


def judge(figures: ArmFigures) -> tuple[Condition, ...]:
    """The seven conditions over all 30 cards."""
    precision, held_precision, held_f1 = figures.precision, figures.held_out_precision, figures.held_out_f1
    if held_precision is None or held_f1 is None:
        raise ValueError("the seven conditions need the held-out figures")
    up = precision.difference > 0 and precision.low > 0
    return (
        *_shared(figures, up, "Underline precision up, its interval above zero", MAXIMUM_FULL_CARDS),
        Condition(
            6,
            "On held-out, neither precision nor F1 below",
            f"precision {_difference(held_precision)}; F1 {_difference(held_f1)}",
            held_precision.difference >= 0 and held_f1.difference >= 0,
        ),
        Condition(
            7,
            f"At most {MAXIMUM_REFUSED_CUTS} cuts refused, and no unsupported text",
            f"{figures.refused_cuts} refused, {figures.unsupported_cards} with unsupported text",
            figures.refused_cuts <= MAXIMUM_REFUSED_CUTS and figures.unsupported_cards == 0,
        ),
    )


def arm_for_held_out(arms: Mapping[str, ArmFigures]) -> str | None:
    """The arm dev sends to held-out, or None when no arm meets conditions 1 to 5 there."""
    met = {name: arm for name, arm in arms.items() if all(one.holds for one in judge_dev(arm))}
    if not met:
        return None
    best = max(arm.f1.candidate_mean for arm in met.values())
    close = {name: arm for name, arm in met.items() if best - arm.f1.candidate_mean <= CLOSE_F1}
    return min(close, key=lambda name: (close[name].model != MODEL_IN_USE, close[name].cost_per_card))


# --------------------------------------------------------------------------------------------
# From reports to figures
# --------------------------------------------------------------------------------------------


def _f1(row: Row) -> float:
    return underline_f1(CaseCounts(**row["counts"]))


def _score(name: str) -> Any:
    return lambda row: row["scores"][name]


def _rows(reports: Reports, split: str | None) -> list[tuple[int, Row]]:
    return [
        (report["run"]["sample"], row)
        for report in reports.values()
        for row in report["cards"]
        if split is None or row["split"] == split
    ]


def _shares(reports: Reports, split: str | None) -> dict[tuple[str, ...], float]:
    held: dict[tuple[str, ...], list[float]] = {}
    for _, row in _rows(reports, split):
        counts = row["counts"]
        if not row["refused"]:
            held.setdefault(tuple(row["case_ids"]), []).append(
                counts["underline_model"] / counts["selection_model"]
            )
    return {key: fmean(values) for key, values in held.items()}


def _check_comparable(baseline: Reports, arm: Reports, name: str, split: str | None) -> None:
    """Refuse an arm the conditions cannot be read on: another golden set or split, a card without three
    samples in both arms, or a cut that is not the baseline's own (each sample reuses the baseline's)."""
    first = next(iter(baseline.values()))
    for report_name, report in {**baseline, **arm}.items():
        if golden_set_of(report) != golden_set_of(first):
            raise SetupError(f"{report_name} was scored on another golden set than the baseline")
        if report["run"]["split_digest"] != first["run"]["split_digest"]:
            raise SetupError(f"{report_name} was scored on another split than the baseline")
    cuts = []
    for reports in (baseline, arm):
        held: dict[tuple[tuple[str, ...], int], tuple[int, int] | None] = {}
        for sample, row in _rows(reports, split):
            counts, cut = row["counts"], (tuple(row["case_ids"]), sample)
            if cut in held:
                raise SetupError(f"{name}: {', '.join(cut[0])} is held twice as sample {sample}")
            held[cut] = None if row["refused"] else (counts["selection_model"], counts["selection_both"])
        cuts.append(held)
    ours, theirs = cuts
    cards = {key for key, _ in ours}
    if ours.keys() != theirs.keys() or len(ours) != SAMPLES_PER_CARD * len(cards):
        raise SetupError(f"{name} does not hold the baseline's {SAMPLES_PER_CARD} samples of every card")
    moved = sorted(
        f"{'/'.join(cut[0])} sample {cut[1]}"
        for cut in ours
        if ours[cut] is not None and theirs[cut] is not None and ours[cut] != theirs[cut]
    )
    if moved:
        raise SetupError(f"{name} marked up other cuts than the baseline: {', '.join(moved)}")


def _markup_model(report: Mapping[str, Any]) -> str:
    own = report.get("prompt_routes", {}).get("card.markup")
    return str((own or report["route"])["model_id"])


def figures_of(baseline: Reports, arm: Reports, name: str, split: str | None = None) -> ArmFigures:
    """`arm` paired with the baseline, on `split`'s cards or on all 30."""
    _check_comparable(baseline, arm, name, split)

    def paired(metric: Any, only: str | None) -> PairedResult:
        return compare(pair_reports(baseline, arm, metric, split=only).cards)

    shares, rows = _shares(arm, split), [row for _, row in _rows(arm, split)]
    return ArmFigures(
        precision=paired(_score("underline_precision"), split),
        f1=paired(_f1, split),
        recall=paired(_score("underline_recall"), split),
        share=fmean(shares.values()),
        full_cards=sum(1 for share in shares.values() if share > FULL_CARD_SHARE),
        refused_cuts=sum(1 for row in rows if row["refused"]),
        unsupported_cards=sum(1 for row in rows if row["unsupported"]),
        held_out_precision=None if split else paired(_score("underline_precision"), "held-out"),
        held_out_f1=None if split else paired(_f1, "held-out"),
        model=_markup_model(next(iter(arm.values()))),
        cost_per_card=fmean(row["cost_usd"] for row in rows),
    )


def _read(paths: Sequence[Path]) -> dict[str, Any]:
    return {path.name: json.loads(path.expanduser().read_text(encoding="utf-8")) for path in paths}


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n", 1)[0] if __doc__ else None)
    parser.add_argument("--split", choices=("dev",), help="read conditions 1 to 5 on dev, and name the arm")
    parser.add_argument("--arm", nargs="+", action="append", required=True, metavar="NAME REPORT...")
    arguments = parser.parse_args(argv)
    try:
        baseline = _read(BASELINE)
        arms = {
            name: figures_of(baseline, _read([Path(one) for one in reports]), name, arguments.split)
            for name, *reports in arguments.arm
        }
    except (OSError, SetupError, ComparisonError) as problem:
        print(f"markup_choice_rule: {problem}", file=sys.stderr)
        return 2
    for name, arm in arms.items():
        conditions = judge_dev(arm) if arguments.split else judge(arm)
        cost = f"${arm.cost_per_card:.4f} a card with its cut"
        print(f"\n{name} ({arm.model}), {cost}, {arm.refused_cuts} refused\n")
        print("| | Asks | Figure | Holds |\n|---|---|---|---|")
        for one in conditions:
            print(f"| {one.number} | {one.asks} | {one.figure} | {'yes' if one.holds else 'no'} |")
    if arguments.split:
        print(f"\nTo held-out: {arm_for_held_out(arms) or 'none. No arm meets conditions 1 to 5'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

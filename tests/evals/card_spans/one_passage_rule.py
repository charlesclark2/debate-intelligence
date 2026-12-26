"""Whether card.select 1.1.1 with card.markup 2.0.0 may go on from the dev cards (v1-e09-t49).

The PM's rule of 2026-12-25, fixed before the first recording. The pair is recorded once, on prod's route
(Sonnet 4.6 on Bedrock), and read against prod's baseline, `v1-e09-t48`'s report on version 2 of the golden
set, on the same 20 dev cards. The dev cards pass when all five conditions hold:

1. No card is answered with several passages.
2. No text is unsupported.
3. No more cards are refused than the baseline's.
4. Selection F1, the mean per card, is at most 0.02 lower.
5. Underline recall, the mean per card, is at most 0.02 lower.

The held-out cards are recorded only when the dev cards pass. When they do not, nothing more is recorded
until the PM rules. One sample of 20 cards is noisy, so a miss on 4 or 5 alone does not end the task: the PM
decides what follows. On held-out the rule is the promotion gate's own (`scripts/compare_evals.py`), and a
held-out card answered with several passages also comes back to the PM, so `--split held-out` and `--split
all` print the figures and those cards, and judge nothing.

`CardSelector` joins several passages into one (v1-e09-t43), so a report no longer shows how many a card was
answered with. The harness writes that to its local detail (`passages_answered`, `characters_joined`), which
is why the detail folder is asked for. Beside the underline scores it prints how much of a cut is underlined,
with the coach's share: more underlining raises recall, and no condition checks the amount. It asks no model,
and prints counts, scores and case ids only:

    .venv/bin/python -m tests.evals.card_spans.one_passage_rule <report.json> --detail <folder>

`--baseline-detail` adds the baseline's own passage counts, from a replay of its report with `--as-recorded`.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from statistics import fmean, median
from typing import Any, Final

from tests.evals.card_spans.corpus import SetupError
from tests.evals.card_spans.golden_set import golden_set_of

__all__ = ["BASELINE", "Condition", "Figures", "figures_of", "judge_dev", "verdict"]

CANDIDATE_VERSIONS: Final = {"card.select": "1.1.1", "card.markup": "2.0.0"}
MAXIMUM_FALL: Final = 0.02
"""How far selection F1 and underline recall may each fall: the promotion gate's own margin."""
TOLERANCE: Final = 1e-9
"""Float slack, as the gate's: a fall of exactly `MAXIMUM_FALL` passes."""
LONG_JOIN: Final = 3000
"""Past this many characters added by the join, a cut is counted as grown (v1-e09-t43's count)."""
SCORES_ALONE: Final = frozenset({4, 5})
"""The conditions whose miss, alone, leaves the PM to decide what follows."""
DETAIL_NAME: Final = "detail.json"

BASELINE: Final = (
    Path(__file__).resolve().parents[1]
    / "baselines"
    / "card_spans"
    / "card.select-1.1.0+card.markup-1.1.0__anthropic.claude-sonnet-4-6__golden-2.json"
)

type Report = Mapping[str, Any]
type CardKey = tuple[str, ...]


@dataclass(frozen=True)
class Figures:
    """What one report, and its local detail when there is one, says of a split's cards."""

    cards: int
    refused: int
    unsupported: int
    selection_f1: float
    selection_precision: float
    selection_recall: float
    underline_recall: float
    underline_precision: float
    share_underlined: float
    """The mean over the cards of the share of its cut underlined; a refused cut is left out."""
    coach_share_of_these_cuts: float
    """The same mean, of what the coach underlined in those same cuts."""
    coach_share_of_own_cuts: float
    """The mean share the coach underlined of the coach's own cuts, on every card."""
    cut_lengths: tuple[int, ...]
    """Each cut's length in the scored characters the report counts, longest first."""
    cost_per_card: float
    dearest_card: float
    several_passages: tuple[str, ...] | None = None
    """The cards answered with several passages; None without the detail, which alone says."""
    grown: tuple[str, ...] | None = None
    """Those of them the join made more than `LONG_JOIN` characters longer; None without the detail."""


@dataclass(frozen=True)
class Condition:
    """One condition: its number, what it asks, the figure it read, and whether it holds."""

    number: int
    asks: str
    figure: str
    holds: bool


def judge_dev(baseline: Figures, candidate: Figures) -> tuple[Condition, ...]:
    """The five conditions on the dev cards."""
    if candidate.several_passages is None:
        raise SetupError("the first condition needs the candidate's detail folder")

    def fall(number: int, name: str, before: float, now: float) -> Condition:
        figure = f"{before:.3f} to {now:.3f}: {now - before:+.3f}"
        asks = f"{name} at most {MAXIMUM_FALL:.2f} lower"
        return Condition(number, asks, figure, before - now <= MAXIMUM_FALL + TOLERANCE)

    several = candidate.several_passages
    return (
        Condition(
            1, "No card answered with several passages", _named(several, candidate.cards), several == ()
        ),
        Condition(2, "No unsupported text", f"{candidate.unsupported} cards", candidate.unsupported == 0),
        Condition(
            3,
            "No more cards refused",
            f"{baseline.refused} to {candidate.refused}",
            candidate.refused <= baseline.refused,
        ),
        fall(4, "Selection F1", baseline.selection_f1, candidate.selection_f1),
        fall(5, "Underline recall", baseline.underline_recall, candidate.underline_recall),
    )


def verdict(conditions: Sequence[Condition]) -> str:
    """What the dev cards' result allows next."""
    missed = {one.number for one in conditions if not one.holds}
    if not missed:
        return "PASS: the held-out cards may be recorded, once"
    if missed <= SCORES_ALONE:
        return "NOT PASSED, on a score alone: record nothing more, the PM decides what follows"
    return "NOT PASSED: record nothing more until the PM rules"


# --------------------------------------------------------------------------------------------
# From a report and its detail to figures
# --------------------------------------------------------------------------------------------


def _named(cards: Sequence[str], of: int) -> str:
    return f"{len(cards)} of {of}" + (f" ({', '.join(cards)})" if cards else "")


def _key(row: Report) -> CardKey:
    return tuple(row["case_ids"])


def _rows(report: Report, split: str) -> list[Report]:
    return [row for row in report["cards"] if split in ("all", row["split"])]


def check_comparable(baseline: Report, candidate: Report, split: str) -> None:
    """Refuse a report the rule was not made for: other prompts, another route, golden set or cards."""
    versions = {one["prompt_id"]: one["version"] for one in candidate["prompts"]}
    for prompt_id, version in CANDIDATE_VERSIONS.items():
        if versions.get(prompt_id) != version:
            raise SetupError(
                f"the rule is for {prompt_id} {version}, not {prompt_id} {versions.get(prompt_id)}"
            )
    if candidate["route"] != baseline["route"] or candidate.get("prompt_routes"):
        raise SetupError("the candidate was not recorded on the baseline's route")
    if golden_set_of(candidate) != golden_set_of(baseline):
        raise SetupError("the candidate was scored on another golden set than the baseline")
    if candidate["run"]["split_digest"] != baseline["run"]["split_digest"]:
        raise SetupError("the candidate was scored on another split than the baseline")
    ours, theirs = (sorted(map(_key, _rows(one, split))) for one in (baseline, candidate))
    if ours != theirs:
        raise SetupError(f"the candidate does not hold the baseline's {len(ours)} {split} cards")


def figures_of(report: Report, split: str, detail: Report | None = None) -> Figures:
    """Figures of `report`'s `split` cards, with the passages its `detail` says each was answered with."""
    rows = _rows(report, split)
    cut = [row["counts"] for row in rows if not row["refused"]]

    def mean(name: str) -> float:
        return fmean(row["scores"][name] or 0.0 for row in rows)

    several: tuple[str, ...] | None = None
    grown: tuple[str, ...] | None = None
    if detail is not None:
        local = {_key(row): row for row in detail["cards"]}
        for row in rows:
            held = local.get(_key(row))
            if held is None or held["scores"] != row["scores"]:
                raise SetupError(f"the detail is not this report's: {'/'.join(_key(row))} differs")
            if "passages_answered" not in held:
                raise SetupError("the detail was written before v1-e09-t49: replay the report to write it")
        chosen = [local[_key(row)] for row in rows]
        several = tuple("/".join(_key(row)) for row in chosen if row["passages_answered"] > 1)
        grown = tuple("/".join(_key(row)) for row in chosen if row["characters_joined"] > LONG_JOIN)
    return Figures(
        cards=len(rows),
        refused=sum(1 for row in rows if row["refused"]),
        unsupported=sum(1 for row in rows if row["unsupported"]),
        selection_f1=mean("selection_f1"),
        selection_precision=mean("selection_precision"),
        selection_recall=mean("selection_recall"),
        underline_recall=mean("underline_recall"),
        underline_precision=mean("underline_precision"),
        share_underlined=fmean(one["underline_model"] / one["selection_model"] for one in cut),
        coach_share_of_these_cuts=fmean(
            one["underline_coach_in_selection"] / one["selection_model"] for one in cut
        ),
        coach_share_of_own_cuts=fmean(
            row["counts"]["underline_coach"] / row["counts"]["selection_coach"] for row in rows
        ),
        cut_lengths=tuple(sorted((one["selection_model"] for one in cut), reverse=True)),
        cost_per_card=fmean(row["cost_usd"] for row in rows),
        dearest_card=max(row["cost_usd"] for row in rows),
        several_passages=several,
        grown=grown,
    )


def _table(baseline: Figures, candidate: Figures) -> list[str]:
    def counted(cards: tuple[str, ...] | None, of: int) -> str:
        return "not read" if cards is None else _named(cards, of)

    def lengths(one: Figures) -> str:
        return f"{median(one.cut_lengths):,.0f} / {fmean(one.cut_lengths):,.0f} / {one.cut_lengths[0]:,}"

    rows: list[tuple[str, str, str]] = [
        (name, f"{getattr(baseline, field):.3f}", f"{getattr(candidate, field):.3f}")
        for name, field in (
            ("Selection F1", "selection_f1"),
            ("Selection precision", "selection_precision"),
            ("Selection recall", "selection_recall"),
            ("Underline recall", "underline_recall"),
            ("Underline precision", "underline_precision"),
            ("Share of a cut underlined", "share_underlined"),
            ("The coach's share of those same cuts", "coach_share_of_these_cuts"),
            ("The coach's share of the coach's own cuts", "coach_share_of_own_cuts"),
        )
    ]
    ours, theirs = baseline, candidate
    rows += [
        ("Cards refused", str(ours.refused), str(theirs.refused)),
        ("Cards with unsupported text", str(ours.unsupported), str(theirs.unsupported)),
        (
            "Answered with several passages",
            counted(ours.several_passages, ours.cards),
            counted(theirs.several_passages, theirs.cards),
        ),
        (
            f"Grew by more than {LONG_JOIN:,} characters",
            counted(ours.grown, ours.cards),
            counted(theirs.grown, theirs.cards),
        ),
        ("Cut length, scored characters: median / mean / longest", lengths(ours), lengths(theirs)),
        (
            "Cost of a card: average / dearest",
            f"${ours.cost_per_card:.4f} / ${ours.dearest_card:.4f}",
            f"${theirs.cost_per_card:.4f} / ${theirs.dearest_card:.4f}",
        ),
    ]
    return ["| | Baseline | Candidate |", "|---|---|---|", *(f"| {a} | {b} | {c} |" for a, b, c in rows)]


def _read(path: Path) -> dict[str, Any]:
    return json.loads(path.expanduser().read_text(encoding="utf-8"))


def _detail(folder: Path | None, report: Path) -> dict[str, Any] | None:
    return None if folder is None else _read(folder / report.stem / DETAIL_NAME)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n", 1)[0] if __doc__ else None)
    parser.add_argument("report", type=Path, help="the candidate's replay report")
    parser.add_argument("--detail", type=Path, required=True, help="the detail root that replay wrote to")
    parser.add_argument("--baseline-detail", type=Path, help="the detail root of a replay of the baseline")
    parser.add_argument("--split", choices=("dev", "held-out", "all"), default="dev")
    arguments = parser.parse_args(argv)
    split = arguments.split
    try:
        baseline, candidate = _read(BASELINE), _read(arguments.report)
        check_comparable(baseline, candidate, split)
        before = figures_of(baseline, split, _detail(arguments.baseline_detail, BASELINE))
        now = figures_of(candidate, split, _detail(arguments.detail, arguments.report))
    except (OSError, SetupError) as problem:
        print(f"one_passage_rule: {problem}", file=sys.stderr)
        return 2
    print(f"{now.cards} {split} cards\n")
    print("\n".join(_table(before, now)))
    if split != "dev":
        several = now.several_passages or ()
        print("\nThe promotion gate judges these cards, not this rule.")
        print(f"Answered with several passages, for the PM: {_named(several, now.cards)}")
        return 0
    conditions = judge_dev(before, now)
    print("\n| | Asks | Figure | Holds |\n|---|---|---|---|")
    for one in conditions:
        print(f"| {one.number} | {one.asks} | {one.figure} | {'yes' if one.holds else 'NO'} |")
    print(f"\n{verdict(conditions)}")
    return 0 if all(one.holds for one in conditions) else 1


if __name__ == "__main__":
    raise SystemExit(main())

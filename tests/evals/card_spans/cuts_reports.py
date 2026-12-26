"""Reading the cuts reports and the marked reports a rule judges, for the trim and for the look at short cuts
(v1-e09-t56).

Both rules start from the same saved cuts, `card.select` 1.1.0's on Sonnet 4.6 (:data:`BASELINE`), and average
three samples of each dev card. A report that measures anything else is refused, never averaged in.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping, Sequence, Set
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
    "SAMPLES",
    "MarkedFigures",
    "Report",
    "Row",
    "averaged",
    "card_of",
    "check_from_the_saved_cuts",
    "check_samples",
    "condition_table",
    "dev_rows",
    "every_row",
    "f1_of",
    "inside_of",
    "marked_figures",
    "read_report",
    "version_of",
]

BASELINE: Final = (
    Path(__file__).resolve().parents[1]
    / "baselines"
    / "card_spans"
    / "card.select-1.1.0+card.markup-1.1.0__anthropic.claude-sonnet-4-6__golden-2.json"
)
"""The committed report of the saved cuts every sample starts from."""

SAMPLES: Final = 3

type Row = Mapping[str, Any]
type Report = Mapping[str, Any]


@dataclass(frozen=True)
class MarkedFigures:
    """What a rule reads once the cuts are marked up."""

    underline_recall: Figure
    refused_cards: int
    unsupported_cards: int


def card_of(row: Row) -> str:
    return "/".join(row["case_ids"])


def f1_of(counts: Mapping[str, int]) -> float:
    both = counts["selection_both"]
    return f1(ratio(both, counts["selection_model"]), ratio(both, counts["selection_coach"]))


def inside_of(counts: Mapping[str, int]) -> float:
    return ratio(counts["underline_coach_in_selection"], counts["underline_coach"])


def dev_rows(report: Report) -> dict[str, Row]:
    return {card_of(row): row for row in report["cards"] if row["split"] == "dev"}


def check_samples(reports: Mapping[str, Report], what: str) -> None:
    """Refuse anything but three recordings: one report given twice would be averaged as two samples."""
    numbers = [report["run"].get("sample") for report in reports.values()]
    if len(reports) != SAMPLES or None in numbers or len(set(numbers)) != SAMPLES:
        raise SetupError(f"the rule reads {SAMPLES} {what} of different samples, not samples {numbers}")


def check_from_the_saved_cuts(
    baseline: Report, cuts: Mapping[str, Report], asked_of: Set[str], what: str
) -> None:
    """Refuse a report that did not start from the saved cuts, on the same cards and golden set, or that asked
    about other cards than `asked_of`, which `what` names."""
    saved = dev_rows(baseline)
    for name, report in cuts.items():
        if report.get("format") != CUTS_FORMAT:
            raise SetupError(f"{name} is not a cuts report")
        if golden_set_of(report) != golden_set_of(baseline):
            raise SetupError(f"{name} was scored on another golden set than the saved cuts")
        rows = dev_rows(report)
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
        if asked != asked_of:
            raise SetupError(
                f"{name} asked about {', '.join(sorted(asked)) or 'no cut'}, not the {len(asked_of)} {what}"
            )


def every_row(cuts: Mapping[str, Report]) -> list[Row]:
    return [row for report in cuts.values() for row in dev_rows(report).values()]


def averaged(
    rows: Sequence[Row], score: Callable[[Mapping[str, int]], float], chosen: Callable[[Row], bool]
) -> Figure:
    held = [row for row in rows if chosen(row)]
    return Figure(fmean(score(row["first_cut"]) for row in held), fmean(score(row["cut"]) for row in held))


def marked_figures(
    marked_baseline: Report, cuts: Mapping[str, Report], marked: Mapping[str, Report]
) -> MarkedFigures:
    """The ordinary reports of the same three samples, which must mark up exactly those cuts."""
    check_samples(marked, "marked reports")
    pinned = version_of(marked_baseline, "card.markup")
    held = {
        (report["run"]["sample"], card): row
        for report in cuts.values()
        for card, row in dev_rows(report).items()
    }
    rows: dict[tuple[Any, str], Row] = {}
    for name, report in marked.items():
        if version_of(report, "card.markup") != pinned:
            raise SetupError(
                f"{name} was marked up with card.markup {version_of(report, 'card.markup')}, not {pinned}"
            )
        rows |= {(report["run"]["sample"], card): row for card, row in dev_rows(report).items()}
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
        raise SetupError(f"the marked reports are not of these cuts: {', '.join(other)}")
    before = dev_rows(marked_baseline).values()
    return MarkedFigures(
        underline_recall=Figure(
            fmean(row["scores"]["underline_recall"] for row in before),
            fmean(row["scores"]["underline_recall"] for row in rows.values()),
        ),
        refused_cards=sum(1 for row in rows.values() if row["refused"]),
        unsupported_cards=sum(1 for row in rows.values() if row["unsupported"]),
    )


def version_of(report: Report, prompt_id: str) -> str:
    """The version of `prompt_id` the report's run used."""
    return next(str(one["version"]) for one in report["prompts"] if one["prompt_id"] == prompt_id)


def condition_table(conditions: Sequence[Condition]) -> str:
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


def read_report(path: Path) -> dict[str, Any]:
    return json.loads(path.expanduser().read_text(encoding="utf-8"))

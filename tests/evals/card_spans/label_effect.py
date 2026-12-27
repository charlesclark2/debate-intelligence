"""What a label repair changed, on answers already saved (v1-e09-t37, v1-e09-t39). Offline: no model is asked.

For each committed report scored on one version (`--from-version`, the one before the current) that holds a
card, it takes the answer saved on the operator's machine and scores it twice: against that version's label
and against a later one's (`--to-version`, the current). The answer is the same,
so the difference is the labels' effect. It is never a model's or a prompt's, and nothing is chosen from it.

Only a card whose question did not change can be read this way: the model was asked with the old tag, so a
card with a new tag, or a new article, needs a new recording and is refused. A saved answer counts only when
it gives the committed report's own counts under the label the report was scored on.

It prints scores and case ids only, and writes nothing:

    .venv/bin/python -m tests.evals.card_spans.label_effect --card ld-016 --card ld-017
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Final

from tests.evals.card_spans.corpus import DEFAULT_SNAPSHOTS, GoldenCase, SetupError, load_text
from tests.evals.card_spans.golden_set import (
    CURRENT_VERSION,
    golden_set_files,
    golden_set_of,
    golden_set_version,
)
from tests.evals.card_spans.metrics import CaseCounts, ModelMarks, case_scores, count_case

BASELINES: Final = Path(__file__).resolve().parents[1] / "baselines" / "card_spans"
DEFAULT_ANSWERS: Final = Path("~/.debate-intelligence")
SHOWN: Final = ("selection_f1", "underline_precision", "underline_recall")


@dataclass(frozen=True)
class LabelEffect:
    """One saved answer's scores under the old label and under the current one."""

    report: str
    case_id: str
    before: Mapping[str, float | None]
    after: Mapping[str, float | None]


def _marks(answer: Mapping[str, Any]) -> ModelMarks:
    def ranges(name: str) -> tuple[tuple[int, int], ...]:
        return tuple((start, end) for start, end in answer[name])

    return ModelMarks(
        passages=ranges("passages"),
        underline=ranges("underline"),
        highlight=ranges("highlight"),
        need_alignment=answer.get("need_alignment") or "",
    )


def _same_question(case_id: str, old: Mapping[str, GoldenCase], new: Mapping[str, GoldenCase]) -> None:
    if case_id not in old or case_id not in new:
        raise SetupError(f"{case_id} is not in both versions of the golden set, so no saved answer fits both")
    before, after = old[case_id], new[case_id]
    if before.research_need != after.research_need or before.record != after.record:
        raise SetupError(f"{case_id}'s tag or article changed, so its saved answers answer another question")


def _saved_counts(
    row: Mapping[str, Any], text: str, case: GoldenCase, details: Sequence[Path]
) -> tuple[ModelMarks | None, CaseCounts]:
    """The saved answer that gives `row`'s own counts under the label it was scored on, and those counts."""
    for path in details:
        for saved in json.loads(path.read_text(encoding="utf-8"))["cards"]:
            if saved["case_ids"] != row["case_ids"]:
                continue
            marks = None if row["refused"] else _marks(saved["model"])
            counts = count_case(text, case.coach, marks)
            if asdict(counts) == row["counts"]:
                return marks, counts
    raise SetupError(f"no saved answer gives the committed counts of {', '.join(row['case_ids'])}")


def label_effects(
    case_ids: Sequence[str],
    *,
    old: Mapping[str, GoldenCase],
    new: Mapping[str, GoldenCase],
    baselines: Path,
    answers: Path,
    snapshots: Path,
    scored_on: int,
) -> list[LabelEffect]:
    """The answer to each of `case_ids` in every report scored on version `scored_on`, under both labels."""
    for case_id in case_ids:
        _same_question(case_id, old, new)
    texts = {case_id: load_text(old[case_id], snapshots).text for case_id in case_ids}
    effects = []
    for path in sorted(baselines.glob("*.json")):
        report = json.loads(path.read_text(encoding="utf-8"))
        if golden_set_version(golden_set_of(report)) != scored_on:
            continue
        rows = [row for row in report["cards"] if row["case_ids"][0] in texts]
        details = sorted(answers.glob(f"**/{path.stem}/detail.json")) if rows else []
        for row in rows:
            case_id = row["case_ids"][0]
            try:
                marks, counts = _saved_counts(row, texts[case_id], old[case_id], details)
            except SetupError as error:
                raise SetupError(f"{path.stem}: {error}") from error
            relabelled = count_case(texts[case_id], new[case_id].coach, marks)
            effects.append(LabelEffect(path.stem, case_id, case_scores(counts), case_scores(relabelled)))
    return effects


def _number(value: float | None) -> str:
    return "none" if value is None else f"{value:.3f}"


def _cell(effect: LabelEffect, metric: str) -> str:
    before, after = effect.before[metric], effect.after[metric]
    change = "" if before is None or after is None else f" ({after - before:+.3f})"
    return f"{_number(before)} → {_number(after)}{change}"


def render(effects: Sequence[LabelEffect]) -> str:
    """A Markdown table per card: old label → new label (change), one row a report."""
    lines: list[str] = []
    for case_id in dict.fromkeys(effect.case_id for effect in effects):
        mine = [effect for effect in effects if effect.case_id == case_id]
        lines += [
            f"### The labels' effect on `{case_id}`: {len(mine)} saved answers",
            "",
            "| Report | Selection F1 | Underline precision | Underline recall |",
            "|---|---|---|---|",
            *(
                f"| `{effect.report}` | {' | '.join(_cell(effect, metric) for metric in SHOWN)} |"
                for effect in mine
            ),
            "",
        ]
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Score saved answers under the old label and the new one.")
    parser.add_argument("--card", action="append", required=True, help="a case id; once per card")
    parser.add_argument("--from-version", type=int, default=CURRENT_VERSION - 1, help="the reports' version")
    parser.add_argument(
        "--to-version", type=int, default=CURRENT_VERSION, help="the version of the new label"
    )
    parser.add_argument("--answers", type=Path, default=DEFAULT_ANSWERS, help="the folder of local details")
    parser.add_argument("--snapshots", type=Path, default=DEFAULT_SNAPSHOTS)
    arguments = parser.parse_args(argv)
    try:
        effects = label_effects(
            arguments.card,
            old={case.case_id: case for case in golden_set_files(arguments.from_version).cases()},
            new={case.case_id: case for case in golden_set_files(arguments.to_version).cases()},
            baselines=BASELINES,
            answers=arguments.answers.expanduser(),
            snapshots=arguments.snapshots.expanduser(),
            scored_on=arguments.from_version,
        )
    except SetupError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    print(render(effects))
    return 0


if __name__ == "__main__":
    sys.exit(main())

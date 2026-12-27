"""Whether a second question may be asked in dev when every word of a card is underlined (v1-e09-t58).

The rule, committed before the first recording. `card.mark_again` 1.0.0 is asked three times about each of two
dev cards whose saved `card.markup` 2.0.0 answer underlined every word: `policy-015` on prod's cuts, and
`pf-010` on dev's (sample 4 of v1-e09-t18's recordings). Sonnet 4.6 answers all six, the model that gave both
first answers. The six pass when:

1. **No unsupported text**: no card quotes text its snapshot does not hold at the model's offsets.
2. **Every kept answer passes the guard**: no card is refused.
3. **At least five of the six leave words without underlining**: the second answer was kept, which it is only
   when it does.

The six are read once, and nothing is recorded again whatever the result. A pass moves nothing by itself: the
coach sees both cards before and after, and the PM rules on dev. Two cards cannot show how the question does
on others, so later recordings count when it was asked and what was kept.

A report whose cut is not its first answer's, or on another route, version or golden set, is not this
measurement and is refused. This asks no model, and prints counts, scores and case ids only:

    .venv/bin/python -m tests.evals.card_spans.every_word_rule
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any, Final

from tests.evals.card_spans.corpus import SetupError
from tests.evals.card_spans.golden_set import golden_set_of
from tests.evals.card_spans.metrics import REPO_ROOT

from debate_core.evidence.selection_contract import CARD_MARK_AGAIN_PROMPT_ID, SecondAnswer

__all__ = ["FIRST_ANSWERS", "LEAST_THAT_CHOOSE", "SAMPLES", "judge", "main", "read_second_answers"]

BASELINES: Final = REPO_ROOT / "tests" / "evals" / "baselines" / "card_spans"
MARK_AGAIN_VERSION: Final = "1.0.0"
SAMPLES: Final = (1, 2, 3)
"""The recordings of each card's second question. They number the second answers, not the first."""
LEAST_THAT_CHOOSE: Final = 5
"""Of the six second answers, how many must leave words without underlining."""
FIRST_ANSWERS: Final = {
    "policy-015": "card.select-1.1.0+card.markup-2.0.0__anthropic.claude-sonnet-4-6__golden-2.json",
    "pf-010": (
        "card.select-1.4.0+card.markup-2.0.0__claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6"
        "__golden-2__sample-4.json"
    ),
}
"""The committed report that holds each card's first answer."""

type Report = Mapping[str, Any]


def _row(report: Report, card: str) -> Report:
    rows = [row for row in report["cards"] if card in row["case_ids"]]
    if len(rows) != 1:
        raise SetupError(f"a report holds {card} {len(rows)} times, not once")
    return rows[0]


def _versions(report: Report) -> dict[str, str]:
    return {one["prompt_id"]: one["version"] for one in report["prompts"]}


def _routes(report: Report) -> tuple[Any, Any]:
    return report["route"], report.get("prompt_routes") or {}


def _check_second(card: str, first: Report, second: Report) -> None:
    """Refuse a report that is not the second question about `first`'s own answer on `card`."""
    wanted = _versions(first) | {CARD_MARK_AGAIN_PROMPT_ID: MARK_AGAIN_VERSION}
    if _versions(second) != wanted:
        raise SetupError(f"a report of {card} names other prompt versions than its first answer's")
    if _routes(second) != _routes(first):
        raise SetupError(f"a report of {card} was not recorded on its first answer's routes")
    if golden_set_of(second) != golden_set_of(first):
        raise SetupError(f"a report of {card} was scored on another golden set than its first answer")
    if [row["case_ids"] for row in second["cards"]] != [_row(first, card)["case_ids"]]:
        raise SetupError(f"a report of {card} holds other cards")
    ours, theirs = _row(first, card)["counts"], _row(second, card)["counts"]
    if not _row(second, card)["refused"] and any(
        ours[key] != theirs[key] for key in ours if key.startswith("selection_")
    ):
        raise SetupError(f"a report of {card} is not on its first answer's cut")
    if "second_answer" not in _row(second, card) and not _row(second, card)["refused"]:
        raise SetupError(f"a report of {card} asked no second question")


def read_second_answers(reports: Path) -> dict[str, list[Report]]:
    """Each card's three reports in `reports`, by sample, checked against its first answer's."""
    found: dict[str, list[Report]] = {}
    for card, name in FIRST_ANSWERS.items():
        first = json.loads((BASELINES / name).read_text(encoding="utf-8"))
        paths = sorted(reports.glob(f"*+{CARD_MARK_AGAIN_PROMPT_ID}-{MARK_AGAIN_VERSION}__*__{card}.json"))
        seconds = [json.loads(path.read_text(encoding="utf-8")) for path in paths]
        seconds.sort(key=lambda report: report["run"].get("sample") or 0)
        if tuple(report["run"].get("sample") for report in seconds) != SAMPLES:
            raise SetupError(f"{reports} does not hold samples 1, 2 and 3 of {card}'s second question")
        for second in seconds:
            _check_second(card, first, second)
        found[card] = seconds
    return found


def judge(answers: Mapping[str, Sequence[Report]]) -> list[tuple[str, bool]]:
    """Each condition of the rule in words, and whether the six meet it."""
    rows = [(report, _row(report, card)) for card, reports in answers.items() for report in reports]
    unsupported = sum(1 for report, _ in rows if report["unsupported"]["cards"])
    refused = sum(1 for _, row in rows if row["refused"])
    choose = sum(1 for _, row in rows if row.get("second_answer") == SecondAnswer.KEPT.value)
    return [
        (f"no unsupported text: {unsupported} of {len(rows)} with some", unsupported == 0),
        (f"every kept answer passes the guard: {refused} of {len(rows)} cards refused", refused == 0),
        (
            f"at least {LEAST_THAT_CHOOSE} of {len(rows)} leave words without underlining: {choose} do",
            choose >= LEAST_THAT_CHOOSE,
        ),
    ]


def _figures(answers: Mapping[str, Sequence[Report]]) -> list[str]:
    """Each second answer's underlining beside the first's, in scored characters."""
    lines = [
        "| Card | Answer | Share of the cut underlined | Underline precision | Underline recall | Became |",
        "|---|---|---|---|---|---|",
    ]

    def line(card: str, answer: str, row: Report, became: str) -> str:
        counts, scores = row["counts"], row["scores"]
        share = counts["underline_model"] / counts["selection_model"] if counts["selection_model"] else 0.0
        precision, recall = scores["underline_precision"] or 0.0, scores["underline_recall"] or 0.0
        return f"| {card} | {answer} | {share:.3f} | {precision:.3f} | {recall:.3f} | {became} |"

    for card, name in FIRST_ANSWERS.items():
        first = json.loads((BASELINES / name).read_text(encoding="utf-8"))
        lines.append(line(card, "first", _row(first, card), ""))
        for number, report in zip(SAMPLES, answers[card], strict=True):
            row = _row(report, card)
            lines.append(line(card, f"second, {number}", row, str(row.get("second_answer", "refused"))))
    return lines


def main(argv: Sequence[str] | None = None) -> int:
    """0 when the six pass the rule, 1 when they do not, 2 for reports this rule was not made for."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n", 1)[0] if __doc__ else None)
    parser.add_argument("--reports", type=Path, default=BASELINES, help="the folder of the six replays")
    try:
        answers = read_second_answers(parser.parse_args(argv).reports.expanduser())
        verdict = judge(answers)
    except (OSError, ValueError, KeyError, SetupError) as problem:
        print(f"every_word_rule: {problem}", file=sys.stderr)
        return 2
    print("\n".join(_figures(answers)) + "\n")
    for words, met in verdict:
        print(f"{'PASS' if met else 'FAIL'}  {words}")
    passed = all(met for _, met in verdict)
    print(
        "\nPASSED: the coach sees both cards before and after, and the PM rules on dev"
        if passed
        else "\nNOT PASSED: nothing is switched on, and nothing more is recorded"
    )
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())

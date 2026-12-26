"""How one recorded sample's first `card.markup` answers fared before they were scored (v1-e09-t26).

card.markup 2.1.0's only recording was written off because most of its first answers ran past the rationale's
limit, which cost a repair each until v1-e09-t62 and says nothing about underlining. So each sample recorded
with 2.2.0 is counted: the first answers over that limit, those cut off at `max_tokens`, and the cards then
repaired or refused. With `--most-over` the exit status is 3 when more than that many ran over (the PM's
ruling of 2026-12-23), which stops a recording block before its next sample.

It reads one sample's folder, its saved answers in `cassettes` and its report in `reports`, asks no model, and
prints counts only:

    .venv/bin/python -m tests.evals.card_spans.markup_first_answers <folder> [--most-over 3]
"""

from __future__ import annotations

import argparse
import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from debate_core.evidence.selection_contract import MAX_RATIONALE_CHARACTERS


def _over_the_limit(response: dict[str, Any]) -> bool:
    """Whether a saved answer ran over: refused for it, or, since v1-e09-t62, kept with its explanation
    saved whole."""
    problems = response.get("problems")
    if problems is None:
        return len(response["output"]["rationale"]) > MAX_RATIONALE_CHARACTERS
    return any(one["loc"] == ["rationale"] and one["type"] == "string_too_long" for one in problems)


def _cut_off(response: dict[str, Any]) -> bool:
    return any("max_tokens" in one["msg"] for one in response.get("problems", []))


def _repaired_and_refused(folder: Path) -> str:
    reports = sorted((folder / "reports").glob("*.json"))
    if len(reports) != 1:
        return f"cards repaired and refused: not known, {len(reports)} reports in this sample's folder"
    cards = json.loads(reports[0].read_text(encoding="utf-8"))["cards"]
    repaired = sum(card["repairs"] > 0 and not card["refused"] for card in cards)
    return f"cards repaired: {repaired}; refused: {sum(bool(card['refused']) for card in cards)}"


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n", 1)[0] if __doc__ else None)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--most-over", type=int, help="exit 3 when more first answers than this ran over")
    arguments = parser.parse_args(argv)
    answers = [
        json.loads(path.read_text(encoding="utf-8"))["response"]
        for path in sorted((arguments.folder / "cassettes").glob("*/card.markup/**/*.json"))
    ]
    over = sum(map(_over_the_limit, answers))
    cut_off = sum(map(_cut_off, answers))
    limit = f"over the {MAX_RATIONALE_CHARACTERS}-character rationale limit"
    print(f"first answers: {len(answers)}; {limit}: {over}; cut off at max_tokens: {cut_off}")
    print(_repaired_and_refused(arguments.folder))
    if arguments.most_over is not None and over > arguments.most_over:
        print(f"STOP: more than {arguments.most_over} first answers ran over the limit")
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

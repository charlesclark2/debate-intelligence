"""Record `cite.choose`'s answers for the cards whose request changed, and stop on any surprise (v1-e09-t71).

For the operator, on the machine that holds the golden pages:

    uv run --frozen python -m tests.evals.cites.record_changed_cites ld-006 policy-005 case-02 --max-cost 0.10

A cassette is keyed on what the model was shown, so a change to what a page gives needs a few new answers.
`scripts/run_cite_eval.py --model-mode fill` records them. This names beforehand which cards may be asked, and
ends in one line, SUCCESS or STOP:

1. It replays both sets, free. A card with no answer that is not one of those named is a STOP, with no call.
2. It runs the fill for each set that needs one, the second under what the first left of `--max-cost`.
3. It counts the new answers and prices them, and replays again: every card has an answer, no fill made more
   calls than its cards and their repairs, and no named card's author scores below what it did in the last
   committed report (`--before`). A card that report does not name is held to 1.

It prints case ids, counts and costs, and no name, title or address. A whole new version of the prompt is
recorded with :mod:`tests.evals.cites.record_new_version` instead.
"""

from __future__ import annotations

import argparse
import json
import logging
import subprocess
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Final

REPO_ROOT: Final = Path(__file__).resolve().parents[3]
if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))

import run_cite_eval as harness  # noqa: E402
from tests.evals.cites.runner import CiteRun  # noqa: E402
from tests.evals.cites.second_set import SECOND_SET, read_second_set  # noqa: E402

from debate_core.integrations.models.usage import PRICING_FILE_NAME, ModelPricing  # noqa: E402

__all__ = ["CALLS_A_CARD", "MODEL_COMMAND", "STOPPED", "CardSet", "Stop", "cost_of", "main", "unanswered"]

PROMPT_VERSION: Final = "1.1.0"
CALLS_A_CARD: Final = 2
"""The question, and one repair of its answer."""
_ROUNDING: Final = 1e-6
LAST_REPORT: Final = harness.DEFAULT_REPORTS / "cite.choose-1.1.0-a-key-with-both-authors__all.json"
STOPPED: Final = 3
"""The exit code after a STOP line, which tells a stop from a crash that said nothing."""
MODEL_COMMAND: Final = (sys.executable, str(REPO_ROOT / "scripts" / "run_cite_eval.py"))


class Stop(Exception):
    """Something the operator must send back before anything else is run."""


@dataclass(frozen=True, slots=True)
class CardSet:
    """One of the two sets of cards, as the harness is asked for it."""

    name: str
    options: tuple[str, ...]
    cassettes: Path
    version: str = PROMPT_VERSION

    def replay(self) -> list[CiteRun]:
        arguments = harness._arguments(  # pyright: ignore[reportPrivateUsage]
            [*self.options, "--arm", "replay", "--choose", self.version, "--cassettes", str(self.cassettes)]
        )
        chooser, _ = harness._chooser(arguments)  # pyright: ignore[reportPrivateUsage]
        if self.name != SECOND_SET:
            pages = harness._saved_pages(arguments, None)  # pyright: ignore[reportPrivateUsage]
            return harness._cite(arguments, chooser, pages)  # pyright: ignore[reportPrivateUsage]
        second = read_second_set(arguments.set_folder, arguments.gold_file)
        pages = harness._saved_pages(arguments, second)  # pyright: ignore[reportPrivateUsage]
        return harness._cite_second_set(arguments, second, chooser, pages)  # pyright: ignore[reportPrivateUsage]

    def answers(self) -> set[Path]:
        return {path for path in self.cassettes.expanduser().rglob("*") if path.is_file()}


def unanswered(runs: Sequence[CiteRun]) -> list[str]:
    """The cards whose model step fell open for want of an answer, and none for another reason."""
    codes = {_case_id(run): run.resolution.choice_code for run in runs}
    failed = {
        case: code for case, code in codes.items() if code not in (None, harness.REFUSED_ANSWER, _MISSING)
    }
    if failed:
        raise Stop(f"the replay failed for another reason than a missing answer: {failed}")
    return [case for case, code in codes.items() if code == _MISSING]


_MISSING: Final = "MISSING_FIXTURE_ERROR"


def _case_id(run: CiteRun) -> str:
    return str(run.group.case_ids[0])


def cost_of(answers: set[Path]) -> float:
    pricing = ModelPricing.load(REPO_ROOT / "config" / PRICING_FILE_NAME)
    total = 0.0
    for path in answers:
        response = json.loads(path.read_text(encoding="utf-8"))["response"]
        # An answer that was refused, and then repaired, is recorded without a route.
        model_id, usage = response.get("route", response)["model_id"], response["usage"]
        cost = usage and pricing.structured_cost(model_id, usage["input_tokens"], usage["output_tokens"])
        if cost is None:
            raise Stop("an answer was recorded that has no price, so the cost is not known")
        total += cost
    return total


def author_scores(report: Path) -> dict[str, float]:
    """Each card's author score in a committed report."""
    cards = json.loads(report.read_text(encoding="utf-8"))["cards"]
    return {case: card["scores"]["author"] for card in cards for case in card["case_ids"]}


def record(
    cases: Sequence[str],
    max_cost: float,
    arm: str,
    sets: Sequence[CardSet],
    command: Sequence[str],
    before_scores: Mapping[str, float],
) -> str:
    """Record what `cases` lack and check it; the line that says so. Raises :class:`Stop`."""
    lacking = {one.name: unanswered(one.replay()) for one in sets}
    surprises = sorted({case for found in lacking.values() for case in found} - set(cases))
    if surprises:
        raise Stop(f"no call was made: these cards need an answer too, and were not named: {surprises}")
    calls, spent = 0, 0.0
    for one in sets:
        asked = lacking[one.name]
        print(f"{one.name}: {len(asked)} card(s) to ask: {', '.join(asked) or 'none'}", flush=True)
        before = one.answers()
        fill = ("--arm", arm, "--choose", PROMPT_VERSION, "--cassettes", str(one.cassettes))
        cap = ("--model-mode", harness.FILL, "--max-cost", f"{max_cost - spent:.4f}")
        done = subprocess.run([*command, *one.options, *fill, *cap], cwd=REPO_ROOT, check=False)
        new = one.answers() - before
        calls += len(new)
        spent += cost_of(new)
        print(f"{one.name}: {len(new)} new answer(s); ${spent:.4f} spent so far", flush=True)
        if done.returncode != 0:
            raise Stop(f"the {one.name} recording ended with exit code {done.returncode}")
        if len(new) > CALLS_A_CARD * len(asked):
            raise Stop(f"the {one.name} recording made {len(new)} calls for {len(asked)} card(s)")
    if spent > max_cost:
        raise Stop(f"${spent:.4f} was spent, over the cap of ${max_cost:.2f}")
    worse: list[str] = []
    seen: set[str] = set()
    for one in sets:
        runs = one.replay()
        if left := unanswered(runs):
            raise Stop(f"these cards still have no answer: {left}")
        for run in runs:
            if (case := _case_id(run)) in cases:
                seen.add(case)
                verified = "verified" if run.resolution.citation.authors.verified else "unverified"
                score, floor = run.scores.author, before_scores.get(case, 1.0)
                print(f"changed: {case}: author score {score:.3f}, {floor:.3f} before, {verified}")
                worse += [case] if score < floor - _ROUNDING else []
    if absent := sorted(set(cases) - seen):
        raise Stop(f"these cards are in neither set: {absent}")
    if worse:
        raise Stop(f"the author got worse on {worse}; {calls} call(s), ${spent:.4f}")
    return f"{calls} call(s), ${spent:.4f}, {len(seen)} changed case(s): {', '.join(sorted(seen))}"


def main(
    argv: Sequence[str] | None = None,
    *,
    sets: Sequence[CardSet] | None = None,
    command: Sequence[str] = MODEL_COMMAND,
) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n", 1)[0])
    parser.add_argument("cases", nargs="+", help="the ids of the cards that may be asked")
    parser.add_argument("--max-cost", type=float, required=True, help="the cap on the whole spend, in USD")
    parser.add_argument("--arm", default="cite.choose-1.1.0-a-key-with-both-authors")
    parser.add_argument("--before", type=Path, default=LAST_REPORT, help="the last report's author scores")
    arguments = parser.parse_args(argv)
    sets = sets or (
        CardSet("golden", ("--split", "all"), harness.DEFAULT_CASSETTES),
        CardSet(SECOND_SET, ("--set", SECOND_SET), harness.DEFAULT_FOLDER / "cassettes"),
    )
    try:
        done = record(
            arguments.cases,
            arguments.max_cost,
            arguments.arm,
            sets,
            command,
            before_scores=author_scores(arguments.before),
        )
    except Stop as reason:
        print(f"STOP: {reason}")
        return STOPPED
    except Exception as error:
        print(f"STOP: {type(error).__name__}: {error}")
        return STOPPED
    print(f"SUCCESS: {done}")
    return 0


if __name__ == "__main__":
    logging.disable(logging.WARNING)
    raise SystemExit(main())

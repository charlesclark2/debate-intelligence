"""Record `cite.choose`'s answers at a new version, once, and apply the no-worse rule (v1-e09-t103).

For the operator, on the machine that holds the golden pages:

    uv run --frozen python -m tests.evals.cites.record_new_version 1.2.0 --max-cost 0.30

A cassette is keyed on the prompt's version, so a new one needs an answer for every card of both sets. The
last line is SUCCESS, MISS or STOP:

1. No call is made on a Wednesday in Chicago, the weekly cloud run's day, nor when this checkout's code
   scores the version in use (:data:`IN_USE`) otherwise than its last reports did, card by card: the new
   version would then be compared with a figure that is not the one the rule names.
2. It runs `scripts/run_cite_eval.py --model-mode fill` for each set, the second under what the first left of
   `--max-cost`. A card already answered is never asked again, so after a stop the same command goes on
   from where it was; the cap is then on the new run's own spend.
3. It counts the new answers, prices them, and scores both sets and the web's way from the recorded answers.
   A SUCCESS passes every counted line of the rule in `docs/data/cite-accuracy.md`. A MISS names the lines
   that fail, and is a result to keep, not one to record again.
4. The rule's first line is a person's to read: no card gains another person's credentials. Each card whose
   credentials differ from the version in use is written to `--to-read`, which stays on this machine.

It prints case ids, counts, scores and costs, and no name, title, credential or address.
"""

from __future__ import annotations

import argparse
import contextlib
import io
import json
import logging
import subprocess
import tempfile
from collections.abc import Callable, Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Final
from zoneinfo import ZoneInfo

from tests.evals.cites.comparison import compare_reports, no_worse_verdict, web_verdict
from tests.evals.cites.record_changed_cites import (
    CALLS_A_CARD,
    LAST_REPORT,
    MODEL_COMMAND,
    REPO_ROOT,
    STOPPED,
    CardSet,
    Stop,
    cost_of,
    harness,
    unanswered,
)
from tests.evals.cites.second_set import SECOND_SET

__all__ = ["IN_USE", "STOPPED", "main"]

IN_USE: Final = "1.1.0"
CHICAGO: Final = ZoneInfo("America/Chicago")
_WEDNESDAY: Final = 2
_WEB: Final = ("--split", "all", "--web")
_NOT_ASKED: Final = "no call was made"

Report = Mapping[str, Any]
Measure = Callable[[str, tuple[str, ...]], tuple[Report, Report]]
"""The harness's report and local detail for an arm's name and its options, from recorded answers alone."""


class _Harness:
    """Runs the harness in this process. The new version's reports go where it keeps reports; what they are
    compared with is scored again into a scratch folder."""

    def __init__(self, scratch: Path, kept: str) -> None:
        self._scratch = scratch
        self._kept = kept

    def __call__(self, arm: str, options: tuple[str, ...]) -> tuple[Report, Report]:
        folders = ("--reports", str(self._scratch / "reports"), "--detail", str(self._scratch / "detail"))
        command = ["--arm", arm, *options, *(() if arm.startswith(self._kept) else folders)]
        said = io.StringIO()
        with contextlib.redirect_stdout(said), contextlib.redirect_stderr(said):
            code = harness.main(command)
        if code == harness.SETUP_FAILED:
            raise Stop(f"{arm} could not be scored: {said.getvalue().strip().splitlines()[-1]}")
        asked = harness._arguments(command)  # pyright: ignore[reportPrivateUsage]
        report, detail = (
            json.loads((folder.expanduser() / f"{arm}__{asked.split}.json").read_text(encoding="utf-8"))
            for folder in (asked.reports, asked.detail)
        )
        return report, detail


def _scores(report: Report) -> dict[str, Any]:
    return {card["case_ids"][0]: card["scores"] for card in report["cards"]}


def _start(one: CardSet, committed: Report, measure: Measure) -> tuple[Report, Report]:
    """`one` at the version in use, which must score as its last report says."""
    now, detail = measure(f"{one.name}-in-use", (*one.options, "--choose", IN_USE))
    before, after = _scores(committed), _scores(now)
    moved = sorted(case for case in before.keys() | after.keys() if before.get(case) != after.get(case))
    if moved:
        raise Stop(f"{_NOT_ASKED}: these are not the starting figures of the last {one.name} report: {moved}")
    return now, detail


def _fill(one: CardSet, cap: float, command: Sequence[str], scratch: Path) -> tuple[int, float]:
    """Record what `one` lacks under `cap`: the calls made and what they cost."""
    asked = unanswered(one.replay())
    print(f"{one.name}: {len(asked)} card(s) to ask", flush=True)
    before = one.answers()
    folders = ("--cassettes", str(one.cassettes), "--reports", str(scratch), "--detail", str(scratch))
    fill = (
        "--arm",
        "fill",
        "--choose",
        one.version,
        "--model-mode",
        harness.FILL,
        "--max-cost",
        f"{cap:.4f}",
    )
    done = subprocess.run([*command, *one.options, *fill, *folders], cwd=REPO_ROOT, check=False)
    new = one.answers() - before
    spent = cost_of(new)
    print(f"{one.name}: {len(new)} new answer(s), ${spent:.4f}", flush=True)
    if done.returncode not in (0, harness.INTEGRITY_FAILED):
        raise Stop(f"the {one.name} recording ended with exit code {done.returncode}, after ${spent:.4f}")
    if len(new) > CALLS_A_CARD * len(asked):
        raise Stop(f"the {one.name} recording made {len(new)} calls for {len(asked)} card(s)")
    if left := unanswered(one.replay()):
        raise Stop(f"these cards still have no answer: {left}, after ${spent:.4f}")
    return len(new), spent


def _say(name: str, before: Report, after: Report) -> None:
    for field, result in compare_reports(before, after).items():
        print(f"{name}: {field}: {result.baseline_mean:.3f} -> {result.candidate_mean:.3f}")
    integrity = sum(after["summary"]["integrity"].values())
    present = [report["summary"]["quals_present"] for report in (before, after)]
    print(f"{name}: quals present on {present[0]} -> {present[1]} cards; integrity {integrity}")


def _to_read(name: str, before: Report, after: Report) -> list[str]:
    """A passage for each card of `name` whose credentials the new version changes."""
    old = {card["case_ids"][0]: card for card in before["cards"]}
    passages = []
    for card in after["cards"]:
        case = card["case_ids"][0]
        was = old[case]
        if was["cite"]["quals"] == card["cite"]["quals"]:
            continue
        lines = [f"## {name} {case} ({card.get('split')})", f"author: {card['cite'].get('author')}"]
        lines += [f"key: {card.get('gold', {}).get('quals')}"]
        lines += [f"{IN_USE}: {was['cite']['quals']} ({was['raw']['quals']})"]
        lines += [f"new: {card['cite']['quals']} ({card['raw']['quals']})"]
        passages.append("\n\n".join(lines))
    return passages


def record(
    version: str,
    max_cost: float,
    to_read: Path,
    *,
    sets: Sequence[tuple[CardSet, Report]],
    command: Sequence[str],
    measure: Measure,
    now: datetime,
    scratch: Path,
) -> str:
    """Record `version` and apply the rule; the last line to print. Raises :class:`Stop`."""
    if now.astimezone(CHICAGO).weekday() == _WEDNESDAY:
        raise Stop(f"{_NOT_ASKED}: it is Wednesday in Chicago, the weekly cloud run's day")
    started = [_start(one, committed, measure) for one, committed in sets]
    web_before, _ = measure("web-no-chooser", _WEB)
    calls, spent = 0, 0.0
    for one, _ in sets:
        made, paid = _fill(one, max_cost - spent, command, scratch)
        calls, spent = calls + made, spent + paid
        if spent > max_cost:
            raise Stop(f"${spent:.4f} was spent, over the cap of ${max_cost:.2f}")
    failures: list[str] = []
    passages: list[str] = []
    arm = f"cite.choose-{version}"
    for (one, _), (before, detail_before) in zip(sets, started, strict=True):
        after, detail = measure(arm, (*one.options, "--choose", version))
        _say(one.name, before, after)
        failures += [f"{one.name} {failure}" for failure in no_worse_verdict(before, after).failures]
        passages += _to_read(one.name, detail_before, detail)
    web, _ = measure(f"{arm}-the-web-way", (*_WEB, "--choose", version))
    _say("web, against no chooser", web_before, web)
    missing = web["run"].get("choose", {}).get("no_recorded_answer", 0)
    print(f"web: {missing} card(s) have no recorded answer, and count as their harvested cite")
    failures += [f"web {failure}" for failure in web_verdict(web_before, web).failures]
    to_read.parent.mkdir(parents=True, exist_ok=True)
    to_read.write_text("\n\n".join(passages or ["No card's credentials changed."]) + "\n", encoding="utf-8")
    counted = f"the counted lines fail: {'; '.join(failures)}" if failures else "the counted lines pass"
    return (
        f"{'MISS' if failures else 'SUCCESS'}: {calls} call(s), ${spent:.4f}; {counted}; "
        f"{len(passages)} card(s) with other credentials to read in {to_read}"
    )


def _card_sets(version: str) -> list[tuple[CardSet, Report]]:
    """Both sets at `version`, each with the last report of the version in use."""
    folder = harness.DEFAULT_FOLDER
    golden = CardSet("golden", ("--split", "all"), harness.DEFAULT_CASSETTES, version)
    second = CardSet(SECOND_SET, ("--set", SECOND_SET), folder / "cassettes", version)
    last = folder / "reports" / LAST_REPORT.name.replace("__all", f"__{SECOND_SET}")
    reports = [json.loads(path.expanduser().read_text(encoding="utf-8")) for path in (LAST_REPORT, last)]
    return list(zip((golden, second), reports, strict=True))


def main(
    argv: Sequence[str] | None = None,
    *,
    sets: Sequence[tuple[CardSet, Report]] | None = None,
    command: Sequence[str] = MODEL_COMMAND,
    measure: Measure | None = None,
    now: Callable[[], datetime] = lambda: datetime.now(UTC),
) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n", 1)[0])
    parser.add_argument("version", help="the new version of cite.choose")
    parser.add_argument("--max-cost", type=float, required=True, help="the cap on this run's spend, in USD")
    parser.add_argument("--to-read", type=Path, help="default: beside the eval's local detail")
    arguments = parser.parse_args(argv)
    version: str = arguments.version
    default = harness.DEFAULT_DETAIL / f"cite.choose-{version}-credentials-to-read.md"
    try:
        to_read = harness.outside_checkout(arguments.to_read or default, "the credentials to read")
        with tempfile.TemporaryDirectory() as folder:
            said = record(
                version,
                arguments.max_cost,
                to_read,
                sets=sets or _card_sets(version),
                command=command,
                measure=measure or _Harness(Path(folder), f"cite.choose-{version}"),
                now=now(),
                scratch=Path(folder),
            )
    except Stop as reason:
        print(f"STOP: {reason}")
        return STOPPED
    except Exception as error:
        print(f"STOP: {type(error).__name__}: {error}")
        return STOPPED
    print(said)
    return 0


if __name__ == "__main__":
    logging.disable(logging.WARNING)
    raise SystemExit(main())

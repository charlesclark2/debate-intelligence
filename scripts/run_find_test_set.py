#!/usr/bin/env python3
"""The one run of `find` over the test set's sentences, and the hand check of its closed pages (v1-e43-t02).
The coach runs it, once the PM has read its blocks; no session and no test runs it live.

    .venv/bin/python scripts/run_find_test_set.py run --dry-run
    .venv/bin/python scripts/run_find_test_set.py run --execute
    .venv/bin/python scripts/run_find_test_set.py hand-check
    .venv/bin/python scripts/run_find_test_set.py import-answers
    .venv/bin/python scripts/run_find_test_set.py write-page

`run` cuts today's ranking of each saved search as `find` cuts, one card wanted and the web's stop around it.
It searches nothing and reads no sentence again. `--dry-run` says what would run and what it costs, and asks
nobody anything. `hand-check` opens the page of closed articles in a Chrome Incognito window. `write-page`
writes `docs/data/find-stages.md` from the counts.

**`run` refuses** a Wednesday in Chicago (looked at again before each sentence), any `DEBATE_` variable, a
second copy of itself, a missing saved search or one that is not the committed baseline's, a `split.json` that
is not the last commit's, grades that are not imported, other prompts or models than the finished finds had,
and more than $3.00 for the whole run, earlier pastes counted.

**A stop leaves** every finished find, which is never paid for again. The one under way is cut again next
time. The cards, the links and each find's outcome are in `find-run/` in the private folder, by number. What
is printed is numbers and counts.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Final

REPO_ROOT: Final = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tests.evals.find_set.find_run import (  # noqa: E402
    LIKELY_USD_A_FIND,
    LIMITS_SAID,
    MOST_USD,
    RUN_FILE,
    RUN_FOLDER,
    FindRun,
    Outcome,
    ToFind,
    load_finds,
    load_outcomes,
    nothing_to_find,
    pins_of,
    tasks_in,
)
from tests.evals.find_set.find_run_page import PAGE_PATH, page_of, readings_of  # noqa: E402
from tests.evals.find_set.hand_check import HandCheck, class_counts, serve  # noqa: E402
from tests.evals.find_set.private_folder import SECOND_COPY, SET_FOLDER, PrivateFolder  # noqa: E402
from tests.evals.find_set.saved_search import load_searches  # noqa: E402
from tests.evals.find_set.stopping import Stop, run_without_private_words  # noqa: E402

from debate_cli.build_info import current_build_info  # noqa: E402
from debate_core.application.find_stages import ArticleStage  # noqa: E402
from debate_core.application.settings import ConfigurationError, Settings, load_settings  # noqa: E402
from debate_core.integrations.models.model_mode import MODEL_MODE_VARIABLE, ModelMode  # noqa: E402
from debate_core.integrations.models.usage import UsageLog  # noqa: E402

LEFT_BEHIND: Final = "Everything finished is kept. Paste the same block again to go on."


def _settings() -> Settings:
    try:
        return load_settings(environment="dev")
    except ConfigurationError as error:  # read from the settings files alone, so it can name what is wrong
        raise Stop(f"the dev settings did not load: {error}") from None


def _folders(arguments: argparse.Namespace) -> tuple[PrivateFolder, PrivateFolder]:
    whole = PrivateFolder(arguments.set)
    return whole, PrivateFolder(whole.path / RUN_FOLDER)


def run(arguments: argparse.Namespace) -> int:
    """Cuts every sentence that is not finished, or says what that would be."""
    whole, folder = _folders(arguments)
    settings = _settings()
    find_run = FindRun(folder, settings, max_usd=arguments.max_cost)
    with whole.only_one_command():
        tasks = tasks_in(REPO_ROOT)
        find_run.ready(tasks)
        finds = load_finds(whole, REPO_ROOT)
        if arguments.dry_run:
            return _say_what_would_run(find_run, finds, tasks, settings)
        os.environ[MODEL_MODE_VARIABLE] = ModelMode.LIVE.value
        find_run.execute(finds, commit=current_build_info().commit or "unknown", tasks=tasks)
        done = load_outcomes(folder)
        print(_with_nothing_to_find(done, nothing_to_find(whole)))
        print(f"the run has cost ${find_run.spent_usd():.2f} of ${arguments.max_cost:.2f}")
        if len(done) == len(finds):
            print(f"FINISHED: {len(done)} of {len(finds)} finds")
            return 0
        if find_run.out_of_money():
            print(f"STOPPED AT THE LIMIT: {len(done)} of {len(finds)} finds; don't paste again, tell the PM")
        else:
            print(f"NOT DONE: {len(done)} of {len(finds)} finds; paste the same block again")
        return 1


def _say_what_would_run(
    find_run: FindRun, finds: Sequence[ToFind], tasks: dict[str, bool], settings: Settings
) -> int:
    done = load_outcomes(find_run.folder)
    left = [find for find in finds if find.number not in done]
    print(f"to do: {len(left)} of {len(finds)} finds, in this order:")
    print(", ".join(f"{find.number} ({find.event}, {find.part})" for find in left) or "none")
    print(f"{LIMITS_SAID}; nothing is searched or read again")
    print("; ".join(f"{name}: {value}" for name, value in pins_of(settings).items()))
    print("; ".join(f"{task}: {'in' if there else 'not in'}" for task, there in tasks.items()))
    print(
        f"spent so far ${find_run.spent_usd():.2f}; the rest likely costs about "
        f"${len(left) * LIKELY_USD_A_FIND:.2f} (estimated); ${find_run.max_usd:.2f} at most in all"
    )
    print("DRY RUN: nobody was asked anything")
    return 0


def _with_nothing_to_find(done: dict[int, Outcome], empty: frozenset[int]) -> str:
    known = [
        outcome.line.articles.read.get(ArticleStage.CARD_VERIFIED)
        for number, outcome in done.items()
        if number in empty and outcome.line.articles != "not recorded"
    ]
    without = sum(cards is None or cards.whole + cards.short == 0 for cards in known)
    return f"sentences with nothing to find: {without} of {len(known)} finds ended with no verified card"


def _finished(folder: PrivateFolder) -> tuple[dict[int, Outcome], dict[str, Any]]:
    """The run's outcomes, once it is over: every find finished, or its money spent."""
    about, done = folder.read_json(RUN_FILE), load_outcomes(folder)
    if about is None or not done:
        raise Stop("the run has no finished find yet")
    return done, about


def _over(arguments: argparse.Namespace, whole: PrivateFolder, folder: PrivateFolder) -> dict[int, Outcome]:
    done, _ = _finished(folder)
    sentences = whole.read_json("sentences.json")["sentences"]
    if len(done) < len(sentences) and not FindRun(folder, _settings(), environ={}).out_of_money():
        raise Stop(f"the run is not done: {len(done)} of {len(sentences)} finds; paste its block again")
    return done


def _check(whole: PrivateFolder, folder: PrivateFolder, done: dict[int, Outcome]) -> HandCheck:
    secret = whole.read_bytes("random-value")
    if secret is None:
        raise Stop("the private folder has no random value")
    return HandCheck(folder, done, secret)


def open_incognito(address: str) -> None:
    """Open `address` in a Chrome Incognito window."""
    print(f"If no window opens, open an Incognito window in Chrome and go to {address}", flush=True)
    subprocess.run(
        ["open", "-na", "Google Chrome", "--args", "--incognito", address], check=False, capture_output=True
    )


def hand_check(arguments: argparse.Namespace) -> int:
    """Opens the page of closed articles in Chrome, and keeps each answer as it is given."""
    whole, folder = _folders(arguments)
    with whole.only_one_command():
        check = _check(whole, folder, _over(arguments, whole, folder))
        if check.pages:
            print(f"{len(check.given())} of {len(check.pages)} pages answered so far", flush=True)
            serve(check, open_incognito)
        given = len(check.given())
    print(f"ANSWERED: {given} of {len(check.pages)} pages")
    return 0


def import_answers(arguments: argparse.Namespace) -> int:
    """Takes the answers in and makes the second copy of the whole private folder."""
    whole, folder = _folders(arguments)
    with whole.only_one_command():
        counts = _check(whole, folder, _over(arguments, whole, folder)).take_in(datetime.now(UTC).isoformat())
        copied = whole.copy_to(PrivateFolder(arguments.copy))
    for name, its in counts.items():
        said = f"{its.get('yes', 0)} can be read, {its.get('no', 0)} can't, {its.get('gone', 0)} gone"
        print(f"{name}: {sum(its.values())} pages: {said}")
    print(f"the second copy was made: {copied} files")
    print("IMPORTED: the answers are kept")
    return 0


def write_page(arguments: argparse.Namespace) -> int:
    """Writes the committed page from the run's counts."""
    whole, folder = _folders(arguments)
    settings = _settings()
    with whole.only_one_command():
        done = _over(arguments, whole, folder)
        _, about = _finished(folder)
        check = class_counts(folder)
        if check is None:
            raise Stop("the hand check is not imported yet")
        numbers = [row["number"] for row in whole.read_json("sentences.json")["sentences"]]
        page = page_of(
            done,
            searches={saved.number: saved for saved in load_searches(whole, numbers)},
            readings=readings_of(whole, UsageLog.for_data_dir(settings.storage.data_dir)),
            about=about,
            check=check,
            nothing_to_find=nothing_to_find(whole),
            spent_usd=FindRun(folder, settings, environ={}).spent_usd(),
        )
    (REPO_ROOT / PAGE_PATH).write_text(page, encoding="utf-8")
    print(f"WRITTEN: {PAGE_PATH}, counts alone")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    commands = parser.add_subparsers(required=True)

    def command(name: str, does: Any) -> argparse.ArgumentParser:
        added = commands.add_parser(name, help=(does.__doc__ or "").splitlines()[0])
        added.set_defaults(does=does)
        added.add_argument("--set", type=Path, default=SET_FOLDER, help="the private folder")
        return added

    running = command("run", run)
    which = running.add_mutually_exclusive_group(required=True)
    which.add_argument("--dry-run", action="store_true", help="say what would run; ask nobody anything")
    which.add_argument("--execute", action="store_true", help="run it")
    running.add_argument("--max-cost", type=float, default=MOST_USD, help="the most the whole run may cost")
    command("hand-check", hand_check)
    command("import-answers", import_answers).add_argument("--copy", type=Path, default=SECOND_COPY)
    command("write-page", write_page)
    arguments = parser.parse_args(argv)
    return run_without_private_words(lambda: arguments.does(arguments), left_behind=LEFT_BEHIND)


if __name__ == "__main__":
    sys.exit(main())

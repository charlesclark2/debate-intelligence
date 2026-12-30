#!/usr/bin/env python3
"""Records the find test set's searches: reads each sentence and searches it as `find` does, and stops there
(v1-e43-t01). The operator runs it, once the PM has read its block; no session and no test runs it live.

    .venv/bin/python scripts/record_find_searches.py --check
    .venv/bin/python scripts/record_find_searches.py --max-cost 0.25

`--check` asks nobody anything: it names the sources each topic will ask, what is saved and what the set has
cost. Without it, every sentence that is not saved yet is recorded, so a second paste carries on from a stop.
The calls still missing in the sentences an earlier paste saved are then asked again, with no model call,
until the grading page is built. The line above the last says how many are missing for each source.

**It refuses** a Wednesday in Chicago, any `DEBATE_` variable, a `split.json` that is not the last commit's,
a sentence whose digest is not the committed one, a source whose key is missing, a private folder inside a
git folder, a second copy of itself, and more than $0.25 for the whole set, earlier runs counted.

**A stop leaves** the sentences finished so far, each whole. The one under way is searched again next time;
its reading, once paid for, is kept. A saved sentence whose missing calls were being asked again is as it was,
or has the new answers. What it prints is numbers, sources and counts.
"""

from __future__ import annotations

import argparse
import os
import sys
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Final

REPO_ROOT: Final = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tests.evals.find_set.private_folder import SET_FOLDER, PrivateFolder  # noqa: E402
from tests.evals.find_set.recorder import MOST_USD, Recorder, refuse_to_start, spent_usd  # noqa: E402
from tests.evals.find_set.saved_search import calls_missing, load_searches, search_name  # noqa: E402
from tests.evals.find_set.split import check_digests, committed_split, read_sentences  # noqa: E402
from tests.evals.find_set.stopping import Stop, run_without_private_words  # noqa: E402

from debate_cli.build_info import current_build_info  # noqa: E402
from debate_core.application.settings import ConfigurationError, load_settings  # noqa: E402
from debate_core.integrations.models.model_mode import MODEL_MODE_VARIABLE, ModelMode  # noqa: E402
from debate_core.integrations.models.usage import UsageLog  # noqa: E402

LEFT_BEHIND: Final = "Every sentence reported saved is whole. Paste the same block again to do the rest."


def run(arguments: argparse.Namespace) -> int:
    refuse_to_start(datetime.now(UTC), os.environ)
    folder = PrivateFolder(arguments.set)
    content, secret = folder.read_bytes("sentences.json"), folder.read_bytes("random-value")
    if content is None or secret is None:
        raise Stop("the private folder has no sentences; run the block that takes them in first")
    sentences = read_sentences(content)
    split = committed_split(REPO_ROOT)
    if split is None:
        raise Stop("split.json is not committed; nothing is searched before it is")
    check_digests(sentences, secret, split)
    numbers = [one.number for one in sentences]
    if arguments.only and not set(arguments.only) <= set(numbers):
        raise Stop("--only names a sentence the set does not have")
    try:
        settings = load_settings(environment="dev")
    except ConfigurationError as error:  # read from the settings files alone, so it can name what is wrong
        raise Stop(f"the dev settings did not load: {error}") from None
    recorder = Recorder(folder, REPO_ROOT, settings, max_usd=arguments.max_cost)
    with folder.only_one_command():
        if arguments.check:
            for topic, sources in recorder.check_sources(sentences).items():
                print(f"{topic}: {', '.join(sources)}")
        else:
            os.environ[MODEL_MODE_VARIABLE] = ModelMode.LIVE.value
            chosen = [one for one in sentences if not arguments.only or one.number in arguments.only]
            recorder.record(chosen, commit=current_build_info().commit or "unknown")
        saved = [number for number in numbers if folder.read_bytes(search_name(number)) is not None]
        missing = calls_missing(load_searches(folder, saved))
        spent = spent_usd(folder, UsageLog.for_data_dir(settings.storage.data_dir))
    print(f"{len(saved)} of {len(numbers)} sentences saved; the set has cost ${spent:.4f} of ${MOST_USD:.2f}")
    print(missing)
    if arguments.check:
        print("CHECKED: nobody was asked anything")
        return 0
    if len(saved) < len(numbers):
        print("NOT DONE: paste the same block again")
        return 1
    print("RECORDED: every sentence is saved")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--set", type=Path, default=SET_FOLDER, help="the private folder")
    parser.add_argument("--only", type=int, nargs="+", metavar="N", help="only these sentences")
    parser.add_argument("--max-cost", type=float, default=MOST_USD, help="the most the whole set may cost")
    parser.add_argument("--check", action="store_true", help="name the sources; ask nobody anything")
    arguments = parser.parse_args(argv)
    return run_without_private_words(lambda: run(arguments), left_behind=LEFT_BEHIND)


if __name__ == "__main__":
    sys.exit(main())

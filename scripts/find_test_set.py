#!/usr/bin/env python3
"""The find test set's offline half: takes the sentences in, builds the grading page, takes the grades in,
scores today's ranking and looks for private words (v1-e43-t01). Nothing here uses a network or a model.

    .venv/bin/python scripts/find_test_set.py take-sentences
    .venv/bin/python scripts/find_test_set.py build-page
    .venv/bin/python scripts/find_test_set.py import-grades
    .venv/bin/python scripts/find_test_set.py score [--held-out] [--write]
    .venv/bin/python scripts/find_test_set.py check-private-words
    .venv/bin/python scripts/find_test_set.py try-out-page

The private folder is `~/.debate-intelligence/find-test-set/`. Every command prints numbers and counts alone,
and is safe to run again. `docs/data/find-test-set.md` says how the set works.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import secrets
import sys
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Final

REPO_ROOT: Final = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tests.evals.find_set.grades import READS_FILE, import_grades, latest_grades  # noqa: E402
from tests.evals.find_set.grading_page import made_up_pool, page_for  # noqa: E402
from tests.evals.find_set.pool import add_rows, make_pool, row_id  # noqa: E402
from tests.evals.find_set.private_folder import (  # noqa: E402
    SECOND_COPY,
    SET_FOLDER,
    TRY_OUT_FOLDER,
    PrivateFolder,
)
from tests.evals.find_set.private_words import PrivateWords, branch_texts  # noqa: E402
from tests.evals.find_set.saved_search import (  # noqa: E402
    Rankings,
    SavedSearch,
    Version,
    calls_missing,
    load_searches,
    ranking_config,
    replayed,
    search_name,
)
from tests.evals.find_set.score import (  # noqa: E402
    RECALL_WARNING,
    SentenceScore,
    report_lines,
    score_sentence,
    summed,
)
from tests.evals.find_set.split import (  # noqa: E402
    HELD_OUT,
    SPLIT_PATH,
    TUNING,
    Sentence,
    check_digests,
    committed_split,
    read_sentences,
    split_document,
)
from tests.evals.find_set.stopping import Stop, run_without_private_words  # noqa: E402

SENTENCES_FILE: Final = Path("~/Documents/debate/find-test-set/sentences.json")
DOWNLOADS: Final = Path("~/Downloads")
BASELINE_PATH: Final = "tests/evals/find_set/baseline.json"
SENTENCES, SECRET, POOL, PAGE = "sentences.json", "random-value", "pool.json", "grading-page.html"


def take_sentences(arguments: argparse.Namespace) -> int:
    """Copies the coach's sentences into the private folder and writes `split.json` for the commit."""
    try:
        content = arguments.sentences.expanduser().read_bytes()
    except OSError:
        raise Stop("the sentences file is not where it was said to be") from None
    sentences = read_sentences(content)
    folder = PrivateFolder(arguments.set)
    secret = folder.read_bytes(SECRET)
    if secret is None:
        if folder.names("searches/*.json"):
            raise Stop("searches are saved but the random value is gone; restore it from the second copy")
        secret = secrets.token_bytes(32)
    split = split_document(sentences, secret)
    text = json.dumps(split, indent=1) + "\n"
    if folder.names("searches/*.json"):
        committed = committed_split(REPO_ROOT)
        if committed != split:
            raise Stop("a search is saved already, and these are not the sentences it was made for")
    folder.write_bytes(SECRET, secret)
    folder.write_bytes(SENTENCES, content)
    (REPO_ROOT / SPLIT_PATH).write_text(text, encoding="utf-8")
    rows = split["sentences"]
    parts = {part: sum(row["part"] == part for row in rows) for part in (TUNING, HELD_OUT)}
    events = {event: sum(row["event"] == event for row in rows) for event in ("LD", "POLICY")}
    print(f"{len(rows)} sentences: {events['LD']} LD, {events['POLICY']} Policy")
    print(f"{parts[TUNING]} for tuning, {parts[HELD_OUT]} held out; the doubtful ones are the committed ones")
    print(f"TAKEN IN: {SPLIT_PATH} is written and waits for its commit")
    return 0


def _set(folder: PrivateFolder) -> tuple[tuple[Sentence, ...], bytes, dict[str, Any]]:
    """The private sentences and random value, held to the committed split."""
    content, secret = folder.read_bytes(SENTENCES), folder.read_bytes(SECRET)
    if content is None or secret is None:
        raise Stop("the private folder has no sentences; run take-sentences first")
    split = committed_split(REPO_ROOT)
    if split is None:
        raise Stop(f"{SPLIT_PATH} is not committed")
    sentences = read_sentences(content)
    check_digests(sentences, secret, split)
    return sentences, secret, split


def _searches(folder: PrivateFolder, sentences: Sequence[Sentence]) -> list[tuple[SavedSearch, Rankings]]:
    config, _ = ranking_config(REPO_ROOT)
    saved = load_searches(folder, [one.number for one in sentences])
    return [(one, replayed(one, config)) for one in saved]


def build_page(arguments: argparse.Namespace) -> int:
    """Pools the saved searches and writes the grading page; with `--add`, the page of a later sitting."""
    folder = PrivateFolder(arguments.set)
    with folder.only_one_command():
        sentences, secret, _ = _set(folder)
        searches = _searches(folder, sentences)
        print(calls_missing(saved for saved, _ in searches))
        pool = folder.read_json(POOL)
        if pool is None:
            pool = make_pool(searches, frozenset(one.number for one in sentences if one.doubtful), secret)
        if arguments.add is not None:
            try:
                wanted = [(row["number"], row["key"]) for row in json.loads(arguments.add.read_bytes())]
            except (OSError, ValueError, TypeError, KeyError):
                raise Stop("the file of added rows can't be read") from None
            pool = add_rows(
                pool, {saved.number: (saved, ranked) for saved, ranked in searches}, wanted, secret
            )
        kept = latest_grades(folder)
        page, html = page_for(pool, graded=kept.grades if kept else {}, typed=kept.card_types if kept else {})
        folder.write_json(POOL, pool)
        folder.write_json("pages.json", list(dict.fromkeys([*(folder.read_json("pages.json") or []), page])))
        folder.write_bytes(PAGE, html.encode("utf-8"))
    count = {
        group: sum(row["group"] == group for row in pool["rows"]) for group in ("one", "two", "rest", "added")
    }
    print(
        f"{count['one']} rows in round one, {count['two']} in round two ({pool['left_out']} cut from rank 20 "
        f"upwards), {count['rest']} waiting on the doubtful sentences, {count['added']} added later"
    )
    print(f"BUILT: {arguments.set / PAGE}")
    return 0


def _newest_download(downloads: Path) -> Path:
    found = sorted(downloads.expanduser().glob("find-grades-*.json"), key=lambda path: path.stat().st_mtime)
    if not found:
        raise Stop("no find-grades file is in the Downloads folder; press S on the grading page first")
    return found[-1]


def import_page(arguments: argparse.Namespace) -> int:
    """Takes in the newest saved grades, then makes the second copy of the whole private folder."""
    folder = PrivateFolder(arguments.set)
    with folder.only_one_command():
        pool = folder.read_json(POOL)
        if pool is None:
            raise Stop("no grading page has been built")
        source = arguments.grades or _newest_download(arguments.downloads)
        version, changed = import_grades(
            folder, source.read_bytes(), pool, reason=arguments.reason, at=datetime.now(UTC).isoformat()
        )
        copied = folder.copy_to(PrivateFolder(arguments.copy))
    counts = ", ".join(f"{count} of grade {grade}" for grade, count in version.counts.items())
    print(f"version {version.version}: {len(version.grades)} of {len(pool['rows'])} rows graded: {counts}")
    print(f"{changed} grades changed; card types for {len(version.card_types)} of {len(pool['order'])}")
    print(f"digest of the grades: {version.digest}")
    print(f"the second copy was made: {copied} files in {arguments.copy}, readable by this account alone")
    print("IMPORTED: the grades are kept")
    return 0


def _scored(folder: PrivateFolder, part: str) -> tuple[dict[str, Any], dict[Version, list[dict[str, Any]]]]:
    sentences, secret, split = _set(folder)
    kept = latest_grades(folder)
    if kept is None:
        raise Stop("no grades have been imported")
    parts = {row["number"]: row["part"] for row in split["sentences"]}
    pool = folder.read_json(POOL)
    whose = {row["id"]: row["number"] for row in pool["rows"]}
    config, weights = ranking_config(REPO_ROOT)
    searches = load_searches(folder, [one.number for one in sentences if parts[one.number] == part])
    figures: dict[Version, list[dict[str, Any]]] = {}
    for version in Version:
        scores: dict[int, SentenceScore | None] = {}
        for saved in searches:
            order = [row_id(secret, saved.number, key) for key in replayed(saved, config, version).today]
            mine = {row: grade for row, grade in kept.grades.items() if whose[row] == saved.number}
            scores[saved.number] = score_sentence(order, mine)
        figures[version] = summed(scores, {saved.number: saved.event for saved in searches})
    about = {
        "grades": {"version": kept.version, "digest": kept.digest, "count": list(kept.counts.values())},
        "ranking_sha256": weights,
        "searches": {
            str(one.number): hashlib.sha256(folder.read_bytes(search_name(one.number)) or b"").hexdigest()
            for one in sentences
        },
    }
    return about, figures


def score(arguments: argparse.Namespace) -> int:
    """Replays the saved searches and scores today's ranking on the tuning part, or, by name, the held-out."""
    folder = PrivateFolder(arguments.set)
    part = HELD_OUT if arguments.held_out else TUNING
    with folder.only_one_command():
        about, figures = _scored(folder, part)
        committed = REPO_ROOT / BASELINE_PATH
        baseline = json.loads(committed.read_text(encoding="utf-8")) if committed.exists() else {}
        if baseline and baseline["searches"] != about["searches"]:
            raise Stop("the saved searches are not the ones the committed baseline was made from")
        reads = folder.read_json(READS_FILE) or []
        folder.write_json(
            READS_FILE,
            [
                *reads,
                {"part": part, "digest": about["grades"]["digest"], "at": datetime.now(UTC).isoformat()},
            ],
        )
    if arguments.write:
        same = baseline if baseline.get("grades") == about["grades"] else {}
        scores = {**same.get("scores", {}), part: {str(version): rows for version, rows in figures.items()}}
        document = {"format": "find-set-baseline/1", **about, "scores": scores}
        committed.write_text(json.dumps(document, indent=1) + "\n", encoding="utf-8")
    print(f"grades version {about['grades']['version']}, digest {about['grades']['digest']}\n")
    for version, rows in figures.items():
        print("\n".join(report_lines(part, version, rows)))
    print(RECALL_WARNING)
    return 0


def check_private_words(arguments: argparse.Namespace) -> int:
    """Counts the set's private words in the branch's files, commits and commit messages."""
    folder = PrivateFolder(arguments.set)
    content = folder.read_bytes(SENTENCES)
    if content is None:
        raise Stop("the private folder has no sentences to look for")
    sentences = read_sentences(content)
    numbers = [one.number for one in sentences if folder.read_bytes(search_name(one.number)) is not None]
    words = PrivateWords([one.text for one in sentences], load_searches(folder, numbers))
    texts = branch_texts(REPO_ROOT, arguments.base)
    found = 0
    for name, text in texts:
        if count := words.found_in(text):
            found += count
            print(f"{name}: {count} private")
    print(f"looked for {len(words)} private runs of words and links in {len(texts)} commits and files")
    if found:
        raise Stop("private words are in the branch; it must not be pushed")
    print("CLEAN: 0 private words in the branch")
    return 0


def try_out_page(arguments: argparse.Namespace) -> int:
    """Writes the made-up page the coach tries first."""
    _, html = page_for(made_up_pool(), graded={}, typed={}, made_up=True)
    PrivateFolder(arguments.folder).write_bytes(PAGE, html.encode("utf-8"))
    print(f"BUILT: {arguments.folder / PAGE}, made-up rows alone")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    commands = parser.add_subparsers(required=True)

    def command(name: str, does: Any, *, in_set: bool = True) -> argparse.ArgumentParser:
        added = commands.add_parser(name, help=(does.__doc__ or "").splitlines()[0])
        added.set_defaults(does=does)
        if in_set:
            added.add_argument("--set", type=Path, default=SET_FOLDER, help="the private folder")
        return added

    taking = command("take-sentences", take_sentences)
    taking.add_argument("--from", dest="sentences", type=Path, default=SENTENCES_FILE)
    building = command("build-page", build_page)
    building.add_argument("--add", type=Path, help='rows to add, as [{"number", "key"}]')
    importing = command("import-grades", import_page)
    importing.add_argument("--from", dest="grades", type=Path, help="default: the newest in Downloads")
    importing.add_argument("--downloads", type=Path, default=DOWNLOADS)
    importing.add_argument("--copy", type=Path, default=SECOND_COPY)
    importing.add_argument("--reason", help="why grades changed after a score was read")
    scoring = command("score", score)
    scoring.add_argument("--held-out", action="store_true", help="read the held-out part")
    scoring.add_argument("--write", action="store_true", help=f"write {BASELINE_PATH} for the commit")
    checking = command("check-private-words", check_private_words)
    checking.add_argument("--base", default="origin/dev")
    trying = command("try-out-page", try_out_page, in_set=False)
    trying.add_argument("--folder", type=Path, default=TRY_OUT_FOLDER)
    arguments = parser.parse_args(argv)
    return run_without_private_words(lambda: arguments.does(arguments))


if __name__ == "__main__":
    sys.exit(main())

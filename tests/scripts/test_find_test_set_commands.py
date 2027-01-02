"""`scripts/find_test_set.py`'s commands over an invented set, in a git repository of their own (v1-e43-t01).

Every sentence, title, link, snippet, outlet and query of the invented set carries a marked word; none may be
in anything a command prints, whichever way it ends (condition C of the PM's ruling of 2026-12-29).
"""

from __future__ import annotations

import json
import logging
import shutil
import stat
import subprocess
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final

import pytest
from tests.evals.find_set.grades import latest_grades
from tests.evals.find_set.invented_set import MARKS, saved_search, sentences_file
from tests.evals.find_set.private_folder import PrivateFolder
from tests.evals.find_set.saved_search import search_name
from tests.evals.find_set.stopping import Stop, run_without_private_words

from debate_core.application.query_expansion import ARGUMENT_TAXONOMY_PATH, load_argument_taxonomy

REPO_ROOT: Final = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import find_test_set as script  # noqa: E402

AS_SOMEONE: Final = ("-c", "user.name=t", "-c", "user.email=t@example.test")


@dataclass
class World:
    repository: Path
    folder: Path
    copy: Path
    run: Callable[..., tuple[int, str]]

    def git(self, *arguments: str) -> None:
        subprocess.run(["git", "-C", str(self.repository), *arguments], check=True, capture_output=True)

    def commit(self, message: str) -> None:
        self.git("add", "-A")
        self.git(*AS_SOMEONE, "commit", "-qm", message)


@pytest.fixture
def world(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capfd: pytest.CaptureFixture[str]) -> World:
    repository, folder, copy = tmp_path / "repository", tmp_path / "set", tmp_path / "copy"
    (repository / "config").mkdir(parents=True)
    (repository / "tests/evals/find_set").mkdir(parents=True)
    shutil.copy(REPO_ROOT / "config/federated_ranking.yaml", repository / "config")
    (tmp_path / "sentences.json").write_bytes(sentences_file(15))
    monkeypatch.setattr(script, "REPO_ROOT", repository)

    def run(command: str, *options: str) -> tuple[int, str]:
        try:
            code = script.main([command, "--set", str(folder), *options])
        except SystemExit as refused:  # argparse's own way out
            code = int(refused.code or 0)
        printed = "".join(capfd.readouterr())
        assert not [mark for mark in MARKS if mark in printed.casefold()], f"{command} printed a private word"
        return code, printed

    made = World(repository, folder, copy, run)
    made.git("init", "-qb", "base")
    made.commit("The base")
    made.git("checkout", "-qb", "work")
    return made


def take(world: World) -> tuple[int, str]:
    return world.run("take-sentences", "--from", str(world.folder.parent / "sentences.json"))


def test_the_set_from_its_sentences_to_its_scores(world: World, tmp_path: Path) -> None:
    code, printed = take(world)
    assert (code, printed.splitlines()[-1]) == (
        0,
        "TAKEN IN: tests/evals/find_set/split.json is written and waits for its commit",
    )
    written = (world.repository / "tests/evals/find_set/split.json").read_bytes()
    code, printed = world.run("build-page")
    assert code == 2 and "is not committed" in printed
    world.commit("The split")
    assert take(world)[0] == 0
    assert (world.repository / "tests/evals/find_set/split.json").read_bytes() == written, "pasted twice"

    for number in range(1, 15):
        saved = world.folder / "searches" / f"{number:02d}.json"
        saved.parent.mkdir(exist_ok=True)
        saved.write_text(saved_search(number, still_missing=number == 14).model_dump_json())
    code, printed = world.run("build-page")
    assert code == 2 and "no search is saved for sentences 15" in printed
    (world.folder / "searches/15.json").write_text(saved_search(15).model_dump_json())
    code, printed = world.run("build-page")
    assert code == 0 and printed.splitlines()[-1].startswith("BUILT: ")
    assert printed.splitlines()[0] == "calls still missing: crossref 1 of 15, openalex 0 of 15"
    page = (world.folder / "grading-page.html").read_bytes()
    assert world.run("build-page")[0] == 0
    assert (world.folder / "grading-page.html").read_bytes() == page, "pasted twice"

    rows = json.loads((world.folder / "pool.json").read_text())["rows"]
    grades = {row["id"]: 3 if row["place"] == 1 else 0 for row in rows if row["group"] == "one"}
    file = tmp_path / "find-grades-1.json"
    pages = json.loads((world.folder / "pages.json").read_text())
    file.write_text(
        json.dumps(
            {"format": "find-grades/1", "page": pages[0], "grades": grades, "card_types": {"1": "link"}}
        )
    )
    taking = ("import-grades", "--downloads", str(tmp_path), "--copy", str(world.copy))
    code, printed = world.run(*taking)
    assert code == 0 and f"the second copy was made: 21 files in {world.copy}" in printed
    assert (world.copy / "grades/version-1.json").read_bytes() == (
        world.folder / "grades/version-1.json"
    ).read_bytes()
    assert {stat.S_IMODE(path.stat().st_mode) for path in (world.copy, *world.copy.rglob("*"))} == {
        0o700,
        0o600,
    }

    first = world.run("score")
    assert first == world.run("score"), "the same figures twice"
    assert first[0] == 0 and "| All | 9 | 0 | 1.000" in first[1]
    assert "tuning" in first[1] and "held-out" not in first[1]
    assert "No later task may compare recall without grading its new rows first." in first[1]
    assert world.run("score", "--held-out", "--write")[0] == 0
    baseline = json.loads((world.repository / "tests/evals/find_set/baseline.json").read_text())
    assert list(baseline["scores"]) == ["held-out"] and len(baseline["searches"]) == 15


def test_a_private_word_in_a_file_a_commit_or_a_commit_message_is_counted_and_never_printed(
    world: World,
) -> None:
    take(world)
    world.commit("The split")
    (world.folder / "searches").mkdir()
    (world.folder / "searches/01.json").write_text(saved_search(1).model_dump_json())
    looking = ("check-private-words", "--base", "base")
    assert world.run(*looking)[1].splitlines()[-1] == "CLEAN: 0 private words in the branch"

    world.git(*AS_SOMEONE, "commit", "-q", "--allow-empty", "-m", "Zqtitle openalex 1 7 on kettles")
    code, printed = world.run(*looking)
    assert code == 2 and printed.count(" private\n") == 1 and printed.startswith("commit ")

    (world.repository / "notes.md").write_text("See https://zqlink.example/openalex/1/3 for it.")
    world.commit("Add a note")
    (world.repository / "notes.md").unlink()
    world.commit("Take it out again")
    (world.repository / "new.md").write_text("ZQSENTENCE number 5 says\nthat kettles")
    code, printed = world.run(*looking)
    assert code == 2 and sum(line.startswith("commit ") for line in printed.splitlines()) == 3
    assert "file new.md: 1 private" in printed


def test_the_private_folder_is_never_inside_a_git_folder(world: World) -> None:
    inside = world.repository / "deep" / "set"
    code, printed = world.run(
        "take-sentences", "--from", str(world.folder.parent / "sentences.json"), "--set", str(inside)
    )
    assert code == 2 and "inside a git folder" in printed
    assert not inside.exists()


READINGS: Final = {
    1: ("flash-war", "link"),
    2: ("flash-war", "impact"),
    3: ("util", "framework-good"),
    11: ("politics-da", "link"),
    12: ("cap-k", "link"),
}
"""What the model read, for the invented sentences it read anything for. LD is offered no kritik."""
COACH: Final = {"1": "link", "2": "link", "3": "impact", "4": "impact", "11": "link", "12": "kritik"}
"""The coach's card types for the sentences that have one; the others are "None of these"."""


def read_as(world: World, number: int, argument: str | None, need: str | None) -> None:
    saved = saved_search(number)
    reading = saved.reading.model_copy(update={"argument": argument, "need": need})
    path = world.folder / search_name(number)
    path.parent.mkdir(exist_ok=True)
    path.write_text(saved.model_copy(update={"reading": reading}).model_dump_json())


@pytest.fixture
def typed(world: World) -> World:
    """Fifteen sentences, each searched and given a card type, with the split and the taxonomy committed."""
    shutil.copy(REPO_ROOT / "config/argument_taxonomy.yaml", world.repository / "config")
    take(world)
    world.commit("The split")
    for number in range(1, 16):
        read_as(world, number, *READINGS.get(number, (None, None)))
    types = {str(number): COACH.get(str(number), "none") for number in range(1, 16)}
    grades = {"grades": {}, "card_types": types, "reason": None}
    (world.folder / "grades").mkdir()
    (world.folder / "grades/version-1.json").write_text(json.dumps(grades))
    return world


def test_the_count_of_card_types_prints_counts_alone_and_writes_nothing(typed: World) -> None:
    before = {path: path.read_bytes() for path in typed.folder.rglob("*") if path.is_file()}

    code, printed = typed.run("count-card-types", "--read-at", "HEAD")

    kept = latest_grades(PrivateFolder(typed.folder))
    assert kept is not None
    lines = [
        "Card types, 15 sentences",
        f"Grades version 1, digest {kept.digest}",
        f"Taxonomy {load_argument_taxonomy(REPO_ROOT / ARGUMENT_TAXONOMY_PATH).taxonomy_version}",
        "",
        "          right  wrong  missing   of",
        "LD            7      1        2   10",
        "Policy        5      0        0    5",
        "All          12      1        2   15",
        "",
        "Told a type: 3 sentences, 1 of them wrong",
        "The first way needs 13 right: not passed",
        "The second way needs 9 told a type and at most 1 of them wrong: not passed",
        "NEITHER WAY PASSED",
        "Not right: the coach impact, the rule none (2); the coach link, the rule impact (1)",
    ]
    assert (code, printed.splitlines()) == (0, lines)
    assert {path: path.read_bytes() for path in typed.folder.rglob("*") if path.is_file()} == before

    grouped = typed.run("count-card-types", "--read-at", "HEAD", "--group", "1", "2", "3", "11", "12")
    asked = "The group, 5 sentences: told a type 3 (impact 1, link 2), told none 2"
    assert (grouped[0], grouped[1].splitlines()) == (0, [*lines[:-1], asked, lines[-1]])


def test_the_count_of_card_types_stops_and_says_how_many_sentences_and_never_which(typed: World) -> None:
    def stopped(*options: str) -> str:
        code, printed = typed.run("count-card-types", "--read-at", "HEAD", *options)
        assert code == 2
        return printed

    assert stopped("--group", "1", "977", "Zqsentence") == (
        "STOP: 2 entries of the group are not a sentence's number; nothing was counted\n"
    )
    for mistyped in (("--gruop", "977"), ("--group=977", "--wrong=978")):
        printed = stopped(*mistyped)
        assert "the command line can't be read" in printed and "97" not in printed

    read_as(typed, 7, "a-da-since-renamed", "link")
    assert stopped() == (
        "STOP: sentences read with an argument or need not in today's taxonomy: 1; nothing was counted\n"
    )

    unusable = (
        "STOP: sentences with no saved search that can be read: {}; with no card type from the coach: 1; "
        "nothing was counted\n"
    )
    grades = json.loads((typed.folder / "grades/version-1.json").read_text())
    del grades["card_types"]["9"]
    (typed.folder / "grades/version-1.json").write_text(json.dumps(grades))
    assert stopped() == unusable.format(0)
    (typed.folder / search_name(13)).unlink()
    (typed.folder / search_name(14)).write_text("{}")
    assert stopped() == unusable.format(2)

    with (typed.repository / "config/argument_taxonomy.yaml").open("a") as taxonomy:
        taxonomy.write("# changed\n")
    assert stopped() == (
        "STOP: the rule, the taxonomy or the count is not as it was at the commit given; "
        "nothing was counted\n"
    )


def test_an_error_nobody_expected_is_said_without_its_message(capfd: pytest.CaptureFixture[str]) -> None:
    """A log line, a warning and an exception's own text could each hold what a source answered."""

    def fails() -> Any:
        logging.getLogger("debate_core").warning("zqtitle")
        raise ValueError("zqsentence")

    def stops() -> Any:
        raise Stop("sentence 3 is missing")

    assert run_without_private_words(fails) == 2
    assert run_without_private_words(stops) == 2
    printed = capfd.readouterr().err
    assert "zq" not in printed
    assert "STOP: ValueError at test_find_test_set_commands.py:" in printed
    assert printed.endswith("STOP: sentence 3 is missing\n")
    assert logging.root.manager.disable == 0

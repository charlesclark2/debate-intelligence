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
from tests.evals.find_set.invented_set import MARKS, saved_search, sentences_file
from tests.evals.find_set.stopping import Stop, run_without_private_words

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
        code = script.main([command, "--set", str(folder), *options])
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
        saved.write_text(saved_search(number).model_dump_json())
    code, printed = world.run("build-page")
    assert code == 2 and "no search is saved for sentences 15" in printed
    (world.folder / "searches/15.json").write_text(saved_search(15).model_dump_json())
    code, printed = world.run("build-page")
    assert code == 0 and printed.splitlines()[-1].startswith("BUILT: ")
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


@pytest.mark.parametrize("damage", ["sentences", "search", "pool", "grades"])
def test_a_damaged_private_file_is_named_and_not_quoted(world: World, damage: str) -> None:
    take(world)
    world.commit("The split")
    (world.folder / "searches").mkdir()
    for number in range(1, 16):
        (world.folder / f"searches/{number:02d}.json").write_text(saved_search(number).model_dump_json())
    assert world.run("build-page")[0] == 0
    broken = {"zqsentence": MARKS}
    if damage == "sentences":
        (world.folder / "sentences.json").write_text(json.dumps(broken))
    elif damage == "search":
        document = json.loads((world.folder / "searches/03.json").read_text())
        document["created_at"] = "zqsentence"
        (world.folder / "searches/03.json").write_text(json.dumps(document))
    elif damage == "pool":
        (world.folder / "pool.json").write_text(json.dumps(broken))
    grades = world.folder.parent / "find-grades-1.json"
    grades.write_text(json.dumps(broken))
    if damage in ("sentences", "search", "pool"):
        assert world.run("build-page")[0] == 2
    assert world.run("import-grades", "--from", str(grades), "--copy", str(world.copy))[0] == 2


def test_the_private_folder_is_never_inside_a_git_folder(world: World) -> None:
    inside = world.repository / "deep" / "set"
    code, printed = world.run(
        "take-sentences", "--from", str(world.folder.parent / "sentences.json"), "--set", str(inside)
    )
    assert code == 2 and "inside a git folder" in printed
    assert not inside.exists()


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

"""The runbooks' search for leftover restored copies, run on a synthetic home folder (`v1-e40-t21`).

`docs/runbooks/annual-purge.md`'s step 1, `docs/runbooks/landscape-report-from-the-cloud-run.md`'s
last step and `docs/runbooks/caselist-cutover.md`'s hand publish to prod (its step 8, `v1-e40-t16`)
each end with the same search: every directory holding the marker `caselist restore-run-state` writes
(:data:`RESTORED_COPY_MARKER`), at any depth. Until `v1-e40-t23` a second list, "restored before the
marker", searched for `debate.sqlite3` three levels down, for copies older builds had restored; the
operator's passes printed it empty on 2026-10-31 and 2026-12-03, and it is gone. Each test takes the
commands out of the runbook as written and runs them in a shell over a tree under `tmp_path`, with
`HOME` pointed at it and `/tmp` replaced by a directory of its own, so a change to the runbook is what
is tested. What must hold:

* a copy holding the marker is listed at any depth, in the home folder and in `/tmp`;
* a directory holding `debate.sqlite3` and no marker is never listed, at any depth;
* the dev and prod data directories are never listed, even holding a marker; nor is anything under
  `~/Library` or the Trash;
* no runbook keeps the second list, and the purge still asks for any other directory holding
  `debate.sqlite3` to be reported.

Every name here is invented: no school, team code or real path.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from pathlib import Path
from typing import Final

import pytest

from debate_core.application.caselist.run_state_restore import RESTORED_COPY_MARKER

REPO_ROOT: Final = Path(__file__).resolve().parents[2]
PURGE_RUNBOOK: Final = REPO_ROOT / "docs" / "runbooks" / "annual-purge.md"
LANDSCAPE_RUNBOOK: Final = REPO_ROOT / "docs" / "runbooks" / "landscape-report-from-the-cloud-run.md"
CUTOVER_RUNBOOK: Final = REPO_ROOT / "docs" / "runbooks" / "caselist-cutover.md"
PURGE_SECTION: Final = "## Step 1 — No working copy left on this Mac\n"
LANDSCAPE_SECTION: Final = "## 5. Delete the copy\n"
CUTOVER_STEP: Final = "### 8. Delete the copy\n"
SEARCH_START: Final = 'find -H "$HOME" /tmp '
SHELLS: Final = [shell for shell in ("bash", "zsh") if shutil.which(shell)]
"""The operator pastes into zsh; CI's runner may have only bash. Each that is here runs the search."""


def section_block(runbook: Path, heading: str) -> str:
    """The one `bash` block in the runbook's section under `heading`."""
    section = runbook.read_text(encoding="utf-8").split(heading, 1)[1].split("\n## ", 1)[0]
    [block] = re.findall(r"^```bash\n(.*?)^```$", section, re.DOTALL | re.MULTILINE)
    return block


def step_block(runbook: Path, heading: str) -> str:
    """The one `bash` block under a `###` step, up to the next heading of any depth."""
    step = re.split(r"\n#{2,3} ", runbook.read_text(encoding="utf-8").split(heading, 1)[1], maxsplit=1)[0]
    [block] = re.findall(r"^```bash\n(.*?)^```$", step, re.DOTALL | re.MULTILINE)
    return block


def search_lines(block: str) -> list[str]:
    return [line for line in block.splitlines() if line.startswith(SEARCH_START)]


def the_purge_search() -> list[str]:
    return search_lines(section_block(PURGE_RUNBOOK, PURGE_SECTION))


def the_landscape_search() -> list[str]:
    return search_lines(section_block(LANDSCAPE_RUNBOOK, LANDSCAPE_SECTION))


def the_prod_publish_search() -> list[str]:
    """The cutover runbook's hand publish to prod, whose last step deletes its copy (`v1-e40-t16`)."""
    return search_lines(step_block(CUTOVER_RUNBOOK, CUTOVER_STEP))


RUNBOOK_SEARCHES: Final = {
    "the annual purge's step 1": the_purge_search,
    "the landscape runbook's last step": the_landscape_search,
    "the cutover runbook's prod publish, step 8": the_prod_publish_search,
}


def plant(directory: Path, *names: str) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    for name in names:
        (directory / name).write_text(
            "{}\n" if name == RESTORED_COPY_MARKER else "a database\n", encoding="utf-8"
        )
    return directory


class Tree:
    """A home folder and a `/tmp` with one of each kind of directory the search must tell apart."""

    def __init__(self, root: Path, *, planted: bool = True) -> None:
        self.home = plant(root / "home")
        self.tmp = plant(root / "tmp")
        if planted:
            self.plant()

    def plant(self) -> None:
        both = (RESTORED_COPY_MARKER, "debate.sqlite3")
        self.dev = plant(self.home / ".debate-research" / "dev", *both)
        self.prod = plant(self.home / ".debate-research" / "prod", *both)
        self.landscape_copy = plant(self.home / ".debate-research" / "landscape-copy-samplecl26", *both)
        self.deep_copy = plant(self.home / "one" / "two" / "three" / "four" / "copy-five-down", *both)
        self.stopped_copy = plant(self.home / "work" / "a" / "b" / "c" / "stopped-copy", RESTORED_COPY_MARKER)
        self.tmp_copy = plant(self.tmp / "one" / "two" / "three" / "four" / "copy-in-tmp", *both)
        self.plain_two_down = plant(self.home / ".debate-research" / "plain-two-down", "debate.sqlite3")
        self.plain_shallow = plant(self.tmp / "plain-shallow", "debate.sqlite3")
        self.plain_deep = plant(
            self.home / "one" / "two" / "three" / "four" / "plain-five-down", "debate.sqlite3"
        )
        self.in_library = plant(self.home / "Library" / "Caches" / "copy-in-library", *both)
        self.in_trash = plant(self.home / ".Trash" / "copy-in-the-trash", *both)
        # A directory named as the marker is not one.
        plant(self.home / "named-like-the-marker" / RESTORED_COPY_MARKER)

    def run(self, shell: str, lines: list[str]) -> list[str]:
        """The list the search prints, checked against the count after it."""
        assert len(lines) == 1, "one search, by the marker: no second list"
        script = "\n".join(lines) + "\n"
        assert script.count('"$HOME" /tmp ') == 1, "the search names the home folder and /tmp"
        script = script.replace('"$HOME" /tmp ', '"$HOME" "$SEARCHED_TMP" ')
        ran = subprocess.run(
            [shell, "-c", script],
            env={"PATH": os.environ["PATH"], "HOME": str(self.home), "SEARCHED_TMP": str(self.tmp)},
            capture_output=True,
            text=True,
            check=False,
        )
        assert ran.returncode == 0, ran.stderr
        *copies, count = ran.stdout.splitlines()
        assert count == f"restored copies: {len(copies)}"
        return copies


@pytest.fixture(params=SHELLS)
def shell(request: pytest.FixtureRequest) -> str:
    return request.param


@pytest.mark.parametrize("runbook", list(RUNBOOK_SEARCHES))
def test_a_marked_copy_is_found_at_any_depth_and_a_plain_database_directory_is_not(
    tmp_path: Path, shell: str, runbook: str
) -> None:
    tree = Tree(tmp_path)

    copies = tree.run(shell, RUNBOOK_SEARCHES[runbook]())

    assert sorted(copies) == sorted(
        str(path) for path in (tree.landscape_copy, tree.deep_copy, tree.stopped_copy, tree.tmp_copy)
    )
    plain = {str(path) for path in (tree.plain_two_down, tree.plain_shallow, tree.plain_deep)}
    assert plain.isdisjoint(copies), "a directory with no marker is no restored copy, at any depth"


@pytest.mark.parametrize("runbook", list(RUNBOOK_SEARCHES))
def test_the_data_directories_library_and_trash_are_never_listed(
    tmp_path: Path, shell: str, runbook: str
) -> None:
    tree = Tree(tmp_path)

    copies = tree.run(shell, RUNBOOK_SEARCHES[runbook]())

    never = {str(path) for path in (tree.dev, tree.prod, tree.in_library, tree.in_trash)}
    assert never.isdisjoint(copies)


@pytest.mark.parametrize("runbook", list(RUNBOOK_SEARCHES))
def test_an_empty_home_folder_lists_nothing(tmp_path: Path, shell: str, runbook: str) -> None:
    """The success line the runbooks ask for: `restored copies: 0`."""
    assert Tree(tmp_path, planted=False).run(shell, RUNBOOK_SEARCHES[runbook]()) == []


def test_both_runbooks_search_with_the_same_commands_and_the_purge_block_is_only_the_search() -> None:
    assert the_landscape_search() == the_purge_search()
    assert the_prod_publish_search() == the_purge_search()
    assert (
        search_lines(section_block(PURGE_RUNBOOK, PURGE_SECTION))
        == section_block(PURGE_RUNBOOK, PURGE_SECTION).splitlines()
    ), "the purge's step 1 block is the search and nothing else, so all of it is tested"


def test_the_runbooks_name_the_marker_the_restore_writes() -> None:
    for line in the_purge_search():
        assert RESTORED_COPY_MARKER in line


@pytest.mark.parametrize("runbook", [PURGE_RUNBOOK, LANDSCAPE_RUNBOOK, CUTOVER_RUNBOOK], ids=lambda p: p.name)
def test_no_runbook_keeps_the_list_of_copies_restored_before_the_marker(runbook: Path) -> None:
    """`v1-e40-t23`: the three-level `debate.sqlite3` search and its label are gone, prose included."""
    text = runbook.read_text(encoding="utf-8")

    assert "restored before the marker" not in text
    assert "-name debate.sqlite3" not in text


def test_the_purge_still_asks_for_any_other_directory_holding_a_database_to_be_reported() -> None:
    """A stray store, such as a scratch one a `DEBATE_STORAGE__DATA_DIR` override left, is still the PM's."""
    step = " ".join(
        PURGE_RUNBOOK.read_text(encoding="utf-8").split(PURGE_SECTION, 1)[1].split("\n## ", 1)[0].split()
    )

    assert "`debate.sqlite3`" in step
    assert "tell the PM its last path part only" in step

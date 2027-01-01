"""The promotion runbook's first step: no promotion takes a new `cite.choose` to main unread (v1-e42-t10).

The `prompt-promotion` check passes this pin by name alone, so the block is what says STOP. It runs here as it
is pasted, over a repository whose branches hold the committed pins and runbook, with a made-up version of
`cite.choose` in place of the one pinned, if any.
"""

from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path
from typing import Final

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
RUNBOOK = "docs/runbooks/dev-to-main-promotion.md"
PINS = "config/promoted.yaml"
PIN: Final = re.compile(r"^      cite\.choose: \S+\n", re.MULTILINE)
VERSION: Final = "9.9.9"
SHELL: Final = shutil.which("zsh") or "bash"
"""The operator's shell is zsh, which reads some of what bash does another way."""
IDENTITY = ["-c", "user.name=x", "-c", "user.email=x@example.com", "-c", "commit.gpgsign=false"]


def git(where: Path, *words: str) -> None:
    subprocess.run(["git", *IDENTITY, *words], cwd=where, check=True, capture_output=True)


def said(tmp_path: Path, *, on_main: bool, result: str, fetches: bool = True) -> str:
    """What the block prints when `main` has dev's pin or none, and the sample's row ends with `result`."""
    runbook = (REPO_ROOT / RUNBOOK).read_text(encoding="utf-8")
    recorded = f"{runbook}\n| {VERSION} | 2027-01-04 | 10 | 6 | 10 | {result} |\n"
    without = PIN.sub("", (REPO_ROOT / PINS).read_text(encoding="utf-8"))
    another = "      search.claim: "
    assert without.count(another) == 1
    pins = without.replace(another, f"      cite.choose: {VERSION}\n{another}")
    origin, checkout = tmp_path / "origin", tmp_path / "checkout"
    for branch, held in (("main", pins if on_main else without), ("dev", pins)):
        if branch == "main":
            origin.mkdir()
            git(origin, "init", "-q", "-b", "main")
        else:
            git(origin, "switch", "-q", "-c", "dev")
        for name, text in ((PINS, held), (RUNBOOK, recorded)):
            (origin / name).parent.mkdir(parents=True, exist_ok=True)
            (origin / name).write_text(text, encoding="utf-8")
        git(origin, "add", ".")
        git(origin, "commit", "-q", "--allow-empty", "-m", branch)
    git(tmp_path, "clone", "-q", str(origin), str(checkout))
    if not fetches:
        git(checkout, "remote", "set-url", "origin", str(tmp_path / "gone"))
    [block] = [
        block for block in re.findall(r"^```bash\n(.*?)^```$", runbook, re.M | re.S) if "_sample() (" in block
    ]
    done = subprocess.run([SHELL, "-c", block], cwd=checkout, capture_output=True, text=True, timeout=30)
    assert (done.returncode == 0) is done.stdout.startswith("OK:"), done.stderr
    return done.stdout


@pytest.mark.parametrize(
    ("on_main", "result", "starts"),
    [
        (False, "Not read yet", "STOP: this promotion takes cite.choose"),
        (False, "Failed", "STOP: this promotion takes cite.choose"),
        (False, "Passed", "OK: the coach's sample of cite.choose"),
        (True, "Not read yet", "OK: main already pins cite.choose"),
    ],
)
def test_a_new_pin_stops_a_promotion_until_its_sample_is_recorded_as_passed(
    tmp_path: Path, on_main: bool, result: str, starts: str
) -> None:
    assert said(tmp_path, on_main=on_main, result=result).startswith(starts)


def test_branches_that_cannot_be_fetched_stop_a_promotion(tmp_path: Path) -> None:
    """Yesterday's copy of dev could say OK for a pin it doesn't hold yet."""
    assert said(tmp_path, on_main=False, result="Passed", fetches=False).startswith("STOP: main and dev")

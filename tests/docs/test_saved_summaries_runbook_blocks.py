"""The runbooks' blocks that delete what a model said of positions and cards, run on made-up answers
(`v1-e32-t70`, `v1-e32-t76`).

After a removal, and when a season leaves the window, no summary or card's role may be left in a saved file,
in a cassette or in a coach's page. Each block is taken out of its runbook as written and run in the shell.
The cassette blocks run the real command: `uv run` is stood in for by this checkout's own `debate-research`.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from collections.abc import Mapping
from pathlib import Path
from typing import Final

import pytest

from debate_core.application.cassette_filing import filed_under
from debate_core.application.errors import OutputProblem
from debate_core.application.structured_output import repair_prompt
from debate_core.domain.landscape_summaries import PositionSummaryAnswer
from debate_core.domain.model_contracts import ModelPrompt, ModelRequest, TaskClass
from debate_core.integrations.models.prompt_registry import RenderedPrompt
from debate_core.integrations.models.record_replay import CassetteDirectory

REPO_ROOT: Final = Path(__file__).resolve().parents[2]
RUNBOOKS: Final = REPO_ROOT / "docs" / "runbooks"
REMOVED, KEPT, AGED_OUT, BACKFILE = "samplecl26", "sampleld26", "samplecl24", "samplecl25"
SUMMARY: Final = "Teams say the change closes town libraries"
BOTH_SHELLS = pytest.mark.parametrize("shell", ["bash", "zsh"])


def block(runbook: str, holding: str) -> str:
    text = (RUNBOOKS / runbook).read_text("utf-8")
    blocks = re.findall(r"^```bash\n(.*?)^```$", text, re.DOTALL | re.MULTILINE)
    [found] = [one for one in blocks if holding in one]
    return found


def run(shell: str, script: str, home: Path, stubs: Path) -> str:
    program = shutil.which(shell)
    if program is None:
        pytest.skip(f"{shell} is not installed here; the operator's Mac has it, and the bash case ran")
    done = subprocess.run(
        [program, *(["-f"] if shell == "zsh" else []), "-c", script],
        capture_output=True,
        text=True,
        check=False,
        cwd=REPO_ROOT,
        env={"HOME": str(home), "PATH": f"{stubs}:/usr/bin:/bin"},
        timeout=60,
    )
    assert SUMMARY not in done.stdout + done.stderr
    return done.stdout + done.stderr


@pytest.fixture
def stubs(tmp_path: Path) -> Path:
    made = tmp_path / "stubs"
    made.mkdir()
    command = shutil.which("debate-research") or f"{Path(sys.executable).parent}/debate-research"
    (made / "uv").write_text(f'#!/bin/sh\nshift 2\nexec "{command}" "$@"\n')
    (made / "uv").chmod(0o755)
    return made


def plant(landscape: Path, *caselists: str) -> None:
    """Each caselist's two saved files, a leftover beside each, the cassettes of an answer and its retry, and
    both tests' pages."""
    directory = CassetteDirectory(landscape / "model-cassettes")
    answer = {"output": {"sentences": [{"text": SUMMARY, "supports": ["i2"]}]}, "model_id": "recorded"}
    for caselist in caselists:
        for saved in (landscape / "position_summaries", landscape / "card_roles"):
            saved.mkdir(parents=True, exist_ok=True)
            (saved / f"{caselist}.jsonl").write_text(SUMMARY, "utf-8")
            (saved / f"{caselist}.jsonl.incoming").write_text(SUMMARY, "utf-8")
        asked = ModelPrompt(
            prompt_id="landscape.position_summary", prompt_version="1.0.0", variables={"inputs": caselist}
        )
        retried = repair_prompt(
            asked, RenderedPrompt(user=caselist), PositionSummaryAnswer, [OutputProblem((), "marks", "no")]
        )
        classified = ModelPrompt(
            prompt_id="landscape.classify_position", prompt_version="1.3.1", variables={"items": caselist}
        )
        with filed_under(caselist):
            for prompt in (asked, retried):
                request = ModelRequest.build(TaskClass.COMPLEX_REASONING, prompt, PositionSummaryAnswer)
                directory.write_structured(request, answer)
            request = ModelRequest.build(TaskClass.HIGH_VOLUME, classified, PositionSummaryAnswer)
            directory.write_structured(request, {"output": {"position": "x"}, "model_id": "recorded"})
    for test in (landscape / "position_summary_test", landscape / "card_role_test"):
        test.mkdir()
        (test / "page.html").write_text(SUMMARY, "utf-8")


def holding_a_summary(landscape: Path) -> Mapping[str, int]:
    """How many files hold a summary, by the caselist they are of."""
    counts: dict[str, int] = {}
    for path in landscape.rglob("*"):
        if path.is_file() and SUMMARY in (text := path.read_text("utf-8")):
            named = json.loads(text)["caselists"] if path.suffix == ".json" else [path.name.split(".")[0]]
            for caselist in named:
                counts[caselist] = counts.get(caselist, 0) + 1
    return counts


def test_after_a_removals_blocks_no_summary_of_the_caselist_is_left(tmp_path: Path, stubs: Path) -> None:
    landscape = tmp_path / ".debate-research" / "dev" / "landscape"
    plant(landscape, REMOVED, KEPT)
    everything = {REMOVED: 6, KEPT: 6, "page": 2}
    assert holding_a_summary(landscape) == everything

    runbook = "caselist-removal.md"
    listing = block(runbook, "--for-removal\nfi").replace("hspolicy26", REMOVED)
    listed = run("bash", listing, tmp_path, stubs)
    code = re.search(r"--confirm ([0-9a-f]{12})", listed)
    assert code is not None, listed
    assert holding_a_summary(landscape) == everything
    deleting = block(runbook, "CASSETTES_CODE=\n").replace("CASSETTES_CODE=\n", f"CASSETTES_CODE={code[1]}\n")
    run("bash", f"CASELIST={REMOVED}\nREMOVAL_ENV=dev\n{deleting}", tmp_path, stubs)
    saved = block(runbook, "position_summaries/").replace("hspolicy26", REMOVED)
    # In the operator's own shell, where there is one.
    shell = "zsh" if shutil.which("zsh") else "bash"
    assert run(shell, saved, tmp_path, stubs).count("\ndeleted: ") == 5

    assert holding_a_summary(landscape) == {KEPT: 6}
    assert run(shell, saved, tmp_path, stubs).count("nothing to delete: ") == 6
    # With no caselist named, nothing of another is reached.
    assert "STOP" in run(shell, saved.replace(REMOVED, ""), tmp_path, stubs)
    assert holding_a_summary(landscape) == {KEPT: 6}


@BOTH_SHELLS
def test_the_purge_deletes_the_summaries_of_every_season_out_of_the_window_and_of_backfiles(
    shell: str, tmp_path: Path, stubs: Path
) -> None:
    data_dir, views = tmp_path / "data", tmp_path / "views"
    landscape = data_dir / "landscape"
    plant(landscape, KEPT, AGED_OUT, BACKFILE)
    # A backfile's report made this week, with a date in the window, keeps no summary either.
    for caselist, day in ((KEPT, "2027-10-05"), (AGED_OUT, "2025-04-01"), (BACKFILE, "2027-10-05")):
        (data_dir / "reports" / "landscape" / caselist / day).mkdir(parents=True)
    views.mkdir()
    listed = [{"Key": f"reports/landscape/{AGED_OUT}/2025-04-08/report.md", "VersionId": "a"}]
    (views / "versions.json").write_text(json.dumps({"Versions": listed}))
    settings = {"storage.data_dir": str(data_dir), "caselist.backfile_caselists": [BACKFILE]}
    (tmp_path / "settings.json").write_text(json.dumps({"data": {"settings": settings}}))
    window = (
        f'purge_guard() {{ true; }}\nPURGE="{tmp_path}"\nVIEWS="{views}"\nWINDOW_START=2027-08-01\n'
        + block("annual-purge.md", "<<'SUMMARIES'")
    )
    before = holding_a_summary(landscape)

    counted = run(shell, window, tmp_path, stubs)
    # Every leftover goes, the kept caselist's too.
    assert "would delete 10 saved file(s), and kept 2" in counted
    assert "would delete 4 cassette(s), and kept 2" in counted
    assert holding_a_summary(landscape) == before

    run(shell, window.replace("MODE=count", "MODE=delete"), tmp_path, stubs)
    assert holding_a_summary(landscape) == {KEPT: 4}
    # The other stages' cassettes stay for a purged season.
    assert len(list((landscape / "model-cassettes" / "landscape.classify_position").glob("*.json"))) == 3
    assert "the coach's tests: none" in run(shell, window, tmp_path, stubs)

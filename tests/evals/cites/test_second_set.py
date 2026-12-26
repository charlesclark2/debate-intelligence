"""The second cite set, read from its folder outside the checkout, over invented cases (v1-e09-t41)."""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path
from typing import Any

import pytest
from tests.evals.cites.invented_pages import (
    LD_PAGE,
    PF_PAGE,
    REPO_ROOT,
    build_invented_world,
)

if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))

import run_cite_eval as harness  # noqa: E402

from debate_core.integrations.models.model_mode import ModelMode  # noqa: E402
from debate_core.integrations.models.record_replay import RecordReplayModelRouter  # noqa: E402
from debate_core.testing.fakes.model_router import ScriptedModelRouter  # noqa: E402


@pytest.fixture
def folder(tmp_path: Path) -> Path:
    """The set's folder with two cases, one of them not confirmed."""
    world = build_invented_world(tmp_path / "world", (LD_PAGE, PF_PAGE))
    folder = tmp_path / "set"
    folder.mkdir()
    cases = [
        json.loads((world.fixtures / page.case_id / "case.json").read_text(encoding="utf-8"))
        | {"segments": [], "underline": [], "highlight": []}
        for page in (LD_PAGE, PF_PAGE)
    ]
    document = {"format": "card-span-golden-cases/1", "cases": cases}
    (folder / "cases.json").write_text(json.dumps(document), encoding="utf-8")
    gold = json.loads(world.gold_file.read_text(encoding="utf-8"))
    gold["cases"]["pf-901"]["confirmed"] = False
    (folder / "cite_gold.json").write_text(json.dumps(gold), encoding="utf-8")
    shutil.copytree(world.snapshots, folder / "snapshots")
    return folder


def run_set(folder: Path, *extra: str) -> int:
    where = ["--set-folder", str(folder), "--author-pages", str(folder / "author-pages")]
    return harness.main(["--set", "arxiv-and-reports", *where, "--arm", "today", *extra])


def test_a_run_keeps_its_report_in_the_folder_and_says_the_score_is_provisional(
    folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run_set(folder) == 0
    report = json.loads((folder / "reports" / "today__arxiv-and-reports.json").read_text(encoding="utf-8"))
    assert report["run"]["set"] == "arxiv-and-reports"
    assert report["run"]["gold_unconfirmed"] == 1
    assert report["summary"]["cards"] == 2
    assert (folder / "detail" / "today__arxiv-and-reports.json").is_file()
    assert "PROVISIONAL: the coach has not confirmed 1 of the 2 gold cites" in capsys.readouterr().out


def test_a_machine_without_the_set_is_told_what_is_missing(
    folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (folder / "cite_gold.json").unlink()
    assert run_set(folder) == 2
    err = capsys.readouterr().err
    assert "is not on this machine" in err
    assert "has no cite_gold.json" in err
    assert not (folder / "reports").exists()


def test_reports_of_different_sets_are_never_compared(
    folder: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run_set(folder) == 0
    second = folder / "reports" / "today__arxiv-and-reports.json"
    report = json.loads(second.read_text(encoding="utf-8"))
    del report["run"]["set"]
    golden = tmp_path / "golden.json"
    golden.write_text(json.dumps(report), encoding="utf-8")
    assert harness.main(["--compare", str(golden), str(second)]) == 2
    assert "different sets, golden and arxiv-and-reports" in capsys.readouterr().err


def test_another_gold_can_score_the_set_and_the_two_reports_are_never_compared(
    folder: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """How a change to the gold is told from a change to the code."""
    gold = json.loads((folder / "cite_gold.json").read_text(encoding="utf-8"))
    gold["cases"]["ld-901"]["quals_keys"] = [["choir director"]]
    before = tmp_path / "gold-before.json"
    before.write_text(json.dumps(gold), encoding="utf-8")

    assert run_set(folder) == 0
    assert run_set(folder, "--arm", "before", "--gold-file", str(before)) == 0
    now, then = (folder / "reports" / f"{arm}__arxiv-and-reports.json" for arm in ("today", "before"))
    quals = [json.loads(p.read_text(encoding="utf-8"))["cards"][0]["scores"]["quals"] for p in (now, then)]

    assert quals == [1.0, 0.0]
    assert harness.main(["--compare", str(then), str(now)]) == 2
    assert "scored on different golds" in capsys.readouterr().err


def test_filling_replays_what_is_recorded_and_records_only_what_is_missing(
    folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    asked: list[ScriptedModelRouter] = []

    def recording(arguments: Any, registry: Any, cassettes: Path) -> RecordReplayModelRouter:
        asked.append(ScriptedModelRouter([{}, {}]))
        return RecordReplayModelRouter(asked[-1], mode=ModelMode.RECORD, cassette_dir=cassettes, environ={})

    monkeypatch.setattr(harness, "_recording_router", recording)
    fill = ("--choose", "1.0.0", "--model-mode", "fill", "--max-cost", "1")
    assert run_set(folder, *fill) == 0
    recorded = sorted((folder / "cassettes" / "cite.choose").glob("*.json"))
    assert len(recorded) == 2
    recorded[0].unlink()
    assert run_set(folder, *fill) == 0
    assert [len(router.calls) for router in asked] == [2, 1]

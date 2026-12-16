"""`scripts/run_cite_eval.py` end to end over the invented world, offline (v1-e09-t20).

What CI runs instead of the golden cite eval, which needs the operator's snapshots. The figures are the
ones `test_cite_report.py` works out by hand.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
from tests.evals.cites.hand_reports import baseline, candidate
from tests.evals.cites.invented_pages import REPO_ROOT, InventedWorld, build_invented_world

if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))

import run_cite_eval as harness  # noqa: E402

ALL_CITE_SCORE = (1 + 2 / 3 + 11 / 12 + 1 + 0.5) / 5


@pytest.fixture
def world(tmp_path: Path) -> InventedWorld:
    return build_invented_world(tmp_path)


def test_the_committed_reports_go_beside_the_other_baselines() -> None:
    assert harness.DEFAULT_REPORTS == REPO_ROOT / "tests" / "evals" / "baselines" / "cites"
    assert Path("~/.debate-research/dev/crossref") == harness.DEFAULT_CROSSREF


def test_a_run_writes_its_report_and_its_local_detail(
    world: InventedWorld, capsys: pytest.CaptureFixture[str]
) -> None:
    assert harness.main(world.cli_arguments("--arm", "baseline", "--split", "all")) == 0
    report = json.loads((world.reports / "baseline__all.json").read_text(encoding="utf-8"))
    assert report["run"]["arm"] == "baseline"
    assert report["run"]["split"] == "all"
    assert report["summary"]["cite_score"] == pytest.approx(ALL_CITE_SCORE)
    detail = json.loads((world.detail / "baseline__all.json").read_text(encoding="utf-8"))
    assert [row["cite"]["title"] for row in detail["cards"]] == [
        "Orchard Subsidies Lift Valley Jobs",
        "Harbor Dredging Costs",
        "Seawall Funding Gaps",
    ]
    out = capsys.readouterr().out
    assert f"cite score {ALL_CITE_SCORE:.3f}" in out
    assert "on 3 cards" in out


def test_the_dev_split_is_the_default(world: InventedWorld) -> None:
    assert harness.main(world.cli_arguments("--arm", "baseline")) == 0
    report = json.loads((world.reports / "baseline__dev.json").read_text(encoding="utf-8"))
    assert [row["case_ids"] for row in report["cards"]] == [["ld-901"], ["pf-901"]]


def test_a_detail_folder_inside_the_checkout_is_refused_before_anything_is_written(
    world: InventedWorld, capsys: pytest.CaptureFixture[str]
) -> None:
    inside = REPO_ROOT / "tests" / "evals" / "cites" / "detail-that-must-not-exist"
    arguments = [*world.cli_arguments("--arm", "baseline"), "--detail", str(inside)]
    assert harness.main(arguments) == 2
    assert not inside.exists()
    assert not world.reports.exists()
    assert "inside a checkout" in capsys.readouterr().err


def test_a_gold_file_that_misses_a_case_is_refused_naming_it(
    world: InventedWorld, capsys: pytest.CaptureFixture[str]
) -> None:
    document = json.loads(world.gold_file.read_text(encoding="utf-8"))
    del document["cases"]["pf-901"]
    world.gold_file.write_text(json.dumps(document), encoding="utf-8")
    assert harness.main(world.cli_arguments("--arm", "baseline")) == 2
    assert "missing pf-901" in capsys.readouterr().err
    assert not world.reports.exists()


def test_a_missing_snapshot_is_refused_naming_its_case(
    world: InventedWorld, capsys: pytest.CaptureFixture[str]
) -> None:
    (world.snapshots / "ld-901" / "raw").unlink()
    assert harness.main(world.cli_arguments("--arm", "baseline")) == 2
    assert "ld-901" in capsys.readouterr().err


def test_compare_prints_each_field_and_exits_0_when_the_rule_passes(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    first, second = tmp_path / "baseline.json", tmp_path / "candidate.json"
    first.write_text(json.dumps(baseline()), encoding="utf-8")
    second.write_text(json.dumps(candidate()), encoding="utf-8")
    assert harness.main(["--compare", str(first), str(second)]) == 0
    out = capsys.readouterr().out
    for name in ("cite_score", "author", "date", "title", "publication", "quals"):
        assert name in out
    assert "ac2's rule passes" in out


def test_compare_exits_1_and_names_each_failure_when_the_rule_fails(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    first = tmp_path / "baseline.json"
    first.write_text(json.dumps(baseline()), encoding="utf-8")
    assert harness.main(["--compare", str(first), str(first)]) == 1
    out = capsys.readouterr().out
    assert "ac2's rule fails" in out
    assert "(a)" in out
    assert "(d)" in out

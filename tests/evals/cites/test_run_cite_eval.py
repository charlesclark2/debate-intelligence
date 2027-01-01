"""`scripts/run_cite_eval.py` end to end over the invented world, offline (v1-e09-t20).

What CI runs instead of the golden cite eval, which needs the operator's snapshots. The figures are the
ones `test_cite_report.py` works out by hand.
"""

from __future__ import annotations

import json
import sys
from dataclasses import replace
from pathlib import Path
from typing import Any, Final

import pytest
from tests.evals.cites.hand_reports import baseline, candidate
from tests.evals.cites.invented_pages import (
    FETCHED_AT,
    LD_PAGE,
    PF_PAGE,
    REPO_ROOT,
    InventedWorld,
    build_invented_world,
)

if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))

import run_cite_eval as harness  # noqa: E402

from debate_core.application.ports.cite_pages import CitePage  # noqa: E402
from debate_core.application.ports.model_router import ModelRouter  # noqa: E402
from debate_core.integrations.cite_pages import FileCitePages  # noqa: E402
from debate_core.integrations.models.model_mode import ModelMode  # noqa: E402
from debate_core.integrations.models.record_replay import RecordReplayModelRouter  # noqa: E402
from debate_core.testing.fakes.model_router import ScriptedModelRouter  # noqa: E402

ALL_CITE_SCORE = (1 + 1 + 11 / 12 + 1 + 0.5) / 5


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


# ------------------------------------------------------------------------------------------------
# The model step: --choose, recorded by the operator, replayed here (v1-e09-t20)
# ------------------------------------------------------------------------------------------------

BAD_ANSWER: Final[dict[str, Any]] = {"author_candidate": 9}
"""No invented card offers nine author candidates: refused, repaired with the same, refused again."""


def scripted_recording(monkeypatch: pytest.MonkeyPatch, *answers: Any) -> ScriptedModelRouter:
    """The script's recording router, with a scripted model standing in for Bedrock."""
    scripted = ScriptedModelRouter(answers)

    def recording(arguments: Any, registry: Any, cassettes: Path) -> ModelRouter:
        return RecordReplayModelRouter(scripted, mode=ModelMode.RECORD, cassette_dir=cassettes, environ={})

    monkeypatch.setattr(harness, "_recording_router", recording)
    return scripted


def choose(world: InventedWorld, cassettes: Path, *extra: str) -> list[str]:
    return world.cli_arguments(
        "--arm",
        "cite.choose-1.0.0",
        "--split",
        "all",
        "--choose",
        "1.0.0",
        "--cassettes",
        str(cassettes),
        *extra,
    )


def report_of(world: InventedWorld) -> dict[str, Any]:
    document: dict[str, Any] = json.loads(
        (world.reports / "cite.choose-1.0.0__all.json").read_text(encoding="utf-8")
    )
    return document


def test_a_recorded_choice_replays_to_the_same_report(
    world: InventedWorld, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cassettes = tmp_path / "cassettes"
    scripted = scripted_recording(monkeypatch, {}, {}, {})

    assert harness.main(choose(world, cassettes, "--model-mode", "record", "--max-cost", "1")) == 0
    recorded = report_of(world)
    assert len(scripted.calls) == 3
    assert [call.prompt.prompt_id for call in scripted.calls] == ["cite.choose"] * 3
    assert len(list((cassettes / "cite.choose").glob("*.json"))) == 3

    assert harness.main(choose(world, cassettes)) == 0
    replayed = report_of(world)

    # Every answer agrees with the harvested cite, so the scores are the deterministic arm's.
    assert replayed["summary"] == recorded["summary"]
    assert replayed["summary"]["cite_score"] == pytest.approx(ALL_CITE_SCORE)
    assert recorded["run"]["choose"] == {
        "prompt_id": "cite.choose",
        "version": "1.0.0",
        "status": "draft",
        "model_mode": "record",
        "answered_by": ["fake-model"],
        "fell_open": {},
        "chosen_fields": {},
    }
    assert replayed["run"]["choose"]["model_mode"] == "replay"
    assert replayed["run"]["choose"]["answered_by"] == ["fake-model"]


def test_an_answer_refused_twice_is_scored_as_the_harvested_cite_and_counted(
    world: InventedWorld, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    scripted_recording(monkeypatch, BAD_ANSWER, BAD_ANSWER, {}, {})

    arguments = choose(world, tmp_path / "cassettes", "--model-mode", "record", "--max-cost", "1")
    assert harness.main(arguments) == 0

    report = report_of(world)
    assert report["summary"]["cite_score"] == pytest.approx(ALL_CITE_SCORE)
    assert report["run"]["choose"]["fell_open"] == {"INVALID_MODEL_OUTPUT": 1}


def test_a_field_the_model_changes_is_counted_and_never_verified(
    world: InventedWorld, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """ld-901's region 1 is its author bio, which the harvested cite takes whole as the quals; the
    answer paraphrases it, so the quals come from the model and score as before."""
    quals = {"author": 1, "quals": "agriculture reporter for the Valley Courier", "regions": [1]}
    scripted_recording(monkeypatch, {"quals": [quals]}, {}, {})

    arguments = choose(world, tmp_path / "cassettes", "--model-mode", "record", "--max-cost", "1")
    assert harness.main(arguments) == 0

    report = report_of(world)
    assert report["run"]["choose"]["fell_open"] == {}
    assert report["run"]["choose"]["chosen_fields"] == {"author_credentials": 1}
    first = report["cards"][0]
    assert first["case_ids"] == ["ld-901"]
    assert first["fields"]["quals"] == {"source": "model", "verified": False}
    assert report["summary"]["cite_score"] == pytest.approx(ALL_CITE_SCORE)
    assert sum(report["summary"]["integrity"].values()) == 0


def test_an_authors_saved_page_is_read_named_and_checked_and_a_missing_one_is_counted(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The article links its author's page, which nobody saved at first."""
    hers = "https://courier.example/by/dana"
    without_bio, bio, _ = LD_PAGE.html.partition('<div class="author-bio">')
    assert bio
    page = replace(LD_PAGE, html=f'{without_bio}<a href="{hers}">Dana Whitfield</a></body></html>')
    world = build_invented_world(tmp_path, (page,), {"ld-901": "dev"})
    quals = {"author": 1, "quals": "agriculture reporter", "regions": [1]}
    record = choose(world, tmp_path / "cassettes", "--model-mode", "record", "--max-cost", "1")

    scripted_recording(monkeypatch, {})
    assert harness.main(record) == 0
    assert report_of(world)["run"]["pages_not_saved"] == 1
    assert hers not in json.dumps(report_of(world))
    detail = json.loads((world.detail / "cite.choose-1.0.0__all.json").read_text(encoding="utf-8"))
    assert detail["pages_not_saved"] == [hers]

    body = b"<html><p>Dana Whitfield is an agriculture reporter.</p></html>"
    FileCitePages(tmp_path / "author-pages").keep(CitePage(hers, "text/html", FETCHED_AT, body, hers))
    scripted_recording(monkeypatch, {"quals": [quals]})
    assert harness.main(record) == 0
    report = report_of(world)
    assert (report["run"]["pages_not_saved"], report["summary"]["integrity"]["quals_unstated"]) == (0, 0)
    assert report["cards"][0]["scores"]["quals"] == 1.0


def test_a_replay_with_a_call_nobody_recorded_stops_before_writing_a_report(
    world: InventedWorld, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    cassettes = tmp_path / "cassettes"
    cassettes.mkdir()

    assert harness.main(choose(world, cassettes)) == 2

    err = capsys.readouterr().err
    assert "MISSING_FIXTURE_ERROR" in err
    assert "fell open" in err
    assert not world.reports.exists()


def test_a_replay_with_no_cassettes_says_to_record_them(
    world: InventedWorld, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert harness.main(choose(world, tmp_path / "never-recorded")) == 2
    assert "record them first" in capsys.readouterr().err
    assert not world.reports.exists()


def test_cassettes_inside_the_checkout_are_refused(
    world: InventedWorld, capsys: pytest.CaptureFixture[str]
) -> None:
    inside = REPO_ROOT / "tests" / "evals" / "cites" / "cassettes-that-must-not-exist"
    assert harness.main(choose(world, inside, "--model-mode", "record", "--max-cost", "1")) == 2
    assert not inside.exists()
    assert "inside a checkout" in capsys.readouterr().err


def test_a_version_no_prompt_file_registers_is_refused(
    world: InventedWorld, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    arguments = world.cli_arguments(
        "--arm", "x", "--choose", "9.9.9", "--cassettes", str(tmp_path / "cassettes")
    )
    assert harness.main(arguments) == 2
    assert "cite.choose@9.9.9" in capsys.readouterr().err


@pytest.mark.parametrize(
    "extra",
    [
        pytest.param(["--model-mode", "record"], id="a recording with no --max-cost"),
        pytest.param(["--max-cost", "1"], id="--max-cost with no --choose"),
        pytest.param(["--model-mode", "replay"], id="--model-mode with no --choose"),
        pytest.param(["--cassettes", "/tmp/somewhere"], id="--cassettes with no --choose"),
    ],
)
def test_options_that_need_another_are_refused(world: InventedWorld, extra: list[str]) -> None:
    arguments = world.cli_arguments("--arm", "x", *extra)
    if extra == ["--model-mode", "record"]:
        arguments += ["--choose", "1.0.0"]
    with pytest.raises(SystemExit) as refused:
        harness.main(arguments)
    assert refused.value.code == 2


def test_the_default_cassettes_are_outside_every_checkout() -> None:
    assert Path("~/.debate-intelligence/t20-cite-choose") == harness.DEFAULT_CASSETTES


# ------------------------------------------------------------------------------------------------
# A student's web cut: the credentials alone, from the article alone (v1-e42-t10)
# ------------------------------------------------------------------------------------------------


def test_a_web_run_takes_the_credentials_alone_and_counts_a_card_nobody_recorded(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """The first article links its author's page and a request with that page's words was recorded. A web cut
    asks without them, so nobody recorded its answer. The second run, with linked pages on, is that card's
    alone, and it takes the credentials and not the author."""
    hers = "https://courier.example/by/dana"
    without_bio, _, _ = LD_PAGE.html.partition('<div class="author-bio">')
    other_date = '<head><meta property="article:published_time" content="2025-03-01T09:00:00-05:00">'
    html = without_bio.replace("<head>", other_date) + f'<a href="{hers}">Dana Whitfield</a></body></html>'
    page = replace(LD_PAGE, html=html)
    world = build_invented_world(tmp_path, (page, PF_PAGE), {"ld-901": "dev", "pf-901": "held-out"})
    body = b"<html><p>Dana Whitfield is an agriculture reporter.</p></html>"
    FileCitePages(tmp_path / "author-pages").keep(CitePage(hers, "text/html", FETCHED_AT, body, hers))
    quals = {"author": 1, "quals": "agriculture reporter", "regions": [1]}
    scripted = scripted_recording(monkeypatch, {"date_candidate": 2, "quals": [quals]}, {})
    cassettes = tmp_path / "cassettes"
    record = choose(world, cassettes, "--model-mode", "record", "--max-cost", "1")
    assert harness.main(record) == 0
    asked = len(scripted.calls)
    assert report_of(world)["run"]["choose"]["chosen_fields"] == {"author_credentials": 1, "published_at": 1}
    capsys.readouterr()

    assert harness.main(choose(world, cassettes, "--web")) == 0

    web = report_of(world)
    assert web["run"]["choose"]["no_recorded_answer"] == 1
    assert web["run"]["web"] == "the article alone"
    assert web["run"]["pages_not_saved"] == 0
    assert (web["summary"]["cards"], web["summary"]["quals_present"]) == (2, 0)
    said = capsys.readouterr().out
    assert "1 card(s) have no recorded answer" in said
    assert "ld-901" not in said and "ld-901" not in json.dumps(web["run"])

    detail = tmp_path / "web.json"
    (world.detail / "cite.choose-1.0.0__all.json").rename(detail)
    assert harness.main(choose(world, cassettes, "--web-with-linked-pages", str(detail))) == 0

    linked = report_of(world)
    assert (linked["summary"]["cards"], linked["summary"]["quals_present"]) == (1, 1)
    assert linked["run"]["choose"]["no_recorded_answer"] == 0
    assert linked["run"]["choose"]["chosen_fields"] == {"author_credentials": 1}
    assert len(scripted.calls) == asked, "nothing is recorded by either run"


@pytest.mark.parametrize("way", ["--web", "--web-with-linked-pages=web.json"])
def test_a_web_run_records_nothing(world: InventedWorld, tmp_path: Path, way: str) -> None:
    with pytest.raises(SystemExit) as refused:
        harness.main(choose(world, tmp_path, way, "--model-mode", "fill", "--max-cost", "1"))
    assert refused.value.code == 2

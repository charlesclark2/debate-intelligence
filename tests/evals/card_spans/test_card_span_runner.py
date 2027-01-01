"""The harness end to end over the invented corpus, offline: `run_card_span_eval.py` in replay (v1-e09-t03).

The invented world (`invented_corpus.py`) is four cases in the real corpus's layout, under `tmp_path`,
with cassettes recorded from hand-written answers through the production `CardSelector`. Each card is
cut by the platform's own `CardService`, as `cut` cuts one, and scored. The counts each card should
score are worked out by hand below from the invented paragraphs; a count is scored characters, never
spaces or newlines.

What CI runs instead of the golden evaluation, which needs the operator's snapshots and cassettes (the
PM's ruling of 2026-12-02, item 2).
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path
from typing import Any, Final

import pytest
import yaml
from tests.evals.card_spans.invented_corpus import (
    BASELINE_VERSIONS,
    CARDS,
    HAIKU_4_5,
    LD_CARD,
    LD_INSIDE_WORDS_CARD,
    LD_PARTIAL_WORDS_CARD,
    LD_PARTWAY_CARD,
    LD_REPROMPTED_CARD,
    PF_CARD,
    PINNED_VERSIONS,
    REPO_ROOT,
    InventedWorld,
    as_priced_when_recorded,
    build_invented_world,
    dollars_of,
    record_versions,
)
from tests.evals.card_spans.metrics import snapshots

from debate_core.application import card_selection

if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))

import run_card_span_eval as harness  # noqa: E402

LOCKED: Final = {
    prompt: {version: entry["body_sha256"] for version, entry in versions.items()}
    for prompt, versions in json.loads(
        (REPO_ROOT / "prompts" / "prompts.lock.json").read_text(encoding="utf-8")
    )["prompts"].items()
}
"""Each released prompt version's body digest, as `prompts/prompts.lock.json` pins it."""
PINNED: Final = f"card.select-{PINNED_VERSIONS[0]}+card.markup-{PINNED_VERSIONS[1]}"
"""The card prompt versions `cut` runs, which the invented world is recorded at unless a test names others."""
STEM: Final = f"{PINNED}__anthropic.claude-sonnet-4-6"
"""Dev routes card selection to Sonnet 4.6 (v1-e09-t08), and the invented world answers as it does."""
HAIKU_STEM: Final = f"{PINNED}__anthropic.claude-haiku-4-5-20251001-v1-0"
BASELINE_OPTIONS: Final = ("--select-version", BASELINE_VERSIONS[0], "--markup-version", BASELINE_VERSIONS[1])
"""The options that cut with the versions the committed baselines were recorded at, no longer pinned."""
BASELINE_STEM: Final = "card.select-1.0.0+card.markup-1.0.0__anthropic.claude-sonnet-4-6"

#: Paragraph 2 of the LD page, 63 scored characters, selected whole by coach and model alike.
#: Underlined by both: "added twelve hundred seasonal jobs", 5+6+7+8+4 = 30. The coach highlights
#: "twelve hundred" (13) and "seasonal jobs" (12): one read stretch of 25, joined across a space,
#: and covered by the model's underlining. The model highlights "seasonal jobs" (12).
LD_COUNTS: Final = {
    "selection_both": 63,
    "selection_model": 63,
    "selection_coach": 63,
    "underline_both": 30,
    "underline_model": 30,
    "underline_coach": 30,
    "underline_coach_in_selection": 30,
    "highlight_both": 12,
    "highlight_model": 12,
    "highlight_coach": 25,
    "read_stretches": 1,
    "read_stretches_covered": 1,
    "need_alignment_direct": True,
    "refused": False,
}

#: The coach takes paragraph 2 (64); the model paragraphs 2 and 3 (64 + 53 = 117). The coach
#: underlines "the channel narrows and cargo vessels must wait offshore" (48); the model "cargo
#: vessels must wait offshore." (28, and its stop, which a numbered word holds) and "approved a new
#: dredging budget" (26). No coach highlight.
PF_COUNTS: Final = {
    "selection_both": 64,
    "selection_model": 117,
    "selection_coach": 64,
    "underline_both": 28,
    "underline_model": 55,
    "underline_coach": 48,
    "underline_coach_in_selection": 48,
    "highlight_both": 0,
    "highlight_model": 13,
    "highlight_coach": 0,
    "read_stretches": 0,
    "read_stretches_covered": 0,
    "need_alignment_direct": False,
    "refused": False,
}

#: The coach takes paragraph 2 (6+6+8+3+9+10+3+9+5+4+8 = 71); the model paragraph 1 (53), a miss.
#: Coach underline 50; model "installed storage banks" (21). Two read stretches, "batteries
#: discharged" and "peaks fell" (19 + 9), with "and wholesale" unhighlighted between them.
POLICY_COUNTS: Final = {
    "selection_both": 0,
    "selection_model": 53,
    "selection_coach": 71,
    "underline_both": 0,
    "underline_model": 21,
    "underline_coach": 50,
    "underline_coach_in_selection": 0,
    "highlight_both": 0,
    "highlight_model": 12,
    "highlight_coach": 28,
    "read_stretches": 2,
    "read_stretches_covered": 0,
    "need_alignment_direct": False,
    "refused": False,
}


@pytest.fixture
def world(tmp_path: Path) -> InventedWorld:
    return build_invented_world(tmp_path)


def _report(world: InventedWorld, stem: str = STEM) -> dict[str, Any]:
    return json.loads((world.reports / f"{stem}.json").read_text(encoding="utf-8"))


def _rows(report: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {row["case_ids"][0]: row for row in report["cards"]}


# --------------------------------------------------------------------------------------------
# Scoring, through the platform's own cut
# --------------------------------------------------------------------------------------------


def test_every_invented_card_is_counted_as_worked_out_by_hand(world: InventedWorld) -> None:
    assert harness.main(world.cli_arguments("--split", "all")) == 0
    rows = _rows(_report(world))
    assert rows["ld-901"]["counts"] == LD_COUNTS
    assert rows["pf-901"]["counts"] == PF_COUNTS
    assert rows["policy-901"]["counts"] == POLICY_COUNTS
    assert rows["ld-901"]["scores"]["selection_f1"] == 1.0
    assert rows["pf-901"]["scores"]["selection_precision"] == pytest.approx(64 / 117)
    assert [rows[case]["need_alignment"] for case in ("ld-901", "pf-901", "policy-901")] == [
        "direct",
        "partial",
        "partial",
    ]


def test_the_duplicate_pair_is_cut_once_and_counted_as_one_card(world: InventedWorld) -> None:
    assert harness.main(world.cli_arguments("--split", "all")) == 0
    report = _report(world)
    assert [row["case_ids"] for row in report["cards"]] == [
        ["ld-901"],
        ["pf-901"],
        ["policy-901", "policy-902"],
    ]
    assert report["aggregates"]["all"]["overall"]["n"] == 3
    assert report["aggregates"]["held-out"]["overall"]["n"] == 1
    assert (report["totals"]["cards"], report["totals"]["cases"], report["totals"]["calls"]) == (3, 4, 6)


def test_the_default_run_is_the_dev_split_and_asks_nothing_about_a_held_out_card(
    world: InventedWorld,
) -> None:
    assert harness.main(world.cli_arguments()) == 0
    report = _report(world, f"{STEM}__dev")
    assert [row["case_ids"] for row in report["cards"]] == [["ld-901"], ["pf-901"]]
    assert report["totals"]["calls"] == 4
    assert set(report["aggregates"]) == {"all", "dev"}
    assert report["run"]["split"] == "dev"


def test_the_report_records_versions_route_and_split_and_has_markdown_beside_it(world: InventedWorld) -> None:
    assert harness.main(world.cli_arguments("--split", "all")) == 0
    report = _report(world)
    assert [(prompt["prompt_id"], prompt["version"]) for prompt in report["prompts"]] == [
        ("card.select", "1.1.0"),
        ("card.markup", "2.0.0"),
        ("model.repair", "1.0.0"),
    ]
    assert [prompt["body_sha256"] for prompt in report["prompts"]] == [
        LOCKED["card.select"]["1.1.0"],
        LOCKED["card.markup"]["2.0.0"],
        LOCKED["model.repair"]["1.0.0"],
    ]
    assert report["route"]["model_id"] == "anthropic.claude-sonnet-4-6"
    assert report["route"]["max_tokens"] == 16384
    assert report["route"]["temperature"] is None
    assert report["run"]["mode"] == "replay"
    assert report["run"]["route_name"] == "complex_reasoning"
    assert (world.reports / f"{STEM}.md").read_text(encoding="utf-8").startswith("# Card span evaluation")


def test_the_report_holds_no_invented_page_text(world: InventedWorld) -> None:
    assert harness.main(world.cli_arguments("--split", "all")) == 0
    for suffix in (".json", ".md"):
        written = (world.reports / f"{STEM}{suffix}").read_text(encoding="utf-8")
        assert written
        for word in ("seasonal", "offshore", "substations", "countryside", "sediment", "reserves"):
            assert word not in written
        for card in CARDS:
            assert card.need not in written


def test_a_refused_selection_scores_zero_is_counted_and_does_not_fail_the_run(tmp_path: Path) -> None:
    refusing = PF_CARD.__class__(**{**PF_CARD.__dict__, "refuse_selection": True})
    world = build_invented_world(tmp_path, (LD_CARD, refusing), {"ld-901": "dev", "pf-901": "dev"})
    assert harness.main(world.cli_arguments()) == 0
    report = _report(world, f"{STEM}__dev")
    row = _rows(report)["pf-901"]
    assert row["refused"] == ["MODEL_OUTPUT_INVALID"]
    assert set(row["scores"].values()) <= {0.0, None}
    assert report["aggregates"]["all"]["overall"]["refused"] == 1
    assert row["calls"] == 2 and row["repairs"] == 1


# --------------------------------------------------------------------------------------------
# ac3: unsupported evidence text fails the run
# --------------------------------------------------------------------------------------------


def _one_character_changed(group: Any, card: Any) -> Any:
    if group.case_ids != ("ld-901",):
        return card
    text = card.evidence_text
    return card.model_copy(update={"evidence_text": ("X" if text[0] != "X" else "Y") + text[1:]})


def test_one_changed_evidence_character_reports_unsupported_text_and_exits_non_zero(
    world: InventedWorld,
) -> None:
    assert harness.main(world.cli_arguments("--split", "all"), card_seam=_one_character_changed) == 1
    report = _report(world)
    assert report["unsupported_text_rate"] == pytest.approx(1 / 3)
    assert report["unsupported_text_rate"] > 0
    assert "EVIDENCE_NOT_SNAPSHOT_TEXT" in _rows(report)["ld-901"]["unsupported"]
    assert _rows(report)["pf-901"]["unsupported"] == []


# --------------------------------------------------------------------------------------------
# Stops before scoring: exit 2 and no report
# --------------------------------------------------------------------------------------------


@pytest.mark.parametrize("option", ["--cassettes", "--snapshots"])
def test_a_local_folder_inside_this_checkout_is_refused(
    world: InventedWorld, option: str, capsys: pytest.CaptureFixture[str]
) -> None:
    arguments = world.cli_arguments("--split", "all")
    arguments[arguments.index(option) + 1] = str(REPO_ROOT / "tests" / "fixtures" / "golden_cards")
    assert harness.main(arguments) == 2
    assert "inside a checkout" in capsys.readouterr().err
    assert not world.reports.exists()


@pytest.mark.parametrize(
    ("option", "folder"), [("--cassettes", "cassettes"), ("--snapshots", "snapshots"), ("--detail", "detail")]
)
def test_a_folder_that_would_work_is_refused_when_it_lies_inside_a_checkout(
    world: InventedWorld,
    option: str,
    folder: str,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """The world's own folder, which runs cleanly, is made a checkout: only the refusal can stop the run."""
    checkout = getattr(world, folder).resolve()
    monkeypatch.setattr(snapshots, "_checkouts", lambda repository: [repository.resolve(), checkout])
    assert harness.main(world.cli_arguments("--split", "all")) == 2
    assert f"the {folder.removesuffix('s')} folder {checkout} is inside a checkout" in capsys.readouterr().err
    assert not world.reports.exists()
    assert not world.detail.exists()


def test_a_missing_snapshot_stops_the_run(world: InventedWorld) -> None:
    shutil.rmtree(world.snapshots / "pf-901")
    assert harness.main(world.cli_arguments()) == 2
    assert not world.reports.exists()


def test_a_snapshot_whose_digest_differs_stops_the_run(world: InventedWorld) -> None:
    raw = world.snapshots / "ld-901" / "raw"
    raw.write_bytes(raw.read_bytes() + b" ")
    assert harness.main(world.cli_arguments()) == 2
    assert not world.reports.exists()


def test_an_unrecorded_call_stops_the_run(world: InventedWorld) -> None:
    shutil.rmtree(world.cassettes / "complex_reasoning" / "card.markup")
    assert harness.main(world.cli_arguments()) == 2
    assert not world.reports.exists()


def test_a_corpus_case_with_no_split_stops_the_run(world: InventedWorld) -> None:
    document = json.loads(world.split_file.read_text(encoding="utf-8"))
    del document["cases"]["pf-901"]
    world.split_file.write_text(json.dumps(document), encoding="utf-8")
    assert harness.main(world.cli_arguments()) == 2
    assert not world.reports.exists()


def test_a_recording_needs_a_cost_cap(world: InventedWorld) -> None:
    assert harness.main(world.cli_arguments("--model-mode", "record")) == 2
    assert not world.reports.exists()


def test_the_other_route_replays_from_its_own_cassette_folder(world: InventedWorld) -> None:
    """Cassette keys do not name the route, so each route has a folder; deep_audit has none here."""
    assert harness.main(world.cli_arguments("--route", "deep_audit")) == 2


def test_cassettes_another_model_answered_are_not_scored_as_this_routes(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Haiku's answers under complex_reasoning, recorded before the move, would be scored as Sonnet's
    now that dev routes card selection to Sonnet 4.6 (v1-e09-t08): the run stops instead."""
    world = build_invented_world(tmp_path, model_id=HAIKU_4_5)
    assert harness.main(world.cli_arguments()) == 2
    err = capsys.readouterr().err
    assert (
        "answered by anthropic.claude-haiku-4-5-20251001-v1:0, "
        "not by the route's model anthropic.claude-sonnet-4-6" in err
    )
    assert "--as-recorded" in err
    assert not world.reports.exists()


# --------------------------------------------------------------------------------------------
# The local detail and the replay check against the recording
# --------------------------------------------------------------------------------------------


def test_the_detail_folder_holds_the_lowest_scoring_cards_as_docx(world: InventedWorld) -> None:
    assert harness.main(world.cli_arguments("--split", "all")) == 0
    folder = world.detail / STEM
    detail = json.loads((folder / "detail.json").read_text(encoding="utf-8"))
    assert [card["case_ids"] for card in detail["cards"]] == [
        ["ld-901"],
        ["pf-901"],
        ["policy-901", "policy-902"],
    ]
    assert sorted(path.name for path in (folder / "lowest-f1").iterdir()) == [
        "1-policy-901.model.docx",
        "2-pf-901.model.docx",
        "3-ld-901.model.docx",
    ]


def test_a_replay_says_whether_it_reproduces_the_recording(
    world: InventedWorld, capsys: pytest.CaptureFixture[str]
) -> None:
    assert harness.main(world.cli_arguments("--split", "all")) == 0
    recorded = world.detail / STEM / "record-report.json"
    shutil.copy(world.reports / f"{STEM}.json", recorded)
    assert harness.main(world.cli_arguments("--split", "all")) == 0
    assert "reproduces the recording" in capsys.readouterr().out

    report = json.loads(recorded.read_text(encoding="utf-8"))
    report["cards"][0]["counts"]["selection_both"] = 1
    recorded.write_text(json.dumps(report), encoding="utf-8")
    assert harness.main(world.cli_arguments("--split", "all")) == 2
    assert "does not reproduce the recording" in capsys.readouterr().out


@pytest.mark.parametrize("saved", ["the committed report", "the recording"])
def test_a_plain_replay_keeps_the_dollars_of_the_report_it_reproduces(
    world: InventedWorld, capsys: pytest.CaptureFixture[str], saved: str
) -> None:
    """A price changes; what a run cost on its day does not, and the report says both (v1-e05-t26)."""
    assert harness.main(world.cli_arguments("--split", "all")) == 0
    committed = world.reports / f"{STEM}.json"
    today = json.loads(committed.read_text(encoding="utf-8"))
    recorded = world.detail / STEM / harness.RECORD_REPORT_NAME
    (committed if saved == "the committed report" else recorded).write_text(
        json.dumps(as_priced_when_recorded(today)), encoding="utf-8"
    )
    if saved == "the recording":
        committed.unlink()
    capsys.readouterr()

    assert harness.main(world.cli_arguments("--split", "all")) == 0
    written = json.loads(committed.read_text(encoding="utf-8"))
    assert dollars_of(written) == [1.0, 2.0, 3.0, 6.0]
    assert written["totals"]["input_tokens"] == today["totals"]["input_tokens"]
    assert "6.0 USD" in committed.with_suffix(".md").read_text(encoding="utf-8")
    [said] = [line for line in capsys.readouterr().out.splitlines() if "today's prices" in line]
    assert "$6.0000" in said
    assert f"${today['totals']['cost_usd']:.4f}" in said


# --------------------------------------------------------------------------------------------
# A committed report replays as it was recorded (v1-e09-t08-card-selection-routes-to-sonnet-4-6)
# --------------------------------------------------------------------------------------------

HAIKU_ROUTE_BEFORE_THE_MOVE: Final = {
    "provider": "bedrock",
    "model_id": "anthropic.claude-haiku-4-5-20251001-v1:0",
    "inference_profile": "us.anthropic.claude-haiku-4-5-20251001-v1:0",
    "region": "us-east-1",
    "max_tokens": 8192,
    "timeout_seconds": 300,
}
"""Dev's complex_reasoning until 2026-12-03, written out by hand from the file before v1-e09-t08."""


def _routing_as_before_the_move(tmp_path: Path) -> Path:
    """Dev's routing file with card selection on Haiku 4.5 again, and the committed prices beside it; it
    had no prompt route then (v1-e09-t12 gave card.select one)."""
    config = tmp_path / "config-before-the-move"
    config.mkdir()
    document = yaml.safe_load((REPO_ROOT / "config" / "model_routing.dev.yaml").read_text(encoding="utf-8"))
    document["routes"]["complex_reasoning"] = dict(HAIKU_ROUTE_BEFORE_THE_MOVE)
    document.pop("prompt_routes", None)
    routing = config / "model_routing.dev.yaml"
    routing.write_text(yaml.safe_dump(document), encoding="utf-8")
    shutil.copy(REPO_ROOT / "config" / "model_pricing.yaml", config / "model_pricing.yaml")
    return routing


def _committed_haiku_baseline(tmp_path: Path) -> tuple[InventedWorld, Path]:
    """An invented world recorded on Haiku under complex_reasoning, and its report as committed."""
    world = build_invented_world(tmp_path, model_id=HAIKU_4_5)
    routing = _routing_as_before_the_move(tmp_path)
    assert harness.main(world.cli_arguments("--split", "all", "--routing-file", str(routing))) == 0
    return world, world.reports / f"{HAIKU_STEM}.json"


def test_a_haiku_baseline_recorded_before_the_move_replays_as_recorded(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    world, report = _committed_haiku_baseline(tmp_path)
    document = json.loads(report.read_text(encoding="utf-8"))
    document["run"] |= {"date": "2026-12-03", "commit": "the-recording-s-commit"}
    report.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
    committed = report.read_bytes()
    capsys.readouterr()

    assert harness.main(world.cli_arguments("--split", "all")) == 2, "by route, Sonnet's: refused"
    assert harness.main(world.cli_arguments("--as-recorded", str(report))) == 0
    assert f"{HAIKU_STEM}: this replay reproduces {report}" in capsys.readouterr().out
    assert report.read_bytes() == committed, "the committed report stands as it was"
    assert sorted(path.name for path in world.reports.iterdir()) == [f"{HAIKU_STEM}.json", f"{HAIKU_STEM}.md"]


def test_a_baseline_recorded_on_the_deep_audit_route_replays_from_that_route_s_cassettes(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Sonnet's baseline was recorded with deep_audit standing in; its cassettes stay in that folder."""
    world = build_invented_world(tmp_path, route_directory="deep_audit")
    assert harness.main(world.cli_arguments("--split", "all", "--route", "deep_audit")) == 0
    report = world.reports / f"{STEM}.json"
    assert _report(world)["run"]["route_name"] == "deep_audit"
    capsys.readouterr()

    assert harness.main(world.cli_arguments("--split", "all")) == 2, "complex_reasoning has no cassettes here"
    assert harness.main(world.cli_arguments("--as-recorded", str(report))) == 0
    assert f"{STEM}: this replay reproduces {report}" in capsys.readouterr().out


def test_a_replay_that_does_not_reproduce_its_report_exits_two_and_leaves_it_alone(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    world, report = _committed_haiku_baseline(tmp_path)
    document = json.loads(report.read_text(encoding="utf-8"))
    document["cards"][0]["counts"]["selection_both"] = 1
    report.write_text(json.dumps(document), encoding="utf-8")
    capsys.readouterr()

    assert harness.main(world.cli_arguments("--as-recorded", str(report))) == 2
    assert f"this replay does not reproduce {report}" in capsys.readouterr().out
    assert json.loads(report.read_text(encoding="utf-8")) == document


def test_the_route_a_report_records_is_the_one_replayed_not_the_routing_file_s(tmp_path: Path) -> None:
    """A report naming Sonnet over Haiku's cassettes is refused: the route comes from the report."""
    world, report = _committed_haiku_baseline(tmp_path)
    document = json.loads(report.read_text(encoding="utf-8"))
    document["route"] = {**document["route"], "model_id": "anthropic.claude-sonnet-4-6"}
    report.write_text(json.dumps(document), encoding="utf-8")

    assert harness.main(world.cli_arguments("--as-recorded", str(report))) == 2


@pytest.mark.parametrize(
    ("extra", "refusal"),
    [
        (("--model-mode", "record", "--max-cost", "1"), "replays a committed report; it records nothing"),
        (("--route", "deep_audit"), "records the complex_reasoning route, not deep_audit"),
        (("--split", "dev"), "records the all split, not dev"),
    ],
)
def test_an_option_that_contradicts_the_report_is_refused(
    tmp_path: Path, extra: tuple[str, ...], refusal: str, capsys: pytest.CaptureFixture[str]
) -> None:
    world, report = _committed_haiku_baseline(tmp_path)
    capsys.readouterr()

    assert harness.main(world.cli_arguments("--as-recorded", str(report), *extra)) == 2
    assert refusal in capsys.readouterr().err


def test_a_report_recorded_with_other_prompt_versions_is_refused_by_name(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    world, report = _committed_haiku_baseline(tmp_path)
    document = json.loads(report.read_text(encoding="utf-8"))
    document["prompts"][0]["version"] = "0.9.0"
    report.write_text(json.dumps(document), encoding="utf-8")
    capsys.readouterr()

    assert harness.main(world.cli_arguments("--as-recorded", str(report))) == 2
    assert "was recorded with card.select 0.9.0" in capsys.readouterr().err


COMMITTED_BASELINES: Final = {
    "card.select-1.0.0+card.markup-1.0.0__anthropic.claude-haiku-4-5-20251001-v1-0.json": (
        "complex_reasoning",
        "anthropic.claude-haiku-4-5-20251001-v1:0",
        8192,
        BASELINE_VERSIONS,
    ),
    f"{BASELINE_STEM}.json": ("deep_audit", "anthropic.claude-sonnet-4-6", 16384, BASELINE_VERSIONS),
    "card.select-1.1.0+card.markup-1.1.0__anthropic.claude-sonnet-4-6.json": (
        "complex_reasoning",
        "anthropic.claude-sonnet-4-6",
        16384,
        ("1.1.0", "1.1.0"),
    ),
    "card.select-1.1.0+card.markup-1.1.0__claude-sonnet-5-5.json": (
        "complex_reasoning",
        "claude-sonnet-5-5",
        16384,
        ("1.1.0", "1.1.0"),
    ),
}
"""The replay reports of split all, by hand: the two v1-e09-t03 committed (2026-12-03) and 1.1.0's,
which v1-e09-t11 promoted, and Sonnet 5.5's at medium effort (v1-e09-t12); the route
each was recorded on and its card versions. The hybrid's, which two models answered, is pinned below."""


@pytest.mark.parametrize("name", sorted(COMMITTED_BASELINES))
def test_each_committed_baseline_names_what_its_replay_needs_from_this_checkout(name: str) -> None:
    """Offline, with no cassette: the folder, model and prompts an `--as-recorded` replay of it uses.

    The operator's cassettes stay on their machine; this holds the committed side of the replay.
    """
    path = harness.DEFAULT_REPORTS / name
    report = json.loads(path.read_text(encoding="utf-8"))
    route_name, model_id, max_tokens, versions = COMMITTED_BASELINES[name]

    recorded = harness.recorded_replay(path)
    assert (recorded.route_name, recorded.route["model_id"], recorded.route["max_tokens"]) == (
        route_name,
        model_id,
        max_tokens,
    )
    assert recorded.split == "all"
    assert report["answered_by"] == [model_id]
    assert recorded.prompts[:2] == harness.checkout_prompts(*versions)[:2], "released here, same bodies"
    assert [(p["prompt_id"], p["version"]) for p in harness.checkout_prompts()] == [
        ("card.select", "1.1.0"),
        ("card.markup", "2.0.0"),
        ("model.repair", "1.0.0"),
    ], "a run naming no version cuts with the promoted prompts (v1-e09-t55)"
    assert harness.report_stem(recorded.prompts, model_id, recorded.split) + ".json" == name


def test_a_recording_never_overwrites_another_model_s_answers_in_a_route_folder(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Cassette keys do not name the model: recording Sonnet into complex_reasoning, where Haiku's
    baseline answers are, would overwrite them. Refused before any router is built, so no call."""
    world = build_invented_world(tmp_path, model_id=HAIKU_4_5)
    before = {path: path.read_bytes() for path in (world.cassettes / "complex_reasoning").rglob("*.json")}

    assert (
        harness.main(world.cli_arguments("--split", "all", "--model-mode", "record", "--max-cost", "1")) == 2
    )
    err = capsys.readouterr().err
    assert (
        "holds answers from anthropic.claude-haiku-4-5-20251001-v1:0; recording anthropic.claude-sonnet-4-6"
        in err
    )
    assert {path: path.read_bytes() for path in before} == before
    assert not world.reports.exists()


class RouterReached(Exception):
    """Raised in place of building the Bedrock router: the folder check let the recording go on."""


def _refuse_one_answer(world: InventedWorld, model_id: str | None) -> None:
    """Rewrite one cassette as a refused answer (v1-e05-t10's shape): `model_id` at the top, no route."""
    path = sorted((world.cassettes / "complex_reasoning").rglob("*.json"))[0]
    document = json.loads(path.read_text(encoding="utf-8"))
    document["response"] = {
        "model_id": model_id,
        "output": document["response"]["output"],
        "problems": [{"loc": ["underline", 0], "type": "overlapping_same_style", "msg": "invented"}],
        "prompt_id": "card.markup",
        "prompt_version": "1.0.0",
        "usage": None,
    }
    path.write_text(json.dumps(document), encoding="utf-8")


def _router_reached(*_: object) -> None:
    raise RouterReached


def test_a_refused_answer_from_the_route_s_model_does_not_stop_a_recording_into_its_folder(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A round's folder keeps the answers the guard refused before a repair; recording its held-out
    split into the same folder must go on (v1-e09-t09: it stopped at KeyError('route'))."""
    world = build_invented_world(tmp_path)
    _refuse_one_answer(world, "anthropic.claude-sonnet-4-6")
    monkeypatch.setattr(harness, "_recording_router", _router_reached)

    with pytest.raises(RouterReached):
        harness.main(world.cli_arguments("--split", "all", "--model-mode", "record", "--max-cost", "1"))


def test_a_refused_answer_from_another_model_still_stops_the_recording(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    world = build_invented_world(tmp_path)
    _refuse_one_answer(world, HAIKU_4_5)
    monkeypatch.setattr(harness, "_recording_router", _router_reached)

    assert (
        harness.main(world.cli_arguments("--split", "all", "--model-mode", "record", "--max-cost", "1")) == 2
    )
    assert (
        "holds answers from anthropic.claude-haiku-4-5-20251001-v1:0; recording anthropic.claude-sonnet-4-6"
        in capsys.readouterr().err
    )


def test_a_refused_answer_that_names_no_model_stops_the_recording(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    """Whose answer it was cannot be told, so it may be another model's: never record over it."""
    world = build_invented_world(tmp_path)
    _refuse_one_answer(world, None)
    monkeypatch.setattr(harness, "_recording_router", _router_reached)

    assert (
        harness.main(world.cli_arguments("--split", "all", "--model-mode", "record", "--max-cost", "1")) == 2
    )
    assert "names no model" in capsys.readouterr().err


# --------------------------------------------------------------------------------------------
# Prompt versions named, not inferred (v1-e09-t09-card-prompts-cut-what-the-coach-cuts)
# --------------------------------------------------------------------------------------------

ROUND_ONE: Final = ("1.1.0", "1.1.0")
ROUND_ONE_OPTIONS: Final = ("--select-version", "1.1.0", "--markup-version", "1.1.0")
ROUND_ONE_STEM: Final = "card.select-1.1.0+card.markup-1.1.0__anthropic.claude-sonnet-4-6__dev"


BOTH_DEV: Final = {"ld-901": "dev", "pf-901": "dev"}


def _round_one_world(tmp_path: Path) -> InventedWorld:
    """The LD card answering inside two words, and the PF card, both dev, recorded at 1.1.0."""
    return build_invented_world(tmp_path, (LD_INSIDE_WORDS_CARD, PF_CARD), BOTH_DEV, versions=ROUND_ONE)


def test_a_run_cuts_with_the_versions_it_names_and_reports_them(tmp_path: Path) -> None:
    world = build_invented_world(
        tmp_path, (LD_INSIDE_WORDS_CARD, PF_CARD), BOTH_DEV, versions=BASELINE_VERSIONS
    )

    assert harness.main(world.cli_arguments()) == 2, "the pinned 1.1.0 was never recorded here"
    assert harness.main(world.cli_arguments(*BASELINE_OPTIONS)) == 0
    report = _report(world, f"{BASELINE_STEM}__dev")
    assert [(p["prompt_id"], p["version"], p["body_sha256"]) for p in report["prompts"]] == [
        ("card.select", "1.0.0", LOCKED["card.select"]["1.0.0"]),
        ("card.markup", "1.0.0", LOCKED["card.markup"]["1.0.0"]),
        ("model.repair", "1.0.0", LOCKED["model.repair"]["1.0.0"]),
    ]


def test_a_run_never_labels_a_version_it_did_not_cut(world: InventedWorld) -> None:
    """The world was recorded at the pinned 1.1.0: asked for 1.0.0, the run makes 1.0.0's calls and
    finds none."""
    assert harness.main(world.cli_arguments(*BASELINE_OPTIONS)) == 2
    assert not world.reports.exists()
    assert harness.main(world.cli_arguments()) == 0
    assert sorted(path.name for path in world.reports.iterdir()) == [f"{STEM}__dev.json", f"{STEM}__dev.md"]


@pytest.mark.parametrize(
    ("option", "named"),
    [("--select-version", "card.select 9.9.9"), ("--markup-version", "card.markup 9.9.9")],
)
def test_a_version_this_checkout_does_not_have_is_refused_by_name(
    world: InventedWorld, option: str, named: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert harness.main(world.cli_arguments(option, "9.9.9")) == 2
    assert named in capsys.readouterr().err
    assert not world.reports.exists()


def test_the_detail_counts_the_boundaries_each_card_s_snap_moved(tmp_path: Path) -> None:
    """1.1.0 widens LD's edges between its passages, Th|e and pr|ogram, to whole words. The passages are
    then joined (v1-e09-t43), so the cut is the whole paragraph, 63. The detail alone still says the card was
    answered with two, and that the join added the 9 characters of " subsidy " between them (v1-e09-t49)."""
    world = _round_one_world(tmp_path)
    assert harness.main(world.cli_arguments(*ROUND_ONE_OPTIONS)) == 0

    rows = _rows(_report(world, ROUND_ONE_STEM))
    assert rows["ld-901"]["counts"]["selection_model"] == 63
    detail = json.loads((world.detail / ROUND_ONE_STEM / "detail.json").read_text(encoding="utf-8"))
    moved = {row["case_ids"][0]: row["snap_moved_boundaries"] for row in detail["cards"]}
    assert moved == {"ld-901": 2, "pf-901": 0}
    answered = {
        row["case_ids"][0]: (row["passages_answered"], row["characters_joined"]) for row in detail["cards"]
    }
    assert answered == {"ld-901": (2, 9), "pf-901": (1, 0)}


SHARE_CHECK: Final = ("1.1.0", "1.3.0")
SHARE_CHECK_OPTIONS: Final = ("--select-version", "1.1.0", "--markup-version", "1.3.0")
SHARE_CHECK_STEM: Final = "card.select-1.1.0+card.markup-1.3.0__anthropic.claude-sonnet-4-6__dev"


def test_from_card_markup_1_3_0_the_detail_records_each_card_s_first_and_kept_underline_share(
    tmp_path: Path,
) -> None:
    """The PM's ruling Q1 of 2026-12-15 (v1-e09-t13). LD underlines 1 of its passage's 11 words, is asked
    again and keeps 5 of 11, one call more; PF underlines 10 of 21 ("cargo vessels must wait offshore",
    "approved a new dredging budget"), inside the band, and is asked once."""
    world = build_invented_world(tmp_path, (LD_REPROMPTED_CARD, PF_CARD), BOTH_DEV, versions=SHARE_CHECK)
    assert harness.main(world.cli_arguments(*SHARE_CHECK_OPTIONS)) == 0

    rows = _rows(_report(world, SHARE_CHECK_STEM))
    assert {case_id: (row["calls"], row["repairs"]) for case_id, row in rows.items()} == {
        "ld-901": (3, 0),
        "pf-901": (2, 0),
    }
    detail = json.loads((world.detail / SHARE_CHECK_STEM / "detail.json").read_text(encoding="utf-8"))
    shares = {row["case_ids"][0]: row.get("underline_share") for row in detail["cards"]}
    assert shares == {
        "ld-901": {"first": pytest.approx(1 / 11), "kept": pytest.approx(5 / 11), "reprompted": True},
        "pf-901": {"first": pytest.approx(10 / 21), "kept": pytest.approx(10 / 21), "reprompted": False},
    }
    ld_underline = detail["cards"][0]["model"]["underline"]
    assert [LD_CARD.text[start:end] for start, end in ld_underline] == ["added twelve hundred seasonal jobs"]


def test_before_card_markup_1_3_0_the_detail_records_no_underline_share(tmp_path: Path) -> None:
    world = _round_one_world(tmp_path)
    assert harness.main(world.cli_arguments(*ROUND_ONE_OPTIONS)) == 0

    detail = json.loads((world.detail / ROUND_ONE_STEM / "detail.json").read_text(encoding="utf-8"))
    assert [row.get("underline_share", "absent") for row in detail["cards"]] == [None, None]


@pytest.mark.parametrize(
    ("versions", "options", "stem", "snapped"),
    [
        (BASELINE_VERSIONS, BASELINE_OPTIONS, f"{BASELINE_STEM}__dev", 0),
        (ROUND_ONE, ROUND_ONE_OPTIONS, ROUND_ONE_STEM, 2),
    ],
)
def test_the_snap_s_count_leaves_out_the_move_to_the_paragraph_s_edges(
    tmp_path: Path, versions: tuple[str, str], options: tuple[str, ...], stem: str, snapped: int
) -> None:
    """p|rogram ... job|s is cut as the whole paragraph, 63, at both versions (v1-e09-t25). Only 1.1.0
    snaps to whole words, so only it counts the two edges that were inside one."""
    world = build_invented_world(tmp_path, (LD_PARTWAY_CARD,), {"ld-901": "dev"}, versions=versions)
    assert harness.main(world.cli_arguments(*options)) == 0

    assert _rows(_report(world, stem))["ld-901"]["counts"]["selection_model"] == 63
    detail = json.loads((world.detail / stem / "detail.json").read_text(encoding="utf-8"))
    assert [row["snap_moved_boundaries"] for row in detail["cards"]] == [snapped]


@pytest.mark.parametrize(
    ("versions", "options", "stem", "model_marks", "underline_both"),
    [
        (BASELINE_VERSIONS, BASELINE_OPTIONS, f"{BASELINE_STEM}__dev", (27, 10), 21),
        (ROUND_ONE, ROUND_ONE_OPTIONS, ROUND_ONE_STEM, (30, 12), 22),
    ],
)
def test_the_model_s_spans_are_snapped_from_1_1_0_and_the_coach_s_partial_words_never(
    tmp_path: Path,
    versions: tuple[str, str],
    options: tuple[str, ...],
    stem: str,
    model_marks: tuple[int, int],
    underline_both: int,
) -> None:
    """v1-e09-t10, the PM's amendment of 2026-12-10: the model's "dded ... seasonal jo" becomes "added
    ... seasonal jobs" from card.markup 1.1.0 on; the coach's "... seas" and "twelve hund" are scored as
    the coach cut them, at either version (counts in `LD_PARTIAL_WORDS_CARD`'s docstring)."""
    world = build_invented_world(tmp_path, (LD_PARTIAL_WORDS_CARD,), {"ld-901": "dev"}, versions=versions)
    assert harness.main(world.cli_arguments(*options)) == 0

    counts = _rows(_report(world, stem))["ld-901"]["counts"]
    assert (counts["underline_coach"], counts["highlight_coach"]) == (22, 10)
    assert (counts["underline_model"], counts["highlight_model"]) == model_marks
    assert counts["underline_both"] == underline_both


def test_a_round_replays_as_recorded_on_its_own_versions(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """No version option: `--as-recorded` cuts with the versions the report records, not the pinned ones."""
    world = _round_one_world(tmp_path)
    assert harness.main(world.cli_arguments(*ROUND_ONE_OPTIONS)) == 0
    report = world.reports / f"{ROUND_ONE_STEM}.json"
    committed = report.read_bytes()
    capsys.readouterr()

    assert harness.main(world.cli_arguments("--as-recorded", str(report))) == 0
    assert f"{ROUND_ONE_STEM}: this replay reproduces {report}" in capsys.readouterr().out
    assert report.read_bytes() == committed


@pytest.mark.parametrize(
    ("option", "refusal"),
    [
        ("--select-version", "records card.select 1.1.0, not 1.0.0"),
        ("--markup-version", "records card.markup 1.1.0, not 1.0.0"),
    ],
)
def test_a_version_option_that_contradicts_the_report_is_refused(
    tmp_path: Path, option: str, refusal: str, capsys: pytest.CaptureFixture[str]
) -> None:
    world = _round_one_world(tmp_path)
    assert harness.main(world.cli_arguments(*ROUND_ONE_OPTIONS)) == 0
    report = world.reports / f"{ROUND_ONE_STEM}.json"
    capsys.readouterr()

    assert harness.main(world.cli_arguments("--as-recorded", str(report), option, "1.0.0")) == 2
    assert refusal in capsys.readouterr().err


def test_a_report_that_names_no_repair_prompt_still_replays_as_recorded(
    world: InventedWorld, capsys: pytest.CaptureFixture[str]
) -> None:
    """The baselines v1-e09-t03 committed name card.select and card.markup only: not an error."""
    assert harness.main(world.cli_arguments("--split", "all")) == 0
    report = world.reports / f"{STEM}.json"
    document = json.loads(report.read_text(encoding="utf-8"))
    document["prompts"] = [p for p in document["prompts"] if p["prompt_id"] != "model.repair"]
    report.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
    capsys.readouterr()

    assert harness.main(world.cli_arguments("--as-recorded", str(report))) == 0
    assert f"{STEM}: this replay reproduces {report}" in capsys.readouterr().out


def test_a_report_whose_repair_prompt_body_differs_is_refused(
    world: InventedWorld, capsys: pytest.CaptureFixture[str]
) -> None:
    assert harness.main(world.cli_arguments("--split", "all")) == 0
    report = world.reports / f"{STEM}.json"
    document = json.loads(report.read_text(encoding="utf-8"))
    document["prompts"][2]["body_sha256"] = "0" * 64
    report.write_text(json.dumps(document), encoding="utf-8")
    capsys.readouterr()

    assert harness.main(world.cli_arguments("--as-recorded", str(report))) == 2
    assert (
        f"was recorded with card.select {PINNED_VERSIONS[0]}, card.markup {PINNED_VERSIONS[1]}, "
        "model.repair 1.0.0" in capsys.readouterr().err
    )


def test_a_round_records_into_its_own_cassette_root_beside_the_baseline(tmp_path: Path) -> None:
    """Ruling 5: the round's root holds only its versions' answers; the baseline's folder is untouched."""
    world = build_invented_world(
        tmp_path, (LD_INSIDE_WORDS_CARD, PF_CARD), BOTH_DEV, versions=BASELINE_VERSIONS
    )
    before = {path: path.read_bytes() for path in world.cassettes.rglob("*.json")}
    round_root = record_versions(world, tmp_path / "golden-cassettes-card-prompts" / "round", ROUND_ONE)

    assert harness.main(world.cli_arguments(*ROUND_ONE_OPTIONS, "--cassettes", str(round_root))) == 0
    assert harness.main(world.cli_arguments(*BASELINE_OPTIONS)) == 0
    assert {path: path.read_bytes() for path in world.cassettes.rglob("*.json")} == before


# --------------------------------------------------------------------------------------------
# Replayed reports: a recorded report cut before the markup snap and merge is a record, and its
# replay by this checkout stands beside it (v1-e09-t10, the PM's ruling of 2026-12-10, Q2)
# --------------------------------------------------------------------------------------------

REPLAYED_STEM: Final = f"{ROUND_ONE_STEM}__replayed"
RECORDED_MARKS: Final = (27, 10, 21)
"""The LD partial-words card's underline_model, highlight_model and underline_both as v1-e09-t09's code
cut it: no snap (`LD_PARTIAL_WORDS_CARD`'s docstring)."""
REPLAYED_MARKS: Final = (30, 12, 22)
"""The same card as this checkout cuts it at card.markup 1.1.0: the model's spans widened to whole words."""


def _marks(report: dict[str, Any]) -> tuple[int, int, int]:
    counts = _rows(report)["ld-901"]["counts"]
    return counts["underline_model"], counts["highlight_model"], counts["underline_both"]


def _recorded_before_the_snap(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[InventedWorld, Path]:
    """The LD partial-words card at 1.1.0, its report written as v1-e09-t09's code wrote one: cut with
    no snap and no merge, and naming no snap-and-merge revision in its run."""
    world = build_invented_world(tmp_path, (LD_PARTIAL_WORDS_CARD,), {"ld-901": "dev"}, versions=ROUND_ONE)
    with monkeypatch.context() as before_the_snap:
        before_the_snap.setattr(card_selection, "_snaps_and_merges", lambda version: False)
        assert harness.main(world.cli_arguments(*ROUND_ONE_OPTIONS)) == 0
    report = world.reports / f"{ROUND_ONE_STEM}.json"
    document = json.loads(report.read_text(encoding="utf-8"))
    document["run"].pop("markup_snap_and_merge", None)
    document["run"] |= {"date": "2026-12-09", "commit": "the-round-s-recording"}
    report.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
    assert _marks(document) == RECORDED_MARKS
    return world, report


def test_a_report_cut_before_the_snap_and_merge_is_checked_only_as_a_record(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Its figures are not this checkout's to reproduce: every call it made is answered and scored, and
    the run exits 0, writing nothing beside it."""
    world, report = _recorded_before_the_snap(tmp_path, monkeypatch)
    committed = report.read_bytes()
    capsys.readouterr()

    assert harness.main(world.cli_arguments("--as-recorded", str(report))) == 0
    out = capsys.readouterr().out
    assert f"{ROUND_ONE_STEM}: {report} is checked only as a record" in out
    assert "no markup snap and merge; this checkout cuts card.markup 1.1.0 with revision 1" in out
    assert f"no replayed report beside it ({REPLAYED_STEM}.json)" in out
    assert report.read_bytes() == committed
    assert sorted(path.name for path in world.reports.iterdir()) == [
        f"{ROUND_ONE_STEM}.json",
        f"{ROUND_ONE_STEM}.md",
    ]


def test_a_record_s_replay_is_written_beside_it_and_reproduces_from_this_checkout(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    world, report = _recorded_before_the_snap(tmp_path, monkeypatch)
    committed = report.read_bytes()

    assert harness.main(world.cli_arguments("--as-recorded", str(report), "--write-replayed")) == 0
    replayed_path = world.reports / f"{REPLAYED_STEM}.json"
    replayed = json.loads(replayed_path.read_text(encoding="utf-8"))
    recorded = json.loads(committed)
    assert _marks(replayed) == REPLAYED_MARKS
    assert replayed["run"]["mode"] == "replay"
    assert replayed["run"].get("replay_of") == f"{ROUND_ONE_STEM}.json"
    assert replayed["run"]["markup_snap_and_merge"] == card_selection.MARKUP_SNAP_AND_MERGE_REVISION == "1"
    for key in ("prompts", "route", "answered_by"):
        assert replayed[key] == recorded[key], key
    assert replayed["totals"]["calls"] == recorded["totals"]["calls"]
    assert report.read_bytes() == committed, "the record stands as it was recorded"
    markdown = (world.reports / f"{REPLAYED_STEM}.md").read_text(encoding="utf-8")
    assert f"A replay by this checkout of the recorded report `{ROUND_ONE_STEM}.json`" in markdown
    assert (world.detail / REPLAYED_STEM / "detail.json").is_file()
    capsys.readouterr()

    assert harness.main(world.cli_arguments("--as-recorded", str(replayed_path))) == 0
    assert f"{ROUND_ONE_STEM}: this replay reproduces {replayed_path}" in capsys.readouterr().out
    assert harness.main(world.cli_arguments("--as-recorded", str(report))) == 0
    assert f"this replay reproduces its replayed report {replayed_path}" in capsys.readouterr().out


def test_a_replayed_report_this_checkout_does_not_reproduce_fails_both_checks(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    world, report = _recorded_before_the_snap(tmp_path, monkeypatch)
    assert harness.main(world.cli_arguments("--as-recorded", str(report), "--write-replayed")) == 0
    replayed_path = world.reports / f"{REPLAYED_STEM}.json"
    document = json.loads(replayed_path.read_text(encoding="utf-8"))
    document["cards"][0]["counts"]["underline_model"] = 27
    replayed_path.write_text(json.dumps(document), encoding="utf-8")
    capsys.readouterr()

    assert harness.main(world.cli_arguments("--as-recorded", str(replayed_path))) == 2
    assert f"this replay does not reproduce {replayed_path}" in capsys.readouterr().out
    assert harness.main(world.cli_arguments("--as-recorded", str(report))) == 2
    assert f"this replay does not reproduce its replayed report {replayed_path}" in capsys.readouterr().out
    assert json.loads(replayed_path.read_text(encoding="utf-8")) == document


def test_a_report_naming_another_revision_is_also_only_a_record(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """A later revision of the snap and merge turns today's replayed reports into records in turn."""
    world, report = _recorded_before_the_snap(tmp_path, monkeypatch)
    document = json.loads(report.read_text(encoding="utf-8"))
    document["run"]["markup_snap_and_merge"] = "0"
    report.write_text(json.dumps(document), encoding="utf-8")
    capsys.readouterr()

    assert harness.main(world.cli_arguments("--as-recorded", str(report))) == 0
    assert "is checked only as a record: it was cut with markup snap and merge revision 0" in (
        capsys.readouterr().out
    )


def test_a_report_cut_with_this_revision_is_compared_figure_for_figure(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """A round recorded by this checkout names revision 1, so a changed figure is caught, not excused."""
    world = build_invented_world(tmp_path, (LD_PARTIAL_WORDS_CARD,), {"ld-901": "dev"}, versions=ROUND_ONE)
    assert harness.main(world.cli_arguments(*ROUND_ONE_OPTIONS)) == 0
    report = world.reports / f"{ROUND_ONE_STEM}.json"
    document = json.loads(report.read_text(encoding="utf-8"))
    assert document["run"].get("markup_snap_and_merge", "absent") == "1"
    assert _marks(document) == REPLAYED_MARKS
    document["cards"][0]["counts"]["underline_model"] = 27
    report.write_text(json.dumps(document), encoding="utf-8")
    capsys.readouterr()

    assert harness.main(world.cli_arguments("--as-recorded", str(report))) == 2
    assert f"this replay does not reproduce {report}" in capsys.readouterr().out


def test_a_1_0_0_report_that_names_no_revision_is_still_compared_figure_for_figure(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """card.markup 1.0.0 is never snapped or merged, so a baseline from before v1-e09-t10 reproduces."""
    world = build_invented_world(tmp_path, versions=BASELINE_VERSIONS)
    assert harness.main(world.cli_arguments("--split", "all", *BASELINE_OPTIONS)) == 0
    report = world.reports / f"{BASELINE_STEM}.json"
    document = json.loads(report.read_text(encoding="utf-8"))
    assert document["run"].get("markup_snap_and_merge", "absent") is None
    document["run"].pop("markup_snap_and_merge", None)
    report.write_text(json.dumps(document), encoding="utf-8")
    capsys.readouterr()
    assert harness.main(world.cli_arguments("--as-recorded", str(report))) == 0
    assert f"{BASELINE_STEM}: this replay reproduces {report}" in capsys.readouterr().out

    document["cards"][0]["counts"]["selection_both"] = 1
    report.write_text(json.dumps(document), encoding="utf-8")
    assert harness.main(world.cli_arguments("--as-recorded", str(report))) == 2


def test_a_plain_replay_never_overwrites_a_record_cut_before_the_snap_and_merge(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    world, report = _recorded_before_the_snap(tmp_path, monkeypatch)
    committed = report.read_bytes()
    capsys.readouterr()

    assert harness.main(world.cli_arguments(*ROUND_ONE_OPTIONS)) == 2
    out = capsys.readouterr().out
    assert f"{report} is a record cut with no markup snap and merge" in out
    assert "--as-recorded" in out and "--write-replayed" in out
    assert report.read_bytes() == committed


def test_a_plain_replay_does_not_compare_itself_with_a_recording_cut_before_the_snap(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """The recording's figures are another cut's: the run stops, sending the operator to --as-recorded."""
    world, report = _recorded_before_the_snap(tmp_path, monkeypatch)
    recording = world.detail / ROUND_ONE_STEM / "record-report.json"
    shutil.copy(report, recording)
    report.unlink()
    capsys.readouterr()

    assert harness.main(world.cli_arguments(*ROUND_ONE_OPTIONS)) == 2
    out = capsys.readouterr().out
    assert f"the recording in {recording} was cut with no markup snap and merge" in out
    assert not report.exists()


def test_a_record_s_replay_says_it_did_not_compare_itself_with_the_recording(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """The operator's machine keeps the round's recording beside its detail: checked as a record, the
    replay neither compares itself with it nor claims to reproduce it (v1-e09-t10's first replayed
    reports printed "reproduces the recording" here)."""
    world, report = _recorded_before_the_snap(tmp_path, monkeypatch)
    recording = world.detail / ROUND_ONE_STEM / "record-report.json"
    shutil.copy(report, recording)
    capsys.readouterr()

    assert harness.main(world.cli_arguments("--as-recorded", str(report))) == 0
    out = capsys.readouterr().out
    assert "reproduces the recording" not in out
    assert f"the recording in {recording} was cut with no markup snap and merge: not compared" in out


@pytest.mark.parametrize(
    ("extra", "refusal"),
    [
        ((), "--write-replayed needs --as-recorded REPORT"),
        (("--select-version", "1.1.0", "--markup-version", "1.1.0"), "--write-replayed needs --as-recorded"),
    ],
)
def test_write_replayed_without_a_report_is_refused(
    world: InventedWorld, extra: tuple[str, ...], refusal: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert harness.main(world.cli_arguments("--write-replayed", *extra)) == 2
    assert refusal in capsys.readouterr().err
    assert not world.reports.exists()


def test_write_replayed_for_a_report_this_checkout_reproduces_is_refused(
    world: InventedWorld, capsys: pytest.CaptureFixture[str]
) -> None:
    assert harness.main(world.cli_arguments("--split", "all")) == 0
    report = world.reports / f"{STEM}.json"
    capsys.readouterr()

    assert harness.main(world.cli_arguments("--as-recorded", str(report), "--write-replayed")) == 2
    assert "reproduces from this checkout; it needs no replayed report" in capsys.readouterr().err
    assert sorted(path.name for path in world.reports.iterdir()) == [f"{STEM}.json", f"{STEM}.md"]


REPRODUCES: Final = harness.ReplayState.REPRODUCES
A_RECORD_REPLAYED_BESIDE_IT: Final = harness.ReplayState.RECORD
DOES_NOT_REPLAY: Final = harness.ReplayState.DOES_NOT_REPLAY

ROUND_ONE_SONNET_4_6: Final = "card.select-1.1.0+card.markup-1.1.0__anthropic.claude-sonnet-4-6"
"""The stem of v1-e09-t09's first round on Sonnet 4.6, and of the version 1 report v1-e09-t11 promoted."""
ONE_PASSAGE_PAIR_DEV: Final = (
    "card.select-1.1.1+card.markup-2.0.0__anthropic.claude-sonnet-4-6__dev__golden-2.json"
)
"""card.select 1.1.1 with card.markup 2.0.0 on prod's route, the 20 dev cards (v1-e09-t49)."""
ONE_PASSAGE_PAIR_ALL: Final = (
    "card.select-1.1.1+card.markup-2.0.0__anthropic.claude-sonnet-4-6__golden-2.json"
)
"""The same pair on all 30 cards, dev and held-out, from the same cassettes (v1-e09-t49)."""
MARKUP_BY_NUMBER_ON_PRODS_CUTS: Final = (
    "card.select-1.1.0+card.markup-2.0.0__anthropic.claude-sonnet-4-6__golden-2.json"
)
"""card.markup 2.0.0 on prod's own card.select 1.1.0 cuts (v1-e09-t55), named by config/promoted.yaml until
v1-e09-t62."""
PRODS_CUTS_EXPLANATIONS_SHORTENED: Final = (
    "card.select-1.1.0+card.markup-2.0.0__anthropic.claude-sonnet-4-6__golden-2__explanations-shortened.json"
)
"""The same pair with its long explanations shortened (v1-e09-t62), named by config/promoted.yaml until
v1-e09-t67."""
PRODS_BASELINE_ON_GOLDEN_2: Final = f"{ROUND_ONE_SONNET_4_6}__golden-2.json"
"""main's baseline when card.markup 2.0.0 was pinned: 1.1.0 of both on version 2 (v1-e09-t48, 2026-12-25)."""
ROUND_TWO_SONNET_4_6: Final = "card.select-1.2.0+card.markup-1.2.0__anthropic.claude-sonnet-4-6"
HYBRID_MARKUP: Final = "+anthropic.claude-sonnet-4-6"
"""What a hybrid's stem adds for card.markup and its repairs on Sonnet 4.6."""
TYPE_GUIDANCE_SAMPLE: Final = (
    "card.select-1.4.0+card.markup-1.1.0__claude-sonnet-5-5@high" + HYBRID_MARKUP + "__sample-"
)
"""v1-e09-t17's guidance arm, one report per sample: card.select 1.4.0 given the coach's type."""
TYPE_GUIDANCE_BASELINE_SAMPLE: Final = (
    "card.select-1.2.0+card.markup-1.1.0__claude-sonnet-5-5@high" + HYBRID_MARKUP + "__sample-"
)
"""v1-e09-t17's baseline arm, one report per sample: dev's card.select 1.2.0 at high, recorded beside it."""
SONNET_5_6_MEASURED: Final = (
    *(
        f"card.select-{version}+card.markup-1.1.0__claude-sonnet-5-6{rest}.json"
        for version in ("1.2.0", "1.4.0")
        for rest in (
            f"{HYBRID_MARKUP}__dev",
            f"@high{HYBRID_MARKUP}__dev",
            f"@high{HYBRID_MARKUP}__held-out",
        )
    ),
    *(
        f"card.select-1.2.0+card.markup-1.1.0__claude-sonnet-5-5@high{HYBRID_MARKUP}__{split}__sample-4.json"
        for split in ("dev", "held-out")
    ),
)
"""v1-e09-t36's eight reports: card.select on Sonnet 5.6, and the 1.2.0 Sonnet 5.5 sample it is paired
with, recorded on 2026-12-22 after v1-e09-t25's move."""
MARKUP_FORMAT_SAMPLE: Final = "__claude-sonnet-5-5@high" + HYBRID_MARKUP + "__golden-2__sample-"
MARKUP_BY_OFFSET: Final = tuple(
    f"card.select-1.4.0+card.markup-1.1.0{MARKUP_FORMAT_SAMPLE}{number}.json" for number in (4, 5, 6)
)
MARKUP_BY_NUMBER: Final = tuple(
    f"card.select-1.4.0+card.markup-2.0.0{MARKUP_FORMAT_SAMPLE}{number}.json" for number in (4, 5, 6)
)
"""v1-e09-t18's six reports, both arms on the same cuts, recorded 2026-12-23: the first on version 2 of the
golden set."""
RIGHT_SENTENCES_REPAIRED: Final = tuple(
    f"card.select-1.4.0+card.markup-2.2.0__claude-sonnet-5-5@high+{sample}.json"
    for sample in (
        "anthropic.claude-sonnet-4-6__dev__golden-2__sample-6",
        *(f"claude-sonnet-5-5__dev__golden-2__sample-{number}" for number in (4, 5, 6)),
    )
)
RIGHT_SENTENCES_NOT_REPAIRED: Final = tuple(
    f"card.select-1.4.0+card.markup-2.2.0__claude-sonnet-5-5@high+{sample}.json"
    for sample in (
        *(f"anthropic.claude-sonnet-4-6__dev__golden-2__sample-{number}" for number in (4, 5)),
        *(f"claude-sonnet-5-6__dev__golden-2__sample-{number}" for number in (4, 5, 6)),
    )
)
"""v1-e09-t26's nine dev reports, card.markup 2.2.0 on three models, recorded 2026-12-24."""
WHOLE_SENTENCES: Final = tuple(
    "card.select-1.4.0+card.markup-2.2.0__claude-sonnet-5-5@high+claude-sonnet-5-6__"
    f"{scored}__sample-{number}.json"
    for scored in (
        "dev__golden-2__whole-sentences",
        "held-out__golden-2__whole-sentences",
        "held-out__golden-2",
    )
    for number in (4, 5, 6)
)
"""v1-e09-t45's nine: v1-e09-t26's Sonnet 5.6 dev answers and three held-out samples recorded 2026-12-25,
their underlining grown to whole sentences, and the held-out ones as answered too."""
EVERY_WORD_ASKED_AGAIN: Final = tuple(
    f"{stem}__sample-{number}__{card}.json"
    for stem, card in (
        (
            "card.select-1.1.0+card.markup-2.0.0+card.mark_again-1.0.0__anthropic.claude-sonnet-4-6"
            "__dev__golden-2",
            "policy-015",
        ),
        (
            "card.select-1.4.0+card.markup-2.0.0+card.mark_again-1.0.0__claude-sonnet-5-5@high"
            f"{HYBRID_MARKUP}__dev__golden-2",
            "pf-010",
        ),
    )
    for number in (1, 2, 3)
)
"""v1-e09-t58's six, one card each: a saved answer that underlined every word, asked about once more on
Sonnet 4.6, recorded 2026-12-26."""
CHOOSES_WHOLE_SENTENCES: Final = tuple(
    f"card.select-1.4.0+card.markup-2.3.0+card.mark_again-1.0.0__claude-sonnet-5-5@high+{model}"
    f"__dev__golden-3__whole-sentences__sample-{number}.json"
    for model in ("claude-sonnet-5-6", "claude-sonnet-5-5")
    for number in (4, 5, 6)
)
"""v1-e09-t54's six, card.markup 2.3.0 on Sonnet 5.6 and on Sonnet 5.5, recorded 2026-12-27. Neither passed
its rule, and no pin names 2.3.0. Sample 5 on Sonnet 5.5 made the one repair."""
PRODS_STATE_ON_GOLDEN_3: Final = tuple(
    "card.select-1.1.0+card.markup-2.0.0__anthropic.claude-sonnet-4-6__golden-3__explanations-shortened__"
    f"sample-{number}.json"
    for number in (1, 2, 3)
)
DEVS_STATE_ON_GOLDEN_3: Final = tuple(
    "card.select-1.4.0+card.markup-2.2.0__claude-sonnet-5-5@high+claude-sonnet-5-6__dev__golden-3__"
    f"whole-sentences__sample-{number}.json"
    for number in (4, 5, 6)
)
"""v1-e09-t39's six, the first on version 3 of the golden set, recorded 2026-12-26. Prod's three hold the
same saved answer for each of the 27 cards that did not change, and config/promoted.yaml names the first of
the three (v1-e09-t67)."""
NEWER_MODEL_ON_DEV: Final = tuple(
    "card.select-1.4.0+card.markup-2.2.0+card.mark_again-1.0.0__claude-sonnet-5-5@high+claude-sonnet-5-6"
    f"__dev__golden-3__whole-sentences__sample-{number}.json"
    for number in (4, 5, 6)
)
"""v1-e09-t63's three, dev's state above replayed with the second question on, 2026-12-26."""
PRODS_STATE_ASKED_AGAIN: Final = (
    "card.select-1.1.0+card.markup-2.0.0+card.mark_again-1.0.0__anthropic.claude-sonnet-4-6__golden-3"
    "__explanations-shortened__sample-1.json"
)
"""v1-e09-t68's: the first of prod's three above with the second question on, recorded 2026-12-28 for ld-013
and policy-022, with policy-015's saved second answer."""
TYPE_GUIDANCE_SAMPLES: Final = tuple(
    f"{stem}{number}.json"
    for stem in (TYPE_GUIDANCE_SAMPLE, TYPE_GUIDANCE_BASELINE_SAMPLE)
    for number in (1, 2, 3)
)
"""The six samples of v1-e09-t17's paired experiment, recorded 2026-12-17 on the markup schema since
v1-e09-t13: three days of one pair each, replayed and committed after the third (the PM's rulings Q13 A,
Q14 A and Q16 A)."""

ASKED_FOR_ONE_PASSAGE: Final = tuple(
    "card.select-1.1.0+card.select_again-1.0.0+card.markup-2.0.0__anthropic.claude-sonnet-4-6__dev__golden-3__"
    f"explanations-shortened__sample-{number}.json"
    for number in (1, 2, 3)
)
"""v1-e09-t73's dev trial: prod's saved answers, with `card.select_again` asked about `pf-033`."""

COMMITTED_REPORTS_REPRODUCE: Final = {
    "card.select-1.0.0+card.markup-1.0.0__anthropic.claude-haiku-4-5-20251001-v1-0.json": DOES_NOT_REPLAY,
    f"{BASELINE_STEM}.json": DOES_NOT_REPLAY,
    f"{ROUND_ONE_SONNET_4_6}.json": DOES_NOT_REPLAY,
    f"{ROUND_ONE_SONNET_4_6}__dev.json": DOES_NOT_REPLAY,
    f"{ROUND_ONE_SONNET_4_6}__dev__replayed.json": DOES_NOT_REPLAY,
    f"{ROUND_ONE_SONNET_4_6}__held-out.json": DOES_NOT_REPLAY,
    f"{ROUND_ONE_SONNET_4_6}__held-out__replayed.json": DOES_NOT_REPLAY,
    f"{ROUND_TWO_SONNET_4_6}__dev.json": DOES_NOT_REPLAY,
    f"{ROUND_TWO_SONNET_4_6}__dev__replayed.json": DOES_NOT_REPLAY,
    "card.select-1.1.0+card.markup-1.1.0__claude-sonnet-5-5__dev.json": DOES_NOT_REPLAY,
    "card.select-1.1.0+card.markup-1.1.0__claude-sonnet-5-5.json": DOES_NOT_REPLAY,
    f"card.select-1.1.0+card.markup-1.1.0__claude-sonnet-5-5{HYBRID_MARKUP}.json": DOES_NOT_REPLAY,
    f"card.select-1.3.0+card.markup-1.1.0__claude-sonnet-5-5{HYBRID_MARKUP}.json": DOES_NOT_REPLAY,
    f"card.select-1.3.0+card.markup-1.1.0__claude-sonnet-5-5@high{HYBRID_MARKUP}.json": DOES_NOT_REPLAY,
    f"card.select-1.2.0+card.markup-1.1.0__claude-sonnet-5-5{HYBRID_MARKUP}.json": DOES_NOT_REPLAY,
    f"card.select-1.2.0+card.markup-1.1.0__claude-sonnet-5-5@high{HYBRID_MARKUP}.json": DOES_NOT_REPLAY,
    "card.select-1.1.0+card.markup-1.3.0__claude-sonnet-5-5.json": DOES_NOT_REPLAY,
    **{f"{TYPE_GUIDANCE_SAMPLE}{number}.json": REPRODUCES for number in (1, 2, 3)},
    **{f"{TYPE_GUIDANCE_BASELINE_SAMPLE}{number}.json": DOES_NOT_REPLAY for number in (1, 2, 3)},
    **{name: DOES_NOT_REPLAY if "card.select-1.2.0" in name else REPRODUCES for name in SONNET_5_6_MEASURED},
    **dict.fromkeys((*MARKUP_BY_OFFSET, *MARKUP_BY_NUMBER), REPRODUCES),
    **dict.fromkeys((*RIGHT_SENTENCES_REPAIRED, *RIGHT_SENTENCES_NOT_REPAIRED), REPRODUCES),
    **dict.fromkeys((*WHOLE_SENTENCES, *EVERY_WORD_ASKED_AGAIN), REPRODUCES),
    **dict.fromkeys(CHOOSES_WHOLE_SENTENCES, REPRODUCES),
    PRODS_BASELINE_ON_GOLDEN_2: REPRODUCES,
    ONE_PASSAGE_PAIR_DEV: REPRODUCES,
    ONE_PASSAGE_PAIR_ALL: REPRODUCES,
    MARKUP_BY_NUMBER_ON_PRODS_CUTS: REPRODUCES,
    PRODS_CUTS_EXPLANATIONS_SHORTENED: REPRODUCES,
    **dict.fromkeys((*PRODS_STATE_ON_GOLDEN_3, *DEVS_STATE_ON_GOLDEN_3, *NEWER_MODEL_ON_DEV), REPRODUCES),
    **dict.fromkeys(ASKED_FOR_ONE_PASSAGE, REPRODUCES),
    PRODS_STATE_ASKED_AGAIN: REPRODUCES,
}
"""Every committed card span report, and what this checkout's `--as-recorded` replay of it is.

* **Reproduces:** replayed and compared figure for figure: 60. All but fifteen are on card.select 1.4.0 given
  the coach's type, whose prompt asks for one stretch of whole paragraphs: the three samples of v1-e09-t17's
  guidance arm, v1-e09-t36's three on 1.4.0, v1-e09-t18's six, v1-e09-t26's nine, v1-e09-t45's nine,
  v1-e09-t58's three on pf-010, v1-e09-t39's three of dev's state, v1-e09-t63's three
  and v1-e09-t54's six. The others are prod's
  1.1.0 on version 2 of the golden set (v1-e09-t48), recorded after v1-e09-t43 joined its cuts, 1.1.1 on the
  dev cards and on all 30 (v1-e09-t49), and prod's cuts marked up with 2.0.0 (v1-e09-t55), again with long
  explanations shortened (v1-e09-t62), policy-015 of them asked about again three times (v1-e09-t58), and
  three times on version 3 (v1-e09-t39), those three with pf-033 asked about for one passage (v1-e09-t73) and
  the first of them with the second question on (v1-e09-t68).
* **A record that does not replay from this checkout, for its markup repairs** (v1-e09-t23, the PM's
  rulings Q4 A and Q5 A of 2026-12-17): 13. Each made a card.markup repair that carried
  `MarkupSuggestion`'s schema from before v1-e09-t13, which raised the span cap to 300 and reworded
  underline and highlight; a repair's cassette key covers its variables, the schema among them, so none
  of their markup repairs is answered. They include the split-all 1.1.0 report on version 1 that
  v1-e09-t11 promoted (replayed again by v1-e09-t10), v1-e09-t09's three records cut
  before the markup snap and merge with their replayed reports, the hybrid of v1-e09-t12, and
  v1-e09-t16's four candidates, dev's 1.2.0 at high among them. Nothing was re-recorded: v1-e09-t17's
  1.2.0-high baseline samples are the current-schema measurement of dev's configuration.
* **A record that does not replay from this checkout, for its cuts alone** (v1-e09-t25, the PM's rulings
  Q1 B and Q2 A of 2026-12-17): 7. Haiku 4.5's 1.0.0 baseline, Sonnet 5.5's dev and split-all reports at
  medium effort, v1-e09-t13's candidate, and v1-e09-t17's three 1.2.0-high baseline samples. Each has a
  card cut partway through a paragraph (COMMITTED_REPORTS_CUT_PARTWAY); this checkout moves the cut and
  asks card.markup about the moved one, which no cassette answers. Eleven of the 13 have such a card too.
* **A record that does not replay from this checkout, for its joined cuts alone** (v1-e09-t43): 5, the ones
  of v1-e09-t36's eight on card.select 1.2.0. Each has a card cut as several passages
  (COMMITTED_REPORTS_CUT_AS_SEVERAL_PASSAGES), which this checkout joins into one. All 20 above have one too.
* **A record, replayed beside it** (v1-e09-t10): none since v1-e09-t13. v1-e09-t09's records were.
"""

BEFORE_T13_MARKUP_SCHEMA: Final = (
    "its card.markup repairs carried MarkupSuggestion's answer schema from before v1-e09-t13; every call "
    "it made replays from 54f73ad, dev before v1-e09-t13's merge (v1-e09-t23, verified for each)"
)
CUT_PARTWAY_THROUGH_A_PARAGRAPH: Final = (
    "a card in it was cut partway through a paragraph, which this checkout moves to the paragraph's edge; "
    "every call it made replays from c93d294, dev before v1-e09-t25's merge (v1-e09-t25, verified for each)"
)
CUT_AS_SEVERAL_PASSAGES: Final = (
    "a card in it was cut as several passages, which this checkout joins into one; every call it made "
    "replays from d17cd2c, dev before v1-e09-t43's merge (v1-e09-t43, verified for each)"
)
COMMITTED_REPORTS_CUT_PARTWAY: Final = {
    "card.select-1.0.0+card.markup-1.0.0__anthropic.claude-haiku-4-5-20251001-v1-0.json": 10,
    f"{BASELINE_STEM}.json": 10,
    f"{ROUND_ONE_SONNET_4_6}.json": 2,
    f"{ROUND_ONE_SONNET_4_6}__dev.json": 1,
    f"{ROUND_ONE_SONNET_4_6}__dev__replayed.json": 1,
    f"{ROUND_ONE_SONNET_4_6}__held-out.json": 1,
    f"{ROUND_ONE_SONNET_4_6}__held-out__replayed.json": 1,
    f"{ROUND_TWO_SONNET_4_6}__dev.json": 1,
    f"{ROUND_TWO_SONNET_4_6}__dev__replayed.json": 1,
    "card.select-1.1.0+card.markup-1.1.0__claude-sonnet-5-5__dev.json": 1,
    "card.select-1.1.0+card.markup-1.1.0__claude-sonnet-5-5.json": 1,
    f"card.select-1.3.0+card.markup-1.1.0__claude-sonnet-5-5@high{HYBRID_MARKUP}.json": 1,
    f"card.select-1.2.0+card.markup-1.1.0__claude-sonnet-5-5{HYBRID_MARKUP}.json": 1,
    f"card.select-1.2.0+card.markup-1.1.0__claude-sonnet-5-5@high{HYBRID_MARKUP}.json": 3,
    "card.select-1.1.0+card.markup-1.3.0__claude-sonnet-5-5.json": 1,
    f"{TYPE_GUIDANCE_BASELINE_SAMPLE}1.json": 1,
    f"{TYPE_GUIDANCE_BASELINE_SAMPLE}2.json": 2,
    f"{TYPE_GUIDANCE_BASELINE_SAMPLE}3.json": 3,
}
"""How many cards each committed report's run cut partway through a paragraph, measured by replaying its
select cassettes (v1-e09-t25's session report). A report not named here has none, and no such key."""
COMMITTED_REPORTS_CUT_AS_SEVERAL_PASSAGES: Final = {
    "card.select-1.0.0+card.markup-1.0.0__anthropic.claude-haiku-4-5-20251001-v1-0.json": 2,
    f"{BASELINE_STEM}.json": 20,
    f"{ROUND_ONE_SONNET_4_6}.json": 16,
    f"{ROUND_ONE_SONNET_4_6}__dev.json": 9,
    f"{ROUND_ONE_SONNET_4_6}__dev__replayed.json": 9,
    f"{ROUND_ONE_SONNET_4_6}__held-out.json": 7,
    f"{ROUND_ONE_SONNET_4_6}__held-out__replayed.json": 7,
    f"{ROUND_TWO_SONNET_4_6}__dev.json": 8,
    f"{ROUND_TWO_SONNET_4_6}__dev__replayed.json": 8,
    "card.select-1.1.0+card.markup-1.1.0__claude-sonnet-5-5__dev.json": 9,
    "card.select-1.1.0+card.markup-1.1.0__claude-sonnet-5-5.json": 15,
    f"card.select-1.1.0+card.markup-1.1.0__claude-sonnet-5-5{HYBRID_MARKUP}.json": 16,
    f"card.select-1.3.0+card.markup-1.1.0__claude-sonnet-5-5{HYBRID_MARKUP}.json": 13,
    f"card.select-1.3.0+card.markup-1.1.0__claude-sonnet-5-5@high{HYBRID_MARKUP}.json": 17,
    f"card.select-1.2.0+card.markup-1.1.0__claude-sonnet-5-5{HYBRID_MARKUP}.json": 7,
    f"card.select-1.2.0+card.markup-1.1.0__claude-sonnet-5-5@high{HYBRID_MARKUP}.json": 4,
    "card.select-1.1.0+card.markup-1.3.0__claude-sonnet-5-5.json": 14,
    f"{TYPE_GUIDANCE_BASELINE_SAMPLE}1.json": 5,
    f"{TYPE_GUIDANCE_BASELINE_SAMPLE}2.json": 4,
    f"{TYPE_GUIDANCE_BASELINE_SAMPLE}3.json": 4,
    f"card.select-1.2.0+card.markup-1.1.0__claude-sonnet-5-6{HYBRID_MARKUP}__dev.json": 10,
    f"card.select-1.2.0+card.markup-1.1.0__claude-sonnet-5-6@high{HYBRID_MARKUP}__dev.json": 14,
    f"card.select-1.2.0+card.markup-1.1.0__claude-sonnet-5-6@high{HYBRID_MARKUP}__held-out.json": 5,
    f"card.select-1.2.0+card.markup-1.1.0__claude-sonnet-5-5@high{HYBRID_MARKUP}__dev__sample-4.json": 3,
    f"card.select-1.2.0+card.markup-1.1.0__claude-sonnet-5-5@high{HYBRID_MARKUP}__held-out__sample-4.json": 1,
}
"""The same for its cards cut as several passages (v1-e09-t43's session report)."""

SELECTION_SCHEMA: Final = "d2012ad0437ec219d840e5c1c2ffb3ec80d5c2080f0b988329151ee670498a2d"
"""`CardSelection`'s schema as a repair carries it, unchanged since v1-e05-t06 (from the cassettes)."""
MARKUP_SCHEMA_SINCE_T13: Final = "cb8da6363a675bc395f8d83aceead8674c3242b143adfa81d706e762e6e24007"
"""`MarkupSuggestion`'s schema as a repair carries it since v1-e09-t13 (from the cassettes)."""
MARKUP_SCHEMA_BEFORE_T13: Final = "c55a434a52fc27e1684afb38c985399f42505941d9c652a0ac339f0bddff74b3"
"""`MarkupSuggestion`'s schema as a repair carried it before v1-e09-t13 (from the cassettes)."""
LABELLED_MARKUP_SCHEMA: Final = "df5e1bb631b6881181d1465d24eae945bd20732df65ab6ddb796979e972e5e0b"
"""`LabelledMarkup`'s schema, what a repair of card.markup 2.0.0 carries (from the cassettes)."""
_BOTH_BEFORE_T13: Final = {"card.markup": MARKUP_SCHEMA_BEFORE_T13, "card.select": SELECTION_SCHEMA}
_MARKUP_BEFORE_T13: Final = {"card.markup": MARKUP_SCHEMA_BEFORE_T13}

COMMITTED_REPORTS_REPAIR_SCHEMAS: Final = {
    "card.select-1.0.0+card.markup-1.0.0__anthropic.claude-haiku-4-5-20251001-v1-0.json": {
        "card.select": SELECTION_SCHEMA
    },
    f"{BASELINE_STEM}.json": _BOTH_BEFORE_T13,
    f"{ROUND_ONE_SONNET_4_6}.json": _BOTH_BEFORE_T13,
    f"{ROUND_ONE_SONNET_4_6}__dev.json": _BOTH_BEFORE_T13,
    f"{ROUND_ONE_SONNET_4_6}__dev__replayed.json": _BOTH_BEFORE_T13,
    f"{ROUND_ONE_SONNET_4_6}__held-out.json": _BOTH_BEFORE_T13,
    f"{ROUND_ONE_SONNET_4_6}__held-out__replayed.json": _BOTH_BEFORE_T13,
    f"{ROUND_TWO_SONNET_4_6}__dev.json": _BOTH_BEFORE_T13,
    f"{ROUND_TWO_SONNET_4_6}__dev__replayed.json": _BOTH_BEFORE_T13,
    "card.select-1.1.0+card.markup-1.1.0__claude-sonnet-5-5__dev.json": {},
    "card.select-1.1.0+card.markup-1.1.0__claude-sonnet-5-5.json": {},
    f"card.select-1.1.0+card.markup-1.1.0__claude-sonnet-5-5{HYBRID_MARKUP}.json": _MARKUP_BEFORE_T13,
    f"card.select-1.3.0+card.markup-1.1.0__claude-sonnet-5-5{HYBRID_MARKUP}.json": _MARKUP_BEFORE_T13,
    f"card.select-1.3.0+card.markup-1.1.0__claude-sonnet-5-5@high{HYBRID_MARKUP}.json": (_MARKUP_BEFORE_T13),
    f"card.select-1.2.0+card.markup-1.1.0__claude-sonnet-5-5{HYBRID_MARKUP}.json": _BOTH_BEFORE_T13,
    f"card.select-1.2.0+card.markup-1.1.0__claude-sonnet-5-5@high{HYBRID_MARKUP}.json": (_MARKUP_BEFORE_T13),
    "card.select-1.1.0+card.markup-1.3.0__claude-sonnet-5-5.json": {"card.markup": MARKUP_SCHEMA_SINCE_T13},
    **dict.fromkeys(TYPE_GUIDANCE_SAMPLES, {"card.markup": MARKUP_SCHEMA_SINCE_T13}),
    **dict.fromkeys(SONNET_5_6_MEASURED, {"card.markup": MARKUP_SCHEMA_SINCE_T13}),
    **dict.fromkeys(MARKUP_BY_OFFSET, {"card.markup": MARKUP_SCHEMA_SINCE_T13}),
    **{
        name: {"card.markup": LABELLED_MARKUP_SCHEMA}
        if "claude-sonnet-5-5__dev" in name and "sample-5" in name
        else {}
        for name in CHOOSES_WHOLE_SENTENCES
    },
    **dict.fromkeys((*MARKUP_BY_NUMBER, *RIGHT_SENTENCES_REPAIRED), {"card.markup": LABELLED_MARKUP_SCHEMA}),
    **dict.fromkeys(
        (
            *RIGHT_SENTENCES_NOT_REPAIRED,
            *WHOLE_SENTENCES,
            *EVERY_WORD_ASKED_AGAIN,
            *DEVS_STATE_ON_GOLDEN_3,
            *NEWER_MODEL_ON_DEV,
        ),
        {},
    ),
    PRODS_BASELINE_ON_GOLDEN_2: {"card.markup": MARKUP_SCHEMA_SINCE_T13, "card.select": SELECTION_SCHEMA},
    ONE_PASSAGE_PAIR_DEV: {"card.markup": LABELLED_MARKUP_SCHEMA, "card.select": SELECTION_SCHEMA},
    ONE_PASSAGE_PAIR_ALL: {"card.markup": LABELLED_MARKUP_SCHEMA, "card.select": SELECTION_SCHEMA},
    MARKUP_BY_NUMBER_ON_PRODS_CUTS: {"card.markup": LABELLED_MARKUP_SCHEMA, "card.select": SELECTION_SCHEMA},
    PRODS_CUTS_EXPLANATIONS_SHORTENED: {
        "card.markup": LABELLED_MARKUP_SCHEMA,
        "card.select": SELECTION_SCHEMA,
    },
    **dict.fromkeys(
        (*PRODS_STATE_ON_GOLDEN_3, PRODS_STATE_ASKED_AGAIN),
        {"card.markup": LABELLED_MARKUP_SCHEMA, "card.select": SELECTION_SCHEMA},
    ),
    **{
        name: {"card.select": SELECTION_SCHEMA}
        if "sample-2" in name
        else {"card.markup": LABELLED_MARKUP_SCHEMA, "card.select": SELECTION_SCHEMA}
        for name in ASKED_FOR_ONE_PASSAGE
    },
}
"""The answer schemas each committed report's repairs carried, by the prompt repaired, written by hand from
the operator's cassettes: each root's `model.repair` cassettes by `failed_prompt` and the SHA-256 of their
`json_schema` (v1-e09-t23's session report, the cassette table). A report with no repair carries none."""


COMMITTED_REPORTS_THAT_DO_NOT_REPLAY: Final = {
    name: (
        BEFORE_T13_MARKUP_SCHEMA
        if COMMITTED_REPORTS_REPAIR_SCHEMAS[name].get("card.markup") == MARKUP_SCHEMA_BEFORE_T13
        else CUT_PARTWAY_THROUGH_A_PARAGRAPH
        if name in COMMITTED_REPORTS_CUT_PARTWAY
        else CUT_AS_SEVERAL_PASSAGES
    )
    for name, state in COMMITTED_REPORTS_REPRODUCE.items()
    if state is DOES_NOT_REPLAY
}
"""Why each committed report that does not replay from this checkout does not: a record, with its reason.
A report with several reasons stands under the oldest one."""


def test_every_committed_report_is_listed_with_whether_it_reproduces() -> None:
    assert sorted(path.name for path in harness.DEFAULT_REPORTS.glob("*.json")) == sorted(
        COMMITTED_REPORTS_REPRODUCE
    )
    assert sorted(COMMITTED_REPORTS_REPAIR_SCHEMAS) == sorted(COMMITTED_REPORTS_REPRODUCE)


@pytest.mark.parametrize("name", sorted(COMMITTED_REPORTS_REPRODUCE))
def test_which_committed_reports_reproduce_from_this_checkout(name: str) -> None:
    path = harness.DEFAULT_REPORTS / name
    assert path.is_file()
    assert harness.replay_state(harness.recorded_replay(path)) is COMMITTED_REPORTS_REPRODUCE[name]


@pytest.mark.parametrize("name", sorted(COMMITTED_REPORTS_REPAIR_SCHEMAS))
def test_each_committed_report_records_the_answer_schemas_its_repairs_carried(name: str) -> None:
    document = json.loads((harness.DEFAULT_REPORTS / name).read_text(encoding="utf-8"))
    expected = COMMITTED_REPORTS_REPAIR_SCHEMAS[name]
    assert document["run"].get("repair_schemas", {}) == expected
    assert ("repair_schemas" in document["run"]) is (document["totals"]["repairs"] > 0)


@pytest.mark.parametrize("name", sorted(COMMITTED_REPORTS_REPRODUCE))
def test_each_committed_report_records_how_many_cards_it_cut_as_this_checkout_cuts_none(name: str) -> None:
    run = json.loads((harness.DEFAULT_REPORTS / name).read_text(encoding="utf-8"))["run"]
    assert run.get("cards_cut_partway_through_a_paragraph") == COMMITTED_REPORTS_CUT_PARTWAY.get(name)
    assert run.get("cards_cut_as_several_passages") == COMMITTED_REPORTS_CUT_AS_SEVERAL_PASSAGES.get(name)


def test_every_committed_report_that_does_not_replay_has_its_reason() -> None:
    """13 for their markup repairs' schema, 7 for a cut partway through a paragraph, 5 for joined cuts
    alone; the other 56 reproduce."""
    reasons = COMMITTED_REPORTS_THAT_DO_NOT_REPLAY
    assert sorted(reasons) == sorted(
        n for n, s in COMMITTED_REPORTS_REPRODUCE.items() if s is DOES_NOT_REPLAY
    )
    assert list(reasons.values()).count(BEFORE_T13_MARKUP_SCHEMA) == 13
    assert list(reasons.values()).count(CUT_PARTWAY_THROUGH_A_PARAGRAPH) == 7
    assert list(reasons.values()).count(CUT_AS_SEVERAL_PASSAGES) == 5


@pytest.mark.parametrize("name", sorted(COMMITTED_REPORTS_THAT_DO_NOT_REPLAY))
def test_a_committed_report_that_does_not_replay_is_refused_before_its_replay(
    name: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Up front, naming every reason it has: no cassette, snapshot or detail folder is read."""
    path = harness.DEFAULT_REPORTS / name
    missing = tmp_path / "not-there"
    arguments = ["--as-recorded", str(path), "--cassettes", str(missing), "--snapshots", str(missing)]
    capsys.readouterr()

    assert harness.main([*arguments, "--detail", str(missing)]) == 2
    err = capsys.readouterr().err
    assert f"{path} does not replay from this checkout" in err
    schema = (
        f"its card.markup repairs carried the answer schema {MARKUP_SCHEMA_BEFORE_T13}, and this checkout's "
        f"carry {MARKUP_SCHEMA_SINCE_T13}"
    )
    assert (schema in err) is (COMMITTED_REPORTS_THAT_DO_NOT_REPLAY[name] == BEFORE_T13_MARKUP_SCHEMA)
    cut_partway = COMMITTED_REPORTS_CUT_PARTWAY.get(name)
    assert (f"its run cut cards partway through a paragraph ({cut_partway})" in err) is (
        cut_partway is not None
    )
    assert f"its run cut cards as several passages ({COMMITTED_REPORTS_CUT_AS_SEVERAL_PASSAGES[name]})" in err
    assert "card.select repairs" not in err
    assert not missing.exists()


@pytest.mark.parametrize(
    "name", sorted(n for n in COMMITTED_REPORTS_REPRODUCE if n.endswith("__replayed.json"))
)
def test_each_committed_replayed_report_stands_beside_the_record_it_replays(name: str) -> None:
    """Offline: the replayed report names its record and this checkout's revision, and was cut on the
    record's route, split and prompts, every one of the record's calls answered from its cassettes."""
    path = harness.DEFAULT_REPORTS / name
    assert path.is_file()
    replayed = json.loads(path.read_text(encoding="utf-8"))
    record_name = name.removesuffix("__replayed.json") + ".json"
    recorded = json.loads((harness.DEFAULT_REPORTS / record_name).read_text(encoding="utf-8"))

    assert replayed["run"].get("replay_of") == record_name
    assert replayed["run"]["mode"] == "replay"
    assert replayed["run"]["markup_snap_and_merge"] == card_selection.MARKUP_SNAP_AND_MERGE_REVISION
    assert "markup_snap_and_merge" not in recorded["run"]
    for key in ("split", "split_digest", "route_name"):
        assert replayed["run"][key] == recorded["run"][key], key
    for key in ("prompts", "route", "answered_by"):
        assert replayed[key] == recorded[key], key
    assert replayed["totals"]["calls"] == recorded["totals"]["calls"]
    assert path.with_suffix(".md").is_file()


# --------------------------------------------------------------------------------------------
# A candidate routing file: the provider and effort a report measured (v1-e09-t12)
# --------------------------------------------------------------------------------------------

SONNET_5_5: Final = "claude-sonnet-5-5"
"""The model config/candidate_routing.claude-5-5.yaml routes card selection to, on anthropic_api."""


def _candidate_routing(root: Path, effort: str) -> Path:
    """A copy of the candidate routing file at `effort`, with the pricing file beside it, as the
    operator keeps one per effort level outside the checkout."""
    folder = root / f"candidate-routing-effort-{effort}"
    folder.mkdir()
    document = yaml.safe_load((REPO_ROOT / "config" / "candidate_routing.claude-5-5.yaml").read_text("utf-8"))
    document["routes"]["complex_reasoning"]["effort"] = effort
    routing_file = folder / "candidate_routing.yaml"
    routing_file.write_text(yaml.safe_dump(document), encoding="utf-8")
    shutil.copyfile(REPO_ROOT / "config" / "model_pricing.yaml", folder / "model_pricing.yaml")
    return routing_file


def test_a_candidate_routing_files_provider_and_effort_are_in_the_report_as_the_gate_matches_them(
    tmp_path: Path,
) -> None:
    world = build_invented_world(tmp_path / "world", model_id=SONNET_5_5)
    routing_file = _candidate_routing(tmp_path, "low")
    assert harness.main(world.cli_arguments("--split", "all", "--routing-file", str(routing_file))) == 0
    # The name says an effort other than medium (v1-e09-t16), so a report at each level keeps its own.
    stem = f"{PINNED}__{SONNET_5_5}@low"
    report = _report(world, stem)
    assert report["route"] == {
        "model_id": "claude-sonnet-5-5",
        "inference_profile": None,
        "region": None,
        "max_tokens": 16384,
        "temperature": None,
        "provider": "anthropic_api",
        "effort": "low",
    }
    assert report["answered_by"] == ["claude-sonnet-5-5"]
    headline = (world.reports / f"{stem}.md").read_text(encoding="utf-8").splitlines()[2]
    assert headline.startswith(
        "card.select 1.1.0, card.markup 2.0.0, model.repair 1.0.0 on `claude-sonnet-5-5` (provider "
        "`anthropic_api`, route `complex_reasoning`, max_tokens 16384, effort low, temperature the "
        "route's default)."
    )
    import compare_evals  # noqa: PLC0415 - scripts/ is on the path above; the gate's own matcher

    one_set = compare_evals.GoldenSets(1, {1: "a" * 64}, {1: "b" * 64})

    prod_at_low = {"model_id": "claude-sonnet-5-5", "max_tokens": 16384, "temperature": None, "effort": "low"}
    problems = compare_evals.match_problems(
        report, pins={}, lock={}, route=prod_at_low, split_digest="", golden_sets=one_set
    )
    assert [problem for problem in problems if problem.startswith("route.")] == []
    prod_at_medium = {**prod_at_low, "effort": "medium"}
    problems = compare_evals.match_problems(
        report, pins={}, lock={}, route=prod_at_medium, split_digest="", golden_sets=one_set
    )
    assert [problem for problem in problems if problem.startswith("route.")] == [
        "route.effort is 'low'; prod routes complex_reasoning at 'medium'"
    ]


def test_dev_routing_reports_bedrock_and_no_effort(world: InventedWorld) -> None:
    assert harness.main(world.cli_arguments("--split", "all")) == 0
    route = _report(world)["route"]
    assert (route["provider"], route["effort"]) == ("bedrock", None)
    headline = (world.reports / f"{STEM}.md").read_text(encoding="utf-8").splitlines()[2]
    assert (
        "(provider `bedrock`, route `complex_reasoning`, max_tokens 16384, effort the model's default,"
        in headline
    )


def test_an_as_recorded_baseline_takes_provider_and_effort_only_when_the_report_has_them(
    tmp_path: Path,
) -> None:
    baseline = REPO_ROOT / "tests" / "evals" / "baselines" / "card_spans" / f"{BASELINE_STEM}.json"
    assert set(harness.recorded_replay(baseline).route) == {
        "model_id",
        "inference_profile",
        "region",
        "max_tokens",
        "temperature",
    }
    document = json.loads(baseline.read_text(encoding="utf-8"))
    document["route"] = {**document["route"], "provider": "anthropic_api", "effort": "medium"}
    candidate = tmp_path / "candidate.json"
    candidate.write_text(json.dumps(document), encoding="utf-8")
    route = harness.recorded_replay(candidate).route
    assert (route["provider"], route["effort"]) == ("anthropic_api", "medium")


def test_the_last_lines_give_the_cost_and_the_splits_headline_figures(
    world: InventedWorld, capsys: pytest.CaptureFixture[str]
) -> None:
    # The dev split is ld-901 and pf-901. Selection F1: ld 1, pf 2 x (64/117) / (64/117 + 1) = 128/181,
    # macro (1 + 128/181) / 2 = 0.8536. Underline recall: ld 30/30, pf 28/48, macro 0.7917. Read-text
    # completeness: ld 1 of 1 stretch; pf has no read stretch and is not counted. The scripted answers
    # carry no tokens, so the cost is nothing.
    assert harness.main(world.cli_arguments()) == 0
    lines = capsys.readouterr().out.splitlines()
    assert (
        f"{STEM}__dev: cost $0.0000 (0 input, 0 output tokens); dev macro over 2 cards: selection F1 0.854, "
        "underline recall 0.792, read-text completeness 1.000; 0 refused" in lines
    )


# --------------------------------------------------------------------------------------------
# The hybrid: card.select on its own route (v1-e09-t12, the PM's ruling of 2026-12-12)
# --------------------------------------------------------------------------------------------

SONNET_4_6: Final = "anthropic.claude-sonnet-4-6"
HYBRID_STEM: Final = f"{PINNED}__{SONNET_5_5}+{SONNET_4_6}"
"""Both models in the stem, the select prompt's first, so a hybrid report never takes a one-model name."""

SELECT_ON_5_5: Final = {
    "model_id": SONNET_5_5,
    "inference_profile": None,
    "region": None,
    "max_tokens": 16384,
    "temperature": None,
    "provider": "anthropic_api",
    "effort": "medium",
}


def _hybrid_routing(root: Path) -> Path:
    """Dev's routing file with card.select given the candidate's complex_reasoning route at medium, the
    pricing file beside it: the hybrid's routing copy, kept outside the checkout."""
    folder = root / "hybrid-routing"
    folder.mkdir()
    document = yaml.safe_load((REPO_ROOT / "config" / "model_routing.dev.yaml").read_text("utf-8"))
    candidate = yaml.safe_load(
        (REPO_ROOT / "config" / "candidate_routing.claude-5-5.yaml").read_text("utf-8")
    )
    document["prompt_routes"] = {
        "card.select": {**candidate["routes"]["complex_reasoning"], "effort": "medium"}
    }
    routing_file = folder / "hybrid_routing.yaml"
    routing_file.write_text(yaml.safe_dump(document), encoding="utf-8")
    shutil.copyfile(REPO_ROOT / "config" / "model_pricing.yaml", folder / "model_pricing.yaml")
    return routing_file


def _answer_prompt_on(cassettes: Path, prompt_id: str, model_id: str) -> int:
    """Restamp every answer to `prompt_id` under `cassettes` as `model_id`'s; how many were."""
    count = 0
    for path in sorted(cassettes.rglob("*.json")):
        document = json.loads(path.read_text(encoding="utf-8"))
        if document["request"]["prompt"]["prompt_id"] != prompt_id:
            continue
        route = document["response"]["route"]
        route.update(model_id=model_id, provider="anthropic_api", inference_profile=None, region=None)
        path.write_text(json.dumps(document), encoding="utf-8")
        count += 1
    return count


def _hybrid_world(tmp_path: Path) -> tuple[InventedWorld, Path]:
    world = build_invented_world(tmp_path / "world")
    assert _answer_prompt_on(world.cassettes / "complex_reasoning", "card.select", SONNET_5_5) > 0
    return world, _hybrid_routing(tmp_path)


def test_a_hybrid_run_reports_each_prompt_s_route_and_both_models(tmp_path: Path) -> None:
    world, routing_file = _hybrid_world(tmp_path)

    assert harness.main(world.cli_arguments("--split", "all", "--routing-file", str(routing_file))) == 0

    report = _report(world, HYBRID_STEM)
    assert report["route"]["model_id"] == SONNET_4_6
    assert (report["route"]["provider"], report["route"]["effort"]) == ("bedrock", None)
    assert report["prompt_routes"] == {"card.select": SELECT_ON_5_5}
    assert report["answered_by"] == sorted([SONNET_5_5, SONNET_4_6])
    headline = (world.reports / f"{HYBRID_STEM}.md").read_text(encoding="utf-8").splitlines()[2]
    assert (
        "temperature the route's default). card.select on a route of its own: `claude-sonnet-5-5` "
        "(provider `anthropic_api`, max_tokens 16384, effort medium). Split `all`" in headline
    )


def test_the_gate_never_takes_a_hybrid_report_for_prod_s_one_model(tmp_path: Path) -> None:
    """Its route is prod's Sonnet 4.6, but Sonnet 5.5 answered card.select: answered_by says so."""
    world, routing_file = _hybrid_world(tmp_path)
    assert harness.main(world.cli_arguments("--split", "all", "--routing-file", str(routing_file))) == 0
    import compare_evals  # noqa: PLC0415 - scripts/ is on the path above; the gate's own matcher

    one_set = compare_evals.GoldenSets(1, {1: "a" * 64}, {1: "b" * 64})

    prod = {"model_id": SONNET_4_6, "max_tokens": 16384, "temperature": None, "effort": None}
    problems = compare_evals.match_problems(
        _report(world, HYBRID_STEM), pins={}, lock={}, route=prod, split_digest="", golden_sets=one_set
    )
    assert [problem for problem in problems if problem.startswith(("route.", "answered_by"))] == [
        f"answered_by is {sorted([SONNET_5_5, SONNET_4_6])!r}, not [{SONNET_4_6!r}] alone"
    ]


def test_the_gate_takes_a_hybrid_report_for_a_prod_that_routes_its_prompts_the_same(tmp_path: Path) -> None:
    """The report the harness writes, matched on the routing file it ran on, and on one effort away
    (v1-e09-t30)."""
    world, routing_file = _hybrid_world(tmp_path)
    assert harness.main(world.cli_arguments("--split", "all", "--routing-file", str(routing_file))) == 0
    import compare_evals  # noqa: PLC0415 - scripts/ is on the path above; the gate's own matcher

    one_set = compare_evals.GoldenSets(1, {1: "a" * 64}, {1: "b" * 64})

    routed = yaml.safe_load(routing_file.read_text("utf-8"))
    select = routed["prompt_routes"]["card.select"]

    def route_problems(prompt_routes: dict[str, Any]) -> list[str]:
        problems = compare_evals.match_problems(
            _report(world, HYBRID_STEM),
            pins={},
            lock={},
            route=routed["routes"]["complex_reasoning"],
            split_digest="",
            golden_sets=one_set,
            prompt_routes=prompt_routes,
        )
        return [
            problem.split(" ")[0]
            for problem in problems
            if problem.startswith(("route.", "prompt_routes.", "answered_by"))
        ]

    assert route_problems({"card.select": select}) == []
    assert route_problems({"card.select": select | {"effort": "high"}}) == [
        "prompt_routes.card.select.effort"
    ]


def test_a_report_with_no_prompt_routes_has_no_prompt_routes_key(world: InventedWorld) -> None:
    assert harness.main(world.cli_arguments("--split", "all")) == 0
    report = _report(world)
    assert "prompt_routes" not in report
    assert harness.recorded_replay(world.reports / f"{STEM}.json").prompt_routes == {}


def test_a_hybrid_replay_refuses_a_selection_its_prompt_route_did_not_answer(
    world: InventedWorld, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Sonnet 4.6 answered every call in these cassettes: they are not the hybrid's selections."""
    routing_file = _hybrid_routing(tmp_path)

    assert harness.main(world.cli_arguments("--split", "all", "--routing-file", str(routing_file))) == 2
    err = capsys.readouterr().err
    assert f"card.select was answered by {SONNET_4_6}, not by its route's model {SONNET_5_5}" in err
    assert not world.reports.exists()


def test_a_hybrid_recording_goes_on_in_a_root_that_holds_its_own_models_answers(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    world, routing_file = _hybrid_world(tmp_path)
    monkeypatch.setattr(harness, "_recording_router", _router_reached)

    with pytest.raises(RouterReached):
        harness.main(
            world.cli_arguments(
                "--split",
                "all",
                "--routing-file",
                str(routing_file),
                "--model-mode",
                "record",
                "--max-cost",
                "1",
            )
        )


def test_a_hybrid_recording_never_overwrites_another_model_s_selections(
    world: InventedWorld, tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    """Sonnet 4.6's card.select answers fill this root: recording the hybrid's would overwrite them."""
    routing_file = _hybrid_routing(tmp_path)
    monkeypatch.setattr(harness, "_recording_router", _router_reached)

    assert (
        harness.main(
            world.cli_arguments(
                "--split",
                "all",
                "--routing-file",
                str(routing_file),
                "--model-mode",
                "record",
                "--max-cost",
                "1",
            )
        )
        == 2
    )
    assert (
        f"holds card.select answers from {SONNET_4_6}; recording {SONNET_5_5} there"
        in capsys.readouterr().err
    )


def test_a_one_model_recording_never_overwrites_a_hybrid_s_selections(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    world, _ = _hybrid_world(tmp_path)
    monkeypatch.setattr(harness, "_recording_router", _router_reached)

    assert (
        harness.main(world.cli_arguments("--split", "all", "--model-mode", "record", "--max-cost", "1")) == 2
    )
    assert (
        f"holds answers from {SONNET_5_5}; recording {SONNET_4_6} there would overwrite them"
        in capsys.readouterr().err
    )


def test_a_hybrid_report_replays_as_recorded_with_its_prompt_routes(tmp_path: Path) -> None:
    world, routing_file = _hybrid_world(tmp_path)
    assert harness.main(world.cli_arguments("--split", "all", "--routing-file", str(routing_file))) == 0
    report = world.reports / f"{HYBRID_STEM}.json"

    recorded = harness.recorded_replay(report)
    assert recorded.prompt_routes == {"card.select": SELECT_ON_5_5}
    assert harness.main(world.cli_arguments("--as-recorded", str(report))) == 0


def test_the_committed_hybrid_report_names_each_prompt_s_route_and_both_models() -> None:
    """Offline, with no cassette: what an `--as-recorded` replay of the hybrid's split-all report uses."""
    stem = f"card.select-1.1.0+card.markup-1.1.0__{SONNET_5_5}+{SONNET_4_6}"
    path = harness.DEFAULT_REPORTS / f"{stem}.json"
    report = json.loads(path.read_text(encoding="utf-8"))
    recorded = harness.recorded_replay(path)

    assert (recorded.route_name, recorded.route["model_id"], recorded.route["provider"]) == (
        "complex_reasoning",
        SONNET_4_6,
        "bedrock",
    )
    assert recorded.prompt_routes == {"card.select": SELECT_ON_5_5}
    assert recorded.split == "all"
    assert report["answered_by"] == sorted([SONNET_5_5, SONNET_4_6])
    assert recorded.prompts[:2] == harness.checkout_prompts("1.1.0", "1.1.0")[:2]


# --------------------------------------------------------------------------------------------
# A repair is held to the route of the call it repairs; an answer to its route's effort (v1-e09-t16)
# --------------------------------------------------------------------------------------------

SELECT_ON_5_5_HIGH: Final = {**SELECT_ON_5_5, "effort": "high"}


def _hybrid_routing_at(root: Path, effort: str) -> Path:
    """The hybrid's routing copy with card.select's route at `effort`."""
    root.mkdir(parents=True, exist_ok=True)
    routing_file = _hybrid_routing(root)
    document = yaml.safe_load(routing_file.read_text(encoding="utf-8"))
    document["prompt_routes"]["card.select"]["effort"] = effort
    routing_file.write_text(yaml.safe_dump(document), encoding="utf-8")
    return routing_file


def _restamp_effort(cassettes: Path, prompt_id: str, effort: str) -> int:
    """Restamp every answer to `prompt_id` under `cassettes` as given at `effort`; how many were."""
    count = 0
    for path in sorted(cassettes.rglob("*.json")):
        document = json.loads(path.read_text(encoding="utf-8"))
        if document["request"]["prompt"]["prompt_id"] == prompt_id:
            document["response"]["route"]["effort"] = effort
            path.write_text(json.dumps(document), encoding="utf-8")
            count += 1
    return count


def _add_repair_answer(world: InventedWorld, repaired: str, model_id: str, effort: str | None) -> None:
    """A `model.repair` answer for `repaired`, given by `model_id` at `effort`, beside the world's answers:
    a card.select answer refiled as the repair the guard would have sent for it."""
    folder = world.cassettes / "complex_reasoning"
    source = next(
        path
        for path in sorted(folder.rglob("*.json"))
        if json.loads(path.read_text(encoding="utf-8"))["request"]["prompt"]["prompt_id"] == "card.select"
    )
    document = json.loads(source.read_text(encoding="utf-8"))
    document["request"]["prompt"] = {
        "prompt_id": "model.repair",
        "prompt_version": "1.0.0",
        "variables": {"failed_prompt": f"{repaired}@1.1.0"},
    }
    route = document["response"]["route"]
    route.update(model_id=model_id, effort=effort)
    target = folder / "model.repair" / f"{repaired}-invented.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(document), encoding="utf-8")


def test_a_repair_is_held_to_the_route_of_the_prompt_it_repairs() -> None:
    route = {"model_id": SONNET_4_6, "effort": None}
    prompt_routes = {"card.select": SELECT_ON_5_5}

    assert harness.held_to("model.repair", "card.select", route, prompt_routes) == SELECT_ON_5_5
    assert harness.held_to("model.repair", "card.markup", route, prompt_routes) == route
    assert harness.held_to("model.repair", None, route, prompt_routes) == route
    assert harness.held_to("card.select", None, route, prompt_routes) == SELECT_ON_5_5
    assert harness.held_to("card.markup", None, route, prompt_routes) == route
    repair_route = {"model_id": "claude-model-r", "effort": "low"}
    with_repair = {**prompt_routes, "model.repair": repair_route}
    assert harness.held_to("model.repair", "card.markup", route, with_repair) == repair_route
    assert harness.held_to("model.repair", "card.select", route, with_repair) == SELECT_ON_5_5


def test_a_hybrid_recording_goes_on_where_card_select_s_repair_was_answered_on_card_select_s_route(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    world, routing_file = _hybrid_world(tmp_path)
    _add_repair_answer(world, "card.select", SONNET_5_5, "medium")
    monkeypatch.setattr(harness, "_recording_router", _router_reached)

    with pytest.raises(RouterReached):
        harness.main(
            world.cli_arguments(
                "--split",
                "all",
                "--routing-file",
                str(routing_file),
                "--model-mode",
                "record",
                "--max-cost",
                "1",
            )
        )


def test_a_hybrid_recording_stops_where_card_markup_s_repair_was_answered_by_the_select_model(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    world, routing_file = _hybrid_world(tmp_path)
    _add_repair_answer(world, "card.markup", SONNET_5_5, "medium")
    monkeypatch.setattr(harness, "_recording_router", _router_reached)

    assert (
        harness.main(
            world.cli_arguments(
                "--split",
                "all",
                "--routing-file",
                str(routing_file),
                "--model-mode",
                "record",
                "--max-cost",
                "1",
            )
        )
        == 2
    )
    assert f"holds answers from {SONNET_5_5}; recording {SONNET_4_6} there" in capsys.readouterr().err


def test_a_recording_at_one_effort_never_overwrites_the_answers_given_at_another(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    """A cassette's key names neither the model nor the effort: recording card.select at high into a root
    of its medium answers would overwrite them."""
    world, _ = _hybrid_world(tmp_path)
    assert _restamp_effort(world.cassettes / "complex_reasoning", "card.select", "medium") > 0
    routing_file = _hybrid_routing_at(tmp_path / "high", "high")
    monkeypatch.setattr(harness, "_recording_router", _router_reached)

    assert (
        harness.main(
            world.cli_arguments(
                "--split",
                "all",
                "--routing-file",
                str(routing_file),
                "--model-mode",
                "record",
                "--max-cost",
                "1",
            )
        )
        == 2
    )
    assert (
        f"holds card.select answers from {SONNET_5_5} at effort medium; recording {SONNET_5_5} at effort high"
        in capsys.readouterr().err
    )


@pytest.mark.parametrize(
    ("where", "named"),
    [("prompt_routes", "card.select"), ("routes", "complex_reasoning")],
)
def test_a_recording_on_a_claude_route_that_names_no_effort_is_refused_before_a_router_is_built(
    where: str,
    named: str,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The models' own defaults differ (Sonnet 5.5's is high, Sonnet 5.6's medium), and a recording left
    to one says nowhere which effort it measured (v1-e09-t36)."""
    world = build_invented_world(tmp_path)
    source = (
        _hybrid_routing(tmp_path)
        if where == "prompt_routes"
        else REPO_ROOT / "config" / "candidate_routing.claude-5-5.yaml"
    )
    document = yaml.safe_load(source.read_text(encoding="utf-8"))
    del document[where][named]["effort"]
    folder = tmp_path / "no-effort-routing"
    folder.mkdir()
    routing_file = folder / "routing.yaml"
    routing_file.write_text(yaml.safe_dump(document), encoding="utf-8")
    shutil.copyfile(REPO_ROOT / "config" / "model_pricing.yaml", folder / "model_pricing.yaml")
    monkeypatch.setattr(harness, "_recording_router", _router_reached)

    code = harness.main(
        world.cli_arguments(
            "--split",
            "all",
            "--routing-file",
            str(routing_file),
            "--cassettes",
            str(tmp_path / "new-root"),
            "--model-mode",
            "record",
            "--max-cost",
            "1",
        )
    )

    assert code == 2
    assert f"{named} is recorded on {SONNET_5_5} with no effort named" in capsys.readouterr().err


def test_a_replay_refuses_answers_given_at_another_effort_than_its_route_s(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    world, _ = _hybrid_world(tmp_path)
    assert _restamp_effort(world.cassettes / "complex_reasoning", "card.select", "medium") > 0
    routing_file = _hybrid_routing_at(tmp_path / "high", "high")

    assert harness.main(world.cli_arguments("--split", "all", "--routing-file", str(routing_file))) == 2
    assert (
        "card.select was answered at effort medium, not at its route's effort high" in capsys.readouterr().err
    )
    assert not world.reports.exists()


def test_a_report_s_name_says_an_effort_other_than_medium_and_medium_reports_keep_their_names(
    tmp_path: Path,
) -> None:
    world, _ = _hybrid_world(tmp_path)
    assert _restamp_effort(world.cassettes / "complex_reasoning", "card.select", "high") > 0
    routing_file = _hybrid_routing_at(tmp_path / "high", "high")

    assert harness.main(world.cli_arguments("--split", "all", "--routing-file", str(routing_file))) == 0

    stem = f"{PINNED}__{SONNET_5_5}@high+{SONNET_4_6}"
    assert _report(world, stem)["prompt_routes"] == {"card.select": SELECT_ON_5_5_HIGH}
    assert harness.main(world.cli_arguments("--as-recorded", str(world.reports / f"{stem}.json"))) == 0
    assert not (world.reports / f"{HYBRID_STEM}.json").exists()


def _repair_one_selection_on(world: InventedWorld, model_id: str) -> None:
    """Record PF_CARD again with a first selection the guard refuses and a repair that answers, then stamp
    the selection and its repair as `model_id`'s and the markup as Sonnet 4.6's: how the hybrid repairs a
    selection since v1-e09-t16."""
    import asyncio  # noqa: PLC0415

    from debate_core.application.card_selection import CardSelector  # noqa: PLC0415
    from debate_core.application.structured_output import StructuredOutputGuard  # noqa: PLC0415
    from debate_core.integrations.models.model_mode import ModelMode  # noqa: PLC0415
    from debate_core.integrations.models.prompt_registry import PromptRegistry  # noqa: PLC0415
    from debate_core.integrations.models.record_replay import RecordReplayModelRouter  # noqa: PLC0415
    from debate_core.testing.fakes.model_router import ScriptedModelRouter  # noqa: PLC0415

    folder = world.cassettes / "complex_reasoning"
    answers = [PF_CARD.refused_select_answer(), PF_CARD.select_answer(), PF_CARD.markup_answer()]
    router = RecordReplayModelRouter(
        ScriptedModelRouter(answers, model_id=SONNET_4_6),
        mode=ModelMode.RECORD,
        cassette_dir=folder,
        environ={},
    )
    selector = CardSelector(StructuredOutputGuard(router, PromptRegistry.load(REPO_ROOT / "prompts")))
    loaded = world.loaded[PF_CARD.case_id]
    selected = asyncio.run(selector.select(loaded, PF_CARD.need))
    asyncio.run(selector.mark_up(loaded, selected, PF_CARD.need))
    assert _answer_prompt_on(folder, "card.select", model_id) > 0
    assert _answer_prompt_on(folder, "model.repair", model_id) == 1


def test_a_hybrid_replay_holds_card_select_s_repair_to_card_select_s_model(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """The repair went on card.select's route, so Sonnet 5.5 answering it is the hybrid's own answer; the
    same answer held to the class route would be refused as another route's recording."""
    world, routing_file = _hybrid_world(tmp_path)
    _repair_one_selection_on(world, SONNET_5_5)

    assert harness.main(world.cli_arguments("--split", "all", "--routing-file", str(routing_file))) == 0
    report = _report(world, HYBRID_STEM)
    assert report["totals"]["repairs"] == 1
    assert report["answered_by"] == sorted([SONNET_5_5, SONNET_4_6])


def test_a_hybrid_replay_refuses_card_select_s_repair_answered_by_the_class_route_s_model(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    world, routing_file = _hybrid_world(tmp_path)
    _repair_one_selection_on(world, SONNET_5_5)
    assert _answer_prompt_on(world.cassettes / "complex_reasoning", "model.repair", SONNET_4_6) == 1

    assert harness.main(world.cli_arguments("--split", "all", "--routing-file", str(routing_file))) == 2
    assert (
        f"card.select was answered by {SONNET_4_6}, not by its route's model {SONNET_5_5}"
        in capsys.readouterr().err
    )


# --------------------------------------------------------------------------------------------
# A report is named by the models that answer it: a repair by the model of the call it repairs (v1-e09-t13)
# --------------------------------------------------------------------------------------------


def _both_card_prompts_on_5_5(tmp_path: Path) -> tuple[InventedWorld, Path]:
    """The hybrid's world and routing copy with card.markup on card.select's route too: card.markup 1.3.0's
    recording of 2026-12-15, where every call, its repairs included, was answered by Sonnet 5.5."""
    world, routing_file = _hybrid_world(tmp_path)
    assert _answer_prompt_on(world.cassettes / "complex_reasoning", "card.markup", SONNET_5_5) > 0
    document = yaml.safe_load(routing_file.read_text(encoding="utf-8"))
    document["prompt_routes"]["card.markup"] = dict(document["prompt_routes"]["card.select"])
    routing_file.write_text(yaml.safe_dump(document), encoding="utf-8")
    return world, routing_file


def test_a_run_with_both_card_prompts_on_one_model_is_named_by_that_model_alone(tmp_path: Path) -> None:
    """Sonnet 4.6 is the class route's model, but no call of the run goes to it: a repair goes on the route
    of the call it repairs, so the name says Sonnet 5.5 and nothing else."""
    world, routing_file = _both_card_prompts_on_5_5(tmp_path)

    assert harness.main(world.cli_arguments("--split", "all", "--routing-file", str(routing_file))) == 0

    report = _report(world, f"{PINNED}__{SONNET_5_5}")
    assert report["answered_by"] == [SONNET_5_5]
    assert set(report["prompt_routes"]) == {"card.select", "card.markup"}
    assert not (world.reports / f"{HYBRID_STEM}.json").exists()
    assert not (world.reports / f"{PINNED}__{SONNET_5_5}+{SONNET_4_6}.json").exists()


@pytest.mark.parametrize(
    ("prompt_routes", "named"),
    [
        ({}, SONNET_4_6),
        ({"card.select": SELECT_ON_5_5}, f"{SONNET_5_5}+{SONNET_4_6}"),
        ({"card.select": SELECT_ON_5_5, "card.markup": SELECT_ON_5_5}, SONNET_5_5),
        ({"card.select": {**SELECT_ON_5_5, "effort": "high"}}, f"{SONNET_5_5}@high+{SONNET_4_6}"),
        ({"card.markup": SELECT_ON_5_5}, f"{SONNET_4_6}+{SONNET_5_5}"),
        (
            {
                "card.select": SELECT_ON_5_5,
                "card.markup": SELECT_ON_5_5,
                "model.repair": {"model_id": "claude-r"},
            },
            SONNET_5_5,
        ),
        ({"model.repair": {"model_id": "claude-r"}}, f"{SONNET_4_6}+claude-r"),
    ],
    ids=[
        "one-model",
        "the-hybrid",
        "both-card-prompts-on-5-5",
        "the-hybrid-at-high",
        "markup-alone-routed",
        "a-repair-route-no-repair-takes",
        "a-repair-route-both-repairs-take",
    ],
)
def test_a_report_s_name_holds_each_model_a_call_of_the_run_is_sent_to(
    prompt_routes: dict[str, dict[str, Any]], named: str
) -> None:
    route = {"model_id": SONNET_4_6, "effort": None}

    assert harness.stem_model(route, prompt_routes) == named

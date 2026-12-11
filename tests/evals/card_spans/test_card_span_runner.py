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
    PF_CARD,
    PINNED_VERSIONS,
    REPO_ROOT,
    InventedWorld,
    build_invented_world,
    record_versions,
)
from tests.evals.card_spans.metrics import snapshots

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
#: vessels must wait offshore" (28) and "approved a new dredging budget" (26). No coach highlight.
PF_COUNTS: Final = {
    "selection_both": 64,
    "selection_model": 117,
    "selection_coach": 64,
    "underline_both": 28,
    "underline_model": 54,
    "underline_coach": 48,
    "underline_coach_in_selection": 48,
    "highlight_both": 0,
    "highlight_model": 12,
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
        "tangential",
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
        ("card.markup", "1.1.0"),
        ("model.repair", "1.0.0"),
    ]
    assert [prompt["body_sha256"] for prompt in report["prompts"]] == [
        LOCKED["card.select"]["1.1.0"],
        LOCKED["card.markup"]["1.1.0"],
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
    """Dev's routing file with card selection on Haiku 4.5 again, and the committed prices beside it."""
    config = tmp_path / "config-before-the-move"
    config.mkdir()
    document = yaml.safe_load((REPO_ROOT / "config" / "model_routing.dev.yaml").read_text(encoding="utf-8"))
    document["routes"]["complex_reasoning"] = dict(HAIKU_ROUTE_BEFORE_THE_MOVE)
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
}
"""The replay reports of split all, by hand: the two v1-e09-t03 committed (2026-12-03) and 1.1.0's,
which config/promoted.yaml names (v1-e09-t11); the route each was recorded on and its card versions."""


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
        ("card.markup", "1.1.0"),
        ("model.repair", "1.0.0"),
    ], "a run naming no version cuts with the promoted prompts (v1-e09-t11)"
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
    """1.1.0 widens the LD passage, s|ubsidy to vall|ey, to whole words: 59 scored characters, not 56."""
    world = _round_one_world(tmp_path)
    assert harness.main(world.cli_arguments(*ROUND_ONE_OPTIONS)) == 0

    rows = _rows(_report(world, ROUND_ONE_STEM))
    assert rows["ld-901"]["counts"]["selection_model"] == 59
    assert rows["ld-901"]["counts"]["selection_both"] == 59
    detail = json.loads((world.detail / ROUND_ONE_STEM / "detail.json").read_text(encoding="utf-8"))
    moved = {row["case_ids"][0]: row["snap_moved_boundaries"] for row in detail["cards"]}
    assert moved == {"ld-901": 2, "pf-901": 0}


def test_the_same_answer_at_1_0_0_is_cut_as_answered_and_the_snap_moves_nothing(tmp_path: Path) -> None:
    world = build_invented_world(
        tmp_path, (LD_INSIDE_WORDS_CARD,), {"ld-901": "dev"}, versions=BASELINE_VERSIONS
    )
    assert harness.main(world.cli_arguments(*BASELINE_OPTIONS)) == 0

    assert _rows(_report(world, f"{BASELINE_STEM}__dev"))["ld-901"]["counts"]["selection_model"] == 56
    detail = json.loads((world.detail / f"{BASELINE_STEM}__dev" / "detail.json").read_text(encoding="utf-8"))
    assert [row["snap_moved_boundaries"] for row in detail["cards"]] == [0]


@pytest.mark.parametrize(
    ("versions", "options", "stem", "model_marks", "underline_both"),
    [
        (("1.0.0", "1.0.0"), (), f"{STEM}__dev", (27, 10), 21),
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

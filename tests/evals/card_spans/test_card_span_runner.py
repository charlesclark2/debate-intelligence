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
from tests.evals.card_spans.invented_corpus import (
    CARDS,
    LD_CARD,
    PF_CARD,
    REPO_ROOT,
    InventedWorld,
    build_invented_world,
)
from tests.evals.card_spans.metrics import snapshots

if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))

import run_card_span_eval as harness  # noqa: E402

STEM: Final = "card.select-1.0.0+card.markup-1.0.0__anthropic.claude-haiku-4-5-20251001-v1-0"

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
        ("card.select", "1.0.0"),
        ("card.markup", "1.0.0"),
    ]
    assert report["route"]["model_id"] == "anthropic.claude-haiku-4-5-20251001-v1:0"
    assert report["route"]["max_tokens"] == 8192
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
    world: InventedWorld, capsys: pytest.CaptureFixture[str]
) -> None:
    """Haiku's answers filed under deep_audit would be scored as Sonnet's: the run stops instead."""
    shutil.copytree(world.cassettes / "complex_reasoning", world.cassettes / "deep_audit")
    assert harness.main(world.cli_arguments("--route", "deep_audit")) == 2
    assert "not by the route's model anthropic.claude-sonnet-4-6" in capsys.readouterr().err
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

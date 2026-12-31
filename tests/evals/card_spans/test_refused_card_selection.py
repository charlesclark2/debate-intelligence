"""The selection of a card whose markup was refused is scored too, beside today's metrics (v1-e09-t38).

Offline, over the invented corpus. The LD card is accepted and selects what the coach did: F1 1. The PF
card's selection is the coach's paragraph 2 (64 scored characters) and paragraph 3 (53), so 64/117, 1 and
128/181, once its first edge is moved from inside paragraph 2 to that paragraph's start.
"""

from __future__ import annotations

import argparse
import copy
import json
import sys
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path
from typing import Any, Final

import pytest
from tests.evals.card_spans.invented_corpus import (
    LD_CARD,
    MODEL_ID,
    PF_CARD,
    REPO_ROOT,
    InventedCard,
    InventedWorld,
    as_priced_when_recorded,
    build_invented_world,
)
from tests.evals.card_spans.metrics import snapshots

from debate_core.evidence import far_passages
from debate_core.integrations.models.model_mode import ModelMode
from debate_core.integrations.models.record_replay import RecordReplayModelRouter
from debate_core.testing.fakes.model_router import ScriptedModelRouter

if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))

import compare_card_span_reports as comparison  # noqa: E402
import run_card_span_eval as harness  # noqa: E402

STEM: Final = "card.select-1.1.0+card.markup-2.0.0__anthropic.claude-sonnet-4-6__dev"
KEY: Final = "selection_before_markup"
SHOWN: Final = "before markup"
PF_F1: Final = 128 / 181
PARTWAY: Final = ((2, 8, 3, None),)
"""Paragraph 2 from "dredging" on, and paragraph 3: an answer the cut moves to whole paragraphs."""
MARKUP_REFUSED: Final = replace(PF_CARD, model_passages=PARTWAY, refuse_markup=True)
NOTHING: Final = {"precision": 0.0, "recall": 0.0, "f1": 0.0}


def _world(root: Path, pf: InventedCard) -> InventedWorld:
    return build_invented_world(root, (LD_CARD, pf), {"ld-901": "dev", "pf-901": "dev"})


@pytest.fixture
def refused(tmp_path: Path) -> InventedWorld:
    return _world(tmp_path / "refused", MARKUP_REFUSED)


def _replayed(world: InventedWorld, stem: str = STEM, *options: str) -> dict[str, Any]:
    assert harness.main(world.cli_arguments(*options)) == 0
    return json.loads((world.reports / f"{stem}.json").read_text(encoding="utf-8"))


def _pf(report: dict[str, Any]) -> dict[str, Any]:
    [row] = [row for row in report["cards"] if row["case_ids"] == ["pf-901"]]
    return row


def _markdown(world: InventedWorld) -> str:
    return (world.reports / f"{STEM}.md").read_text(encoding="utf-8")


def _without(value: Any, key: str) -> Any:
    """`value` with every `key` in it left out, as a report made before this task has none."""
    if isinstance(value, dict):
        return {name: _without(held, key) for name, held in value.items() if name != key}
    return [_without(held, key) for held in value] if isinstance(value, list) else value


def _rewrite(path: Path, change: Callable[[Any], Any]) -> bytes:
    path.write_text(json.dumps(change(json.loads(path.read_text(encoding="utf-8")))), encoding="utf-8")
    return path.read_bytes()


# --------------------------------------------------------------------------------------------
# The row and the second mean
# --------------------------------------------------------------------------------------------


def test_a_card_whose_markup_was_refused_has_its_moved_selection_scored_beside_todays_zeros(
    refused: InventedWorld, capsys: pytest.CaptureFixture[str]
) -> None:
    report = _replayed(refused)
    row, cell = _pf(report), report["aggregates"]["dev"]["overall"]

    assert row[KEY] == {
        "precision": pytest.approx(64 / 117),
        "recall": 1.0,
        "f1": pytest.approx(PF_F1),
    }
    assert cell[KEY]["f1"] == pytest.approx((1 + PF_F1) / 2)
    assert cell[KEY]["precision"] == pytest.approx((1 + 64 / 117) / 2)
    assert report["aggregates"]["dev"]["by_event"]["PF"][KEY]["f1"] == pytest.approx(PF_F1)

    assert (row["refused"], cell["refused"]) == (["MODEL_OUTPUT_INVALID"], 1)
    assert set(row["scores"].values()) == {0.0, None}
    assert (row["counts"]["selection_both"], row["counts"]["selection_model"]) == (0, 0)
    assert (cell["macro"]["selection_f1"], cell["macro"]["underline_recall"]) == (0.5, 0.5)

    [figures] = [line for line in capsys.readouterr().out.splitlines() if "dev macro over" in line]
    assert "selection F1 0.500, " in figures
    assert figures.endswith("; 1 refused; selection F1 before markup 0.854")
    headline = _markdown(refused).split("## Headline (macro)")[1].split("## Pooled")[0]
    assert "| Selection F1 before markup |" in headline
    assert "| 0.854 |" in headline


def test_the_selection_scored_is_the_second_answers_when_the_run_asked_for_one_passage(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The first answer holds all three paragraphs; the second, kept, is the third alone, the coach's here."""
    monkeypatch.setattr(far_passages, "FAR_APART_CHARACTERS", 40)
    card = replace(PF_CARD, coach_segments=(3,), coach_underline=((3, "approved a new dredging budget"),))
    world = _world(tmp_path / "first", replace(card, model_passages=((1, 0, 1, None), (3, 0, 3, None))))
    second = replace(card, model_passages=((3, 0, 3, None),)).select_answer()
    refusal = PF_CARD.refused_markup_answer()
    model = ScriptedModelRouter([second, refusal, refusal], model_id=MODEL_ID)

    def router(_: argparse.Namespace, __: Any, cassettes: Path) -> RecordReplayModelRouter:
        return RecordReplayModelRouter(model, mode=ModelMode.RECORD, cassette_dir=cassettes, environ={})

    monkeypatch.setattr(harness, "_recording_router", router)
    again = ("--select-again-version", "1.0.0", "--cassettes", str(tmp_path / "again"))
    recording = ("--model-mode", "record", "--max-cost", "1", "--reuse", str(world.cassettes))
    assert harness.main(world.cli_arguments(*recording, *again)) == 0
    stem = STEM.replace("+card.markup", "+card.select_again-1.0.0+card.markup")
    row = _pf(_replayed(world, stem, *again))

    assert (row["second_selection"], row["refused"]) == ("kept", ["MODEL_OUTPUT_INVALID"])
    assert row[KEY] == {"precision": 1.0, "recall": 1.0, "f1": 1.0}
    assert row["scores"]["selection_f1"] == 0.0


@pytest.mark.parametrize(
    ("pf", "reason", "selection"),
    [
        (replace(PF_CARD, refuse_selection=True), ["MODEL_OUTPUT_INVALID"], NOTHING),
        (replace(PF_CARD, need_alignment="tangential"), ["EVIDENCE_DOES_NOT_SUPPORT_NEED"], NOTHING),
        (PF_CARD, [], {"precision": pytest.approx(64 / 117), "recall": 1.0, "f1": pytest.approx(PF_F1)}),
    ],
    ids=["card-select-refused", "need-not-supported", "accepted"],
)
def test_every_other_card_scores_the_same_in_both_means_and_only_todays_is_shown(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    pf: InventedCard,
    reason: list[str],
    selection: dict[str, Any],
) -> None:
    world = _world(tmp_path, pf)
    report = _replayed(world)
    row, cell = _pf(report), report["aggregates"]["dev"]["overall"]

    assert (row["refused"], row[KEY]) == (reason, selection)
    for name, value in cell[KEY].items():
        assert value == cell["macro"][f"selection_{name}"]
    assert SHOWN not in capsys.readouterr().out
    assert SHOWN not in _markdown(world)


# --------------------------------------------------------------------------------------------
# A report made before the figure
# --------------------------------------------------------------------------------------------


def test_a_report_made_before_the_figure_replays_unedited_and_no_replay_writes_over_it(
    refused: InventedWorld, capsys: pytest.CaptureFixture[str]
) -> None:
    _replayed(refused)
    older = refused.reports / f"{STEM}.json"
    committed = _rewrite(older, lambda report: _without(report, KEY))
    recorded = refused.detail / STEM / harness.RECORD_REPORT_NAME
    recorded.write_bytes(committed)
    capsys.readouterr()

    assert harness.main(refused.cli_arguments("--as-recorded", str(older))) == 0
    out = capsys.readouterr().out
    assert f"this replay reproduces {older}" in out
    assert "this replay reproduces the recording" in out
    assert harness.main(refused.cli_arguments()) == 2
    assert "before a refused card's selection was scored" in capsys.readouterr().out
    assert older.read_bytes() == committed


def _another_row(report: Any) -> Any:
    _pf(report)[KEY]["f1"] = 0.7
    return report


def _another_mean(report: Any) -> Any:
    report["aggregates"]["dev"]["overall"][KEY]["f1"] = 0.7
    return report


def _missing_in_one_row(report: Any) -> Any:
    del _pf(report)[KEY]
    return report


@pytest.mark.parametrize("change", [_another_row, _another_mean, _missing_in_one_row])
def test_a_figure_the_report_holds_and_the_replay_does_not_reproduce_is_a_difference(
    refused: InventedWorld, capsys: pytest.CaptureFixture[str], change: Callable[[Any], Any]
) -> None:
    _replayed(refused)
    report = refused.reports / f"{STEM}.json"
    _rewrite(report, change)

    assert harness.main(refused.cli_arguments("--as-recorded", str(report))) == 2
    assert f"does not reproduce {report}" in capsys.readouterr().out


def test_an_older_report_is_scored_again_into_a_folder_outside_every_checkout(
    refused: InventedWorld,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    expected = _replayed(refused)
    older = refused.reports / f"{STEM}.json"
    committed = _rewrite(older, lambda report: _without(as_priced_when_recorded(report), KEY))
    into = tmp_path / "scored-again"
    again = ("--as-recorded", str(older), "--score-again-into")

    assert harness.main(refused.cli_arguments(*again, str(into))) == 0
    written = json.loads((into / older.name).read_text(encoding="utf-8"))
    assert written["cards"] == as_priced_when_recorded(expected)["cards"], "at the older report's dollars"
    assert written["totals"] == as_priced_when_recorded(expected)["totals"]
    assert written["aggregates"] == expected["aggregates"]
    assert older.read_bytes() == committed

    capsys.readouterr()
    assert harness.main(refused.cli_arguments("--score-again-into", str(into))) == 2
    assert "--score-again-into needs --as-recorded" in capsys.readouterr().err

    (into / older.name).unlink()
    with monkeypatch.context() as patched:
        patched.setattr(snapshots, "_checkouts", lambda repository: [repository.resolve(), into.resolve()])
        assert harness.main(refused.cli_arguments(*again, str(into))) == 2
    assert f"the scored-again report folder {into.resolve()} is inside a checkout" in capsys.readouterr().err
    _rewrite(older, lambda report: {**report, "unsupported_text_rate": 0.5})
    assert harness.main(refused.cli_arguments(*again, str(into))) == 2
    assert not (into / older.name).exists()


# --------------------------------------------------------------------------------------------
# The paired comparison
# --------------------------------------------------------------------------------------------


def test_the_comparison_pairs_the_new_mean_only_when_every_report_has_it(
    refused: InventedWorld, tmp_path: Path
) -> None:
    """The arms select alike, so the new means are equal, and today's differ by the refused card's F1."""
    accepted = _world(tmp_path / "accepted", replace(PF_CARD, model_passages=PARTWAY))
    baseline, candidate = (_replayed(world) for world in (refused, accepted))
    better = copy.deepcopy(candidate)
    _pf(better)[KEY]["f1"] = 1.0
    paths = {}
    reports = {
        "baseline": baseline,
        "candidate": candidate,
        "better": better,
        "older": _without(baseline, KEY),
    }
    for name, report in reports.items():
        paths[name] = tmp_path / f"{name}.json"
        paths[name].write_text(json.dumps(report), encoding="utf-8")

    def compared(ours: str, theirs: str) -> tuple[dict[str, Any], str]:
        assert refused.card_types_file is not None
        result = comparison.compare_reports(
            [paths[ours]], [paths[theirs]], fixtures=refused.fixtures, card_types=refused.card_types_file
        )
        return result, comparison.render(result)

    result, printed = compared("baseline", "candidate")
    assert result["paired"]["selection_f1"]["difference"] == pytest.approx(PF_F1 / 2)
    assert "| Selection F1 before markup | 2 | 0.854 | 0.854 | +0.000 | +0.000 to +0.000 | no |" in printed
    # Two articles: a resample holds PF twice, once or not at all, so the interval is 0 to its whole gain.
    _, printed = compared("baseline", "better")
    assert "| Selection F1 before markup | 2 | 0.854 | 1.000 | +0.146 | +0.000 to +0.293 | no |" in printed

    for ours, theirs in (("older", "candidate"), ("candidate", "older")):
        result, printed = compared(ours, theirs)
        assert "| Selection F1 before markup |" not in printed
        [line] = [line for line in printed.splitlines() if SHOWN in line]
        assert "not compared" in line
        assert "`older`" in line
        assert "`candidate`" not in line
        assert set(result["paired"]) == set(comparison.PAIRED_METRICS)

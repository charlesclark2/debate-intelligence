"""Recording a second arm on the first arm's own cuts, and asking again only what changed (v1-e09-t18).

The PM's ruling Q5 of 2026-12-22: v1-e09-t17's recorded answers stand for every golden card whose question is
the same, and a card whose tag or article changed is asked again in both arms. Offline: the invented corpus,
with a scripted router where the model would be. It answers only as often as each test says it should be
asked, and raises after that.

Word numbers below are counted by hand. LD's paragraph 2: "The"1 "subsidy"2 "program"3 "added"4 "twelve"5
"hundred"6 "seasonal"7 "jobs"8. PF's paragraph 2: "Without"1 "dredging"2 "the"3 "channel"4 "narrows"5 "and"6
"cargo"7 "vessels"8 "must"9 "wait"10 "offshore."11; paragraph 3: "The"1 "port"2 "authority"3 "approved"4 "a"5
"new"6 "dredging"7 "budget"8.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path
from typing import Any, Final

import pytest
from tests.evals.card_spans.card_types import read_card_types
from tests.evals.card_spans.corpus import read_corpus
from tests.evals.card_spans.golden_set import golden_set_digest
from tests.evals.card_spans.invented_corpus import (
    HAIKU_4_5,
    LD_CARD,
    MODEL_ID,
    PF_CARD,
    REPO_ROOT,
    InventedCard,
    InventedWorld,
    build_invented_world,
)

from debate_core.integrations.models.model_mode import ModelMode
from debate_core.integrations.models.record_replay import RecordReplayModelRouter
from debate_core.testing.fakes.model_router import ScriptedModelRouter

if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))

import run_card_span_eval as harness  # noqa: E402

BOTH_DEV: Final = {"ld-901": "dev", "pf-901": "dev"}
OFFSETS_STEM: Final = "card.select-1.1.0+card.markup-1.1.0__anthropic.claude-sonnet-4-6__dev"
LABELS_STEM: Final = "card.select-1.1.0+card.markup-2.0.0__anthropic.claude-sonnet-4-6__dev"
LABELS: Final = ("--markup-version", "2.0.0")
OFFSETS: Final = ("--markup-version", "1.1.0")


def _span(paragraph: int, first: int, last: int, style: str = "underline") -> dict[str, Any]:
    return {
        "paragraph": paragraph,
        "first_sentence": 1,
        "last_sentence": 1,
        "first_word": first,
        "last_word": last,
        "style": style,
        "purpose": None,
    }


LD_LABELS: Final = {
    "spans": [_span(2, 4, 8), _span(2, 7, 8, "highlight")],
    "rationale": "The marks keep the count and what it measures.",
}
PF_LABELS: Final = {
    "spans": [_span(2, 7, 11), _span(3, 4, 8), _span(2, 10, 11, "highlight")],
    "rationale": "The marks keep the delay and the money.",
}


@pytest.fixture
def world(tmp_path: Path) -> InventedWorld:
    return build_invented_world(tmp_path / "invented", (LD_CARD, PF_CARD), BOTH_DEV)


@pytest.fixture
def offsets_world(tmp_path: Path) -> InventedWorld:
    """The same cards marked up by card.markup 1.1.0: the first arm of a comparison with 2.0.0."""
    return build_invented_world(
        tmp_path / "offsets", (LD_CARD, PF_CARD), BOTH_DEV, versions=("1.1.0", "1.1.0")
    )


def _record(
    world: InventedWorld,
    monkeypatch: pytest.MonkeyPatch,
    answers: list[Any],
    into: Path,
    *extra: str,
) -> tuple[int, ScriptedModelRouter]:
    """A recording into `into` with `answers` for a model: the exit code, and the model's own calls."""
    model = ScriptedModelRouter(answers, model_id=MODEL_ID)

    def router(_: argparse.Namespace, __: Any, cassettes: Path) -> RecordReplayModelRouter:
        return RecordReplayModelRouter(model, mode=ModelMode.RECORD, cassette_dir=cassettes, environ={})

    monkeypatch.setattr(harness, "_recording_router", router)
    recording = ("--model-mode", "record", "--max-cost", "1", "--cassettes", str(into))
    return harness.main(world.cli_arguments(*recording, *extra)), model


def _asked(model: ScriptedModelRouter) -> list[str]:
    return [call.prompt.prompt_id for call in model.calls]


def _passages(world: InventedWorld, stem: str) -> dict[str, Any]:
    detail = json.loads((world.detail / stem / "detail.json").read_text(encoding="utf-8"))
    return {row["case_ids"][0]: row["model"]["passages"] for row in detail["cards"]}


def test_a_second_arm_marks_up_the_first_arm_s_own_cuts(
    offsets_world: InventedWorld,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Only card.markup is asked; both arms mark the same passages; and the new root replays alone."""
    assert harness.main(offsets_world.cli_arguments(*OFFSETS)) == 0
    into = tmp_path / "labels"

    code, model = _record(
        offsets_world,
        monkeypatch,
        [LD_LABELS, PF_LABELS],
        into,
        *LABELS,
        "--reuse",
        str(offsets_world.cassettes),
    )

    assert code == 0
    assert _asked(model) == ["card.markup", "card.markup"]
    printed = capsys.readouterr().out
    assert "answers reused: 2 (card.select 2); asked of the model: 2 (card.markup 2)" in printed
    assert _passages(offsets_world, LABELS_STEM) == _passages(offsets_world, OFFSETS_STEM)

    shutil.rmtree(offsets_world.cassettes)
    assert harness.main(offsets_world.cli_arguments("--cassettes", str(into), *LABELS)) == 0
    assert "this replay reproduces the recording" in capsys.readouterr().out


def test_the_same_marks_named_by_number_score_as_they_did_by_offset(
    offsets_world: InventedWorld, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The invented answers name the same words in both formats. A numbered word holds its punctuation, so
    "offshore." has the stop that the offsets left out: 55 underlined characters against 54."""
    assert harness.main(offsets_world.cli_arguments(*OFFSETS)) == 0
    into = tmp_path / "labels"
    _record(
        offsets_world,
        monkeypatch,
        [LD_LABELS, PF_LABELS],
        into,
        *LABELS,
        "--reuse",
        str(offsets_world.cassettes),
    )
    assert harness.main(offsets_world.cli_arguments("--cassettes", str(into), *LABELS)) == 0

    def underlined(stem: str) -> dict[str, tuple[int, int, int]]:
        report = json.loads((offsets_world.reports / f"{stem}.json").read_text(encoding="utf-8"))
        return {
            row["case_ids"][0]: tuple(row["counts"][f"underline_{who}"] for who in ("both", "model", "coach"))
            for row in report["cards"]
        }

    assert underlined(OFFSETS_STEM) == {"ld-901": (30, 30, 30), "pf-901": (28, 54, 48)}
    assert underlined(LABELS_STEM) == {"ld-901": (30, 30, 30), "pf-901": (28, 55, 48)}


def test_only_a_card_with_a_new_tag_is_asked_again(
    world: InventedWorld, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """LD's tag changes, so its cut and its markup are new; PF's answers are the old recording's."""
    retagged = InventedCard(**{**LD_CARD.__dict__, "need": "Orchard aid creates farm work"})
    after = build_invented_world(tmp_path / "repaired", (retagged, PF_CARD), BOTH_DEV)

    code, model = _record(
        after,
        monkeypatch,
        [LD_CARD.select_answer(), LD_CARD.markup_answer()],
        tmp_path / "new",
        "--reuse",
        str(world.cassettes),
    )

    assert code == 0
    assert _asked(model) == ["card.select", "card.markup"]
    assert {call.prompt.variables["research_need"] for call in model.calls} == {
        "Orchard aid creates farm work"
    }


def test_a_refused_answer_is_reused_with_its_repair(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    repaired = InventedCard(**{**LD_CARD.__dict__, "repair_markup": True})
    world = build_invented_world(tmp_path / "offsets", (repaired, PF_CARD), BOTH_DEV)

    code, model = _record(world, monkeypatch, [], tmp_path / "again", "--reuse", str(world.cassettes))

    assert (code, _asked(model)) == (0, [])
    kept = sorted(path.parent.name for path in (tmp_path / "again").rglob("*.json"))
    assert kept == ["card.markup"] * 2 + ["card.select"] * 2 + ["model.repair"]


def test_a_recording_that_stopped_goes_on_from_its_own_root(
    world: InventedWorld, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Its own root as the folder to reuse: nothing is asked twice, and no file is copied onto itself."""
    markup = sorted((world.cassettes / "complex_reasoning" / "card.markup").glob("*.json"))
    lost = next(path for path in markup if "orchard" in path.read_text(encoding="utf-8").lower())
    lost.unlink()

    code, model = _record(
        world, monkeypatch, [LD_CARD.markup_answer()], world.cassettes, "--reuse", str(world.cassettes)
    )

    assert (code, _asked(model)) == (0, ["card.markup"])
    assert lost.is_file()


def test_another_model_s_answers_are_refused_before_any_router_is_built(
    world: InventedWorld, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    others = build_invented_world(tmp_path / "haiku", (LD_CARD, PF_CARD), BOTH_DEV, model_id=HAIKU_4_5)

    code, model = _record(world, monkeypatch, [], tmp_path / "new", "--reuse", str(others.cassettes))

    assert (code, _asked(model)) == (2, [])
    assert "is not a recording on this run's routes" in capsys.readouterr().err
    assert not (tmp_path / "new").exists()


def test_a_folder_with_no_answers_for_the_route_is_refused(
    world: InventedWorld, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    code, _ = _record(world, monkeypatch, [], tmp_path / "new", "--reuse", str(tmp_path / "none"))

    assert code == 2
    assert "holds no cassettes for the complex_reasoning route" in capsys.readouterr().err


def test_a_replay_takes_no_folder_to_reuse(world: InventedWorld, capsys: pytest.CaptureFixture[str]) -> None:
    assert harness.main(world.cli_arguments("--reuse", str(world.cassettes))) == 2
    assert "--reuse is for a recording" in capsys.readouterr().err


def test_a_report_names_its_golden_set_and_a_labelled_run_its_sentence_rule(
    offsets_world: InventedWorld, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert harness.main(offsets_world.cli_arguments(*OFFSETS)) == 0
    into = tmp_path / "labels"
    _record(
        offsets_world,
        monkeypatch,
        [LD_LABELS, PF_LABELS],
        into,
        *LABELS,
        "--reuse",
        str(offsets_world.cassettes),
    )
    assert harness.main(offsets_world.cli_arguments("--cassettes", str(into), *LABELS)) == 0

    def run(stem: str) -> dict[str, Any]:
        return json.loads((offsets_world.reports / f"{stem}.json").read_text(encoding="utf-8"))["run"]

    assert offsets_world.card_types_file is not None
    digest = golden_set_digest(
        read_corpus(offsets_world.fixtures), read_card_types(offsets_world.card_types_file)
    )
    assert (run(OFFSETS_STEM)["golden_set"], run(LABELS_STEM)["golden_set"]) == (digest, digest)
    assert run(LABELS_STEM)["markup_sentence_rule"] == "1"
    assert "markup_sentence_rule" not in run(OFFSETS_STEM)


def test_one_recording_is_scored_as_answered_and_with_its_underlining_grown_to_whole_sentences(
    world: InventedWorld, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """v1-e09-t45. LD underlines 30 of its sentence's 63 scored characters, and PF 29 of 64 and 26 of 53."""
    into = tmp_path / "labels"
    _record(world, monkeypatch, [LD_LABELS, PF_LABELS], into, *LABELS, "--reuse", str(world.cassettes))
    replay = ("--cassettes", str(into))
    grown_stem = f"{LABELS_STEM}__whole-sentences"
    assert harness.main(world.cli_arguments(*replay, *LABELS)) == 0
    assert harness.main(world.cli_arguments(*replay, *LABELS, "--whole-sentences")) == 0

    def counts(stem: str, name: str) -> list[int]:
        report = json.loads((world.reports / f"{stem}.json").read_text(encoding="utf-8"))
        assert report["run"].get("whole_sentences") == (True if stem == grown_stem else None)
        return [row["counts"][name] for row in report["cards"]]

    assert counts(LABELS_STEM, "underline_model") == [30, 55]
    assert counts(grown_stem, "underline_model") == [63, 117]
    assert counts(grown_stem, "highlight_model") == counts(LABELS_STEM, "highlight_model") == [12, 13]

    capsys.readouterr()
    for stem in (LABELS_STEM, grown_stem):
        report = str(world.reports / f"{stem}.json")
        assert harness.main(world.cli_arguments(*replay, "--as-recorded", report)) == 0
        assert f"{stem}: this replay reproduces" in capsys.readouterr().out
    as_answered = str(world.reports / f"{LABELS_STEM}.json")
    assert harness.main(world.cli_arguments("--as-recorded", as_answered, "--whole-sentences")) == 2
    assert "leave --whole-sentences out" in capsys.readouterr().err

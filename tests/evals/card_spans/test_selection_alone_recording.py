"""Recording a selection by itself, to read its cuts before any markup is paid for (v1-e09-t56).

Offline: the invented corpus, with a scripted router where the model would be, which answers only as often as
each test says it should be asked. LD's coach cut paragraphs 2 and 3 of three.

Counted by hand, in scored characters. LD's paragraph 1 is 50, paragraph 2 is 63 and paragraph 3 is 42.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import replace
from pathlib import Path
from typing import Any, Final

import pytest
from tests.evals.card_spans import second_look
from tests.evals.card_spans.invented_corpus import LD_CARD, MODEL_ID, PF_CARD, REPO_ROOT, build_invented_world

from debate_core.integrations.models.model_mode import ModelMode
from debate_core.integrations.models.record_replay import RecordReplayModelRouter
from debate_core.testing.fakes.model_router import ScriptedModelRouter

if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))

import run_card_span_eval as harness  # noqa: E402

LD_016: Final = replace(
    LD_CARD,
    case_id="ld-016",
    coach_segments=(2, 3),
    coach_underline=((2, "added twelve hundred seasonal jobs"), (3, "ignored winter layoffs")),
)
TYPES: Final = {"ld-016": "link", PF_CARD.case_id: "impact"}
OPTIONS: Final = ("--select-version", "1.4.0", "--cuts-only", "--sample", "1")
STEM: Final = "card.select-1.4.0__anthropic.claude-sonnet-4-6__dev__sample-1__cuts"


def _names(*passages: tuple[int, int]) -> dict[str, Any]:
    return {
        "passages": [{"first_paragraph": first, "last_paragraph": last} for first, last in passages],
        "tag": {"text": "Jobs", "argument_role": "link", "need_alignment": "direct", "confidence": 0.9},
        "rationale": "It gives the count.",
        "confidence": 0.9,
    }


def test_a_selection_is_recorded_alone_with_each_type_and_a_refusal_is_a_card_with_no_cut(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """A refused card that ended the run, or was left out, would raise the average it should lower."""
    monkeypatch.setattr(second_look, "NEW_ENDS", {"ld-016": 2})
    cards = (LD_016, PF_CARD)
    world = build_invented_world(
        tmp_path / "world", cards, {card.case_id: "dev" for card in cards}, card_types=TYPES
    )
    beyond = _names((90, 91))
    model = ScriptedModelRouter([_names((1, 1), (3, 3)), beyond, beyond], model_id=MODEL_ID)

    def router(_: argparse.Namespace, __: Any, cassettes: Path) -> RecordReplayModelRouter:
        return RecordReplayModelRouter(model, mode=ModelMode.RECORD, cassette_dir=cassettes, environ={})

    monkeypatch.setattr(harness, "_recording_router", router)
    into = ("--cassettes", str(tmp_path / "alone"))
    record = ("--model-mode", "record", "--max-cost", "1")

    assert harness.main(world.cli_arguments(*OPTIONS, *into, *record)) == 0
    assert harness.main(world.cli_arguments(*OPTIONS, *into)) == 0

    asked = [(call.prompt.prompt_id, call.prompt.prompt_version) for call in model.calls]
    assert asked[:2] == [("card.select", "1.4.0")] * 2
    assert [call.prompt.prompt_id for call in model.calls[2:]] == ["model.repair"]
    assert [call.prompt.variables["card_type"] for call in model.calls[:2]] == ["link", "impact"]
    printed = capsys.readouterr().out
    assert "2 cards, 1 answers named several passages, 1 refused, 0 not one unbroken passage" in printed
    assert "this replay reproduces the recording" in printed
    report = json.loads((world.reports / f"{STEM}.json").read_text(encoding="utf-8"))
    assert [prompt["prompt_id"] for prompt in report["prompts"]] == ["card.select", "model.repair"]
    joined, refused = report["cards"]
    counted = ("selection_both", "selection_model", "selection_coach")
    assert [joined["cut"][name] for name in counted] == [105, 155, 105]
    assert [joined["at_the_coachs_new_end"][name] for name in counted] == [63, 155, 63]
    assert (joined["passages_named"], joined["refused"], joined["one_passage"]) == (2, False, True)
    assert [refused["cut"][name] for name in counted[:2]] == [0, 0]
    assert refused["cut"]["selection_coach"] > 0
    assert (refused["passages_named"], refused["refused"], refused["one_passage"]) == (0, True, True)
    assert (refused["calls"], refused["repairs"]) == (2, 1)

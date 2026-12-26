"""What a report says of answers kept with their explanation shortened, and how a report made before that
rule is still replayed (v1-e09-t62).

Offline: the LD card's saved first selection takes paragraph 2 and ran past the explanation's limit, so it
was refused, and its repair took paragraphs 2 and 3. Its paragraphs hold 63 and 42 scored characters.
"""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path
from typing import Any, Final

import pytest
from tests.evals.card_spans import markup_first_answers
from tests.evals.card_spans.invented_corpus import (
    LD_CARD,
    MODEL_ID,
    PF_CARD,
    REPO_ROOT,
    InventedCard,
    InventedWorld,
    build_invented_world,
)
from tests.evals.card_spans.reused_answers import ReusingRouter

from debate_core.application.card_selection import CardSelector
from debate_core.application.structured_output import StructuredOutputGuard
from debate_core.integrations.models.model_mode import ModelMode
from debate_core.integrations.models.prompt_registry import PromptRegistry
from debate_core.integrations.models.record_replay import RecordReplayModelRouter
from debate_core.testing.fakes.model_router import ScriptedModelRouter

if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))

import run_card_span_eval as harness  # noqa: E402

BEFORE: Final = "card.select-1.1.0+card.markup-2.0.0__anthropic.claude-sonnet-4-6__dev"
SHORTENED: Final = f"{BEFORE}__explanations-shortened"
CUTS_BEFORE: Final = "card.select-1.1.0__anthropic.claude-sonnet-4-6__dev__cuts"
CUTS_SHORTENED: Final = "card.select-1.1.0__anthropic.claude-sonnet-4-6__dev__explanations-shortened__cuts"
REPAIRED_LD_CARD: Final = InventedCard(**{**LD_CARD.__dict__, "model_paragraphs": (2, 3)})
REPAIR: Final = "--repair-long-explanations"


def _refuse_for_length(path: Path) -> None:
    """Rewrites a saved answer as one refused before the rule, for the length of its explanation alone."""
    document = json.loads(path.read_text(encoding="utf-8"))
    response = document["response"]
    document["response"] = {
        "model_id": MODEL_ID,
        "output": {**response["output"], "rationale": "The aid is tied to a count. " * 40},
        "problems": [
            {
                "loc": ["rationale"],
                "type": "string_too_long",
                "msg": "String should have at most 1000 characters",
            }
        ],
        "prompt_id": response["prompt_id"],
        "prompt_version": response["prompt_version"],
        "usage": response["usage"],
    }
    path.write_text(json.dumps(document), encoding="utf-8")


@pytest.fixture
def world(tmp_path: Path) -> InventedWorld:
    """Both cards' answers, with the LD card's first selection refused for length and its repair saved."""
    world = build_invented_world(tmp_path, (LD_CARD, PF_CARD), {"ld-901": "dev", "pf-901": "dev"})
    folder = world.cassettes / "complex_reasoning"
    [selection] = [
        path
        for path in (folder / "card.select").glob("*.json")
        if LD_CARD.need in path.read_text(encoding="utf-8")
    ]
    _refuse_for_length(selection)
    answers = [REPAIRED_LD_CARD.select_answer(), REPAIRED_LD_CARD.markup_answer()]
    model = ScriptedModelRouter(answers, model_id=MODEL_ID)
    recording = RecordReplayModelRouter(model, mode=ModelMode.RECORD, cassette_dir=folder, environ={})
    selector = CardSelector(
        StructuredOutputGuard(
            ReusingRouter(recording, [folder], folder), PromptRegistry.load(REPO_ROOT / "prompts")
        ),
        shortens_explanations=False,
    )
    loaded = world.loaded["ld-901"]
    selected = asyncio.run(selector.select(loaded, LD_CARD.need))
    asyncio.run(selector.mark_up(loaded, selected, LD_CARD.need))
    assert [call.prompt.prompt_id for call in model.calls] == ["model.repair", "card.markup"]
    return world


def _report(world: InventedWorld, stem: str) -> dict[str, Any]:
    return json.loads((world.reports / f"{stem}.json").read_text(encoding="utf-8"))


def _ld(report: dict[str, Any]) -> dict[str, Any]:
    [row] = [row for row in report["cards"] if row["case_ids"] == ["ld-901"]]
    return row


def test_a_report_counts_the_answers_it_kept_and_names_the_rule(
    world: InventedWorld, capsys: pytest.CaptureFixture[str]
) -> None:
    saved = {path: path.read_bytes() for path in world.cassettes.rglob("*.json")}

    assert harness.main(world.cli_arguments()) == 0
    report = _report(world, SHORTENED)

    assert report["run"]["long_explanations"] == {"rule": "1", "shortened": 1}
    assert (_ld(report)["explanations_shortened"], _ld(report)["repairs"]) == (1, 0)
    assert _ld(report)["counts"]["selection_model"] == 63
    assert [row["case_ids"] for row in report["cards"] if "explanations_shortened" in row] == [["ld-901"]]
    assert "1 answer kept with the explanation shortened (rule revision 1)" in capsys.readouterr().out
    markdown = (world.reports / f"{SHORTENED}.md").read_text(encoding="utf-8")
    assert "Explanations shortened: 1 answer whose only fault" in markdown
    assert {path: path.read_bytes() for path in world.cassettes.rglob("*.json")} == saved
    assert harness.main(world.cli_arguments("--as-recorded", str(world.reports / f"{SHORTENED}.json"))) == 0


def test_a_report_made_before_the_rule_reproduces_without_it_and_stands_beside_the_new_one(
    world: InventedWorld, capsys: pytest.CaptureFixture[str]
) -> None:
    assert harness.main(world.cli_arguments(REPAIR)) == 0
    before = world.reports / f"{BEFORE}.json"
    committed, report = before.read_bytes(), _report(world, BEFORE)
    assert "long_explanations" not in report["run"]
    assert (_ld(report)["repairs"], _ld(report)["counts"]["selection_model"]) == (1, 63 + 42)

    assert harness.main(world.cli_arguments("--as-recorded", str(before))) == 0
    assert f"this replay reproduces {before}" in capsys.readouterr().out
    assert harness.main(world.cli_arguments()) == 0

    assert before.read_bytes() == committed
    assert sorted(path.stem for path in world.reports.glob("*.json")) == [BEFORE, SHORTENED]


@pytest.mark.parametrize("options", [(), ("--cuts-only",)], ids=["cards", "cuts-alone"])
def test_a_replay_with_nothing_to_shorten_never_writes_over_a_report_made_before_the_rule(
    tmp_path: Path, options: tuple[str, ...], capsys: pytest.CaptureFixture[str]
) -> None:
    world = build_invented_world(tmp_path, (LD_CARD, PF_CARD), {"ld-901": "dev", "pf-901": "dev"})
    assert harness.main(world.cli_arguments(REPAIR, *options)) == 0
    [report] = world.reports.glob("*.json")
    committed = report.read_bytes()

    assert harness.main(world.cli_arguments(*options)) == 2

    assert "was made with repairing long explanations, and this run with rule revision 1" in (
        capsys.readouterr().out
    )
    assert report.read_bytes() == committed


def test_a_cuts_report_counts_them_too(world: InventedWorld) -> None:
    assert harness.main(world.cli_arguments("--cuts-only", REPAIR)) == 0
    assert harness.main(world.cli_arguments("--cuts-only")) == 0

    before, after = _report(world, CUTS_BEFORE), _report(world, CUTS_SHORTENED)
    assert "long_explanations" not in before["run"]
    assert after["run"]["long_explanations"] == {"rule": "1", "shortened": 1}
    assert [_ld(report)["cut"]["selection_model"] for report in (before, after)] == [63 + 42, 63]
    assert (_ld(after)["explanations_shortened"], _ld(after)["repairs"]) == (1, 0)


def test_a_report_made_with_another_revision_of_the_rule_is_not_replayed_as_this_one_s(
    world: InventedWorld, capsys: pytest.CaptureFixture[str]
) -> None:
    assert harness.main(world.cli_arguments()) == 0
    path = world.reports / f"{SHORTENED}.json"
    document = _report(world, SHORTENED)
    document["run"]["long_explanations"]["rule"] = "0"
    path.write_text(json.dumps(document), encoding="utf-8")

    assert harness.replay_state(harness.recorded_replay(path)) is harness.ReplayState.DOES_NOT_REPLAY
    assert harness.main(world.cli_arguments("--as-recorded", str(path))) == 2
    assert "revision 0 of the rule, and this checkout's is revision 1" in capsys.readouterr().err


def test_a_recording_cannot_be_asked_to_repair_long_explanations(
    world: InventedWorld, capsys: pytest.CaptureFixture[str]
) -> None:
    recording = ("--model-mode", "record", "--max-cost", "1", REPAIR)

    assert harness.main(world.cli_arguments(*recording)) == 2
    assert f"{REPAIR} is for a replay" in capsys.readouterr().err


def test_first_answers_over_the_limit_are_counted_whether_they_were_refused_or_kept(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """A recording made since the rule saves such an answer as any other, its explanation whole."""
    folder = tmp_path / "cassettes" / "complex_reasoning" / "card.markup"
    folder.mkdir(parents=True)
    refused = {
        "output": {"rationale": "x" * 1001},
        "problems": [{"loc": ["rationale"], "type": "string_too_long", "msg": "too long"}],
    }
    responses = [refused, *({"output": {"rationale": "x" * length}} for length in (1000, 1001))]
    for number, response in enumerate(responses):
        (folder / f"{number}.json").write_text(json.dumps({"response": response}), encoding="utf-8")

    assert markup_first_answers.main([str(tmp_path)]) == 0
    assert "first answers: 3; over the 1000-character rationale limit: 2;" in capsys.readouterr().out

"""Recording a trim of the joined cuts, and only of those, before any markup is paid for (v1-e09-t56).

Offline: the invented corpus, with a scripted router where the model would be, which answers only as often as
each test says it should be asked. LD's answer names paragraphs 1 and 3, so its cut is the whole page, 1 to 3,
and its coach takes paragraph 2 alone. PF's names one passage.

Counted by hand, in scored characters. LD's paragraph 1 ("Regional officials released the orchard report on
Monday.") is 8+9+8+3+7+6+2+6 and its full stop, 50; paragraph 2 is 63 and paragraph 3 is 42.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import replace
from pathlib import Path
from typing import Any, Final

import pytest
from tests.evals.card_spans.invented_corpus import (
    LD_CARD,
    MODEL_ID,
    PF_CARD,
    REPO_ROOT,
    InventedWorld,
    build_invented_world,
)
from tests.evals.card_spans.second_look import one_run_inside

from debate_core.domain.prompt_spec import PromptStatus
from debate_core.evidence.numbered_snapshot import NumberedSnapshot
from debate_core.evidence.selection_contract import CardSelection
from debate_core.integrations.models.model_mode import ModelMode
from debate_core.integrations.models.record_replay import RecordReplayModelRouter
from debate_core.testing.fakes.model_router import ScriptedModelRouter

if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))

import run_card_span_eval as harness  # noqa: E402

JOINED_CARD: Final = replace(LD_CARD, case_id="ld-006", model_passages=((1, 0, 1, None), (3, 0, 3, None)))
ONE_PASSAGE_CARD: Final = replace(PF_CARD, case_id="pf-022")
CARDS: Final = (JOINED_CARD, ONE_PASSAGE_CARD)

TRIM: Final = ("--trim-version", "1.0.0")
CUTS: Final = (*TRIM, "--cuts-only")
ONE_MODEL: Final = "anthropic.claude-sonnet-4-6__dev__sample-1"
CUTS_STEM: Final = f"card.select-1.1.0+card.trim-1.0.0__{ONE_MODEL}__cuts"
MARKED_STEM: Final = f"card.select-1.1.0+card.trim-1.0.0+card.markup-1.1.0__{ONE_MODEL}"


def _card(first: int, last: int) -> dict[str, Any]:
    parts = [{"first_paragraph": 1, "last_paragraph": 3, "does": "argument"}]
    return {"parts": parts, "first_paragraph": first, "last_paragraph": last}


@pytest.fixture(autouse=True)
def no_real_router(monkeypatch: pytest.MonkeyPatch) -> None:
    """A recording that should have been refused must fail here, never reach for a model."""

    def reached(*_: object) -> None:
        raise AssertionError("the real recording router was built")

    monkeypatch.setattr(harness, "_recording_router", reached)


@pytest.fixture
def world(tmp_path: Path) -> InventedWorld:
    return build_invented_world(tmp_path / "baseline", CARDS, {card.case_id: "dev" for card in CARDS})


def _record(
    world: InventedWorld, monkeypatch: pytest.MonkeyPatch, answers: list[Any], into: Path, *extra: str
) -> tuple[int, list[str]]:
    """A recording into `into`: its exit code, and the prompts the model itself was asked."""
    model = ScriptedModelRouter(answers, model_id=MODEL_ID)

    def router(_: argparse.Namespace, __: Any, cassettes: Path) -> RecordReplayModelRouter:
        return RecordReplayModelRouter(model, mode=ModelMode.RECORD, cassette_dir=cassettes, environ={})

    monkeypatch.setattr(harness, "_recording_router", router)
    recording = ("--model-mode", "record", "--max-cost", "1", "--sample", "1", "--cassettes", str(into))
    code = harness.main(world.cli_arguments(*recording, *extra))
    return code, [call.prompt.prompt_id for call in model.calls]


def _replay(world: InventedWorld, cassettes: Path, *extra: str) -> int:
    return harness.main(world.cli_arguments("--cassettes", str(cassettes), "--sample", "1", *extra))


def _report(world: InventedWorld, stem: str) -> dict[str, Any]:
    return json.loads((world.reports / f"{stem}.json").read_text(encoding="utf-8"))


def test_a_trim_is_asked_of_the_joined_cut_alone_then_marked_up_and_both_reports_replay(
    world: InventedWorld, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    trims, marked = tmp_path / "trims", tmp_path / "marked"

    code, asked = _record(world, monkeypatch, [_card(2, 2)], trims, *CUTS, "--reuse", str(world.cassettes))

    assert (code, asked) == (0, ["card.trim"])
    assert _replay(world, trims, *CUTS) == 0
    printed = capsys.readouterr().out
    assert "this replay reproduces the recording" in printed
    assert "1 of 1 joined cuts shortened, 0 answers unusable, 0 not one unbroken passage" in printed
    report = _report(world, CUTS_STEM)
    assert [prompt["prompt_id"] for prompt in report["prompts"]] == [
        "card.select",
        "card.trim",
        "model.repair",
    ]
    rows = {row["case_ids"][0]: row for row in report["cards"]}
    joined, one_passage = rows["ld-006"], rows["pf-022"]
    counted = ("selection_model", "selection_both")
    assert [joined["first_cut"][name] for name in counted] == [50 + 63 + 42, 63]
    assert [joined["cut"][name] for name in counted] == [63, 63]
    assert (joined["asked"], joined["paragraphs_before"], joined["paragraphs_after"]) == (True, -1, -1)
    assert (one_passage["asked"], one_passage["calls"], one_passage["usable"]) == (False, 0, True)
    assert one_passage["cut"] == one_passage["first_cut"]
    assert joined["one_passage"] and one_passage["one_passage"]

    reuse = ("--reuse", str(trims), "--reuse", str(world.cassettes))
    code, asked = _record(world, monkeypatch, [JOINED_CARD.markup_answer()], marked, *TRIM, *reuse)

    assert (code, asked) == (0, ["card.markup"])
    assert _replay(world, marked, *TRIM) == 0
    capsys.readouterr()
    committed = world.reports / f"{MARKED_STEM}.json"
    assert harness.main(world.cli_arguments("--cassettes", str(marked), "--as-recorded", str(committed))) == 0
    assert "this replay reproduces" in capsys.readouterr().out


def test_an_answer_that_cannot_be_used_is_counted_and_costs_its_repair(
    world: InventedWorld, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    into = tmp_path / "trims"

    answers = [_card(3, 2), _card(3, 2)]
    code, asked = _record(world, monkeypatch, answers, into, *CUTS, "--reuse", str(world.cassettes))

    assert (code, asked) == (0, ["card.trim", "model.repair"])
    assert "0 of 1 joined cuts shortened, 1 answers unusable" in capsys.readouterr().out
    assert _replay(world, into, *CUTS) == 0
    [row] = [row for row in _report(world, CUTS_STEM)["cards"] if row["asked"]]
    assert (row["usable"], row["calls"], row["repairs"]) == (False, 2, 1)
    assert row["cut"] == row["first_cut"]


def test_a_draft_trim_prompt_is_not_recorded(
    world: InventedWorld, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """A second wording is a draft until the PM has read it, and nothing is paid for with one."""
    real = harness.PromptRegistry.get

    def draft_trim(self: Any, prompt_id: str, *version: Any) -> Any:
        prompt = real(self, prompt_id, *version)
        if prompt_id != "card.trim":
            return prompt
        return replace(prompt, spec=prompt.spec.model_copy(update={"status": PromptStatus.DRAFT}))

    monkeypatch.setattr(harness.PromptRegistry, "get", draft_trim)

    code, asked = _record(
        world, monkeypatch, [_card(2, 2)], tmp_path / "trims", *CUTS, "--reuse", str(world.cassettes)
    )

    assert (code, asked) == (2, [])
    assert "card.trim 1.0.0 is a draft" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("options", "refusal"),
    [
        ((*TRIM, "--extend-version", "1.0.0"), "--extend-version or --trim-version, not both"),
        ((*TRIM, "--select-version", "1.2.0"), "card.select 1.1.0, not 1.2.0"),
        (("--model-mode", "record", "--max-cost", "1", *TRIM), "with --trim-version needs --reuse"),
    ],
    ids=["both-steps", "another-select-version", "a-new-first-cut"],
)
def test_options_that_would_measure_something_else_are_refused(
    options: tuple[str, ...], refusal: str, world: InventedWorld, capsys: pytest.CaptureFixture[str]
) -> None:
    assert harness.main(world.cli_arguments(*options)) == 2
    assert refusal in capsys.readouterr().err


def _selection(*passages: tuple[int, int, int, int | None]) -> CardSelection:
    answer = replace(JOINED_CARD, model_passages=passages).select_answer()
    return CardSelection.model_validate(answer, strict=False)


@pytest.mark.parametrize(
    ("final", "holds"),
    [
        pytest.param(((2, 0, 3, None),), True, id="inside"),
        pytest.param(((1, 0, 3, None),), True, id="the-whole-cut"),
        pytest.param(((2, 0, 2, None), (3, 0, 3, None)), False, id="two-passages"),
        pytest.param(((2, 4, 3, None),), False, id="partway-through-a-paragraph"),
    ],
)
def test_a_trimmed_cut_is_checked_apart_from_the_code_that_trimmed_it(
    world: InventedWorld, final: tuple[tuple[int, int, int, int | None], ...], holds: bool
) -> None:
    numbered = NumberedSnapshot(world.loaded["ld-006"].normalized)
    answered = _selection((1, 0, 1, None), (3, 0, 3, None))

    assert one_run_inside(_selection(*final), answered, numbered) is holds


def test_a_cut_with_a_paragraph_the_first_answer_did_not_reach_is_not_inside_it(world: InventedWorld) -> None:
    numbered = NumberedSnapshot(world.loaded["ld-006"].normalized)

    for answered in (_selection((2, 0, 3, None)), _selection((1, 0, 2, None))):
        assert not one_run_inside(_selection((1, 0, 3, None)), answered, numbered)

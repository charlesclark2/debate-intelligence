"""Recording a look that labels what it passes: at prod's cuts of one passage, then at the coach's own cuts
(v1-e09-t56).

Offline: the invented corpus, with a scripted router where the model would be, which answers only as often as
each test says it should be asked. LD's cut is paragraph 2 of three and PF's answer names two passages, so
only LD is looked at. The coach's cut of LD is paragraphs 2 and 3, and of PF paragraph 2.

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
from tests.evals.card_spans.invented_corpus import (
    LD_CARD,
    MODEL_ID,
    PF_CARD,
    REPO_ROOT,
    InventedWorld,
    build_invented_world,
)
from tests.evals.card_spans.metrics import CoachMarks
from tests.evals.card_spans.second_look_rule import THE_COACHS

from debate_core.integrations.models.model_mode import ModelMode
from debate_core.integrations.models.record_replay import RecordReplayModelRouter
from debate_core.testing.fakes.model_router import ScriptedModelRouter

if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))

import run_card_span_eval as harness  # noqa: E402

SHORT_CARD: Final = replace(
    LD_CARD,
    case_id="ld-016",
    coach_segments=(2, 3),
    coach_underline=((2, "added twelve hundred seasonal jobs"), (3, "ignored winter layoffs")),
)
JOINED_CARD: Final = replace(PF_CARD, case_id="pf-027", model_passages=((1, 0, 1, None), (3, 0, 3, None)))
CARDS: Final = (SHORT_CARD, JOINED_CARD)

LOOK: Final = ("--extend-version", "2.0.0")
CUTS: Final = (*LOOK, "--cuts-only")
COACHS: Final = (*CUTS, "--from-coachs-cuts")
ONE_MODEL: Final = "anthropic.claude-sonnet-4-6__dev__sample-1"
CUTS_STEM: Final = f"card.select-1.1.0+card.extend-2.0.0__{ONE_MODEL}__cuts"
COACHS_STEM: Final = f"card.extend-2.0.0__{ONE_MODEL}__coachs-cuts"


def _part(first: int, last: int, does: str) -> dict[str, Any]:
    return {"first_paragraph": first, "last_paragraph": last, "does": does}


def _card(first: int, last: int, before: list[Any], after: list[Any]) -> dict[str, Any]:
    return {"before": before, "after": after, "first_paragraph": first, "last_paragraph": last}


GOES_ON_PAST_A_STOP: Final = _card(1, 3, [_part(1, 1, "elsewhere")], [_part(3, 3, "argument")])
"""Paragraph 1 is about something else, by its own label, so the cut is 2 to 3."""


@pytest.fixture(autouse=True)
def recording_is_faked(monkeypatch: pytest.MonkeyPatch) -> None:
    """No test here may reach for a model. The invented page's paragraph 2 stands in for where the coach now
    ends `ld-016`."""

    def reached(*_: object) -> None:
        raise AssertionError("the real recording router was built")

    monkeypatch.setattr(harness, "_recording_router", reached)
    monkeypatch.setattr(second_look, "NEW_ENDS", {"ld-016": 2})


@pytest.fixture
def world(tmp_path: Path) -> InventedWorld:
    return build_invented_world(tmp_path / "baseline", CARDS, {card.case_id: "dev" for card in CARDS})


def _record(
    world: InventedWorld, monkeypatch: pytest.MonkeyPatch, answers: list[Any], into: Path, *extra: str
) -> tuple[int, ScriptedModelRouter]:
    model = ScriptedModelRouter(answers, model_id=MODEL_ID)

    def router(_: argparse.Namespace, __: Any, cassettes: Path) -> RecordReplayModelRouter:
        return RecordReplayModelRouter(model, mode=ModelMode.RECORD, cassette_dir=cassettes, environ={})

    monkeypatch.setattr(harness, "_recording_router", router)
    recording = ("--model-mode", "record", "--max-cost", "1", "--sample", "1", "--cassettes", str(into))
    return harness.main(world.cli_arguments(*recording, *extra)), model


def _replayed(world: InventedWorld, cassettes: Path, stem: str, *extra: str) -> dict[str, Any]:
    code = harness.main(world.cli_arguments("--cassettes", str(cassettes), "--sample", "1", *extra))
    assert code == 0
    return json.loads((world.reports / f"{stem}.json").read_text(encoding="utf-8"))


def _rows(report: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {row["case_ids"][0]: row for row in report["cards"]}


def _selected(counts: dict[str, int]) -> tuple[int, int, int]:
    return counts["selection_both"], counts["selection_model"], counts["selection_coach"]


def test_only_the_cut_of_one_passage_is_looked_at_and_a_stop_is_counted(
    world: InventedWorld, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    into = tmp_path / "looks"

    code, model = _record(
        world, monkeypatch, [GOES_ON_PAST_A_STOP], into, *CUTS, "--reuse", str(world.cassettes)
    )
    report = _replayed(world, into, CUTS_STEM, *CUTS)

    assert (code, [call.prompt.prompt_id for call in model.calls]) == (0, ["card.extend"])
    printed = capsys.readouterr().out
    assert "1 of 1 cuts of one passage lengthened, 1 stopped at a label, 0 looks unusable" in printed
    assert "this replay reproduces the recording" in printed
    short, joined = (_rows(report)[card.case_id] for card in CARDS)
    assert (_selected(short["first_cut"]), _selected(short["cut"])) == ((63, 63, 105), (105, 105, 105))
    asked = ("asked", "stopped_at_a_label", "differs_from_its_labels", "usable", "one_passage")
    assert [short[name] for name in asked] == [True, True, True, True, True]
    assert [joined[name] for name in asked] == [False, False, False, True, True]
    assert joined["cut"] == joined["first_cut"]


def test_the_card_the_coach_has_ruled_on_is_also_counted_against_its_new_end(
    world: InventedWorld, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """For information only: the committed label still counts paragraph 3, so a score that read this instead
    would move the rule before v1-e09-t39 moves the label."""
    into = tmp_path / "looks"
    _record(world, monkeypatch, [GOES_ON_PAST_A_STOP], into, *CUTS, "--reuse", str(world.cassettes))

    short, joined = (_rows(_replayed(world, into, CUTS_STEM, *CUTS))[card.case_id] for card in CARDS)

    new_end = short["at_the_coachs_new_end"]
    assert (_selected(new_end["first_cut"]), _selected(new_end["cut"])) == ((63, 63, 63), (63, 105, 63))
    assert (new_end["cut"]["underline_coach"], short["cut"]["underline_coach"]) == (30, 50)
    assert "at_the_coachs_new_end" not in joined


def test_a_coachs_passage_that_runs_past_the_new_end_is_counted_only_up_to_it() -> None:
    """`ld-016`'s label is one passage over the whole card: it is cut there, not left out or kept whole."""
    label = CoachMarks(segments=((0, 100),), underline=((10, 20), (55, 70), (80, 90)), highlight=((60, 65),))

    assert second_look._ending_at(label, 60) == CoachMarks(((0, 60),), ((10, 20), (55, 60)), ())


def test_the_coachs_own_cuts_are_looked_at_with_no_selection_and_told_apart(
    world: InventedWorld, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """The look is shown each card where the coach cut it, and is asked nothing it does not already know."""
    into = tmp_path / "coachs"
    starts_earlier = _card(1, 3, [_part(1, 1, "setup")], [])
    unchanged = _card(2, 2, [_part(1, 1, "elsewhere")], [_part(3, 3, "elsewhere")])

    code, model = _record(
        world, monkeypatch, [starts_earlier, unchanged], into, *COACHS, "--reuse", str(world.cassettes)
    )
    report = _replayed(world, into, COACHS_STEM, *COACHS)

    assert code == 0
    shown = [call.prompt.variables for call in model.calls]
    assert [(one["first_paragraph"], one["last_paragraph"]) for one in shown] == [(2, 3), (2, 2)]
    assert all(card.tag not in str(shown) for card in CARDS)
    assert "1 of 2 of the coach's own cuts lengthened, 0 stopped at a label" in capsys.readouterr().out
    assert report["run"]["first_cuts"] == THE_COACHS
    assert [prompt["prompt_id"] for prompt in report["prompts"]] == ["card.extend", "model.repair"]
    short, joined = (_rows(report)[card.case_id] for card in CARDS)
    assert (_selected(short["first_cut"]), _selected(short["cut"])) == ((105, 105, 105), (105, 155, 105))
    assert joined["cut"] == joined["first_cut"]
    assert joined["asked"]


def test_a_look_already_answered_is_not_paid_for_again_when_the_coach_cut_the_same(
    world: InventedWorld, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """`ld-013`'s two cuts are the same, so the coach's 20 cuts are 19 calls."""
    same = replace(SHORT_CARD, coach_segments=(2,), coach_underline=LD_CARD.coach_underline)
    world = build_invented_world(tmp_path / "same", (same,), {same.case_id: "dev"})
    unchanged = _card(2, 2, [], [_part(3, 3, "repeats")])
    looks = tmp_path / "looks"
    _record(world, monkeypatch, [unchanged], looks, *CUTS, "--reuse", str(world.cassettes))

    code, model = _record(world, monkeypatch, [], tmp_path / "coachs", *COACHS, "--reuse", str(looks))

    assert (code, model.calls) == (0, [])


@pytest.mark.parametrize(
    ("options", "refusal"),
    [
        ((*CUTS, "--select-version", "1.2.0"), "for the cuts of card.select 1.1.0, not 1.2.0"),
        ((*LOOK, "--from-coachs-cuts"), "--from-coachs-cuts needs --cuts-only"),
        (("--extend-version", "1.1.0", "--cuts-only", "--from-coachs-cuts"), "from 2.0.0 on"),
        ((*COACHS, "--split", "held-out"), "reads dev cards alone"),
    ],
    ids=["another-select-version", "marked-up", "a-look-with-no-labels", "held-out"],
)
def test_options_that_would_measure_something_else_are_refused(
    options: tuple[str, ...], refusal: str, world: InventedWorld, capsys: pytest.CaptureFixture[str]
) -> None:
    assert harness.main(world.cli_arguments(*options)) == 2
    assert refusal in capsys.readouterr().err

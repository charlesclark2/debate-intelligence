"""Recording `card.select`'s cuts alone, before any markup is paid for (v1-e09-t19).

Offline: invented cards, with a scripted router where the model would be. `ld-016` is given a page as long
as the paragraph its ruled end names, so the count against that end is tested on the number itself.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import replace
from pathlib import Path
from typing import Any, Final

import pytest
from tests.evals.card_spans import select_cuts
from tests.evals.card_spans.invented_corpus import (
    LD_CARD,
    MODEL_ID,
    PF_CARD,
    REPO_ROOT,
    InventedCard,
    InventedWorld,
    as_priced_when_recorded,
    build_invented_world,
    dollars_of,
)

from debate_core.domain.prompt_spec import PromptStatus
from debate_core.integrations.models.model_mode import ModelMode
from debate_core.integrations.models.record_replay import RecordReplayModelRouter
from debate_core.testing.fakes.model_router import ScriptedModelRouter

if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))

import run_card_span_eval as harness  # noqa: E402


def _as(card: InventedCard, **changes: Any) -> InventedCard:
    return InventedCard(**{**card.__dict__, **changes})


RULED_CARD: Final = _as(
    LD_CARD,
    case_id="ld-016",
    paragraphs=tuple(f"Orchard fact {number:02d}." for number in range(1, 19)),
    coach_segments=tuple(range(1, 19)),
    coach_underline=((2, "Orchard fact 02."), (18, "Orchard fact 18.")),
    coach_highlight=(),
    model_paragraphs=(1, 16),
    model_underline=((2, "fact 02"),),
    model_highlight=(),
)
"""Eighteen paragraphs of three words and 14 scored characters, all the coach's; the ruling ends it at 16."""
SHORT_CARD: Final = _as(PF_CARD, case_id="pf-027")
"""Its coach takes paragraph 2 of three."""
STEM: Final = "card.select-1.1.0__anthropic.claude-sonnet-4-6__dev__sample-1{only}__cuts"
CUTS: Final = ("--cuts-only", "--sample", "1")


@pytest.fixture
def world(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> InventedWorld:
    monkeypatch.setattr(select_cuts, "RULED_ENDS", {"ld-016": 16})
    return build_invented_world(
        tmp_path / "world", (RULED_CARD, SHORT_CARD), {"ld-016": "dev", "pf-027": "dev"}
    )


def _record(
    world: InventedWorld, monkeypatch: pytest.MonkeyPatch, answers: list[Any], into: Path, *extra: str
) -> tuple[int, list[str]]:
    """A recording into `into`: its exit code, and the prompts the model itself was asked."""
    model = ScriptedModelRouter(answers, model_id=MODEL_ID)

    def router(_: argparse.Namespace, __: Any, cassettes: Path) -> RecordReplayModelRouter:
        return RecordReplayModelRouter(model, mode=ModelMode.RECORD, cassette_dir=cassettes, environ={})

    monkeypatch.setattr(harness, "_recording_router", router)
    recording = ("--model-mode", "record", "--max-cost", "1", "--cassettes", str(into))
    code = harness.main(world.cli_arguments(*recording, *CUTS, *extra))
    return code, [call.prompt.prompt_id for call in model.calls]


def _rows(world: InventedWorld, only: str = "") -> dict[str, dict[str, Any]]:
    report = json.loads((world.reports / f"{STEM.format(only=only)}.json").read_text(encoding="utf-8"))
    return {row["case_ids"][0]: row for row in report["cards"]}


def test_the_cuts_alone_are_recorded_replayed_and_counted_on_both_of_ld_016_s_ends(
    world: InventedWorld, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    into = tmp_path / "cuts"
    answers = [RULED_CARD.select_answer(), SHORT_CARD.select_answer()]

    code, asked = _record(world, monkeypatch, answers, into)
    assert (code, asked) == (0, ["card.select", "card.select"])
    assert not list(world.reports.glob("*__cuts.json")), "a recording's own report stays in the detail folder"

    assert harness.main(world.cli_arguments("--cassettes", str(into), *CUTS)) == 0
    assert "this replay reproduces the recording" in capsys.readouterr().out
    ruled, short = _rows(world)["ld-016"], _rows(world)["pf-027"]
    assert ruled["cut"] == {
        "words": 48,
        "words_outside": 0,
        "selection_both": 16 * 14,
        "selection_model": 16 * 14,
        "selection_coach": 18 * 14,
        "underline_coach": 2 * 14,
        "underline_coach_in_selection": 14,
    }
    assert ruled["at_the_ruled_end"] == {**ruled["cut"], "selection_coach": 16 * 14, "underline_coach": 14}
    assert "at_the_ruled_end" not in short
    assert (short["cut"]["words"], short["cut"]["words_outside"]) == (21, 10)
    assert ruled["one_passage"]
    assert short["one_passage"]


@pytest.mark.parametrize("saved", ["the committed report", "the recording"])
def test_a_cuts_replay_keeps_the_dollars_of_the_report_it_reproduces(
    world: InventedWorld,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    saved: str,
) -> None:
    into = tmp_path / "cuts"
    _record(world, monkeypatch, [RULED_CARD.select_answer(), SHORT_CARD.select_answer()], into)
    replay = world.cli_arguments("--cassettes", str(into), *CUTS)
    assert harness.main(replay) == 0
    stem = STEM.format(only="")
    committed, recorded = world.reports / f"{stem}.json", world.detail / stem / harness.RECORD_REPORT_NAME
    priced = committed if saved == "the committed report" else recorded
    priced.write_text(
        json.dumps(as_priced_when_recorded(json.loads(priced.read_text(encoding="utf-8")))), encoding="utf-8"
    )
    if saved == "the recording":
        committed.unlink()
    capsys.readouterr()

    assert harness.main(replay) == 0
    assert dollars_of(json.loads(committed.read_text(encoding="utf-8"))) == [1.0, 2.0, 3.0]
    assert "the recorded $3.0000" in capsys.readouterr().out


def test_a_cuts_report_of_select_alone_holds_no_page_text_and_no_place(
    world: InventedWorld, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    into = tmp_path / "cuts"
    _record(world, monkeypatch, [RULED_CARD.select_answer(), SHORT_CARD.select_answer()], into)
    harness.main(world.cli_arguments("--cassettes", str(into), *CUTS))
    text = (world.reports / f"{STEM.format(only='')}.json").read_text(encoding="utf-8")

    assert not [
        word for word in ("Orchard", "dredging", "invented.example", "first_paragraph") if word in text
    ]


def test_a_refused_cut_is_a_row_that_scores_nothing_and_the_next_card_is_still_cut(
    world: InventedWorld, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    into, no_such_paragraph = tmp_path / "cuts", RULED_CARD.select_answer()
    no_such_paragraph["passages"][0].update(first_paragraph=40, last_paragraph=40)
    answers = [no_such_paragraph, no_such_paragraph, SHORT_CARD.select_answer()]

    code, asked = _record(world, monkeypatch, answers, into)

    assert (code, asked) == (0, ["card.select", "model.repair", "card.select"])
    assert "2 cards cut, 1 refused, 0 not one unbroken passage; 3 calls, 1 repairs" in capsys.readouterr().out
    assert harness.main(world.cli_arguments("--cassettes", str(into), *CUTS)) == 0
    refused, short = _rows(world)["ld-016"], _rows(world)["pf-027"]
    assert (refused["refused"], refused["cut"]["selection_model"]) == (True, 0)
    assert (refused["cut"]["selection_coach"], refused["at_the_ruled_end"]["selection_coach"]) == (252, 224)
    assert not short["refused"]


def test_each_card_s_type_is_sent_and_an_answer_of_two_passages_is_counted_as_one_run(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A typed version cut with no type is another prompt, and its report would not say so."""
    typed = build_invented_world(
        tmp_path / "typed",
        (RULED_CARD, SHORT_CARD),
        {"ld-016": "dev", "pf-027": "dev"},
        card_types={"ld-016": "link", "pf-027": "impact"},
    )
    apart = RULED_CARD.select_answer()
    apart["passages"] = [{"first_paragraph": at, "last_paragraph": at} for at in (1, 3)]
    model = ScriptedModelRouter([apart, SHORT_CARD.select_answer()], model_id=MODEL_ID)
    monkeypatch.setattr(
        harness,
        "_recording_router",
        lambda _, __, cassettes: RecordReplayModelRouter(
            model, mode=ModelMode.RECORD, cassette_dir=cassettes, environ={}
        ),
    )
    options = ("--select-version", "1.4.0", *CUTS, "--cassettes", str(tmp_path / "typed-cuts"))

    assert harness.main(typed.cli_arguments("--model-mode", "record", "--max-cost", "1", *options)) == 0
    assert harness.main(typed.cli_arguments(*options)) == 0

    assert [call.prompt.variables["card_type"] for call in model.calls] == ["link", "impact"]
    [written] = typed.reports.glob("card.select-1.4.0__*__cuts.json")
    joined = json.loads(written.read_text(encoding="utf-8"))["cards"][0]
    assert (joined["cut"]["selection_model"], joined["one_passage"]) == (3 * 14, True)


def test_one_card_alone_is_recorded_in_a_report_named_for_it(
    world: InventedWorld, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """1.6.0 changes one dev card's prompt; the other nineteen would be paid for and say nothing."""
    into, only = tmp_path / "cuts", ("--only-card", "pf-027")

    code, asked = _record(world, monkeypatch, [SHORT_CARD.select_answer()], into, *only)

    assert (code, asked) == (0, ["card.select"])
    assert harness.main(world.cli_arguments("--cassettes", str(into), *CUTS, *only)) == 0
    assert set(_rows(world, "__pf-027")) == {"pf-027"}


@pytest.mark.parametrize(
    ("options", "refusal"),
    [
        (
            ("--only-card", "pf-027", "--cuts-only", "--extend-version", "1.0.0"),
            "--only-card is for a run without --extend-version",
        ),
        (
            ("--only-card", "pf-027", "--cuts-only", "--trim-version", "1.0.0"),
            "--only-card is for a run without --extend-version or --trim-version",
        ),
        (("--only-card", "pf-999", "--cuts-only"), "names a card the dev split does not hold"),
    ],
    ids=["a-second-look", "a-trim", "no-such-card"],
)
def test_only_card_is_refused_where_the_report_would_not_say_so(
    options: tuple[str, ...], refusal: str, world: InventedWorld, capsys: pytest.CaptureFixture[str]
) -> None:
    assert harness.main(world.cli_arguments(*options)) == 2
    assert refusal in capsys.readouterr().err


def test_a_card_left_out_is_not_asked_and_its_report_says_so(
    world: InventedWorld, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """1.9.0 sends a kritik 1.4.0's own words, so its answer is already saved and is not paid for again."""
    into, without = tmp_path / "cuts", ("--leave-out-card", "ld-016")

    code, asked = _record(world, monkeypatch, [SHORT_CARD.select_answer()], into, *without)

    assert (code, asked) == (0, ["card.select"])
    assert harness.main(world.cli_arguments("--cassettes", str(into), *CUTS, *without)) == 0
    assert set(_rows(world, "__without-ld-016")) == {"pf-027"}
    [written] = world.reports.glob("*__without-ld-016__cuts.json")
    assert json.loads(written.read_text(encoding="utf-8"))["run"]["left_out"] == ["ld-016"]


@pytest.mark.parametrize(
    ("options", "refusal"),
    [
        (("--leave-out-card", "pf-027"), "--leave-out-card is for --cuts-only"),
        (
            ("--leave-out-card", "pf-027", "--cuts-only", "--extend-version", "1.0.0"),
            "--leave-out-card is for --cuts-only",
        ),
        (("--leave-out-card", "pf-999", "--cuts-only"), "names a card the dev split does not hold"),
        (("--leave-out-card", "pf-027", "--only-card", "ld-016", "--cuts-only"), "not both"),
    ],
    ids=["an-ordinary-run", "a-second-look", "no-such-card", "with-only-card"],
)
def test_a_card_is_left_out_only_where_the_report_says_so(
    options: tuple[str, ...], refusal: str, world: InventedWorld, capsys: pytest.CaptureFixture[str]
) -> None:
    assert harness.main(world.cli_arguments(*options)) == 2
    assert refusal in capsys.readouterr().err


@pytest.mark.parametrize("options", [("--cuts-only",), ()], ids=["the-cuts", "an-ordinary-run"])
def test_a_draft_card_select_is_not_recorded(
    options: tuple[str, ...],
    world: InventedWorld,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """The PM and the coach read the examples before a recording; releasing the prompt says they did."""
    prompt = harness.PromptRegistry.load(REPO_ROOT / "prompts").get("card.select", "1.1.0")
    draft = replace(prompt, spec=prompt.spec.model_copy(update={"status": PromptStatus.DRAFT}))
    real = harness.PromptRegistry.get
    monkeypatch.setattr(
        harness.PromptRegistry,
        "get",
        lambda self, prompt_id, *version: (
            draft if prompt_id == "card.select" else real(self, prompt_id, *version)
        ),
    )
    monkeypatch.setattr(harness, "_recording_router", lambda *_: pytest.fail("a recording router was built"))

    recording = ("--model-mode", "record", "--max-cost", "1", "--sample", "1", *options)
    assert harness.main(world.cli_arguments(*recording)) == 2
    assert "card.select 1.1.0 is a draft" in capsys.readouterr().err

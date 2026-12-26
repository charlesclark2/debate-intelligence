"""Recording `card.mark_again`'s second question alone, on saved first answers (v1-e09-t58).

Offline: the invented corpus, with a scripted router where the model would be, which answers only as often as
each test says it should be asked. PF's saved answer underlines every word of its cut, paragraphs 2 and 3.
LD's underlines five words of its cut's one sentence, so growing it to whole sentences would underline all.

Counted by hand, in scored characters. PF's paragraph 2 ("Without dredging the channel narrows and cargo
vessels must wait offshore.") is 7+8+3+7+7+3+5+7+4+4+8 and its full stop, 64; paragraph 3 ("The port authority
approved a new dredging budget last spring.") is 3+4+9+8+1+3+8+6+4+6 and its full stop, 53.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import replace
from pathlib import Path
from typing import Any, Final

import pytest
from tests.evals.card_spans import every_word_rule
from tests.evals.card_spans.invented_corpus import (
    LD_CARD,
    MODEL_ID,
    PF_CARD,
    REPO_ROOT,
    InventedWorld,
    build_invented_world,
)

from debate_core.application.budget import BudgetExceededError
from debate_core.domain.prompt_spec import PromptStatus
from debate_core.integrations.models.model_mode import ModelMode
from debate_core.integrations.models.record_replay import RecordReplayModelRouter
from debate_core.testing.fakes.model_router import ScriptedModelRouter

if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))

import run_card_span_eval as harness  # noqa: E402

FULL_CARD: Final = replace(
    PF_CARD, model_underline=((2, PF_CARD.paragraphs[1]), (3, PF_CARD.paragraphs[2])), model_highlight=()
)
CARDS: Final = (LD_CARD, FULL_CARD)
ONE_PHRASE: Final = replace(FULL_CARD, model_underline=((2, "cargo vessels must wait offshore"),))
AGAIN: Final = ("--mark-again-version", "1.0.0", "--whole-sentences")
STEM: Final = (
    "card.select-1.1.0+card.markup-2.0.0+card.mark_again-1.0.0__anthropic.claude-sonnet-4-6__dev"
    "__whole-sentences__sample-1"
)


def _with_status(monkeypatch: pytest.MonkeyPatch, status: PromptStatus) -> None:
    """The committed `card.mark_again` as if its file said `status`, whatever it says today."""
    prompt = harness.PromptRegistry.load(REPO_ROOT / "prompts").get("card.mark_again", "1.0.0")
    stated = replace(prompt, spec=prompt.spec.model_copy(update={"status": status}))
    real = harness.PromptRegistry.get
    monkeypatch.setattr(
        harness.PromptRegistry,
        "get",
        lambda self, prompt_id, *version: (
            stated if prompt_id == "card.mark_again" else real(self, prompt_id, *version)
        ),
    )


@pytest.fixture
def world(tmp_path: Path) -> InventedWorld:
    return build_invented_world(tmp_path / "first", CARDS, {card.case_id: "dev" for card in CARDS})


def _record(
    world: InventedWorld, monkeypatch: pytest.MonkeyPatch, answers: list[Any], into: Path, *extra: str
) -> tuple[int, list[str]]:
    """A recording into `into`: its exit code, and the prompts the model itself was asked."""
    model = ScriptedModelRouter(answers, model_id=MODEL_ID)

    def router(_: argparse.Namespace, __: Any, cassettes: Path) -> RecordReplayModelRouter:
        return RecordReplayModelRouter(model, mode=ModelMode.RECORD, cassette_dir=cassettes, environ={})

    monkeypatch.setattr(harness, "_recording_router", router)
    recording = ("--model-mode", "record", "--max-cost", "1", "--sample", "1", "--cassettes", str(into))
    reused = ("--reuse", str(world.cassettes))
    code = harness.main(world.cli_arguments(*recording, *reused, *AGAIN, *extra))
    return code, [call.prompt.prompt_id for call in model.calls]


def test_the_second_question_alone_is_asked_and_the_report_says_what_became_of_it_and_replays(
    world: InventedWorld, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """The second answer is repaired once, so the replay also needs the schema its repair carried."""
    _with_status(monkeypatch, PromptStatus.RELEASED)
    into = tmp_path / "again"
    answers = [FULL_CARD.refused_markup_answer(), ONE_PHRASE.markup_answer()]

    code, asked = _record(world, monkeypatch, answers, into)

    assert (code, asked) == (0, ["card.mark_again", "model.repair"])
    replay = world.cli_arguments("--cassettes", str(into))
    assert harness.main([*replay, "--sample", "1", *AGAIN]) == 0
    written = world.reports / f"{STEM}.json"
    assert harness.main([*replay, "--as-recorded", str(written)]) == 0
    assert f"this replay reproduces {written}" in capsys.readouterr().out
    report = json.loads(written.read_text(encoding="utf-8"))
    ld, pf = report["cards"]
    assert (pf["second_answer"], pf["counts"]["underline_model"]) == ("kept", 64)
    assert (ld["whole_sentences_left_off"], ld["counts"]["underline_model"]) == (True, 30)
    assert "every_word_underlined" not in pf | ld
    assert report["run"]["every_word_underlined"] == {
        "asked_again": 1,
        "second_answers": {"kept": 1},
        "whole_sentences_left_off": 1,
        "delivered": 0,
    }


def test_one_card_alone_is_asked_about_again_in_a_report_named_for_it(
    world: InventedWorld, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _with_status(monkeypatch, PromptStatus.RELEASED)
    into, only = tmp_path / "again", ("--only-card", "pf-901")

    code, asked = _record(world, monkeypatch, [FULL_CARD.markup_answer()], into, *only)

    assert (code, asked) == (0, ["card.mark_again"])
    replay = world.cli_arguments("--cassettes", str(into))
    assert harness.main([*replay, "--sample", "1", *AGAIN, *only]) == 0
    written = world.reports / f"{STEM}__pf-901.json"
    assert harness.main([*replay, "--as-recorded", str(written)]) == 0
    [pf] = json.loads(written.read_text(encoding="utf-8"))["cards"]
    assert (pf["second_answer"], pf["every_word_underlined"]) == ("every_word_again", True)
    assert pf["counts"]["underline_model"] == 64 + 53


def test_a_second_question_the_budget_refused_stops_the_recording(
    world: InventedWorld, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """`cut` delivers the first answer then; scored here, it would read as an answer no model gave."""
    _with_status(monkeypatch, PromptStatus.RELEASED)
    refused = BudgetExceededError(
        limit_name="per-run", limit_usd=1.0, spent_usd=0.9, ceiling_usd=0.26, model_id=MODEL_ID
    )

    code, _ = _record(world, monkeypatch, [refused], tmp_path / "again")

    assert code == 2
    assert "refused a card's second question" in capsys.readouterr().err
    assert not (world.detail / STEM).exists()


def test_a_draft_second_question_is_not_recorded(
    world: InventedWorld, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """The PM reads the note first; releasing the prompt says so."""
    _with_status(monkeypatch, PromptStatus.DRAFT)

    assert _record(world, monkeypatch, [], tmp_path / "again") == (2, [])
    assert "card.mark_again 1.0.0 is a draft" in capsys.readouterr().err


def test_the_second_question_and_its_repair_are_held_to_card_markup_s_route() -> None:
    route, markup = {"model_id": "the-class-model"}, {"model_id": "the-markup-model"}

    for prompt_id, repaired in (("card.mark_again", None), ("model.repair", "card.mark_again")):
        assert harness.held_to(prompt_id, repaired, route, {"card.markup": markup}) == markup
        assert harness.held_to(prompt_id, repaired, route, {"card.select": markup}) == route


# --------------------------------------------------------------------------------------------
# The rule for the six second answers (every_word_rule.py)
# --------------------------------------------------------------------------------------------


def _six(folder: Path, became: dict[tuple[str, int], str] | None = None, **changes: Any) -> Path:
    """Six reports made from the first answers' own; each second answer is kept unless `became` says not."""
    folder.mkdir()
    for card, name in every_word_rule.FIRST_ANSWERS.items():
        first = json.loads((every_word_rule.BASELINES / name).read_text(encoding="utf-8"))
        [row] = [row for row in first["cards"] if card in row["case_ids"]]
        for sample in every_word_rule.SAMPLES:
            outcome = (became or {}).get((card, sample), "kept")
            second = first | {
                "run": first["run"] | {"sample": sample},
                "prompts": [
                    *first["prompts"],
                    {"prompt_id": "card.mark_again", "version": "1.0.0", "body_sha256": "0" * 64},
                ],
                "cards": [row | {"second_answer": outcome}],
                **changes,
            }
            path = folder / f"x+card.mark_again-1.0.0__y__sample-{sample}__{card}.json"
            path.write_text(json.dumps(second), encoding="utf-8")
    return folder


@pytest.mark.parametrize(
    ("not_kept", "status"),
    [
        pytest.param([], 0, id="six-choose"),
        pytest.param([("pf-010", 2)], 0, id="five-choose"),
        pytest.param([("pf-010", 2), ("policy-015", 1)], 1, id="four-choose"),
    ],
)
def test_five_of_the_six_second_markups_must_leave_words_without_underlining(
    not_kept: list[tuple[str, int]], status: int, tmp_path: Path
) -> None:
    six = _six(tmp_path / "six", dict.fromkeys(not_kept, "every_word_again"))

    assert every_word_rule.main(["--reports", str(six)]) == status


def test_unsupported_text_or_a_refused_card_fails_the_six_markups(tmp_path: Path) -> None:
    six = every_word_rule.read_second_answers(_six(tmp_path / "six"))
    met = [(True, True, True)]
    for card, change in (
        ("pf-010", {"unsupported": {"cards": 1}}),
        ("policy-015", {"cards": [six["policy-015"][0]["cards"][0] | {"refused": ["MODEL_OUTPUT_INVALID"]}]}),
    ):
        changed = six | {card: [six[card][0] | change, *six[card][1:]]}
        met.append(tuple(passed for _, passed in every_word_rule.judge(changed)))  # type: ignore[arg-type]

    assert met == [(True, True, True), (False, True, True), (True, False, True)]


@pytest.mark.parametrize(
    ("change", "why"),
    [
        pytest.param(
            {"route": {"model_id": "another"}}, "not recorded on its first answer's routes", id="model"
        ),
        pytest.param({"prompts": []}, "names other prompt versions", id="versions"),
        pytest.param({"cards": []}, "holds other cards", id="cards"),
    ],
)
def test_a_report_of_another_markup_question_is_refused(
    change: dict[str, Any], why: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert every_word_rule.main(["--reports", str(_six(tmp_path / "six", **change))]) == 2
    assert why in capsys.readouterr().err


def test_a_missing_second_markup_is_not_judged(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    six = _six(tmp_path / "six")
    next(six.glob("*sample-3__pf-010.json")).unlink()

    assert every_word_rule.main(["--reports", str(six)]) == 2
    assert "samples 1, 2 and 3 of pf-010" in capsys.readouterr().err

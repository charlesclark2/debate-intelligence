"""Recording a second look at the cuts, and only at the cuts, before any markup is paid for (v1-e09-t46).

The PM's ruling of 2026-12-25: the look is recorded alone on the baseline's own cuts, and marked up only for
an arm that meets the conditions. Offline: the invented corpus, with a scripted router where the model would
be, which answers only as often as each test says it should be asked.

Counted by hand. LD's page: paragraph 2 is 11 words and 63 scored characters, paragraph 3 ("Critics said the
figures ignored winter layoffs.") 7 words and 7+4+3+7+7+6+8 = 42. Here its coach takes both, underlining 30
characters in the first and "ignored winter layoffs" (7+6+7 = 20) in the second.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from dataclasses import replace
from pathlib import Path
from typing import Any, Final

import pytest
from tests.evals.card_spans.invented_corpus import (
    LD_CARD,
    MODEL_ID,
    PF_CARD,
    POLICY_CARD,
    REPO_ROOT,
    InventedCard,
    InventedWorld,
    build_invented_world,
)
from tests.evals.card_spans.second_look import one_unbroken_passage
from tests.evals.card_spans.second_look_rule import CUTS_FORMAT, cut_figures, marked_figures

from debate_core.domain.prompt_spec import PromptStatus
from debate_core.evidence.numbered_snapshot import NumberedSnapshot
from debate_core.evidence.selection_contract import CardSelection
from debate_core.integrations.models.model_mode import ModelMode
from debate_core.integrations.models.record_replay import RecordReplayModelRouter
from debate_core.testing.fakes.model_router import ScriptedModelRouter

if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))

import run_card_span_eval as harness  # noqa: E402


def _as(card: InventedCard, **changes: Any) -> InventedCard:
    return InventedCard(**{**card.__dict__, **changes})


LONGER_CARD: Final = _as(
    LD_CARD,
    case_id="ld-003",
    coach_segments=(2, 3),
    coach_underline=((2, "added twelve hundred seasonal jobs"), (3, "ignored winter layoffs")),
)
OTHER_LONGER_CARD: Final = _as(POLICY_CARD, case_id="policy-003")
SHORTER_CARD: Final = _as(PF_CARD, case_id="pf-022")
WORLD_CARDS: Final = (LONGER_CARD, OTHER_LONGER_CARD, SHORTER_CARD)

LOOK: Final = ("--extend-version", "1.0.0")
CUTS: Final = (*LOOK, "--cuts-only")
ONE_MODEL: Final = "anthropic.claude-sonnet-4-6__dev__sample-4"
CUTS_STEM: Final = f"card.select-1.1.0+card.extend-1.0.0__{ONE_MODEL}__cuts"
MARKED_STEM: Final = f"card.select-1.1.0+card.extend-1.0.0+card.markup-1.1.0__{ONE_MODEL}"
BASELINE_STEM: Final = f"card.select-1.1.0+card.markup-1.1.0__{ONE_MODEL}"

GOES_ON: Final = {"first_paragraph": 2, "last_paragraph": 3}
"""LD's cut is paragraph 2, so this lengthens it by one."""
ALREADY_RIGHT: Final = {"first_paragraph": 2, "last_paragraph": 3}
"""PF's cut is paragraphs 2 and 3, so this leaves it."""
FIRST_PARAGRAPH_ALONE: Final = {"first_paragraph": 1, "last_paragraph": 1}
"""Policy's cut is paragraph 1, so this leaves it."""
FROM_THE_FIRST_PARAGRAPH: Final = {"first_paragraph": 1, "last_paragraph": 2}
"""Lengthens policy's cut by one."""
NO_SUCH_PARAGRAPH: Final = {"first_paragraph": 2, "last_paragraph": 40}


@pytest.fixture(autouse=True)
def no_real_router(monkeypatch: pytest.MonkeyPatch) -> None:
    """A recording that should have been refused must fail here, never reach for a model."""

    def reached(*_: object) -> None:
        raise AssertionError("the real recording router was built")

    monkeypatch.setattr(harness, "_recording_router", reached)


@pytest.fixture
def world(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> InventedWorld:
    """Three dev cards cut by the baseline. The look's prompt counts as released, which it is not yet."""
    monkeypatch.setattr(harness, "_check_released", lambda *_: None)
    return build_invented_world(
        tmp_path / "baseline", WORLD_CARDS, {card.case_id: "dev" for card in WORLD_CARDS}
    )


def _record(
    world: InventedWorld,
    monkeypatch: pytest.MonkeyPatch,
    answers: list[Any],
    into: Path,
    *extra: str,
) -> tuple[int, list[str]]:
    """A recording of sample 4 into `into`: its exit code, and the prompts the model itself was asked."""
    model = ScriptedModelRouter(answers, model_id=MODEL_ID)

    def router(_: argparse.Namespace, __: Any, cassettes: Path) -> RecordReplayModelRouter:
        return RecordReplayModelRouter(model, mode=ModelMode.RECORD, cassette_dir=cassettes, environ={})

    monkeypatch.setattr(harness, "_recording_router", router)
    recording = ("--model-mode", "record", "--max-cost", "1", "--sample", "4", "--cassettes", str(into))
    code = harness.main(world.cli_arguments(*recording, *extra))
    return code, [call.prompt.prompt_id for call in model.calls]


def _replay(world: InventedWorld, cassettes: Path, *extra: str) -> int:
    return harness.main(world.cli_arguments("--cassettes", str(cassettes), "--sample", "4", *extra))


def _report(world: InventedWorld, stem: str) -> dict[str, Any]:
    return json.loads((world.reports / f"{stem}.json").read_text(encoding="utf-8"))


def _rows(report: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {row["case_ids"][0]: row for row in report["cards"]}


def test_the_look_alone_is_recorded_on_the_baseline_s_cuts_and_replays(
    world: InventedWorld, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Only card.extend is asked, no markup call is made, and each card's two cuts are counted."""
    into = tmp_path / "looks"

    answers = [GOES_ON, ALREADY_RIGHT, FROM_THE_FIRST_PARAGRAPH]
    code, asked = _record(world, monkeypatch, answers, into, *CUTS, "--reuse", str(world.cassettes))

    assert (code, asked) == (0, ["card.extend"] * 3)
    shutil.rmtree(world.cassettes)
    assert _replay(world, into, *CUTS) == 0
    assert "this replay reproduces the recording" in capsys.readouterr().out
    report = _report(world, CUTS_STEM)
    assert report["format"] == CUTS_FORMAT
    assert (report["run"]["sample"], report["totals"]["cards"], report["totals"]["calls"]) == (4, 3, 3)
    assert [prompt["prompt_id"] for prompt in report["prompts"]] == [
        "card.select",
        "card.extend",
        "model.repair",
    ]
    rows = _rows(report)
    assert {name: rows["ld-003"][name] for name in ("first_cut", "cut")} == {
        "first_cut": {
            "words": 11,
            "selection_both": 63,
            "selection_model": 63,
            "selection_coach": 105,
            "underline_coach": 50,
            "underline_coach_in_selection": 30,
        },
        "cut": {
            "words": 18,
            "selection_both": 105,
            "selection_model": 105,
            "selection_coach": 105,
            "underline_coach": 50,
            "underline_coach_in_selection": 50,
        },
    }
    moved = {name: (row["paragraphs_before"], row["paragraphs_after"]) for name, row in rows.items()}
    assert moved == {"ld-003": (0, 1), "policy-003": (0, 1), "pf-022": (0, 0)}
    assert rows["pf-022"]["cut"] == rows["pf-022"]["first_cut"]
    assert all(row["usable"] and row["one_passage"] for row in rows.values())


def test_a_replay_that_differs_from_its_recording_writes_no_cuts_report(
    world: InventedWorld, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    into = tmp_path / "looks"
    answers = [GOES_ON, ALREADY_RIGHT, FROM_THE_FIRST_PARAGRAPH]
    _record(world, monkeypatch, answers, into, *CUTS, "--reuse", str(world.cassettes))
    recorded = world.detail / CUTS_STEM / "record-report.json"
    report = json.loads(recorded.read_text(encoding="utf-8"))
    report["cards"][0]["cut"]["words"] += 1
    recorded.write_text(json.dumps(report), encoding="utf-8")

    assert _replay(world, into, *CUTS) == 2
    assert "does not reproduce the recording" in capsys.readouterr().out
    assert not (world.reports / f"{CUTS_STEM}.json").exists()


def test_the_recording_s_own_report_stays_out_of_the_checkout(
    world: InventedWorld, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The detail folder is the home folder's by default, as `~`: it is never a folder named `~` here."""
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    (tmp_path / "checkout").mkdir()
    monkeypatch.chdir(tmp_path / "checkout")
    answers = [GOES_ON, ALREADY_RIGHT, FROM_THE_FIRST_PARAGRAPH]
    reuse = ("--reuse", str(world.cassettes), "--detail", "~/detail")

    assert _record(world, monkeypatch, answers, tmp_path / "looks", *CUTS, *reuse)[0] == 0

    assert (tmp_path / "home" / "detail" / CUTS_STEM / "record-report.json").is_file()
    assert list((tmp_path / "checkout").iterdir()) == []


def test_an_unusable_look_is_counted_as_one_and_costs_its_repair(
    world: InventedWorld, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    into = tmp_path / "looks"
    answers = [NO_SUCH_PARAGRAPH, NO_SUCH_PARAGRAPH, ALREADY_RIGHT, FROM_THE_FIRST_PARAGRAPH]
    code, asked = _record(world, monkeypatch, answers, into, *CUTS, "--reuse", str(world.cassettes))

    assert (code, asked) == (0, ["card.extend", "model.repair", "card.extend", "card.extend"])
    assert _replay(world, into, *CUTS) == 0
    report = _report(world, CUTS_STEM)
    row = _rows(report)["ld-003"]
    assert (row["usable"], row["calls"], row["repairs"]) == (False, 2, 1)
    assert row["cut"] == row["first_cut"]
    assert set(report["run"]["repair_schemas"]) == {"card.extend"}


def test_a_cuts_report_holds_no_page_text(
    world: InventedWorld, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    into = tmp_path / "looks"
    answers = [GOES_ON, ALREADY_RIGHT, FROM_THE_FIRST_PARAGRAPH]
    _record(world, monkeypatch, answers, into, *CUTS, "--reuse", str(world.cassettes))
    assert _replay(world, into, *CUTS) == 0

    written = (world.reports / f"{CUTS_STEM}.json").read_text(encoding="utf-8")
    for card in WORLD_CARDS:
        for text in (*card.paragraphs, card.need, card.tag, card.select_rationale, "invented.example"):
            assert text not in written


def test_the_cuts_are_then_marked_up_with_no_new_look_and_the_rule_reads_all_three_reports(
    world: InventedWorld, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Markup is asked only for the cut that changed. The rule then takes the baseline's, the cuts' and the
    marked report as the harness writes them, and the marked report replays as recorded."""
    assert _replay(world, world.cassettes) == 0
    looks, marked = tmp_path / "looks", tmp_path / "marked"
    answers = [GOES_ON, ALREADY_RIGHT, FIRST_PARAGRAPH_ALONE]
    _record(world, monkeypatch, answers, looks, *CUTS, "--reuse", str(world.cassettes))
    assert _replay(world, looks, *CUTS) == 0

    reuse = ("--reuse", str(looks), "--reuse", str(world.cassettes))
    code, asked = _record(world, monkeypatch, [LONGER_CARD.markup_answer()], marked, *LOOK, *reuse)

    assert (code, asked) == (0, ["card.markup"])
    assert _replay(world, marked, *LOOK) == 0
    capsys.readouterr()
    committed = world.reports / f"{MARKED_STEM}.json"
    assert harness.main(world.cli_arguments("--cassettes", str(marked), "--as-recorded", str(committed))) == 0
    assert "this replay reproduces" in capsys.readouterr().out

    baseline = {BASELINE_STEM: _report(world, BASELINE_STEM)}
    cuts = {CUTS_STEM: _report(world, CUTS_STEM)}
    figures = cut_figures(baseline, cuts, "one arm")
    assert (figures.longer_inside.before, figures.longer_inside.after) == (0.3, 0.5)
    assert (figures.broken_cuts, figures.model) == (0, MODEL_ID)
    marks = marked_figures(baseline, cuts, {MARKED_STEM: _report(world, MARKED_STEM)}, "one arm", "dev")
    assert (marks.refused_cuts, marks.unsupported_cards) == (0, 0)


@pytest.mark.parametrize(
    ("options", "lost"), [(CUTS, "card.select"), (LOOK, "card.extend")], ids=["cuts-alone", "marked-up"]
)
def test_a_recording_pays_only_for_its_own_step(
    options: tuple[str, ...],
    lost: str,
    world: InventedWorld,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """A step before it that no folder answers would be a new cut or a new look, not the one measured: the
    run stops, and the model is asked nothing."""
    if lost == "card.select":
        shutil.rmtree(world.cassettes / "complex_reasoning" / lost)

    code, asked = _record(
        world, monkeypatch, [GOES_ON] * 3, tmp_path / "new", *options, "--reuse", str(world.cassettes)
    )

    assert (code, asked) == (2, [])
    assert f"no folder answers a {lost} call" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("options", "refusal"),
    [
        (("--cuts-only",), "--cuts-only needs --extend-version"),
        (("--extend-version", "9.9.9"), "this checkout has no card.extend 9.9.9"),
        (("--model-mode", "record", "--max-cost", "1", *LOOK), "needs --reuse"),
    ],
    ids=["cuts-of-nothing", "no-such-version", "a-new-first-cut"],
)
def test_options_that_would_measure_something_else_are_refused(
    options: tuple[str, ...], refusal: str, world: InventedWorld, capsys: pytest.CaptureFixture[str]
) -> None:
    assert harness.main(world.cli_arguments(*options)) == 2
    assert refusal in capsys.readouterr().err


def test_a_draft_prompt_is_not_recorded(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """The PM reads the prompt before anything is recorded, and releasing it is how that is said."""
    world = build_invented_world(tmp_path / "baseline", (LONGER_CARD,), {"ld-003": "dev"})
    registry = harness.PromptRegistry.load(REPO_ROOT / "prompts")
    prompt = registry.get("card.extend", "1.0.0")
    draft = replace(prompt, spec=prompt.spec.model_copy(update={"status": PromptStatus.DRAFT}))
    real = harness.PromptRegistry.get
    monkeypatch.setattr(
        harness.PromptRegistry,
        "get",
        lambda self, prompt_id, *version: (
            draft if prompt_id == "card.extend" else real(self, prompt_id, *version)
        ),
    )

    code, asked = _record(
        world, monkeypatch, [GOES_ON], tmp_path / "new", *CUTS, "--reuse", str(world.cassettes)
    )

    assert (code, asked) == (2, [])
    assert "card.extend 1.0.0 is a draft" in capsys.readouterr().err


def test_a_cuts_report_is_not_replayed_as_an_ordinary_one(
    world: InventedWorld, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    into = tmp_path / "looks"
    answers = [GOES_ON, ALREADY_RIGHT, FROM_THE_FIRST_PARAGRAPH]
    _record(world, monkeypatch, answers, into, *CUTS, "--reuse", str(world.cassettes))
    assert _replay(world, into, *CUTS) == 0
    report = world.reports / f"{CUTS_STEM}.json"

    assert harness.main(world.cli_arguments("--cassettes", str(into), "--as-recorded", str(report))) == 2
    assert "is a cuts report" in capsys.readouterr().err


def test_each_arm_s_reports_have_a_name_of_their_own() -> None:
    """Two arms differ only in the model that looks again, so a name without it would write one arm's reports
    over the other's. A cuts report names no markup model, since it asked none."""
    markup = {"model_id": "markup-model", "effort": None}
    select = {"model_id": "select-model", "effort": "high"}
    versions = harness.PromptVersions(extend="1.0.0")

    def named(looks: dict[str, Any], *, cuts_only: bool) -> str:
        routes = {"card.select": select, "card.extend": looks}
        return harness.stem_model(markup, routes, harness._prompt_ids(versions, cuts_only=cuts_only))

    other = {"model_id": "other-model", "effort": "high"}
    assert named(select, cuts_only=True) == "select-model@high"
    assert named(other, cuts_only=True) == "select-model@high+other-model@high"
    assert named(select, cuts_only=False) == "select-model@high+markup-model"
    assert named(other, cuts_only=False) == "select-model@high+other-model@high+markup-model"


def _passages(*passages: tuple[int, int, int, int | None]) -> CardSelection:
    card = _as(LD_CARD, model_passages=passages)
    return CardSelection.model_validate(card.select_answer())


@pytest.mark.parametrize(
    ("final", "whole"),
    [
        (_passages((2, 0, 3, None)), True),
        (_passages((1, 0, 2, None)), True),
        (_passages((3, 0, 3, None)), False),
        (_passages((2, 4, 3, None)), False),
        (_passages((2, 0, 3, 7)), False),
        (_passages((2, 0, 2, None), (3, 0, 3, None)), False),
    ],
    ids=["longer", "earlier", "lost-the-first-cut", "starts-partway", "ends-partway", "two-passages"],
)
def test_the_harness_checks_the_passage_itself(
    final: CardSelection, whole: bool, world: InventedWorld
) -> None:
    """Beside the code that lengthens it: one passage of whole paragraphs that holds the first cut."""
    numbered = NumberedSnapshot(world.loaded["ld-003"].normalized)

    assert one_unbroken_passage(final, _passages((2, 0, 2, None)), numbered) is whole

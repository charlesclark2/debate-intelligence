"""Recording `card.select_again` on saved first answers, and the rule that reads the trial (v1-e09-t73).

Offline: the invented corpus, with a scripted router where the model would be. The distance is lowered to 40
characters, since the invented articles are short. PF's saved answer names paragraphs 1 and 3, with
paragraph 2 between them, 74 characters and the two breaks; LD's names one passage.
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
from tests.evals.card_spans import far_passages_rule as rule
from tests.evals.card_spans.invented_corpus import (
    LD_CARD,
    MODEL_ID,
    PF_CARD,
    REPO_ROOT,
    InventedWorld,
    build_invented_world,
)

from debate_core.application.budget import BudgetExceededError
from debate_core.evidence import far_passages
from debate_core.integrations.models.model_mode import ModelMode
from debate_core.integrations.models.record_replay import RecordReplayModelRouter
from debate_core.testing.fakes.model_router import ScriptedModelRouter

if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))

import run_card_span_eval as harness  # noqa: E402

APART: Final = replace(PF_CARD, model_passages=((1, 0, 1, None), (3, 0, 3, None)))
ONE: Final = replace(
    PF_CARD,
    model_passages=((3, 0, 3, None),),
    model_underline=((3, "approved a new dredging budget"),),
    model_highlight=(),
)
CARDS: Final = (LD_CARD, APART)
AGAIN: Final = ("--select-again-version", "1.0.0")
STEM: Final = (
    "card.select-1.1.0+card.select_again-1.0.0+card.markup-2.0.0__anthropic.claude-sonnet-4-6__dev__sample-1"
)


@pytest.fixture
def world(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> InventedWorld:
    monkeypatch.setattr(far_passages, "FAR_APART_CHARACTERS", 40)
    return build_invented_world(tmp_path / "first", CARDS, {card.case_id: "dev" for card in CARDS})


def _record(
    world: InventedWorld, monkeypatch: pytest.MonkeyPatch, answers: list[Any], into: Path
) -> tuple[int, list[str]]:
    """A recording into `into`: its exit code, and the prompts the model itself was asked."""
    model = ScriptedModelRouter(answers, model_id=MODEL_ID)

    def router(_: argparse.Namespace, __: Any, cassettes: Path) -> RecordReplayModelRouter:
        return RecordReplayModelRouter(model, mode=ModelMode.RECORD, cassette_dir=cassettes, environ={})

    monkeypatch.setattr(harness, "_recording_router", router)
    recording = ("--model-mode", "record", "--max-cost", "1", "--sample", "1", "--cassettes", str(into))
    code = harness.main(world.cli_arguments(*recording, "--reuse", str(world.cassettes), *AGAIN))
    return code, [call.prompt.prompt_id for call in model.calls]


def test_only_the_question_and_the_new_cut_s_underlining_are_asked_and_the_report_replays(
    world: InventedWorld, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    into = tmp_path / "again"

    code, asked = _record(world, monkeypatch, [ONE.select_answer(), ONE.markup_answer()], into)

    assert (code, asked) == (0, ["card.select_again", "card.markup"])
    replay = world.cli_arguments("--cassettes", str(into))
    assert harness.main([*replay, "--sample", "1", *AGAIN]) == 0
    written = world.reports / f"{STEM}.json"
    assert harness.main([*replay, "--as-recorded", str(written)]) == 0
    assert f"this replay reproduces {written}" in capsys.readouterr().out
    report = json.loads(written.read_text(encoding="utf-8"))
    ld, pf = report["cards"]
    assert "second_selection" not in ld
    # Paragraph 3 alone, 53 scored characters: the first cut held all three paragraphs.
    assert (pf["second_selection"], pf["counts"]["selection_model"], pf["calls"]) == ("kept", 53, 3)
    assert report["run"]["far_passages"] == {"rule": "1", "asked": 1, "second_selections": {"kept": 1}}


def test_a_report_made_by_another_revision_of_the_distance_is_not_replayed(
    world: InventedWorld, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    into = tmp_path / "again"
    _record(world, monkeypatch, [ONE.select_answer(), ONE.markup_answer()], into)
    replay = world.cli_arguments("--cassettes", str(into))
    assert harness.main([*replay, "--sample", "1", *AGAIN]) == 0
    monkeypatch.setattr(harness, "FAR_PASSAGES_REVISION", "2")

    assert harness.main([*replay, "--as-recorded", str(world.reports / f"{STEM}.json")]) == 2
    assert "by revision 1 of the rule" in capsys.readouterr().err


def test_a_question_for_one_passage_the_budget_refused_stops_the_recording(
    world: InventedWorld, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    refused = BudgetExceededError(
        limit_name="per-run", limit_usd=1.0, spent_usd=0.9, ceiling_usd=0.26, model_id=MODEL_ID
    )

    code, _ = _record(world, monkeypatch, [refused], tmp_path / "again")

    assert code == 2
    assert "refused a card's second question" in capsys.readouterr().err
    assert not (world.detail / STEM).exists()


# --------------------------------------------------------------------------------------------
# The rule (far_passages_rule.py)
# --------------------------------------------------------------------------------------------

type Report = dict[str, Any]
type Change = Callable[[Report], None]


def _pf_033(report: Report) -> dict[str, Any]:
    [row] = [row for row in report["cards"] if row["case_ids"] == ["pf-033"]]
    return row


def _trial(sample: int) -> Report:
    """Prod's saved sample, its dev rows alone, with a second cut of `pf-033` that meets every condition."""
    saved = json.loads(next(rule.BASELINES.glob(rule.SAVED.format(sample))).read_text(encoding="utf-8"))
    report = copy.deepcopy(saved)
    report["cards"] = [row for row in report["cards"] if row["split"] == "dev"]
    report["run"] |= {"split": "dev", "far_passages": {"rule": "1", "asked": 1, "second_selections": {}}}
    report["prompts"].append({"prompt_id": "card.select_again", "version": "1.0.0", "body_sha256": "0" * 64})
    row = _pf_033(report)
    row["second_selection"] = "kept"
    row["scores"]["selection_f1"] = 0.8
    row["counts"]["underline_coach_in_selection"] = row["counts"]["underline_coach"]
    return report


def _set(**scores: float) -> Change:
    return lambda report: _pf_033(report)["scores"].update(scores)


def _not_kept(report: Report) -> None:
    _pf_033(report)["second_selection"] = "elsewhere"


def _asked_of_ld(report: Report) -> None:
    next(row for row in report["cards"] if row["event"] == "LD")["second_selection"] = "elsewhere"


def _half_the_underlining(report: Report) -> None:
    counts = _pf_033(report)["counts"]
    counts["underline_coach_in_selection"] = counts["underline_coach"] // 2


def _another_card_moved(report: Report) -> None:
    next(row for row in report["cards"] if row["case_ids"] == ["pf-008"])["counts"]["underline_model"] += 1


def _all_f1_lower(report: Report) -> None:
    for row in report["cards"]:
        row["scores"]["selection_f1"] = row["scores"]["selection_f1"] * 0.9


def _all_recall_lower(report: Report) -> None:
    for row in report["cards"]:
        row["scores"]["underline_recall"] = row["scores"]["underline_recall"] * 0.9


def _write(folder: Path, changes: dict[int, Change]) -> Path:
    folder.mkdir()
    for sample in rule.SAMPLES:
        report = _trial(sample)
        changes.get(sample, lambda _: None)(report)
        (folder / rule.TRIAL.replace("*", "x__").format(sample)).write_text(json.dumps(report))
    return folder


@pytest.mark.parametrize(
    ("changes", "missed"),
    [
        pytest.param({}, [], id="holds"),
        pytest.param({1: _not_kept}, [], id="kept in two"),
        pytest.param({1: _not_kept, 2: _not_kept}, ["4"], id="kept in one"),
        pytest.param({2: _asked_of_ld}, ["1", "2"], id="an LD card asked about"),
        pytest.param({2: _another_card_moved}, ["2"], id="another card moved"),
        pytest.param({3: lambda r: _pf_033(r).update(unsupported=["x"])}, ["3"], id="unsupported text"),
        pytest.param({3: lambda r: r["run"].update(cards_cut_as_several_passages=1)}, ["3"], id="a gap"),
        pytest.param({n: _set(selection_f1=0.49) for n in rule.SAMPLES}, ["5"], id="mean under a half"),
        pytest.param({1: _set(selection_f1=0.21)}, ["5"], id="one sample below its first cut"),
        pytest.param({1: _half_the_underlining}, ["6"], id="underlining lost"),
        pytest.param(dict.fromkeys(rule.SAMPLES, _all_f1_lower), ["2", "7", "9"], id="F1 down"),
        pytest.param(dict.fromkeys(rule.SAMPLES, _all_recall_lower), ["2", "8", "9"], id="recall down"),
    ],
)
def test_each_condition_on_the_dev_cards_can_miss(
    tmp_path: Path, changes: dict[int, Change], missed: list[str]
) -> None:
    conditions = rule.judge_dev(rule.read_trial(_write(tmp_path / "trial", changes)))

    assert [one.number for one in conditions if not one.holds] == missed


@pytest.mark.parametrize(
    ("change", "why"),
    [
        pytest.param(lambda r: r["route"].update(model_id="another"), "prod's route", id="model"),
        pytest.param(lambda r: r["run"]["far_passages"].update(rule="0"), "revision of the rule", id="rule"),
        pytest.param(lambda r: r["prompts"].pop(), "other prompt versions", id="versions"),
        pytest.param(lambda r: r["cards"].pop(), "27 dev cards", id="cards"),
    ],
)
def test_a_report_of_another_trial_is_refused(
    tmp_path: Path, change: Change, why: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert rule.main(["--reports", str(_write(tmp_path / "trial", {2: change}))]) == 2
    assert why in capsys.readouterr().err


KEPT: Final = [rule.RealCut(number == 1, "kept", f"card-{number}") for number in range(1, 6)]
"""Five kept cards, the dev site's long one first. Three quarters of five, rounded up, is four."""
NOT_KEPT: Final = [rule.RealCut(False, "elsewhere", None)] * 2


@pytest.mark.parametrize(
    ("cuts", "unusable", "overclaims", "missed"),
    [
        pytest.param([*KEPT, *NOT_KEPT], {"card-5"}, set[str](), [], id="four of five usable"),
        pytest.param(KEPT, {"card-4", "card-5"}, set[str](), ["12"], id="three of five"),
        pytest.param(KEPT, set[str](), {"card-2"}, ["13"], id="one overclaims"),
        pytest.param(KEPT, {"card-1"}, set[str](), ["14"], id="the long one is not usable"),
        pytest.param(
            [rule.RealCut(True, "elsewhere", None), *KEPT[1:]],
            set[str](),
            set[str](),
            ["14"],
            id="the long one has no second card",
        ),
        pytest.param(KEPT[1:4], set[str](), set[str](), ["10"], id="three asked about"),
        pytest.param([*KEPT[1:3], *NOT_KEPT], set[str](), set[str](), ["11"], id="two kept"),
    ],
)
def test_each_condition_on_the_real_cuts_can_miss(
    cuts: list[rule.RealCut], unusable: set[str], overclaims: set[str], missed: list[str]
) -> None:
    answers = {cut.card: (cut.card not in unusable, cut.card in overclaims) for cut in cuts if cut.card}

    assert [one.number for one in rule.judge_real(cuts, answers) if not one.holds] == missed


@pytest.mark.parametrize(
    ("rows", "why"),
    [
        pytest.param(["card-1,yes,no", "card-2,yes,"], "card-2 is not answered", id="a blank"),
        pytest.param(["card-1,yes,no"], "not for the cards", id="a card missing"),
        pytest.param(["card-1,yes,no", "card-1,no,no"], "answered twice", id="twice"),
    ],
)
def test_answers_the_coach_has_not_finished_are_not_judged(tmp_path: Path, rows: list[str], why: str) -> None:
    sheet = tmp_path / "answers.csv"
    sheet.write_text("\n".join(["Card,a,b", *rows]), encoding="utf-8")

    with pytest.raises(harness.SetupError, match=why):
        rule.read_answers(sheet, KEPT[:2])

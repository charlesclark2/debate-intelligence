"""The rule the newer models' typed cuts are read by on dev, fixed before the replay (v1-e09-t63)."""

from __future__ import annotations

import copy
import json
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path
from typing import Any, Final

import pytest
from tests.evals.card_spans import newer_model_rule
from tests.evals.card_spans.corpus import SetupError
from tests.evals.card_spans.cuts_reports import Figure, dev_rows
from tests.evals.card_spans.newer_model_rule import (
    FLOORS,
    PROD,
    RIGHT_TODAY,
    ROUTES,
    TOO_LONG,
    VERSIONS,
    EventScores,
    NewerModelFigures,
    judge,
    newer_model_figures,
    where_recall_is_lost,
)

AT_EVERY_EDGE: Final = NewerModelFigures(
    unsupported_cards=0,
    refused_cards=0,
    underline_recall=Figure(0.520, 0.500),
    events_on_average=FLOORS,
    events_in_the_gates_sample=FLOORS,
    f1=Figure(0.650, 0.740),
    short_f1=Figure(0.600, 0.700),
    short_under_half=("a", "b"),
    long_f1=Figure(0.700, 0.680),
    long_outside=Figure(20_000, 10_000),
    long_inside=Figure(0.850, 0.800),
    right_today={"a": (-0.05, -0.10), "b": (0.0, 0.0)},
    broken_cuts=0,
)
"""Made-up figures that meet every condition with nothing to spare."""


def _under(event: str, measure: str) -> dict[str, EventScores]:
    return {**FLOORS, event: replace(FLOORS[event], **{measure: getattr(FLOORS[event], measure) - 0.001})}


@pytest.mark.parametrize(
    ("changes", "failed"),
    [
        pytest.param({}, [], id="every-edge-passes"),
        pytest.param({"unsupported_cards": 1}, ["1"], id="1-unsupported-text"),
        pytest.param({"refused_cards": 1}, ["2"], id="2-a-refusal"),
        pytest.param({"underline_recall": Figure(0.520, 0.499)}, ["3"], id="3-underlines-less"),
        *(
            pytest.param({field: _under(event, measure)}, [number], id=f"{number}-{event}-{measure}")
            for field, number in (
                ("events_on_average", "4, average"),
                ("events_in_the_gates_sample", "4, sample 4"),
            )
            for event in FLOORS
            for measure in ("f1", "recall")
        ),
        pytest.param({"f1": Figure(0.650, 0.739)}, ["5"], id="5-too-little-gain"),
        pytest.param({"short_f1": Figure(0.600, 0.699)}, ["6"], id="6-short-cuts-gain-too-little"),
        pytest.param({"short_under_half": ("a", "b", "c")}, ["7"], id="7-still-too-short"),
        pytest.param({"long_f1": Figure(0.700, 0.679)}, ["8"], id="8-long-cuts-lose"),
        pytest.param({"long_outside": Figure(20_000, 10_001)}, ["9"], id="9-still-too-long"),
        pytest.param({"long_inside": Figure(0.850, 0.799)}, ["10"], id="10-shortened-too-far"),
        pytest.param({"right_today": {"a": (-0.051, 0.0)}}, ["11, average"], id="11-a-right-card-loses"),
        pytest.param({"right_today": {"a": (0.0, -0.101)}}, ["11, one sample"], id="11-one-bad-answer"),
        pytest.param({"broken_cuts": 1}, ["12"], id="12-one-broken-cut"),
    ],
)
def test_each_condition_fails_alone_just_past_its_edge(changes: dict[str, Any], failed: list[str]) -> None:
    """Protects the ruled numbers: a candidate just past one would otherwise take the one held-out look."""
    judged = judge(replace(AT_EVERY_EDGE, **changes))

    assert [one.number for one in judged if not one.holds] == failed


SAVED: Final[dict[str, Any]] = json.loads(PROD.read_text(encoding="utf-8"))
SAVED_ROWS: Final = dev_rows(SAVED)
FIELDS: Final = ("provider", "model_id", "effort", "max_tokens")


def _report(sample: int) -> dict[str, Any]:
    """Prod's own dev rows, as if the candidate had made them."""
    return {
        "run": {
            "sample": sample,
            "split": "dev",
            "golden_set": SAVED["run"]["golden_set"],
            "whole_sentences": True,
        },
        "prompts": [{"prompt_id": name, "version": version} for name, version in VERSIONS.items()],
        "prompt_routes": {step: dict(zip(FIELDS, route, strict=True)) for step, route in ROUTES.items()},
        "cards": copy.deepcopy(list(SAVED_ROWS.values())),
    }


def _three() -> dict[str, dict[str, Any]]:
    return {f"sample {sample}": _report(sample) for sample in (4, 5, 6)}


def _row(report: dict[str, Any], card: str) -> dict[str, Any]:
    return next(row for row in report["cards"] if row["case_ids"] == [card])


def _cut_as_the_coach_did(row: dict[str, Any]) -> None:
    counts = row["counts"]
    counts["selection_both"] = counts["selection_model"] = counts["selection_coach"]
    counts["underline_both"] = counts["underline_coach_in_selection"] = counts["underline_coach"]
    row["scores"] |= {"selection_f1": 1.0, "underline_recall": 1.0}


def _failed(candidate: dict[str, dict[str, Any]]) -> list[str]:
    return [one.number for one in judge(newer_model_figures(SAVED, candidate)) if not one.holds]


def test_the_card_groups_are_the_ones_prods_sample_gives() -> None:
    def outside(card: str) -> int:
        counts = SAVED_ROWS[card]["counts"]
        return counts["selection_model"] - counts["selection_both"]

    def missed(card: str) -> int:
        counts = SAVED_ROWS[card]["counts"]
        return counts["selection_coach"] - counts["selection_both"]

    assert {card for card in SAVED_ROWS if outside(card) > missed(card)} == TOO_LONG
    assert {card for card, row in SAVED_ROWS.items() if row["scores"]["selection_f1"] >= 0.9} == RIGHT_TODAY


def test_prods_own_answers_give_prods_published_figures_and_gain_nothing() -> None:
    """The forecast must weigh dev and held-out as the gate does, or condition 4 reads another floor. The
    held-out averages are published to three places, so the last place may differ."""
    figures = newer_model_figures(SAVED, _three())

    for event, published in {"Policy": (0.731, 0.573), "LD": (0.760, 0.589), "PF": (0.555, 0.539)}.items():
        forecast = figures.events_in_the_gates_sample[event]
        assert (forecast.f1, forecast.recall) == pytest.approx(published, abs=0.001)
    assert (len(figures.short_under_half), round(figures.long_outside.before)) == (5, 26589)
    assert [one.number for one in judge(figures) if not one.holds] == ["5", "6", "7", "9"]


def test_the_coachs_own_cuts_pass_and_one_bad_sample_is_seen_in_the_sample_for_the_gate() -> None:
    candidate = _three()
    for report in candidate.values():
        for row in report["cards"]:
            _cut_as_the_coach_did(row)
    assert _failed(candidate) == []

    for row in candidate["sample 4"]["cards"]:
        if row["event"] == "LD" and row["case_ids"][0] not in RIGHT_TODAY:
            row["scores"]["underline_recall"] = 0.3
    assert _failed(candidate) == ["4, sample 4"]

    _row(candidate["sample 6"], "ld-017")["scores"]["selection_f1"] = 0.88
    assert _failed(candidate) == ["4, sample 4", "11, one sample"]


def _unsupported(report: dict[str, Any]) -> None:
    report["cards"][0]["unsupported"] = ["body"]


def _refused(report: dict[str, Any]) -> None:
    report["cards"][0]["refused"] = ["invalid"]


def _several_passages(report: dict[str, Any]) -> None:
    report["run"]["cards_cut_as_several_passages"] = 1


@pytest.mark.parametrize(
    ("spoil", "failed"), [(_unsupported, "1"), (_refused, "2"), (_several_passages, "12")]
)
def test_one_card_in_one_sample_is_enough_to_fail(
    spoil: Callable[[dict[str, Any]], None], failed: str
) -> None:
    candidate = _three()
    before = _failed(candidate)
    spoil(candidate["sample 6"])

    assert set(_failed(candidate)) - set(before) == {failed}


def _no_second_question(report: dict[str, Any]) -> None:
    report["prompts"] = [one for one in report["prompts"] if one["prompt_id"] != "card.mark_again"]


def _other_effort(report: dict[str, Any]) -> None:
    report["prompt_routes"]["card.select"]["effort"] = "medium"


def _no_whole_sentences(report: dict[str, Any]) -> None:
    del report["run"]["whole_sentences"]


def _no_types(report: dict[str, Any]) -> None:
    report["run"]["card_types"] = "none"


def _other_golden_set(report: dict[str, Any]) -> None:
    report["run"]["golden_set"] = "0" * 64


def _a_card_missing(report: dict[str, Any]) -> None:
    report["cards"].pop()


def _the_same_sample_twice(report: dict[str, Any]) -> None:
    report["run"]["sample"] = 4


@pytest.mark.parametrize(
    "change",
    [
        _no_second_question,
        _other_effort,
        _no_whole_sentences,
        _no_types,
        _other_golden_set,
        _a_card_missing,
        _the_same_sample_twice,
    ],
)
def test_a_report_of_anything_but_the_candidate_is_refused(change: Callable[[dict[str, Any]], None]) -> None:
    """The committed samples, made without the second question, are not what the rule reads."""
    candidate = _three()
    change(candidate["sample 5"])

    with pytest.raises(SetupError):
        newer_model_figures(SAVED, candidate)


def test_an_ld_cards_lost_recall_is_split_between_the_cut_and_the_underlining() -> None:
    candidate = _three()
    for report in candidate.values():
        _row(report, "ld-009")["counts"] |= {
            "underline_coach": 1000,
            "underline_coach_in_selection": 700,
            "underline_both": 400,
        }

    line = next(one for one in where_recall_is_lost(SAVED, candidate) if "`ld-009`" in one)

    assert "| 0.400 | 0.300 | 0.300 |" in line


def test_the_command_prints_each_condition_and_the_verdict(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    paths = [tmp_path / f"{sample}.json" for sample in (4, 5, 6)]
    for path, report in zip(paths, _three().values(), strict=True):
        path.write_text(json.dumps(report), encoding="utf-8")

    assert newer_model_rule.main([str(path) for path in paths]) == 0
    printed = capsys.readouterr().out
    assert "| 5 | All 27: F1 up by 0.09 or more |" in printed
    assert "Passes on dev: no" in printed
    assert newer_model_rule.main([str(paths[0])]) == 2

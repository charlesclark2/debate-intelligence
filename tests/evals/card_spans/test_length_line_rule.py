"""The rule 1.9.0's cuts are read by on dev, fixed before the recording (v1-e09-t61)."""

from __future__ import annotations

import copy
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path
from statistics import fmean
from typing import Any, Final

import pytest
from tests.evals.card_spans import length_line_rule as rule
from tests.evals.card_spans.corpus import SetupError
from tests.evals.card_spans.cuts_reports import dev_rows, f1_of, read_report
from tests.evals.card_spans.length_line_rule import (
    BASE_CUTS,
    BASE_MARKED,
    NOT_ASKED,
    RIGHT_TODAY,
    SAMPLES,
    THE_OTHERS,
    TOO_SHORT,
    VARY_ON_THEIR_OWN,
    Forecast,
    LengthLineFigures,
    judge,
    length_line_figures,
)
from tests.evals.card_spans.metrics import ratio
from tests.evals.card_spans.newer_model_rule import PROD
from tests.evals.card_spans.second_look_rule import Figure

AT_EVERY_EDGE: Final = LengthLineFigures(
    short_recall=Figure(0.40, 0.50),
    short_recall_without_the_lead=Figure(0.45, 0.45),
    ld_underline_recall=Forecast(0.53, 0.53),
    f1_by_event={"Policy": Forecast(0.68, 0.68), "LD": Forecast(0.70, 0.70), "PF": Forecast(0.50, 0.50)},
    ld_underlining_held=Figure(0.738, 0.80),
    right_average={"a": -0.05},
    right_below_lowest={"a": -0.10},
    others_below_lowest={"b": -0.10},
    long_words_outside=Figure(1683, 1683),
    short_precision=Figure(0.99, 0.90),
    precision=Figure(0.86, 0.848),
    f1=Figure(0.745, 0.7461),
)
"""Made-up figures that meet every condition with nothing to spare."""


def _event(event: str, **changes: float) -> dict[str, Forecast]:
    return {**AT_EVERY_EDGE.f1_by_event, event: replace(AT_EVERY_EDGE.f1_by_event[event], **changes)}


@pytest.mark.parametrize(
    ("changes", "failed"),
    [
        pytest.param({}, [], id="every-edge-passes"),
        pytest.param({"short_recall": Figure(0.40, 0.499)}, ["1"], id="1-too-little-gain"),
        pytest.param({"short_recall_without_the_lead": Figure(0.45, 0.449)}, ["2"], id="2-one-card-alone"),
        pytest.param({"ld_underline_recall": Forecast(0.529, 0.53)}, ["3, average"], id="3-ld-recall"),
        pytest.param({"ld_underline_recall": Forecast(0.53, 0.529)}, ["3, sample 7"], id="3-ld-recall-in-7"),
        *(
            pytest.param(
                {"f1_by_event": _event(event, **{field: floor - 0.001})}, [number], id=f"3-{event}-{field}"
            )
            for event, floor in (("Policy", 0.68), ("LD", 0.70), ("PF", 0.50))
            for field, number in (("average", "3, average"), ("named_sample", "3, sample 7"))
        ),
        pytest.param({"ld_underlining_held": Figure(0.738, 0.799)}, ["3b"], id="3b-underlining-held"),
        pytest.param({"right_average": {"a": -0.051}}, ["4, average"], id="4-a-right-card-loses"),
        pytest.param({"right_below_lowest": {"a": -0.101}}, ["4, one sample"], id="4-one-bad-answer"),
        pytest.param({"others_below_lowest": {"b": -0.101}}, ["5"], id="5-another-card-cut-shorter"),
        pytest.param({"long_words_outside": Figure(1683, 1684)}, ["6"], id="6-longer"),
        pytest.param({"short_precision": Figure(0.99, 0.899)}, ["6b"], id="6b-short-cards-run-on"),
        pytest.param({"precision": Figure(0.86, 0.847)}, ["6c"], id="6c-precision"),
        pytest.param({"f1": Figure(0.745, 0.746)}, ["6c"], id="6c-f1-is-above-and-not-at"),
    ],
)
def test_each_condition_fails_alone_just_past_its_edge(changes: dict[str, Any], failed: list[str]) -> None:
    """Protects the ruled numbers: a line just past one would otherwise join the next candidate."""
    assert [one.number for one in judge(replace(AT_EVERY_EDGE, **changes)) if not one.holds] == failed


SAVED: Final = [read_report(path) for path in BASE_CUTS]
MARKED: Final = [read_report(path) for path in BASE_MARKED]
PRODS: Final = read_report(PROD)


def _new() -> dict[str, dict[str, Any]]:
    """1.4.0's own cuts, as if 1.9.0 had made them."""
    reports: dict[str, dict[str, Any]] = {}
    for sample, saved in zip(SAMPLES, SAVED, strict=True):
        report = copy.deepcopy(saved)
        report["run"] |= {"sample": sample, "left_out": [NOT_ASKED]}
        report["prompts"][0]["version"] = "1.9.0"
        report["cards"] = [row for row in report["cards"] if row["case_ids"] != [NOT_ASKED]]
        reports[f"sample {sample}"] = report
    return reports


def _cut(report: dict[str, Any], card: str) -> dict[str, Any]:
    return next(row["cut"] for row in report["cards"] if row["case_ids"] == [card])


def _figures(new: dict[str, dict[str, Any]]) -> LengthLineFigures:
    return length_line_figures(PRODS, SAVED, MARKED, new)


def _f1s(card: str) -> list[float]:
    return [f1_of(dev_rows(report)[card]["cut"]) for report in SAVED]


def _recalls(card: str) -> list[float]:
    cuts = [dev_rows(report)[card]["cut"] for report in SAVED]
    return [ratio(cut["selection_both"], cut["selection_coach"]) for cut in cuts]


def test_the_groups_are_the_ones_1_4_0_s_saved_cuts_make() -> None:
    cards = dev_rows(SAVED[0]).keys()

    assert {card for card in cards if fmean(_recalls(card)) < 0.70} == TOO_SHORT
    assert {card for card in cards if fmean(_f1s(card)) >= 0.90} == RIGHT_TODAY
    assert {card for card in RIGHT_TODAY if max(_f1s(card)) - min(_f1s(card)) > 0.10} == VARY_ON_THEIR_OWN
    assert cards - TOO_SHORT - RIGHT_TODAY == THE_OTHERS


def test_1_4_0_against_itself_fails_only_where_a_gain_is_asked_for() -> None:
    """The figures the PM ruled on, and no card or length it already meets is failed by chance."""
    figures = _figures(_new())

    assert (round(figures.short_recall.after, 3), figures.short_recall.change) == (0.399, 0)
    assert round(figures.ld_underline_recall.average, 3) == 0.521
    assert round(figures.f1_by_event["LD"].named_sample, 3) == 0.696
    assert round(figures.ld_underlining_held.after, 3) == 0.738
    assert figures.long_words_outside.after == pytest.approx(1682.67, abs=0.01)
    assert figures.right_average == dict.fromkeys(sorted(RIGHT_TODAY - VARY_ON_THEIR_OWN), 0)
    assert [one.number for one in judge(figures) if not one.holds] == [
        "1",
        "3, average",
        "3, sample 7",
        "3, sample 7",
        "3b",
        "6c",
    ]


THE_REST_OF_THE_SOURCE: Final = {
    "ld-006": (3486, 8003),
    "ld-017": (12986, 15163),
    "ld-021": (5461, 7369),
    "pf-008": (4044, 4308),
    "pf-010": (2606, 3585),
    "pf-024": (6814, 7191),
    "policy-014": (2093, 2093),
}
"""Scored characters of each short card the arm can change: the coach's card, and from its start to its
source's end. Counts alone."""


def test_an_arm_that_runs_every_short_card_to_the_end_of_its_source_fails() -> None:
    """Recall alone would pass it: the coach's whole card is in every cut, and so is all that follows."""
    new = _new()
    for report in new.values():
        for card, (coach, to_the_end) in THE_REST_OF_THE_SOURCE.items():
            cut = _cut(report, card)
            assert cut["selection_coach"] == coach
            cut |= {
                "selection_both": coach,
                "selection_model": to_the_end,
                "underline_coach_in_selection": cut["underline_coach"],
            }

    assert THE_REST_OF_THE_SOURCE.keys() == TOO_SHORT - {NOT_ASKED}
    assert [one.number for one in judge(_figures(new)) if not one.holds] == ["6b", "6c"]


def test_ld_017_whole_is_forecast_at_the_lower_rate_and_left_out_of_condition_2() -> None:
    """`ld-017` whole: prod finds 0.490 of what it holds and 1.4.0 finds 0.768, so 0.490 is taken."""
    new = _new()
    for report in new.values():
        cut = _cut(report, "ld-017")
        cut |= {
            "selection_both": cut["selection_coach"],
            "selection_model": cut["selection_coach"],
            "underline_coach_in_selection": cut["underline_coach"],
        }
    figures = _figures(new)

    assert figures.ld_underline_recall.average == pytest.approx(0.5476, abs=1e-4)
    assert round(figures.ld_underlining_held.after, 3) == 0.822
    assert figures.short_recall.change > 0.10
    assert figures.short_recall_without_the_lead.change == 0


def test_a_refused_cut_scores_nothing_and_is_not_averaged_away() -> None:
    new = _new()
    row = next(row for row in new["sample 8"]["cards"] if row["case_ids"] == ["policy-006"])
    row["refused"] = True
    row["cut"] |= dict.fromkeys(
        ("words", "words_outside", "selection_both", "selection_model", "underline_coach_in_selection"), 0
    )
    figures = _figures(new)

    assert figures.right_below_lowest["policy-006"] == pytest.approx(-min(_f1s("policy-006")))
    assert figures.right_average["policy-006"] == pytest.approx(-1 / 3, abs=1e-3)
    assert "Refused: 1." in rule.each_card(SAVED, new)


def _of_another_version(report: dict[str, Any]) -> None:
    report["prompts"][0]["version"] = "1.4.0"


def _at_another_effort(report: dict[str, Any]) -> None:
    report["prompt_routes"]["card.select"]["effort"] = "medium"


def _on_another_set(report: dict[str, Any]) -> None:
    report["run"]["golden_set"] = "another"


def _without_types(report: dict[str, Any]) -> None:
    report["run"]["card_types"] = "none"


def _of_every_card(report: dict[str, Any]) -> None:
    del report["run"]["left_out"]


def _short_of_a_card(report: dict[str, Any]) -> None:
    report["cards"].pop()


def _of_the_same_sample(report: dict[str, Any]) -> None:
    report["run"]["sample"] = 7


def _of_marked_cards(report: dict[str, Any]) -> None:
    report["format"] = "card-span-report/1"


@pytest.mark.parametrize(
    ("change", "refusal"),
    [
        (_of_another_version, "was cut with card.select 1.4.0"),
        (_at_another_effort, "was not answered on dev's route"),
        (_on_another_set, "was scored on another golden set"),
        (_without_types, "was made without the cards' types"),
        (_of_every_card, "does not hold every dev card but ld-020"),
        (_short_of_a_card, "does not hold every dev card but ld-020"),
        (_of_the_same_sample, "the rule reads samples"),
        (_of_marked_cards, "is not a report of card.select's cuts alone"),
    ],
)
def test_a_report_of_anything_else_is_refused(change: Callable[[dict[str, Any]], None], refusal: str) -> None:
    new = _new()
    change(new["sample 9"])

    with pytest.raises(SetupError, match=refusal):
        _figures(new)


def test_the_reader_prints_every_condition_and_one_verdict(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    new = _new()
    monkeypatch.setattr(rule, "read_report", lambda path: new.get(path.name) or read_report(path))

    assert rule.main([str(tmp_path / name) for name in new]) == 0
    printed = capsys.readouterr().out

    assert printed.count("| yes |") + printed.count("| no |") == 18
    assert printed.splitlines()[-1].startswith("Verdict on dev: MISSES 1; 3, average;")

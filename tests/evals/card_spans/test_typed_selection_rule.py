"""The rule for `card.select` 1.4.0 on prod's model, fixed before it is recorded (v1-e09-t56).

A rule nobody can change after a recording is worth only what its edges are: each condition is shown to fail
alone just past its limit and to hold at it. The reports are made from the committed counts of prod's cuts.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path
from typing import Any, Final

import pytest
from tests.evals.card_spans import typed_selection_rule
from tests.evals.card_spans.corpus import SetupError
from tests.evals.card_spans.cuts_reports import BASELINE, dev_rows, read_report
from tests.evals.card_spans.second_look import CUT_COUNTS
from tests.evals.card_spans.second_look_rule import CUTS_FORMAT, Figure
from tests.evals.card_spans.short_cut_rule import ONE_PASSAGE
from tests.evals.card_spans.trim_rule import JOINED
from tests.evals.card_spans.typed_selection_rule import (
    SelectionFigures,
    judge,
    reported,
    selection_figures,
)

SAVED: Final = read_report(BASELINE)
SAVED_ROWS: Final = dev_rows(SAVED)

AT_EVERY_LIMIT: Final = SelectionFigures(
    f1=Figure(0.500, 0.590),
    one_passage_f1=Figure(0.500, 0.600),
    joined_f1=Figure(0.500, 0.480),
    joined_outside=Figure(1000, 500),
    joined_inside=Figure(0.800, 0.750),
    under_half=3,
    right_cut_change=-0.05,
    right_cut_change_in_one_sample=-0.10,
    broken_cuts=0,
    refused=0,
)


@pytest.mark.parametrize(
    ("past", "failed"),
    [
        ({}, []),
        ({"f1": Figure(0.500, 0.589)}, ["1"]),
        ({"one_passage_f1": Figure(0.500, 0.599)}, ["2"]),
        ({"joined_f1": Figure(0.500, 0.479)}, ["3"]),
        ({"joined_outside": Figure(1000, 501)}, ["4"]),
        ({"joined_inside": Figure(0.800, 0.749)}, ["5"]),
        ({"under_half": 4}, ["6"]),
        ({"right_cut_change": -0.051}, ["7, average"]),
        ({"right_cut_change_in_one_sample": -0.101}, ["7, one sample"]),
        ({"broken_cuts": 1}, ["8"]),
        ({"refused": 1}, ["9"]),
    ],
)
def test_each_condition_fails_alone_just_past_its_limit(past: dict[str, Any], failed: list[str]) -> None:
    assert [one.number for one in judge(replace(AT_EVERY_LIMIT, **past)) if not one.holds] == failed


def _the_coachs_card(card: str) -> dict[str, int]:
    counts = SAVED_ROWS[card]["counts"]
    return {
        "selection_both": counts["selection_coach"],
        "selection_model": counts["selection_coach"],
        "underline_coach_in_selection": counts["underline_coach"],
    }


def _cuts(sample: int, moved: dict[str, dict[str, int]] | None = None) -> dict[str, Any]:
    """A report of 1.1.0's own cuts, but for the cards `moved` gives other counts."""
    return {
        "format": CUTS_FORMAT,
        "run": {"sample": sample, "golden_set": SAVED["run"]["golden_set"]},
        "prompts": [{"prompt_id": "card.select", "version": "1.4.0"}],
        "answered_by": ["anthropic.claude-sonnet-4-6"],
        "totals": {"cost_usd": 0.5},
        "cards": [
            {
                **{name: row[name] for name in ("case_ids", "event", "split")},
                "cut": {name: row["counts"][name] for name in CUT_COUNTS} | (moved or {}).get(card, {}),
                "passages_named": 1,
                "refused": False,
                "one_passage": True,
                "repairs": 0,
            }
            for card, row in SAVED_ROWS.items()
        ],
    }


def _three(*reports: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {f"cuts {number}": report for number, report in enumerate(reports, start=1)}


def test_prods_own_cuts_give_the_figures_the_limits_were_chosen_from() -> None:
    """Another baseline, or a card in the wrong group, would move what every limit asks."""
    figures = selection_figures(SAVED, _three(_cuts(1), _cuts(2), _cuts(3)))

    today = (figures.f1, figures.one_passage_f1, figures.joined_f1, figures.joined_inside)
    assert [round(one.before, 3) for one in today] == [0.538, 0.506, 0.587, 0.869]
    assert all(one.change == pytest.approx(0) for one in today)
    assert (figures.joined_outside.before, figures.under_half) == (28748, 6)
    assert [one.number for one in judge(figures) if not one.holds] == ["1", "2", "4", "6"]


def test_cutting_what_the_coach_cut_passes_and_one_group_alone_does_not() -> None:
    """Mending only the long cuts, or only the short ones, is what the coach has refused."""

    def failed(cards: frozenset[str]) -> list[str]:
        moved = {card: _the_coachs_card(card) for card in cards}
        figures = selection_figures(SAVED, _three(*(_cuts(number, moved) for number in (1, 2, 3))))
        return [one.number for one in judge(figures) if not one.holds]

    assert failed(ONE_PASSAGE | JOINED) == []
    assert failed(JOINED) == ["2", "6"]
    assert failed(ONE_PASSAGE) == ["4"]


def test_one_bad_answer_about_a_right_cut_fails_though_its_average_holds() -> None:
    perfect = {card: _the_coachs_card(card) for card in SAVED_ROWS}
    longer = round(perfect["ld-013"]["selection_model"] * 1.24)
    once = perfect | {"ld-013": perfect["ld-013"] | {"selection_model": longer}}

    figures = selection_figures(SAVED, _three(_cuts(1, perfect), _cuts(2, once), _cuts(3, perfect)))

    assert [one.number for one in judge(figures) if not one.holds] == ["7, one sample"]


def _named(name: str, value: Any) -> Callable[[dict[str, Any]], None]:
    return lambda report: report.update({name: value})


def _a_second_step(report: dict[str, Any]) -> None:
    del report["cards"][0]["passages_named"]


def _no_types(report: dict[str, Any]) -> None:
    report["run"]["card_types"] = "none"


def _another_golden_set(report: dict[str, Any]) -> None:
    report["run"]["golden_set"] = "0" * 64


def _a_card_missing(report: dict[str, Any]) -> None:
    del report["cards"][0]


@pytest.mark.parametrize(
    ("spoil", "refusal"),
    [
        (_a_second_step, "not a cuts report of a selection alone"),
        (_named("prompts", [{"prompt_id": "card.select", "version": "1.1.0"}]), "of card.select 1.1.0"),
        (_no_types, "cut with no card type"),
        (_named("answered_by", ["claude-sonnet-5-5"]), "answered by claude-sonnet-5-5"),
        (_another_golden_set, "another golden set"),
        (_a_card_missing, "does not hold every dev card"),
    ],
)
def test_a_report_of_something_else_is_refused(spoil: Callable[[dict[str, Any]], None], refusal: str) -> None:
    other = _cuts(3)
    spoil(other)

    with pytest.raises(SetupError, match=refusal):
        selection_figures(SAVED, _three(_cuts(1), _cuts(2), other))


def test_the_command_prints_what_the_pm_asked_to_see_beside_the_verdict(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    first = _cuts(1, {"ld-003": _the_coachs_card("ld-003")})
    rows = {row["case_ids"][0]: row for row in first["cards"]}
    rows["ld-016"]["at_the_coachs_new_end"] = rows["ld-016"]["cut"] | _the_coachs_card("ld-016")
    rows["pf-024"] |= {"passages_named": 2, "repairs": 1}
    rows["pf-008"] |= {"refused": True}
    paths: list[str] = []
    for number, report in enumerate((first, _cuts(2), _cuts(3)), start=1):
        paths.append(str(tmp_path / f"{number}.json"))
        Path(paths[-1]).write_text(json.dumps(report), encoding="utf-8")

    assert typed_selection_rule.main(paths) == 0
    printed = capsys.readouterr().out
    assert "| 9 | No card refused | 1 refused | no |" in printed
    assert "Passes on dev: no" in printed
    assert "| LD | 6 | 0.713 to 0.751: +0.038 |" in printed
    assert "`ld-016`: F1 0.181 at its committed label, and 1.000 at the end the coach" in printed
    assert "| `pf-008` | joined | 0.300 to 0.300: +0.000 | refused/0.300/0.300 |" in printed
    assert (
        "1 of 60 answers named several passages, which were joined. 1 were repaired. They cost $1.5000."
        in printed
    )
    assert typed_selection_rule.main(paths[:2]) == 2
    assert reported(SAVED, _three(first))[0].startswith("| Event, not judged")

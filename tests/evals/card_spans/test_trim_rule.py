"""The rule a trim of the joined cuts is judged by, fixed before one is recorded (v1-e09-t56, 2026-12-25)."""

from __future__ import annotations

import copy
import json
from collections.abc import Callable
from dataclasses import replace
from typing import Any, Final

import pytest
from tests.evals.card_spans import trim_rule
from tests.evals.card_spans.corpus import SetupError
from tests.evals.card_spans.second_look_rule import CUTS_FORMAT, Figure
from tests.evals.card_spans.trim_rule import (
    BASELINE,
    JOINED,
    CutFigures,
    MarkedFigures,
    cut_figures,
    judge_cuts,
    judge_marked,
    marked_figures,
    reported,
)

AT_EVERY_EDGE: Final = CutFigures(
    f1=Figure(0.538, 0.568),
    ld_f1=Figure(0.713, 0.693),
    joined_outside=Figure(28748, 14374),
    joined_inside=Figure(0.869, 0.819),
    broken_cuts=0,
)
MARKED_AT_EVERY_EDGE: Final = MarkedFigures(Figure(0.478, 0.458), refused_cards=0, unsupported_cards=0)

SAVED: Final[dict[str, Any]] = json.loads(BASELINE.read_text(encoding="utf-8"))
CUT_COUNTS: Final = (
    "selection_both",
    "selection_model",
    "selection_coach",
    "underline_coach",
    "underline_coach_in_selection",
)


@pytest.mark.parametrize(
    ("changes", "failed"),
    [
        pytest.param({}, [], id="every-edge-passes"),
        pytest.param({"f1": Figure(0.538, 0.567)}, ["1"], id="1-too-little-gain"),
        pytest.param({"ld_f1": Figure(0.713, 0.692)}, ["2"], id="2-ld-loses-too-much"),
        pytest.param({"joined_outside": Figure(28748, 14374.4)}, ["3"], id="3-too-much-left"),
        pytest.param({"joined_inside": Figure(0.869, 0.818)}, ["4"], id="4-underlining-taken-off"),
        pytest.param({"broken_cuts": 1}, ["5, passages"], id="5-one-broken-cut"),
    ],
)
def test_each_condition_on_the_cuts_fails_alone_just_past_its_edge(
    changes: dict[str, Any], failed: list[str]
) -> None:
    """Protects the ruled numbers: a trim just past one would otherwise be paid for and put to the PM."""
    judged = judge_cuts(replace(AT_EVERY_EDGE, **changes))

    assert [one.number for one in judged if not one.holds] == failed


@pytest.mark.parametrize(
    ("changes", "failed"),
    [
        pytest.param({}, [], id="every-edge-passes"),
        pytest.param({"refused_cards": 1}, ["5, cards"], id="5-a-refusal"),
        pytest.param({"unsupported_cards": 1}, ["5, cards"], id="5-unsupported-text"),
        pytest.param({"underline_recall": Figure(0.478, 0.457)}, ["6"], id="6-underline-recall"),
    ],
)
def test_each_condition_on_the_marked_cards_fails_alone_just_past_its_edge(
    changes: dict[str, Any], failed: list[str]
) -> None:
    judged = judge_marked(replace(MARKED_AT_EVERY_EDGE, **changes))

    assert [one.number for one in judged if not one.holds] == failed


def _cuts(sample: int, trims: dict[str, dict[str, int]] | None = None) -> dict[str, Any]:
    """A cuts report from the saved cuts; `trims` gives a card's cut other counts than its first cut's."""
    rows = []
    for row in SAVED["cards"]:
        [card] = row["case_ids"] if row["split"] == "dev" else [None]
        if card is None:
            continue
        first = {"words": 100, **{name: row["counts"][name] for name in CUT_COUNTS}}
        rows.append(
            {
                **{name: row[name] for name in ("case_ids", "event", "split")},
                "first_cut": first,
                "cut": first | (trims or {}).get(card, {}),
                "asked": card in JOINED,
                "usable": True,
                "one_passage": True,
                "repairs": 0,
            }
        )
    return {
        "format": CUTS_FORMAT,
        "run": {"sample": sample, "golden_set": SAVED["run"]["golden_set"]},
        "totals": {"cost_usd": 0.12},
        "cards": rows,
    }


def _three(*reports: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {f"cuts {number}": report for number, report in enumerate(reports, start=1)}


def _coach_text_alone(card: str) -> dict[str, int]:
    [row] = [row for row in SAVED["cards"] if row["case_ids"] == [card]]
    return {"selection_model": row["counts"]["selection_both"]}


def test_the_saved_cuts_give_the_figures_the_rule_was_ruled_on() -> None:
    """The proposal's "today" column, from the committed report: another baseline would move every ask."""
    figures = cut_figures(SAVED, _three(_cuts(1), _cuts(2), _cuts(3)))

    assert (round(figures.f1.before, 3), round(figures.ld_f1.before, 3)) == (0.538, 0.713)
    assert (round(figures.joined_outside.before), round(figures.joined_inside.before, 3)) == (28748, 0.869)
    assert [one.number for one in judge_cuts(figures) if not one.holds] == ["1", "3"]


def test_the_samples_are_averaged_and_the_gain_is_shown_without_the_two_cards_that_hold_most_of_it() -> None:
    """`pf-027` and `pf-033` are trimmed to the coach's own text in every sample, `pf-024` in one of three."""
    two = {card: _coach_text_alone(card) for card in ("pf-027", "pf-033")}
    three = two | {"pf-024": _coach_text_alone("pf-024")}
    cuts = _three(_cuts(1, two), _cuts(2, two), _cuts(3, three))
    [unusable] = [row for row in cuts["cuts 1"]["cards"] if row["case_ids"] == ["ld-006"]]
    unusable |= {"usable": False, "repairs": 1}

    def gain(card: str) -> float:
        """The F1 a card gains when nothing but the coach's text is left: 2R / (1 + R) against its own."""
        [row] = [row["counts"] for row in SAVED["cards"] if row["case_ids"] == [card]]
        both, cut, coach = (row[f"selection_{name}"] for name in ("both", "model", "coach"))
        return 2 * both / (both + coach) - 2 * both / (cut + coach)

    unusable["one_passage"] = False
    figures, text = cut_figures(SAVED, cuts), "\n".join(reported(cuts))

    assert figures.broken_cuts == 1
    assert figures.f1.change == pytest.approx((gain("pf-027") + gain("pf-033") + gain("pf-024") / 3) / 20)
    [without] = [line for line in text.splitlines() if line.startswith("| Without pf-027 and pf-033 |")]
    assert without.endswith(f": {gain('pf-024') / 3 / 18:+.3f} |")
    assert "1 of 24 cuts were left whole" in text
    assert "1 answers were repaired" in text


def _other_format(report: dict[str, Any]) -> None:
    report["format"] = "card-span-eval-report/1"


def _other_golden_set(report: dict[str, Any]) -> None:
    report["run"]["golden_set"] = "0" * 64


def _card_missing(report: dict[str, Any]) -> None:
    report["cards"].pop()


def _other_first_cut(report: dict[str, Any]) -> None:
    report["cards"][0]["first_cut"]["selection_model"] += 1


def _one_passage_asked(report: dict[str, Any]) -> None:
    report["cards"][0]["asked"] = True


def _same_sample(report: dict[str, Any]) -> None:
    report["run"]["sample"] = 1


@pytest.mark.parametrize(
    ("spoil", "named"),
    [
        (_other_format, "is not a cuts report"),
        (_other_golden_set, "another golden set"),
        (_card_missing, "does not hold every dev card"),
        (_other_first_cut, "did not start from the saved cuts: ld-003"),
        (_one_passage_asked, "asked about ld-003"),
        (_same_sample, "3 cuts reports of different samples"),
    ],
)
def test_a_report_that_measures_something_else_is_refused(
    spoil: Callable[[dict[str, Any]], None], named: str
) -> None:
    report = copy.deepcopy(_cuts(3))
    spoil(report)

    with pytest.raises(SetupError, match=named):
        cut_figures(SAVED, _three(_cuts(1), _cuts(2), report))


def _marked(cuts: dict[str, Any], markup: str = "2.0.0", recall: float = 0.5) -> dict[str, Any]:
    return {
        "run": cuts["run"],
        "prompts": [{"prompt_id": "card.markup", "version": markup}],
        "cards": [
            {
                **{name: row[name] for name in ("case_ids", "split")},
                "counts": row["cut"],
                "scores": {"underline_recall": recall},
                "refused": [],
                "unsupported": [],
            }
            for row in cuts["cards"]
        ],
    }


def test_the_marked_reports_must_be_of_the_trimmed_cuts_with_the_same_markup() -> None:
    both = {card: _coach_text_alone(card) for card in ("pf-027", "pf-033")}
    cuts = _three(*(_cuts(number, both) for number in (1, 2, 3)))
    before = _marked(_cuts(1), recall=0.6)
    marked = {name: _marked(report) for name, report in cuts.items()}
    marked["cuts 2"]["cards"][0]["refused"] = ["MODEL_OUTPUT_INVALID"]

    assert marked_figures(before, cuts, marked) == MarkedFigures(Figure(0.6, 0.5), 1, 0)
    with pytest.raises(SetupError, match=r"pf-027 sample 1, pf-033 sample 1"):
        marked_figures(before, cuts, marked | {"cuts 1": _marked(_cuts(1))})
    with pytest.raises(SetupError, match=r"card\.markup 1\.1\.0, not 2\.0\.0"):
        marked_figures(before, cuts, marked | {"cuts 1": _marked(cuts["cuts 1"], "1.1.0")})


def test_the_command_prints_each_condition_and_whether_to_mark_the_cuts_up(
    tmp_path: Any, capsys: pytest.CaptureFixture[str]
) -> None:
    paths = []
    for number in (1, 2, 3):
        path = tmp_path / f"{number}.json"
        path.write_text(json.dumps(_cuts(number)), encoding="utf-8")
        paths.append(str(path))

    assert trim_rule.main(["--cuts", *paths]) == 0
    printed = capsys.readouterr().out
    assert "To be marked up: no" in printed
    assert "28,748 to 28,748 characters | no |" in printed
    assert trim_rule.main(["--cuts", *paths[:2]]) == 2

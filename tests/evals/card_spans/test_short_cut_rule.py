"""The rule a second look at prod's short cuts is judged by, fixed before one is recorded (v1-e09-t56)."""

from __future__ import annotations

import copy
import json
from collections.abc import Callable
from dataclasses import replace
from typing import Any, Final

import pytest
from tests.evals.card_spans import short_cut_rule
from tests.evals.card_spans.corpus import SetupError
from tests.evals.card_spans.cuts_reports import BASELINE, MarkedFigures, f1_of
from tests.evals.card_spans.second_look import CUT_COUNTS
from tests.evals.card_spans.second_look_rule import CUTS_FORMAT, THE_COACHS, Figure
from tests.evals.card_spans.short_cut_rule import (
    ONE_PASSAGE,
    CoachsCutFigures,
    ShortCutFigures,
    coachs_cut_figures,
    judge_coachs_cuts,
    judge_cuts,
    judge_marked,
    reported,
    short_cut_figures,
)

AT_EVERY_EDGE: Final = ShortCutFigures(
    f1=Figure(0.506, 0.606),
    inside=Figure(0.482, 0.632),
    precision=Figure(0.808, 0.758),
    rise_without_the_best_card=0.05,
    under_half=3,
    right_cut_change=-0.05,
    right_cut_change_in_one_sample=-0.10,
    other_cut_change=-0.10,
    broken_cuts=0,
)
SAVED: Final[dict[str, Any]] = json.loads(BASELINE.read_text(encoding="utf-8"))
SAVED_ROWS: Final = {
    row["case_ids"][0]: row for row in SAVED["cards"] if row["split"] == "dev" and len(row["case_ids"]) == 1
}


@pytest.mark.parametrize(
    ("changes", "failed"),
    [
        pytest.param({}, [], id="every-edge-passes"),
        pytest.param({"f1": Figure(0.506, 0.605)}, ["1"], id="1-too-little-gain"),
        pytest.param({"inside": Figure(0.482, 0.631)}, ["2"], id="2-too-little-underlining"),
        pytest.param({"precision": Figure(0.808, 0.757)}, ["3"], id="3-too-much-else"),
        pytest.param({"rise_without_the_best_card": 0.049}, ["4"], id="4-one-card-carries-it"),
        pytest.param({"under_half": 4}, ["5"], id="5-still-too-short"),
        pytest.param({"right_cut_change": -0.051}, ["6, right today"], id="6-a-right-cut-loses"),
        pytest.param({"right_cut_change_in_one_sample": -0.101}, ["6, one sample"], id="6-one-bad-answer"),
        pytest.param({"other_cut_change": -0.101}, ["6, the others"], id="6-another-cut-loses"),
        pytest.param({"broken_cuts": 1}, ["8, passages"], id="8-one-broken-cut"),
    ],
)
def test_each_condition_on_the_cuts_fails_alone_just_past_its_edge(
    changes: dict[str, Any], failed: list[str]
) -> None:
    """Protects the ruled numbers: a look just past one would otherwise be paid for and put to the PM."""
    judged = judge_cuts(replace(AT_EVERY_EDGE, **changes))

    assert [one.number for one in judged if not one.holds] == failed


@pytest.mark.parametrize(
    ("looks", "failed"),
    [
        pytest.param(CoachsCutFigures(-0.03, ("a", "b"), 0), [], id="every-edge-passes"),
        pytest.param(CoachsCutFigures(-0.031, (), 0), ["7, average"], id="7-a-little-off-every-card"),
        pytest.param(CoachsCutFigures(-0.03, ("a", "b", "c"), 0), ["7, cards"], id="7-three-cards-spoiled"),
        pytest.param(CoachsCutFigures(0.0, (), 1), ["8, the coach's cuts"], id="8-one-broken-cut"),
    ],
)
def test_the_coachs_own_cuts_may_lose_only_so_much(looks: CoachsCutFigures, failed: list[str]) -> None:
    assert [one.number for one in judge_coachs_cuts(looks) if not one.holds] == failed


@pytest.mark.parametrize(
    ("marked", "failed"),
    [
        pytest.param(MarkedFigures(Figure(0.478, 0.478), 0, 0), [], id="every-edge-passes"),
        pytest.param(MarkedFigures(Figure(0.478, 0.4779), 0, 0), ["9"], id="9-underline-recall"),
        pytest.param(MarkedFigures(Figure(0.478, 0.5), 1, 0), ["8, cards"], id="8-a-refusal"),
        pytest.param(MarkedFigures(Figure(0.478, 0.5), 0, 1), ["8, cards"], id="8-unsupported-text"),
    ],
)
def test_each_condition_on_the_marked_cards_fails_alone_just_past_its_edge(
    marked: MarkedFigures, failed: list[str]
) -> None:
    assert [one.number for one in judge_marked(marked) if not one.holds] == failed


def _cuts(sample: int, looks: dict[str, dict[str, int]] | None = None) -> dict[str, Any]:
    """A cuts report from the saved cuts; `looks` gives a card's cut other counts than its first cut's."""
    rows = []
    for card, row in SAVED_ROWS.items():
        first = {"words": 100, **{name: row["counts"][name] for name in CUT_COUNTS}}
        asked = card in ONE_PASSAGE
        rows.append(
            {
                **{name: row[name] for name in ("case_ids", "event", "split")},
                "first_cut": first,
                "cut": first | (looks or {}).get(card, {}),
                "asked": asked,
                "overruled": [],
                "usable": True,
                "one_passage": True,
                "repairs": 0,
            }
        )
    return {
        "format": CUTS_FORMAT,
        "run": {"sample": sample, "golden_set": SAVED["run"]["golden_set"]},
        "prompts": [{"prompt_id": "card.extend", "version": "2.0.0"}],
        "totals": {"cost_usd": 0.22},
        "cards": rows,
    }


def _three(*reports: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {f"cuts {number}": report for number, report in enumerate(reports, start=1)}


def _the_whole_card(card: str) -> dict[str, int]:
    """The first cut, and all of the coach's card with it."""
    counts = SAVED_ROWS[card]["counts"]
    outside = counts["selection_model"] - counts["selection_both"]
    return {
        "selection_both": counts["selection_coach"],
        "selection_model": counts["selection_coach"] + outside,
        "underline_coach_in_selection": counts["underline_coach"],
    }


def _with_more_outside(card: str, characters: int) -> dict[str, int]:
    return {"selection_model": SAVED_ROWS[card]["counts"]["selection_model"] + characters}


def _failed(cuts: dict[str, dict[str, Any]]) -> list[str]:
    return [one.number for one in judge_cuts(short_cut_figures(SAVED, cuts)) if not one.holds]


def test_the_saved_cuts_give_the_figures_the_rule_was_ruled_on() -> None:
    """The proposal's "today" column, from the committed report: another baseline would move every ask."""
    figures = short_cut_figures(SAVED, _three(_cuts(1), _cuts(2), _cuts(3)))

    today = (figures.f1.before, figures.inside.before, figures.precision.before)
    assert [round(one, 3) for one in today] == [0.506, 0.482, 0.808]
    assert (figures.under_half, figures.rise_without_the_best_card) == (6, 0.0)
    assert [one.number for one in judge_cuts(figures) if not one.holds] == ["1", "2", "4", "5"]


def test_a_perfect_look_that_leaves_the_misplaced_cut_alone_passes() -> None:
    perfect = {card: _the_whole_card(card) for card in ONE_PASSAGE - {"pf-022", "ld-013", "pf-011"}}
    figures = short_cut_figures(SAVED, _three(*(_cuts(number, perfect) for number in (1, 2, 3))))

    assert [one.number for one in judge_cuts(figures) if not one.holds] == []
    assert (round(figures.f1.after, 3), round(figures.inside.after, 3)) == (0.884, 0.917)


def test_one_bad_answer_about_a_right_cut_fails_though_its_average_holds() -> None:
    """The PM's addition: `ld-013` loses 0.107 in one sample of three, which averages to 0.036."""
    perfect = {card: _the_whole_card(card) for card in ONE_PASSAGE - {"pf-022", "ld-013", "pf-011"}}
    size = SAVED_ROWS["ld-013"]["counts"]["selection_model"]
    once = perfect | {"ld-013": _with_more_outside("ld-013", round(size * 0.24))}

    cuts = _three(_cuts(1, perfect), _cuts(2, once), _cuts(3, perfect))
    figures = short_cut_figures(SAVED, cuts)

    assert figures.right_cut_change == pytest.approx(figures.right_cut_change_in_one_sample / 3, abs=1e-6)
    assert _failed(cuts) == ["6, one sample"]


def test_the_gain_must_not_be_one_card_s_and_no_other_cut_may_pay_for_it() -> None:
    worse = _with_more_outside("policy-011", 4000)
    cuts = _three(*(_cuts(n, {"ld-016": _the_whole_card("ld-016"), "policy-011": worse}) for n in (1, 2, 3)))

    figures = short_cut_figures(SAVED, cuts)

    assert figures.rise_without_the_best_card < 0
    lost = f1_of(SAVED_ROWS["policy-011"]["counts"] | worse) - f1_of(SAVED_ROWS["policy-011"]["counts"])
    assert figures.other_cut_change == pytest.approx(lost)
    assert {"4", "6, the others"} <= set(_failed(cuts))


def _other_first_cut(report: dict[str, Any]) -> None:
    report["cards"][0]["first_cut"]["selection_model"] += 1


def _joined_asked(report: dict[str, Any]) -> None:
    next(row for row in report["cards"] if row["case_ids"] == ["pf-027"])["asked"] = True


def _other_version(report: dict[str, Any]) -> None:
    report["prompts"][0]["version"] = "2.1.0"


@pytest.mark.parametrize(
    ("spoil", "named"),
    [
        (_other_first_cut, "did not start from the saved cuts"),
        (_joined_asked, "pf-027.*not the 12 cuts of one passage"),
        (_other_version, r"card\.extend 2\.0\.0, 2\.1\.0, not of one version"),
    ],
)
def test_a_report_that_measures_something_else_is_refused(
    spoil: Callable[[dict[str, Any]], None], named: str
) -> None:
    report = copy.deepcopy(_cuts(3))
    spoil(report)

    with pytest.raises(SetupError, match=named):
        short_cut_figures(SAVED, _three(_cuts(1), _cuts(2), report))


def _coachs(looks: dict[str, int] | None = None) -> dict[str, Any]:
    """Looks at the coach's own cuts, each F1 1.000 before; `looks` adds characters outside to a card."""
    report = _cuts(1)
    report["run"] |= {"first_cuts": THE_COACHS}
    for row in report["cards"]:
        size = row["first_cut"]["selection_coach"]
        right = row["first_cut"] | {"selection_both": size, "selection_model": size}
        extra = round(size * (looks or {}).get(row["case_ids"][0], 0) / 100)
        row |= {"first_cut": right, "cut": right | {"selection_model": size + extra}, "asked": True}
    return report


def test_the_coachs_cuts_are_read_card_by_card_and_only_from_their_own_report() -> None:
    """A quarter more text than the coach's costs a card 1 - 2 / 2.25 = 0.111; a fifth costs 0.091."""
    cuts = _three(_cuts(1), _cuts(2), _cuts(3))
    looks = _coachs({"ld-013": 25, "pf-022": 20})
    looks["cards"][0]["one_passage"] = False

    figures = coachs_cut_figures(cuts, "the coach's", looks)

    assert (figures.big_falls, figures.broken_cuts) == (("ld-013",), 1)
    assert figures.change == pytest.approx(-(1 - 2 / 2.25 + 1 - 2 / 2.2) / 20, abs=1e-4)
    with pytest.raises(SetupError, match="not a report of looks at the coach's own cuts"):
        coachs_cut_figures(cuts, "prod's", _cuts(1))
    unasked = _coachs()
    unasked["cards"][3]["asked"] = False
    with pytest.raises(SetupError, match="does not hold a look at every dev card"):
        coachs_cut_figures(cuts, "short of one", unasked)


def test_what_the_pm_asked_to_see_is_reported_and_decides_nothing() -> None:
    first = _cuts(1, {"ld-016": _the_whole_card("ld-016")})
    ld_016 = next(row for row in first["cards"] if row["case_ids"] == ["ld-016"])
    ld_016 |= {"overruled": ["repeats_or_elsewhere", "no_label"], "repairs": 1}
    short = {name: ld_016["cut"][name] // 2 for name in CUT_COUNTS}
    ld_016["at_the_coachs_new_end"] = {"first_cut": short, "cut": short}
    other = next(row for row in first["cards"] if row["case_ids"] == ["pf-004"])
    other |= {"usable": False}

    third = next(row for row in first["cards"] if row["case_ids"] == ["ld-003"])
    third |= {"overruled": ["aside"]}

    text = "\n".join(reported(_three(first, _cuts(2), _cuts(3)), _coachs()))

    assert text.index("**`ld-016`**") < text.index("**`policy-003`**") < text.index("| `ld-003`")
    assert f"`ld-016` against the coach's new end, {short['selection_coach']} scored characters" in text
    assert "36 looks at the 12 cuts: 1 left the cut as it was" in text
    assert "in 2 the labels set an end and not the model's number, by kind of end: " in text
    assert "repeats or elsewhere 1, aside 1, no label 1, short of its own labels 0;" in text
    assert "They cost $0.6600." in text
    assert "20 looks at the coach's own cuts" in text


def test_the_command_says_what_comes_next_and_refuses_a_step_taken_early(
    tmp_path: Any, capsys: pytest.CaptureFixture[str]
) -> None:
    perfect = {card: _the_whole_card(card) for card in ONE_PASSAGE - {"pf-022", "ld-013", "pf-011"}}

    def written(name: str, report: dict[str, Any]) -> str:
        path = tmp_path / f"{name}.json"
        path.write_text(json.dumps(report), encoding="utf-8")
        return str(path)

    today = [written(f"today-{n}", _cuts(n)) for n in (1, 2, 3)]
    good = [written(f"good-{n}", _cuts(n, perfect)) for n in (1, 2, 3)]
    coachs = written("coachs", _coachs({"ld-013": 25, "ld-003": 25, "pf-022": 25}))

    assert short_cut_rule.main(["--cuts", *today]) == 0
    assert "The coach's own cuts to be looked at: no" in capsys.readouterr().out
    assert short_cut_rule.main(["--cuts", *good]) == 0
    assert "The coach's own cuts to be looked at: yes" in capsys.readouterr().out
    assert short_cut_rule.main(["--cuts", *good, "--coachs-cuts", coachs]) == 0
    printed = capsys.readouterr().out
    assert "3: ld-003, ld-013, pf-022 | no |" in printed
    assert "To be marked up: no" in printed
    assert short_cut_rule.main(["--cuts", *good, "--marked", *good, "--marked-baseline", good[0]]) == 2
    assert "nothing is marked up before condition 7 is read" in capsys.readouterr().err

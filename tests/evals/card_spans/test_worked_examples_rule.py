"""The rule worked examples are judged by, fixed before one is recorded (v1-e09-t19, ruled 2026-12-26)."""

from __future__ import annotations

import json
from copy import deepcopy
from dataclasses import replace
from typing import Any, Final

import pytest
from tests.evals.card_spans.corpus import SetupError
from tests.evals.card_spans.second_look_rule import Figure
from tests.evals.card_spans.worked_examples_rule import (
    BASELINE_CUTS,
    MARKED_BASELINE,
    RIGHT_TODAY,
    SELECT_CUTS_FORMAT,
    CutFigures,
    MarkedFigures,
    OneLabel,
    RightCard,
    arm_to_mark_up,
    cut_figures,
    judge_cuts,
    judge_held_out,
    judge_marked,
    marked_figures,
)

COMMITTED: Final = OneLabel(Figure(0.635, 0.735), Figure(0.640, 0.690), 0.05)
RULED: Final = OneLabel(Figure(0.672, 0.772), Figure(0.656, 0.706), 0.05)
CUTS_AT_EVERY_EDGE: Final = CutFigures(
    committed=COMMITTED,
    ruled=RULED,
    longer_precision=Figure(0.944, 0.894),
    shorter_precision=Figure(0.782, 0.862),
    shorter_f1=Figure(0.773, 0.773),
    right_today={"ld-013": RightCard(Figure(1.0, 0.9), 0.8), "pf-011": RightCard(Figure(0.926, 1.0), 1.0)},
    broken_cuts=0,
    refused_cuts=2,
    f1_of_all=0.75,
)
MARKED_AT_EVERY_EDGE: Final = MarkedFigures(Figure(0.493, 0.493), refused_cuts=2, unsupported_cards=0)


@pytest.mark.parametrize(
    ("changes", "failed"),
    [
        pytest.param({}, [], id="every-edge-passes"),
        pytest.param({"committed": replace(COMMITTED, inside=Figure(0.635, 0.734))}, ["1"], id="1"),
        pytest.param({"ruled": replace(RULED, inside=Figure(0.672, 0.771))}, ["1, ruled end"], id="1-ruled"),
        pytest.param({"longer_precision": Figure(0.944, 0.893)}, ["2"], id="2"),
        pytest.param({"committed": replace(COMMITTED, f1=Figure(0.640, 0.689))}, ["3"], id="3"),
        pytest.param({"ruled": replace(RULED, f1=Figure(0.656, 0.705))}, ["3, ruled end"], id="3-ruled"),
        pytest.param({"shorter_precision": Figure(0.782, 0.861)}, ["4"], id="4-precision"),
        pytest.param({"shorter_f1": Figure(0.773, 0.772)}, ["4"], id="4-f1"),
        pytest.param(
            {"committed": replace(COMMITTED, inside_rise_without_the_best_card=0.049)}, ["5"], id="5"
        ),
        pytest.param(
            {"ruled": replace(RULED, inside_rise_without_the_best_card=0.049)}, ["5, ruled end"], id="5-ruled"
        ),
        pytest.param({"broken_cuts": 1}, ["6, passages"], id="6-passages"),
        pytest.param({"refused_cuts": 3}, ["6, refusals"], id="6-refusals"),
        pytest.param({"right_today": {"ld-013": RightCard(Figure(1.0, 0.899), 0.85)}}, ["8"], id="8-average"),
        pytest.param({"right_today": {"ld-013": RightCard(Figure(1.0, 0.93), 0.799)}}, ["8"], id="8-worst"),
    ],
)
def test_each_condition_on_the_cuts_fails_alone_just_past_its_edge(
    changes: dict[str, Any], failed: list[str]
) -> None:
    """Protects the ruled numbers: an arm just past one would otherwise be paid for and put to the PM."""
    judged = judge_cuts(replace(CUTS_AT_EVERY_EDGE, **changes))

    assert len(judged) == 11
    assert [one.number for one in judged if not one.holds] == failed


@pytest.mark.parametrize(
    ("changes", "failed"),
    [
        pytest.param({}, [], id="every-edge-passes"),
        pytest.param({"refused_cuts": 3}, ["6, refusals"], id="6-refusals"),
        pytest.param({"unsupported_cards": 1}, ["6, text"], id="6-unsupported-text"),
        pytest.param({"underline_f1": Figure(0.493, 0.492)}, ["7"], id="7"),
    ],
)
def test_each_condition_on_the_marked_cards_fails_alone_just_past_its_edge(
    changes: dict[str, Any], failed: list[str]
) -> None:
    judged = judge_marked(replace(MARKED_AT_EVERY_EDGE, **changes))

    assert [one.number for one in judged if not one.holds] == failed


HELD_OUT_AT_EVERY_EDGE: Final = {
    "inside": Figure(0.6, 0.6),
    "precision": Figure(0.8, 0.78),
    "selection_f1": Figure(0.55, 0.55),
    "broken_cuts": 0,
    "marked": MarkedFigures(Figure(0.4, 0.3), refused_cuts=1, unsupported_cards=0),
}


@pytest.mark.parametrize(
    ("changes", "failed"),
    [
        pytest.param({}, [], id="every-edge-passes"),
        pytest.param({"inside": Figure(0.6, 0.599)}, ["held-out 1"], id="inside"),
        pytest.param({"selection_f1": Figure(0.55, 0.549)}, ["held-out 2"], id="f1"),
        pytest.param({"precision": Figure(0.8, 0.779)}, ["held-out 3"], id="precision"),
        pytest.param({"broken_cuts": 1}, ["6, passages"], id="passages"),
        pytest.param({"marked": MarkedFigures(Figure(0, 0), 2, 0)}, ["6, refusals"], id="refused"),
        pytest.param({"marked": MarkedFigures(Figure(0, 0), 0, 1)}, ["6, text"], id="unsupported-text"),
    ],
)
def test_each_held_out_condition_fails_alone_just_past_its_edge(
    changes: dict[str, Any], failed: list[str]
) -> None:
    judged = judge_held_out(**{**HELD_OUT_AT_EVERY_EDGE, **changes})

    assert [one.number for one in judged if not one.holds] == failed


@pytest.mark.parametrize(
    ("f1_of_all", "chosen"),
    [
        pytest.param({"1.7.0": 0.75, "1.8.0": 0.77}, "1.7.0", id="within-0.02-the-simpler"),
        pytest.param({"1.7.0": 0.75, "1.8.0": 0.771}, "1.8.0", id="past-0.02-the-higher"),
        pytest.param({"1.7.0": 0.78, "1.8.0": 0.75}, "1.7.0", id="the-simpler-is-the-higher"),
        pytest.param({"1.7.0": None, "1.8.0": 0.75}, "1.8.0", id="the-simpler-fails-a-condition"),
        pytest.param({"1.7.0": None, "1.8.0": None}, None, id="neither-passes"),
    ],
)
def test_the_one_arm_that_is_marked_up(f1_of_all: dict[str, float | None], chosen: str | None) -> None:
    arms = {
        version: replace(CUTS_AT_EVERY_EDGE, broken_cuts=1)
        if score is None
        else replace(CUTS_AT_EVERY_EDGE, f1_of_all=score)
        for version, score in f1_of_all.items()
    }

    assert arm_to_mark_up(arms) == chosen


# --------------------------------------------------------------------------------------------
# From reports to figures. The coach's card is 100 characters, all underlined, so a share is read off a count.
# --------------------------------------------------------------------------------------------


def _counts(both: int, model: int, coach: int = 100) -> dict[str, int]:
    """A cut of `model` characters, `both` of them among the coach's, with that much underlining inside."""
    return {
        "words": model,
        "words_outside": model - both,
        "selection_both": both,
        "selection_model": model,
        "selection_coach": coach,
        "underline_coach": coach,
        "underline_coach_in_selection": both,
    }


BEFORE: Final = {
    **{card: _counts(100, 100) for card in RIGHT_TODAY},
    "ld-016": _counts(80, 80),
    "ld-017": _counts(40, 40),
    "pf-024": _counts(50, 50),
    "pf-026": _counts(100, 400),
}
AFTER: Final = {
    **BEFORE,
    "ld-013": _counts(100, 125),
    "ld-016": _counts(100, 100),
    "ld-017": _counts(90, 100),
    "pf-024": _counts(60, 60),
    "pf-026": _counts(100, 200),
}
AT_THE_RULED_END: Final = {"before": _counts(80, 80, 80), "after": _counts(80, 100, 80)}
"""ld-016's 80 characters are the whole card at its ruled end, so the arm's 100 run past it."""


def _report(
    version: str, sample: int, cuts: dict[str, dict[str, int]], ruled: dict[str, int]
) -> dict[str, Any]:
    return {
        "format": SELECT_CUTS_FORMAT,
        "run": {"sample": sample, "golden_set": "g"},
        "prompts": [{"prompt_id": "card.select", "version": version}],
        "route": {"model_id": "anthropic.claude-sonnet-4-6", "effort": None},
        "prompt_routes": {"card.select": {"model_id": "claude-sonnet-5-5", "effort": "high"}},
        "cards": [
            {
                "case_ids": [card],
                "split": "dev",
                "refused": False,
                "one_passage": True,
                "cut": dict(counts),
                **({"at_the_ruled_end": dict(ruled)} if card == "ld-016" else {}),
            }
            for card, counts in cuts.items()
        ],
    }


def _baseline() -> dict[str, Any]:
    return {f"b{n}": _report("1.4.0", n, BEFORE, AT_THE_RULED_END["before"]) for n in (4, 5, 6)}


def _arm() -> dict[str, Any]:
    return {f"a{n}": _report("1.7.0", n, AFTER, AT_THE_RULED_END["after"]) for n in (1, 2, 3)}


def test_the_figures_are_each_group_s_means_with_ld_016_on_both_ends() -> None:
    """Longer: pf-004 and pf-011 at 1.0, ld-016, ld-017 and pf-024. Shorter: ld-013, both policy cards and
    pf-026. On the ruled end ld-016 gains nothing inside, and its F1 falls to 8/9."""
    version, figures = cut_figures(_baseline(), _arm())

    assert version == "1.7.0"
    assert figures.committed.inside.before == pytest.approx((1 + 1 + 0.80 + 0.40 + 0.50) / 5)
    assert figures.committed.inside.after == pytest.approx((1 + 1 + 1 + 0.90 + 0.60) / 5)
    assert figures.ruled.inside.before == pytest.approx((1 + 1 + 1 + 0.40 + 0.50) / 5)
    assert figures.ruled.inside.after == pytest.approx((1 + 1 + 1 + 0.90 + 0.60) / 5)
    assert figures.committed.f1.after - figures.ruled.f1.after == pytest.approx((1 - 8 / 9) / 5)
    assert figures.committed.inside_rise_without_the_best_card == pytest.approx((0.20 + 0.10) / 4)
    assert figures.ruled.inside_rise_without_the_best_card == pytest.approx(0.10 / 4)
    assert figures.longer_precision.after == pytest.approx((1 + 1 + 1 + 0.90 + 1) / 5)
    assert figures.shorter_precision.before == pytest.approx((1 + 1 + 1 + 0.25) / 4)
    assert figures.shorter_precision.after == pytest.approx((0.80 + 1 + 1 + 0.50) / 4)
    assert figures.right_today["ld-016"].average == Figure(1.0, pytest.approx(8 / 9))
    assert (figures.broken_cuts, figures.refused_cuts) == (0, 0)


def test_one_bad_sample_of_a_right_card_is_its_worst_and_a_refused_cut_is_not_a_broken_one() -> None:
    arm = _arm()
    rows = {row["case_ids"][0]: row for row in arm["a2"]["cards"]}
    rows["policy-006"].update(refused=True, one_passage=False, cut=_counts(0, 0))
    rows["policy-011"]["one_passage"] = False

    _, figures = cut_figures(_baseline(), arm)

    assert figures.right_today["policy-006"] == RightCard(Figure(1.0, pytest.approx(2 / 3)), 0.0)
    assert (figures.broken_cuts, figures.refused_cuts) == (1, 1)


@pytest.mark.parametrize(
    ("spoil", "refusal"),
    [
        (lambda arm: arm.pop("a3"), "3 reports of different samples"),
        (lambda arm: arm["a3"]["run"].update(sample=1), "3 reports of different samples"),
        (lambda arm: arm["a3"]["prompts"][0].update(version="1.8.0"), "an arm is one of card.select"),
        (lambda arm: [one["prompts"][0].update(version="1.6.0") for one in arm.values()], "not 1.6.0"),
        (lambda arm: arm["a2"]["run"].update(golden_set="h"), "a2 was scored on another golden set"),
        (lambda arm: arm["a2"]["prompt_routes"]["card.select"].update(effort="low"), "a2 was not cut by"),
        (lambda arm: arm["a2"]["cards"].pop(), "a2 does not hold every dev card once"),
        (lambda arm: arm["a2"].update(format="card-span-cuts-report/1"), "a2 is not a report of"),
    ],
    ids=[
        "two-samples",
        "one-sample-twice",
        "two-versions",
        "not-an-arm",
        "golden-set",
        "effort",
        "a-card-missing",
        "a-second-look",
    ],
)
def test_reports_that_are_not_one_arm_against_the_baseline_are_refused(spoil: Any, refusal: str) -> None:
    """Averaged in, each would move a figure for a reason that is not the examples."""
    arm = _arm()
    spoil(arm)

    with pytest.raises(SetupError, match=refusal):
        cut_figures(_baseline(), arm)


def _marked(cuts: dict[str, Any], underlined: int) -> dict[str, Any]:
    """The same cuts, each marked up with `underlined` characters, all of them the coach's."""
    marked = deepcopy(cuts)
    for report in marked.values():
        report["prompts"].append({"prompt_id": "card.markup", "version": "2.2.0"})
        report["prompt_routes"]["card.markup"] = {"model_id": "claude-sonnet-5-6", "effort": "medium"}
        report["run"]["whole_sentences"] = True
        for row in report["cards"]:
            counts = {name: count for name, count in row.pop("cut").items() if not name.startswith("words")}
            row.update(refused=[], unsupported=[])
            row["counts"] = {**counts, "underline_both": underlined, "underline_model": underlined}
    return marked


def test_the_marked_reports_are_read_on_the_arm_s_own_cuts_marked_as_the_baseline_was() -> None:
    """25 of 100 characters is an F1 of 0.40, and 100 of 100 is 1; ld-016 and the rest underline alike."""
    baseline, arm = _marked(_baseline(), 25), _marked(_arm(), 100)
    refused = arm["a1"]["cards"][0]
    refused["refused"], refused["counts"]["refused"] = ["MODEL_OUTPUT_INVALID"], True

    figures = marked_figures(baseline, _arm(), arm)

    assert figures.underline_f1.before == pytest.approx(0.40)
    assert figures.underline_f1.after == pytest.approx(1 - 1 / (3 * len(AFTER)))
    assert (figures.refused_cuts, figures.unsupported_cards) == (1, 0)

    another_cut = _marked(_arm(), 100)
    another_cut["a3"]["cards"][1]["counts"]["selection_model"] = 99
    with pytest.raises(SetupError, match="hold other cuts than the arm made: ld-016 sample 3"):
        marked_figures(baseline, _arm(), another_cut)

    another_markup = _marked(_arm(), 100)
    another_markup["a3"]["run"]["whole_sentences"] = False
    with pytest.raises(SetupError, match="a3 was not marked up as the baseline was"):
        marked_figures(baseline, _arm(), another_markup)


# --------------------------------------------------------------------------------------------
# The committed baseline
# --------------------------------------------------------------------------------------------


def _committed(paths: Any) -> dict[str, Any]:
    return {path.name: json.loads(path.read_text(encoding="utf-8")) for path in paths}


def test_the_committed_baseline_cuts_are_the_marked_baseline_s_and_give_the_ruled_figures() -> None:
    """The edges the PM ruled on are these figures plus each change: other cuts would move them all."""
    cuts, marked = _committed(BASELINE_CUTS), _committed(MARKED_BASELINE["dev"])
    same = ("selection_both", "selection_model", "selection_coach", "underline_coach_in_selection")
    for ours, theirs in zip(cuts.values(), marked.values(), strict=True):
        counted = {row["case_ids"][0]: [row["cut"][one] for one in same] for row in ours["cards"]}
        assert counted == {
            row["case_ids"][0]: [row["counts"][one] for one in same] for row in theirs["cards"]
        }

    as_an_arm = deepcopy(cuts)
    for report in as_an_arm.values():
        report["prompts"][0]["version"] = "1.7.0"
    _, figures = cut_figures(cuts, as_an_arm)

    today = (
        figures.committed.inside,
        figures.longer_precision,
        figures.committed.f1,
        figures.shorter_precision,
        figures.shorter_f1,
        figures.ruled.inside,
        figures.ruled.f1,
    )
    assert [round(one.before, 3) for one in today] == [0.635, 0.944, 0.640, 0.782, 0.773, 0.672, 0.656]
    assert {card: round(one.average.before, 3) for card, one in figures.right_today.items()} == {
        "ld-013": 1.0,
        "ld-016": 1.0,
        "pf-004": 0.973,
        "pf-011": 0.926,
        "policy-006": 1.0,
        "policy-011": 0.995,
    }
    assert round(marked_figures(marked, cuts, marked).underline_f1.before, 3) == 0.493
    assert not any(one.holds for one in judge_cuts(figures) if one.number[0] in "1345")

"""The rule a second look is judged by, fixed before one is recorded (v1-e09-t46, ruled 2026-12-25)."""

from __future__ import annotations

from dataclasses import replace
from typing import Any, Final

import pytest
from tests.evals.card_spans.corpus import SetupError, read_frozen_corpus
from tests.evals.card_spans.golden_set import VERSIONS_FILE
from tests.evals.card_spans.second_look_rule import (
    CUTS_FORMAT,
    LONGER,
    SHORTER,
    CutFigures,
    Figure,
    MarkedFigures,
    arm_for_held_out,
    cut_figures,
    judge_cuts,
    judge_held_out,
    judge_marked,
    marked_figures,
)
from tests.evals.card_spans.split import DEV, read_split

VERSION_2: Final = VERSIONS_FILE.parent / "version-2"
"""The set the rule was fixed on, frozen."""
CUTS_AT_EVERY_EDGE: Final = CutFigures(
    longer_inside=Figure(0.635, 0.735),
    longer_precision=Figure(0.944, 0.894),
    longer_f1=Figure(0.640, 0.690),
    shorter_precision=Figure(0.782, 0.752),
    shorter_f1=Figure(0.773, 0.753),
    longer_inside_rise_without_the_best_card=0.05,
    broken_cuts=0,
    model="claude-sonnet-5-6",
)
MARKED_AT_EVERY_EDGE: Final = MarkedFigures(Figure(0.489, 0.489), refused_cuts=2, unsupported_cards=0)


@pytest.mark.parametrize(
    ("changes", "failed"),
    [
        pytest.param({}, [], id="every-edge-passes"),
        pytest.param({"longer_inside": Figure(0.635, 0.734)}, ["1"], id="1-too-little-more-inside"),
        pytest.param({"longer_precision": Figure(0.944, 0.893)}, ["2"], id="2-too-much-else"),
        pytest.param({"longer_f1": Figure(0.640, 0.689)}, ["3"], id="3-f1-up-too-little"),
        pytest.param({"shorter_f1": Figure(0.773, 0.752)}, ["4"], id="4-shorter-f1"),
        pytest.param({"shorter_precision": Figure(0.782, 0.751)}, ["4"], id="4-shorter-precision"),
        pytest.param({"longer_inside_rise_without_the_best_card": 0.049}, ["5"], id="5-one-card-s-doing"),
        pytest.param({"broken_cuts": 1}, ["6, passages"], id="6-one-broken-cut"),
    ],
)
def test_each_condition_on_the_cuts_fails_alone_just_past_its_edge(
    changes: dict[str, Any], failed: list[str]
) -> None:
    """Protects the ruled numbers: an arm just past one would otherwise be paid for and put to the PM."""
    judged = judge_cuts(replace(CUTS_AT_EVERY_EDGE, **changes))

    assert [one.number for one in judged if not one.holds] == failed


@pytest.mark.parametrize(
    ("changes", "failed"),
    [
        pytest.param({}, [], id="every-edge-passes"),
        pytest.param({"refused_cuts": 3}, ["6, cards"], id="6-one-refusal-too-many"),
        pytest.param({"unsupported_cards": 1}, ["6, cards"], id="6-unsupported-text"),
        pytest.param({"underline_f1": Figure(0.489, 0.488)}, ["7"], id="7-underline-f1-below"),
    ],
)
def test_each_condition_on_the_marked_cards_fails_alone_just_past_its_edge(
    changes: dict[str, Any], failed: list[str]
) -> None:
    judged = judge_marked(replace(MARKED_AT_EVERY_EDGE, **changes))

    assert [one.number for one in judged if not one.holds] == failed


HELD_OUT_AT_EVERY_EDGE: Final = {
    "inside": Figure(0.6, 0.6),
    "precision": Figure(0.8, 0.75),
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
        pytest.param({"precision": Figure(0.8, 0.749)}, ["held-out 3"], id="precision"),
        pytest.param({"broken_cuts": 1}, ["6, passages"], id="passages"),
        pytest.param({"marked": MarkedFigures(Figure(0, 0), 2, 0)}, ["6, cards"], id="refused"),
    ],
)
def test_each_held_out_condition_fails_alone_just_past_its_edge(
    changes: dict[str, Any], failed: list[str]
) -> None:
    judged = judge_held_out(**{**HELD_OUT_AT_EVERY_EDGE, **changes})

    assert [one.number for one in judged if not one.holds] == failed


def _arm(f1: float, model: str) -> tuple[CutFigures, MarkedFigures]:
    return replace(CUTS_AT_EVERY_EDGE, longer_f1=Figure(0.640, f1), model=model), MARKED_AT_EVERY_EDGE


@pytest.mark.parametrize(
    ("arms", "chosen"),
    [
        pytest.param({"5.5": 0.70, "5.6": 0.72}, "5.5", id="within-0.02-the-cheaper"),
        pytest.param({"5.5": 0.70, "5.6": 0.721}, "5.6", id="past-0.02-the-higher"),
        pytest.param({"5.5": 0.74, "5.6": 0.70}, "5.5", id="the-cheaper-is-the-higher"),
        pytest.param({"5.5": 0.68, "5.6": 0.69}, "5.6", id="the-cheaper-fails-a-condition"),
        pytest.param({"5.5": 0.68, "5.6": 0.68}, None, id="neither-passes"),
    ],
)
def test_the_arm_that_goes_to_held_out(arms: dict[str, float], chosen: str | None) -> None:
    held = {name: _arm(f1, f"claude-sonnet-{name.replace('.', '-')}") for name, f1 in arms.items()}

    assert arm_for_held_out(held) == chosen


def test_an_arm_that_was_not_marked_up_never_goes_to_held_out() -> None:
    assert arm_for_held_out({"5.6": (CUTS_AT_EVERY_EDGE, None)}) is None


def test_the_groups_are_the_dev_cards_split_by_the_letters_in_the_coach_s_cut() -> None:
    """The groups the proposal's figures were read on. Another split of the cards would move every edge.
    They are version 2's cards, frozen: version 3 cuts some of them down (v1-e09-t39)."""
    splits = read_split(VERSION_2 / "split.json")
    coach = {
        case.case_id: sum(end - start for start, end in case.coach.segments)
        for case in read_frozen_corpus(VERSION_2 / "cases.json")
        if splits[case.case_id] == DEV and case.case_id in LONGER | SHORTER
    }

    assert (len(LONGER), len(SHORTER), len(coach)) == (10, 10, 20)
    assert min(coach[card] for card in LONGER) > max(coach[card] for card in SHORTER)


# --------------------------------------------------------------------------------------------
# From reports to figures. Every count is out of 100, so a share is read off it.
# --------------------------------------------------------------------------------------------


def _counts(both: int, model: int, inside: int) -> dict[str, int]:
    """A cut of `model` characters, `both` of them among the coach's 100, with `inside` of 100 underlined."""
    return {
        "words": model,
        "selection_both": both,
        "selection_model": model,
        "selection_coach": 100,
        "underline_coach": 100,
        "underline_coach_in_selection": inside,
    }


FIRST: Final = {card: _counts(50, 50, 40) for card in ("ld-017", "pf-024", "pf-008", "pf-026", "ld-013")}
SECOND: Final = {
    "ld-017": _counts(100, 125, 100),
    "pf-024": _counts(60, 60, 50),
    "pf-008": _counts(50, 50, 40),
    "pf-026": _counts(50, 100, 40),
    "ld-013": _counts(50, 50, 40),
}
"""ld-017 gains 0.60 inside at precision 0.80 and F1 0.889; pf-024 gains 0.10, F1 0.75; pf-008 is left alone
(F1 0.667). Of the shorter two, pf-026 doubles in length: precision 0.50 and F1 0.50 for 1.00 and 0.667."""


def _run(sample: int) -> dict[str, Any]:
    return {"run": {"sample": sample, "golden_set": "g", "split_digest": "s"}}


def _baseline() -> dict[str, Any]:
    rows = [
        {"case_ids": [card], "split": "dev", "refused": [], "counts": dict(counts), "unsupported": []}
        for card, counts in FIRST.items()
    ]
    held_out = {"case_ids": ["pf-999"], "split": "held-out", "refused": [], "counts": {}, "unsupported": []}
    return {f"b{sample}": {**_run(sample), "cards": [*rows, held_out]} for sample in (4, 5, 6)}


def _cuts() -> dict[str, Any]:
    return {
        f"c{sample}": {
            "format": CUTS_FORMAT,
            **_run(sample),
            "route": {"model_id": "anthropic.claude-sonnet-4-6"},
            "prompt_routes": {"card.extend": {"model_id": "claude-sonnet-5-6"}},
            "cards": [
                {
                    "case_ids": [card],
                    "split": "dev",
                    "first_cut": dict(FIRST[card]),
                    "cut": dict(SECOND[card]),
                    "one_passage": True,
                }
                for card in FIRST
            ],
        }
        for sample in (4, 5, 6)
    }


def test_the_figures_are_each_group_s_means_before_and_after() -> None:
    figures = cut_figures(_baseline(), _cuts(), "an arm")

    assert figures.longer_inside.before == pytest.approx(0.40)
    assert figures.longer_inside.after == pytest.approx((1.00 + 0.50 + 0.40) / 3)
    assert figures.longer_precision.after == pytest.approx((0.80 + 1.00 + 1.00) / 3)
    assert figures.longer_f1.after == pytest.approx((8 / 9 + 0.75 + 2 / 3) / 3)
    assert figures.shorter_precision.after == pytest.approx((0.50 + 1.00) / 2)
    assert figures.shorter_f1.after == pytest.approx((0.50 + 2 / 3) / 2)
    assert figures.longer_inside_rise_without_the_best_card == pytest.approx((0.10 + 0.00) / 2)
    assert (figures.broken_cuts, figures.model) == (0, "claude-sonnet-5-6")


def test_one_broken_cut_in_one_sample_is_counted() -> None:
    cuts = _cuts()
    cuts["c5"]["cards"][3]["one_passage"] = False

    assert cut_figures(_baseline(), cuts, "an arm").broken_cuts == 1


def test_an_arm_is_refused_unless_it_starts_from_the_baseline_s_own_cuts() -> None:
    """The change would otherwise be a new draw's as much as the second look's."""
    another_cut = _cuts()
    another_cut["c5"]["cards"][0]["first_cut"]["selection_model"] = 51
    with pytest.raises(SetupError, match=r"did not start from the baseline's cuts: ld-017 sample 5"):
        cut_figures(_baseline(), another_cut, "an arm")

    two_samples = {name: report for name, report in _cuts().items() if name != "c6"}
    with pytest.raises(SetupError, match="samples of every dev card"):
        cut_figures(_baseline(), two_samples, "an arm")

    another_set = _cuts()
    another_set["c4"]["run"]["golden_set"] = "h"
    with pytest.raises(SetupError, match="another golden set"):
        cut_figures(_baseline(), another_set, "an arm")


def _marked(sample: int) -> dict[str, Any]:
    zero = dict.fromkeys(("underline_both", "underline_model"), 50)
    return {
        **_run(sample),
        "cards": [
            {
                "case_ids": [card],
                "split": "dev",
                "refused": [],
                "unsupported": [],
                "counts": {k: v for k, v in {**SECOND[card], **zero}.items() if k != "words"},
            }
            for card in SECOND
        ],
    }


def _marked_baseline() -> dict[str, Any]:
    baseline = _baseline()
    for report in baseline.values():
        for row in report["cards"][:-1]:
            row["counts"] = {
                **{k: v for k, v in row["counts"].items() if k != "words"},
                "underline_both": 25,
                "underline_model": 100,
            }
    return baseline


def test_a_refused_card_is_counted_and_scores_nothing_for_its_underlining() -> None:
    """Every card underlines 50 characters, all the coach's, of 100: F1 2/3, for the baseline's 1/4."""
    marked = {f"m{sample}": _marked(sample) for sample in (4, 5, 6)}
    refused = marked["m4"]["cards"][0]
    refused["refused"], refused["counts"]["refused"] = ["MODEL_OUTPUT_INVALID"], True

    figures = marked_figures(_marked_baseline(), _cuts(), marked, "an arm", "dev")

    assert (figures.refused_cuts, figures.unsupported_cards) == (1, 0)
    assert figures.underline_f1.before == pytest.approx(0.25)
    assert figures.underline_f1.after == pytest.approx(14 / 15 * 2 / 3)


def test_an_arm_marked_up_on_other_cuts_than_it_made_is_refused() -> None:
    marked = {f"m{sample}": _marked(sample) for sample in (4, 5, 6)}
    marked["m6"]["cards"][3]["counts"]["selection_model"] = 99

    with pytest.raises(SetupError, match="marked up other cuts than it made: pf-026 sample 6"):
        marked_figures(_marked_baseline(), _cuts(), marked, "an arm", "dev")

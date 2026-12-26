"""The rule card.select 1.1.1 with card.markup 2.0.0 is read by on the dev cards (v1-e09-t49)."""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest
from tests.evals.card_spans import one_passage_rule as rule

BASELINE = rule.Figures(
    cards=20,
    refused=1,
    unsupported=0,
    selection_f1=0.5,
    selection_precision=0.7,
    selection_recall=0.6,
    underline_recall=0.3,
    underline_precision=0.4,
    share_underlined=0.4,
    coach_share_of_these_cuts=0.3,
    coach_share_of_own_cuts=0.4,
    cut_lengths=(900, 300),
    cost_per_card=0.05,
    dearest_card=0.1,
)
AT_EVERY_EDGE = replace(BASELINE, selection_f1=0.48, underline_recall=0.28, several_passages=(), grown=())


@pytest.mark.parametrize(
    ("candidate", "missed", "says"),
    [
        pytest.param(AT_EVERY_EDGE, [], "PASS: the held-out", id="every-edge-passes"),
        pytest.param(
            replace(AT_EVERY_EDGE, several_passages=("ld-003",)), [1], "until the PM rules", id="1-one-card"
        ),
        pytest.param(replace(AT_EVERY_EDGE, unsupported=1), [2], "until the PM rules", id="2-one-card"),
        pytest.param(replace(AT_EVERY_EDGE, refused=2), [3], "until the PM rules", id="3-one-more"),
        pytest.param(replace(AT_EVERY_EDGE, selection_f1=0.479), [4], "on a score alone", id="4-too-far"),
        pytest.param(replace(AT_EVERY_EDGE, underline_recall=0.279), [5], "on a score alone", id="5-too-far"),
        pytest.param(
            replace(AT_EVERY_EDGE, selection_f1=0.479, refused=2),
            [3, 4],
            "until the PM rules",
            id="a-score-and-a-refusal-is-not-a-score-alone",
        ),
    ],
)
def test_each_condition_fails_alone_just_past_its_edge(
    candidate: rule.Figures, missed: list[int], says: str
) -> None:
    """Protects the PM's numbers: a pair just past one would otherwise send held-out to be recorded."""
    conditions = rule.judge_dev(BASELINE, candidate)

    assert [one.number for one in conditions if not one.holds] == missed
    assert says in rule.verdict(conditions)


def test_the_baseline_s_underlined_shares_are_the_ones_its_session_report_gives() -> None:
    """The density printed beside underline recall, against v1-e09-t48's report: 0.365 of a cut, 0.325 by
    the coach in those cuts, 0.379 by the coach of the coach's own."""
    figures = rule.figures_of(json.loads(rule.BASELINE.read_text(encoding="utf-8")), "all")

    shares = (figures.share_underlined, figures.coach_share_of_these_cuts, figures.coach_share_of_own_cuts)
    assert shares == pytest.approx((0.365, 0.325, 0.379), abs=0.0005)


def _candidate(folder: Path, change: Callable[[dict[str, Any], dict[str, Any]], None]) -> list[str]:
    """The baseline's own report and detail as if the new pair had made them, then changed; the arguments."""
    report = json.loads(rule.BASELINE.read_text(encoding="utf-8"))
    for prompt in report["prompts"]:
        prompt["version"] = {"card.select": "1.1.1", "card.markup": "2.0.0"}.get(
            prompt["prompt_id"], prompt["version"]
        )
    detail = {
        "cards": [
            {
                "case_ids": row["case_ids"],
                "scores": row["scores"],
                "passages_answered": 1,
                "characters_joined": 0,
            }
            for row in report["cards"]
        ]
    }
    change(report, detail)
    (folder / "pair").mkdir()
    (folder / "pair.json").write_text(json.dumps(report), encoding="utf-8")
    (folder / "pair" / "detail.json").write_text(json.dumps(detail), encoding="utf-8")
    return [str(folder / "pair.json"), "--detail", str(folder)]


def test_a_dev_card_joined_from_several_passages_fails_the_rule_and_is_named(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """The report alone cannot show it: its cuts are joined before they are scored."""

    def two_passages(_: dict[str, Any], detail: dict[str, Any]) -> None:
        detail["cards"][0].update(passages_answered=2, characters_joined=3001)

    assert rule.main(_candidate(tmp_path, two_passages)) == 1
    printed = capsys.readouterr().out
    assert "| 1 | No card answered with several passages | 1 of 20 (ld-003) | NO |" in printed
    assert "| Grew by more than 3,000 characters | not read | 1 of 20 (ld-003) |" in printed


def _another_route(report: dict[str, Any], _: dict[str, Any]) -> None:
    report["route"]["model_id"] = "claude-sonnet-5-5"


def _another_version(report: dict[str, Any], _: dict[str, Any]) -> None:
    report["prompts"][0]["version"] = "1.1.0"


def _a_card_missing(report: dict[str, Any], _: dict[str, Any]) -> None:
    del report["cards"][0]


def _another_run_s_detail(_: dict[str, Any], detail: dict[str, Any]) -> None:
    detail["cards"][0]["scores"] = {**detail["cards"][0]["scores"], "selection_f1": 0.0}


@pytest.mark.parametrize(
    ("change", "why"),
    [
        (_another_version, "the rule is for card.select 1.1.1, not card.select 1.1.0"),
        (_another_route, "not recorded on the baseline's route"),
        (_a_card_missing, "does not hold the baseline's 20 dev cards"),
        (_another_run_s_detail, "the detail is not this report's: ld-003 differs"),
    ],
)
def test_a_report_the_rule_was_not_made_for_is_refused(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], change: Any, why: str
) -> None:
    assert rule.main(_candidate(tmp_path, change)) == 2
    assert why in capsys.readouterr().err

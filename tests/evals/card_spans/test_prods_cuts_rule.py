"""The rule card.markup 2.0.0 is read by on prod's own cuts, before the coach and the PM (v1-e09-t55)."""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from tests.evals.card_spans import prods_cuts_rule as rule

type Change = Callable[[dict[str, Any], dict[str, Any]], None]


def _judged(folder: Path, change: Change) -> int:
    """The rule on the baseline's own report as if 2.0.0 had made it, then changed. `change` is given the
    report and its rows by first case id."""
    report = json.loads(rule.BASELINE.read_text(encoding="utf-8"))
    for prompt in report["prompts"]:
        prompt["version"] = rule.VERSIONS.get(prompt["prompt_id"], prompt["version"])
    change(report, {row["case_ids"][0]: row for row in report["cards"]})
    path = folder / "candidate.json"
    path.write_text(json.dumps(report), encoding="utf-8")
    return rule.main([str(path)])


def test_every_word_underlined_is_named_and_a_held_out_card_never_reaches_the_coach_s_page(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """The gate passes both cards: only this says so. pf-021 is held-out and the longest cut of all 30, so a
    page chosen without the split would hold it twice over."""

    def underline_all(_: dict[str, Any], rows: dict[str, Any]) -> None:
        for name in ("pf-021", "policy-014"):
            rows[name]["counts"]["underline_model"] = rows[name]["counts"]["selection_model"]

    assert _judged(tmp_path, underline_all) == 0
    named, page = capsys.readouterr().out.split("PASSED the gate")
    assert "Every word underlined: pf-021, policy-014" in named
    assert "* policy-014: every word underlined; Policy's highest share" in page
    assert all(f"* {name}: one of the longest dev cuts" in page for name in ("pf-033", "ld-017", "pf-027"))
    assert "pf-021" not in page


def test_a_failed_gate_moves_nothing_and_names_no_page(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    def lose_underlining(report: dict[str, Any], _: dict[str, Any]) -> None:
        report["aggregates"]["held-out"]["overall"]["macro"]["underline_recall"] -= 0.03

    assert _judged(tmp_path, lose_underlining) == 1
    printed = capsys.readouterr().out
    assert "NOT PASSED: nothing moves" in printed
    assert "PASSED the gate" not in printed


def test_the_committed_report_is_on_the_cuts_of_prods_baseline() -> None:
    """v1-e09-t55's ac2: card.select was not asked again, so only the underlining may differ."""
    name = "card.select-1.1.0+card.markup-2.0.0__anthropic.claude-sonnet-4-6__golden-2.json"
    baseline, committed = (
        json.loads(path.read_text(encoding="utf-8"))
        for path in (rule.BASELINE, rule.BASELINE.with_name(name))
    )

    rule.check_on_prods_cuts(baseline, committed)
    assert committed["run"]["mode"] == "replay"


def _another_select(report: dict[str, Any], _: dict[str, Any]) -> None:
    report["prompts"][0]["version"] = "1.1.1"


def _another_cut(_: dict[str, Any], rows: dict[str, Any]) -> None:
    rows["pf-024"]["counts"]["selection_model"] += 1


@pytest.mark.parametrize(
    ("change", "why"),
    [
        (_another_select, "the rule is for card.select 1.1.0, not card.select 1.1.1"),
        (_another_cut, "these cuts are not the baseline's: pf-024"),
    ],
)
def test_a_report_that_is_not_on_prod_s_own_cuts_is_refused(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], change: Change, why: str
) -> None:
    assert _judged(tmp_path, change) == 2
    assert why in capsys.readouterr().err

"""How a report counts an answer that says its evidence does not support the need, and how a report made
before that rule is still replayed (v1-e09-t70).

Offline: the PF card's saved selection says `tangential`. Before the rule it was cut and scored as any other.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Final

import pytest
from tests.evals.card_spans.invented_corpus import (
    LD_CARD,
    PF_CARD,
    REPO_ROOT,
    InventedCard,
    InventedWorld,
    build_invented_world,
)

if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))

import run_card_span_eval as harness  # noqa: E402

STEM: Final = "card.select-1.1.0+card.markup-2.0.0__anthropic.claude-sonnet-4-6__dev"

NEAR_CARD: Final = InventedCard(**{**PF_CARD.__dict__, "need_alignment": "tangential"})
CUT_THEM: Final = "--cut-unsupported-needs"
"""Cuts a card from such an answer, as every run before the rule did."""


@pytest.fixture
def world(tmp_path: Path) -> InventedWorld:
    return build_invented_world(tmp_path, (LD_CARD, NEAR_CARD), {"ld-901": "dev", "pf-901": "dev"})


def report_of(world: InventedWorld) -> dict[str, Any]:
    return json.loads((world.reports / f"{STEM}.json").read_text(encoding="utf-8"))


def pf(report: dict[str, Any]) -> dict[str, Any]:
    [row] = [row for row in report["cards"] if row["case_ids"] == ["pf-901"]]
    return row


def test_an_answer_that_does_not_support_the_need_is_a_card_not_made_with_that_reason(
    world: InventedWorld, capsys: pytest.CaptureFixture[str]
) -> None:
    assert harness.main(world.cli_arguments()) == 0
    report, out = report_of(world), capsys.readouterr().out

    row = pf(report)
    assert row["refused"] == ["EVIDENCE_DOES_NOT_SUPPORT_NEED"]
    assert (row["need_alignment"], row["calls"], row["unsupported"]) == ("tangential", 1, [])
    assert set(row["scores"].values()) <= {0.0, None}
    assert report["totals"]["calls"] == 3
    assert report["unsupported"]["cards_with_evidence"] == 1
    assert "not rendered for the coach: pf-901" in out
    assert harness.main(world.cli_arguments("--as-recorded", str(world.reports / f"{STEM}.json"))) == 0


def test_a_report_made_before_the_rule_reproduces_with_every_card_it_cut_and_is_not_written_over(
    world: InventedWorld, capsys: pytest.CaptureFixture[str]
) -> None:
    assert harness.main(world.cli_arguments(CUT_THEM)) == 0
    before = world.reports / f"{STEM}.json"
    committed = before.read_bytes()
    row = pf(report_of(world))
    # The coach takes paragraph 2, 64 characters, and the model paragraphs 2 and 3, 117.
    counts = row["counts"]
    assert (counts["selection_both"], counts["selection_model"]) == (64, 117)
    assert (row["refused"], row["need_alignment"], row["calls"]) == ([], "tangential", 2)

    assert harness.main(world.cli_arguments("--as-recorded", str(before))) == 0
    assert f"this replay reproduces {before}" in capsys.readouterr().out
    assert harness.main(world.cli_arguments()) == 2
    assert "cut a card from an answer that does not support its need" in capsys.readouterr().out
    assert before.read_bytes() == committed


def test_a_recording_cannot_be_asked_to_cut_a_card_that_does_not_support_its_need(
    world: InventedWorld, capsys: pytest.CaptureFixture[str]
) -> None:
    assert harness.main(world.cli_arguments("--model-mode", "record", "--max-cost", "1", CUT_THEM)) == 2
    assert f"{CUT_THEM} is for a replay" in capsys.readouterr().err

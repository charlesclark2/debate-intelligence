"""The rule for a `card.markup` candidate that underlines the right sentences (v1-e09-t26)."""

from __future__ import annotations

from dataclasses import replace
from difflib import ndiff

import pytest
from tests.evals.card_spans.markup_choice_rule import ArmFigures, judge
from tests.evals.card_spans.metrics import REPO_ROOT
from tests.evals.card_spans.paired_comparison import PairedResult


def _paired(difference: float, low: float = -0.1, high: float = 0.1) -> PairedResult:
    return PairedResult(30, 30, (3, 3), (3, 3), 0.5, 0.5 + difference, difference, low, high)


AT_EVERY_EDGE = ArmFigures(
    precision=_paired(0.05, low=0.001),
    f1=_paired(0.0),
    recall=_paired(-0.05),
    share=0.55,
    full_cards=2,
    refused_cuts=3,
    unsupported_cards=0,
    held_out_precision=_paired(0.0),
    held_out_f1=_paired(0.0),
)


@pytest.mark.parametrize(
    ("figures", "failed"),
    [
        pytest.param(AT_EVERY_EDGE, [], id="every-edge-passes"),
        pytest.param(replace(AT_EVERY_EDGE, share=0.35), [], id="4-lower-edge-passes"),
        pytest.param(replace(AT_EVERY_EDGE, precision=_paired(0.05, low=0.0)), [1], id="1-touches-zero"),
        pytest.param(replace(AT_EVERY_EDGE, f1=_paired(-0.001)), [2], id="2-f1-below"),
        pytest.param(replace(AT_EVERY_EDGE, recall=_paired(-0.051)), [3], id="3-recall-falls-too-far"),
        pytest.param(replace(AT_EVERY_EDGE, share=0.349), [4], id="4-too-little"),
        pytest.param(replace(AT_EVERY_EDGE, share=0.551), [4], id="4-too-much"),
        pytest.param(replace(AT_EVERY_EDGE, full_cards=3), [5], id="5-one-full-card-too-many"),
        pytest.param(replace(AT_EVERY_EDGE, held_out_precision=_paired(-0.001)), [6], id="6-precision"),
        pytest.param(replace(AT_EVERY_EDGE, held_out_f1=_paired(-0.001)), [6], id="6-f1"),
        pytest.param(replace(AT_EVERY_EDGE, refused_cuts=4), [7], id="7-one-refusal-too-many"),
        pytest.param(replace(AT_EVERY_EDGE, unsupported_cards=1), [7], id="7-unsupported-text"),
    ],
)
def test_each_condition_fails_alone_just_past_its_edge(figures: ArmFigures, failed: list[int]) -> None:
    """Protects the ruled numbers: a candidate just past one would otherwise be put to the PM as passing."""
    assert [one.number for one in judge(figures) if not one.holds] == failed


def test_2_2_0_changes_only_underlining_and_the_length_of_the_rationale() -> None:
    """Protects the comparison: a change to highlighting or to the answer's form would be scored with it."""
    baseline, wording, candidate = (
        (REPO_ROOT / "prompts/card" / f"markup@{version}.md").read_text(encoding="utf-8").split("---\n", 2)[2]
        for version in ("2.0.0", "2.1.0", "2.2.0")
    )
    changes = [line for line in ndiff(baseline.splitlines(), wording.splitlines()) if line[0] in "+-"]
    removed = [line for line in changes if line.startswith("- ")]
    added = [line for line in changes if line.startswith("+ ")]

    assert [line.startswith("- - Underline the sentences and phrases") for line in removed] == [True]
    assert added
    assert [line for line in added if "highlight" in line.lower()] == []
    assert [line for line in ndiff(wording.splitlines(), candidate.splitlines()) if line[0] in "+-"] == [
        "+ Keep the rationale to two or three sentences, well under 1,000 characters in all."
    ]

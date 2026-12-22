"""Dev's rule read on the committed reports of card.select on Sonnet 5.6 (v1-e09-t36).

`docs/data/card-select-sonnet-5-6.md` says neither card.select version meets the rule, so dev stays on
Sonnet 5.5. These tests recompute that from the committed reports, offline, with the two figures 1.2.0 has
on Sonnet 5.5 and the held-out cards each arm refused.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Final

import pytest

REPO_ROOT: Final = Path(__file__).resolve().parents[3]
if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))

import compare_card_span_reports as comparison  # noqa: E402

REPORTS: Final = REPO_ROOT / "tests" / "evals" / "baselines" / "card_spans"


def _report(version: str, model: str, rest: str) -> Path:
    name = f"card.select-{version}+card.markup-1.1.0__{model}@high+anthropic.claude-sonnet-4-6__{rest}.json"
    return REPORTS / name


BASELINES: Final = {
    "1.2.0": [_report("1.2.0", "claude-sonnet-5-5", "held-out__sample-4")],
    "1.4.0": [_report("1.4.0", "claude-sonnet-5-5", f"sample-{number}") for number in (1, 2, 3)],
}


def _held_out(path: Path) -> list[dict[str, Any]]:
    cards = json.loads(path.read_text(encoding="utf-8"))["cards"]
    return [card for card in cards if card["split"] == "held-out"]


@pytest.mark.parametrize(
    ("version", "difference", "low", "high"),
    [("1.2.0", -0.001, -0.086, 0.080), ("1.4.0", -0.014, -0.075, 0.045)],
)
def test_neither_version_improves_held_out_selection_on_sonnet_5_6(
    version: str, difference: float, low: float, high: float
) -> None:
    candidate = _report(version, "claude-sonnet-5-6", "held-out")

    result = comparison.compare_reports(BASELINES[version], [candidate], split="held-out")

    assert result["cards"] == 10
    selection = result["paired"]["selection_f1"]
    assert (selection["difference"], selection["low"], selection["high"]) == pytest.approx(
        (difference, low, high), abs=0.0006
    )
    assert selection["difference"] < 0, "the rule asks for an improvement"


@pytest.mark.parametrize("version", ["1.2.0", "1.4.0"])
def test_no_held_out_card_is_refused_or_misquoted_on_sonnet_5_6(version: str) -> None:
    path = _report(version, "claude-sonnet-5-6", "held-out")

    assert [card["case_ids"] for card in _held_out(path) if card["refused"]] == []
    assert json.loads(path.read_text(encoding="utf-8"))["unsupported_text_rate"] == 0


SONNET_5_5: Final = "card.select-{}+card.markup-1.1.0__claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6"
SONNET_5_6: Final = "card.select-{}+card.markup-1.1.0__claude-sonnet-5-6@high+anthropic.claude-sonnet-4-6"


def test_the_two_1_2_0_figures_on_sonnet_5_5_and_the_card_between_them() -> None:
    """0.658 on 2026-12-15 and 0.570 on 2026-12-22, and ld-011 is most of the difference."""
    scores = [
        {card["case_ids"][0]: card["scores"]["selection_f1"] for card in _held_out(REPORTS / name)}
        for name in (
            f"{SONNET_5_5.format('1.2.0')}.json",
            f"{SONNET_5_5.format('1.2.0')}__held-out__sample-4.json",
        )
    ]
    earlier, later = scores

    assert [sum(sample.values()) / 10 for sample in scores] == pytest.approx([0.657948, 0.569555], abs=1e-6)
    assert later["ld-011"] - earlier["ld-011"] == pytest.approx(-0.772, abs=0.0006)
    assert sum(1 for card in earlier if earlier[card] != later[card]) == 4


@pytest.mark.parametrize(
    ("name", "refused"),
    [
        (SONNET_5_5.format("1.2.0"), []),
        *((f"{SONNET_5_5.format('1.2.0')}__sample-{number}", []) for number in (1, 2, 3)),
        (f"{SONNET_5_5.format('1.2.0')}__held-out__sample-4", []),
        (f"{SONNET_5_6.format('1.2.0')}__held-out", []),
        (f"{SONNET_5_5.format('1.4.0')}__sample-1", ["pf-001"]),
        *((f"{SONNET_5_5.format('1.4.0')}__sample-{number}", []) for number in (2, 3)),
        (f"{SONNET_5_6.format('1.4.0')}__held-out", []),
    ],
)
def test_which_held_out_cards_each_arm_refused(name: str, refused: list[str]) -> None:
    cards = _held_out(REPORTS / f"{name}.json")

    assert len(cards) == 10
    assert [card["case_ids"][0] for card in cards if card["refused"]] == refused

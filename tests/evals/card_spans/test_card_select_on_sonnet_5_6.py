"""Dev's rule read on the committed reports of card.select on Sonnet 5.6 (v1-e09-t36).

`docs/data/card-select-sonnet-5-6.md` says neither card.select version meets the rule, so dev stays on
Sonnet 5.5. These tests recompute that from the committed reports, offline.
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

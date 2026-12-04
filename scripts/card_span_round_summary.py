#!/usr/bin/env python3
"""A tuning round against the Sonnet 4.6 baseline, in counts (v1-e09-t09): skeleton for the red run."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any, Final

REPO_ROOT: Final = Path(__file__).resolve().parents[1]
DEFAULT_BASELINE: Final = (
    REPO_ROOT
    / "tests"
    / "evals"
    / "baselines"
    / "card_spans"
    / "card.select-1.0.0+card.markup-1.0.0__anthropic.claude-sonnet-4-6.json"
)


def keep_verdict(round_report: Mapping[str, Any], baseline: Mapping[str, Any]) -> dict[str, Any]:
    return {"kept": None}


def replaces_kept(
    round_report: Mapping[str, Any], kept: Mapping[str, Any], baseline: Mapping[str, Any]
) -> bool | None:
    return None


def summarize(round_report: Path, baseline: Path, **options: Any) -> dict[str, Any]:
    return {"keep": {}, "shape": {}, "replaces": "skeleton"}


def main(argv: Sequence[str] | None = None) -> int:
    return 1

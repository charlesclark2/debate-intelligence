#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml>=6"]
# ///
"""The prompt promotion gate (v1-e09-t04): skeleton for the red run."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Final, Protocol

PROMOTED_FILE: Final = "config/promoted.yaml"
THRESHOLDS_FILE: Final = "config/eval_thresholds.yaml"
LOCK_FILE: Final = "prompts/prompts.lock.json"
PROD_ROUTING_FILE: Final = "config/model_routing.prod.yaml"
SPLIT_FILE: Final = "tests/evals/card_spans/split.json"
REPORTS_DIR: Final = "tests/evals/baselines/card_spans"
COACH_APPROVED_LABEL: Final = "coach-approved"


class Tree(Protocol):
    def read(self, path: str) -> bytes | None: ...

    def names(self, directory: str) -> list[str]: ...


@dataclass(frozen=True)
class FilesInMemory:
    files: Mapping[str, bytes | str]

    def read(self, path: str) -> bytes | None:
        return None

    def names(self, directory: str) -> list[str]:
        return []


@dataclass(frozen=True)
class Thresholds:
    unsupported_text_rate: float = 0.0
    refused_may_not_rise: bool = False
    non_regression_split: str = "held-out"
    non_regression_aggregate: str = "macro"
    max_drop: Mapping[str, float] = field(default_factory=dict[str, float])
    floors_split: str = "all"
    floors_aggregate: str = "macro"
    floors: Mapping[str, Mapping[str, float]] = field(default_factory=dict[str, Mapping[str, float]])


@dataclass(frozen=True)
class Comparison:
    rows: list[Any] = field(default_factory=list[Any])
    problems: list[str] = field(default_factory=list[str])
    notes: list[str] = field(default_factory=list[str])

    @property
    def passed(self) -> bool:
        return not self.problems


@dataclass(frozen=True)
class GateResult:
    passed: bool
    summary: str


def parse_thresholds(text: str, *, source: str = THRESHOLDS_FILE) -> Thresholds:
    return Thresholds()


def compare(baseline: Mapping[str, Any] | None, candidate: Mapping[str, Any], thresholds: Thresholds) -> Comparison:
    return Comparison()


def render_comparison(comparison: Comparison) -> str:
    return ""


def match_problems(
    report: Mapping[str, Any],
    *,
    pins: Mapping[str, str],
    lock: Mapping[tuple[str, str], str],
    route: Mapping[str, Any],
    split_digest: str,
) -> list[str]:
    return []


def run_gate(*, head: Tree, main: Tree, changed_paths: Sequence[str], labels: Collection[str]) -> GateResult:
    return GateResult(True, "")


def main(argv: Sequence[str] | None = None) -> int:
    argparse.ArgumentParser().parse_known_args(argv)
    _ = Path
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""SKELETON: reading the golden corpus, for the red run (v1-e09-t03)."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final

from tests.evals.card_spans.metrics import REPO_ROOT, CoachMarks

FIXTURES_DIR: Final = REPO_ROOT / "tests" / "fixtures" / "golden_cards"


class SetupError(Exception):
    """The run cannot start or cannot go on: exit 2, before any scoring."""


@dataclass(frozen=True)
class GoldenCase:
    case_id: str
    event: str
    source_type: str
    research_need: str
    record: Any
    coach: CoachMarks
    cite: Mapping[str, Any]
    folder: Path


@dataclass(frozen=True)
class CardGroup:
    cases: tuple[GoldenCase, ...]

    @property
    def first(self) -> GoldenCase:
        return self.cases[0]

    @property
    def case_ids(self) -> tuple[str, ...]:
        return tuple(case.case_id for case in self.cases)


def read_corpus(fixtures: Path) -> list[GoldenCase]:
    return []


def group_cases(cases: Sequence[GoldenCase]) -> list[CardGroup]:
    return []


def outside_checkout(folder: Path, what: str) -> Path:
    return folder


def load_text(case: GoldenCase, snapshot_folder: Path) -> Any:
    return None

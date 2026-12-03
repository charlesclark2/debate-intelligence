"""SKELETON: the span metrics' API, bodies refusing nothing, for the red run (v1-e09-t03)."""

from __future__ import annotations

import sys
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Final

REPO_ROOT: Final = Path(__file__).resolve().parents[3]
if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))

import golden_snapshots as snapshots  # noqa: E402

Range = tuple[int, int]
WORD_BREAKS: Final = snapshots.WORD_BREAKS
COVERAGE_PERCENT: Final = 80
EVIDENCE_NOT_SNAPSHOT_TEXT: Final = "EVIDENCE_NOT_SNAPSHOT_TEXT"
SPAN_OUTSIDE_EVIDENCE: Final = "SPAN_OUTSIDE_EVIDENCE"
EXPECTED_VERIFIER_CODES: Final = frozenset({"CITATION_UNVERIFIED"})
EXPECTED_WHEN_REFUSED: Final = frozenset({"CARD_INCOMPLETE"})
METRICS: Final = (
    "selection_precision",
    "selection_recall",
    "selection_f1",
    "underline_precision",
    "underline_recall",
    "read_text_completeness",
    "need_alignment_direct",
    "underline_recall_within_selection",
    "highlight_precision",
    "highlight_recall",
)


@dataclass(frozen=True)
class CoachMarks:
    segments: tuple[Range, ...]
    underline: tuple[Range, ...]
    highlight: tuple[Range, ...]


@dataclass(frozen=True)
class ModelMarks:
    passages: tuple[Range, ...]
    underline: tuple[Range, ...]
    highlight: tuple[Range, ...]
    need_alignment: str


@dataclass(frozen=True)
class CaseCounts:
    selection_both: int = 0
    selection_model: int = 0
    selection_coach: int = 0
    underline_both: int = 0
    underline_model: int = 0
    underline_coach: int = 0
    underline_coach_in_selection: int = 0
    highlight_both: int = 0
    highlight_model: int = 0
    highlight_coach: int = 0
    read_stretches: int = 0
    read_stretches_covered: int = 0
    need_alignment_direct: bool = False
    refused: bool = False


def scored_characters(text: str, ranges: Iterable[Range]) -> frozenset[int]:
    return frozenset()


def ratio(part: int, whole: int) -> float:
    return 0.0


def f1(precision: float, recall: float) -> float:
    return 0.0


def read_stretches(text: str, highlight: Sequence[Range]) -> tuple[Range, ...]:
    return tuple(highlight)


def is_covered(text: str, stretch: Range, underline: frozenset[int]) -> bool:
    return True


def count_case(text: str, coach: CoachMarks, model: ModelMarks | None) -> CaseCounts:
    return CaseCounts()


def case_scores(counts: CaseCounts) -> dict[str, float | None]:
    return dict.fromkeys(METRICS, 0.0)


def evidence_problems(
    text: str,
    passages: Sequence[Range],
    evidence_text: str,
    span_ranges: Sequence[Range],
    verifier_codes: Iterable[str],
    *,
    refused: bool,
) -> tuple[str, ...]:
    return ()

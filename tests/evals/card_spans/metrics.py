"""The card span metrics, as pure functions over offsets into a snapshot's normalized text (v1-e09-t03).

The definitions are the PM's ruling of 2026-12-02 (items 1 and 4):

* **Scored characters.** A range counts only its characters that are not word breaks (space, newline,
  and Verbatim's pilcrow: `golden_snapshots.WORD_BREAKS`), as the corpus's matching form of 2026-11-20
  does not compare them. So a paragraph break or a trailing space never counts for or against a range.
* **Selection.** The coach's segments `E` against the model's passages `M`: precision `|M∩E| / |M|`,
  recall `|M∩E| / |E|`, F1 their harmonic mean, and 0 when there is nothing to divide.
* **Underline.** The coach's underlining `U` against the model's `U'`, the same way. Diagnostics with
  no gate: recall within the model's selection, `|U'∩U| / |U∩M|`, and the same pair for highlight.
* **Read-text completeness** (in place of "warrant completeness"; every span purpose is null). A read
  stretch is a maximal run of the coach's highlight, joined across word breaks: the team's highlight
  is its read text. It is covered when at least 80% of its scored characters lie inside the model's
  underlining, which the card.markup prompt calls the text read aloud (and which holds the model's
  highlight). A card with no coach highlight has no value, never 0 or 1.
* **Need-alignment proxy.** Whether the model labels its selection `direct`: every golden card was cut
  for its research need, which is the coach's own tag, so `direct` is expected of every case.
* **Refused.** A case whose selection or markup was refused after its repair scores 0 on every metric
  and is counted as refused.
* **Selection before markup** (v1-e09-t38), beside the metrics and not one of them: the same selection
  precision, recall and F1, with a card whose markup was refused scored on the selection it was cut from.
  Every other card's are its own metrics, so a card with no selection still scores 0.

:func:`evidence_problems` is the unsupported-text check: the card's evidence must be, code point for
code point, the snapshot's characters at the model's offsets (not the matching form), every span must
lie inside it, and the verifier may give no reason but the team's unverified cite (and an incomplete
card where a model answer was refused, which leaves the card incomplete by design).
"""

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

__all__ = [
    "COVERAGE_PERCENT",
    "EVIDENCE_NOT_SNAPSHOT_TEXT",
    "METRICS",
    "SPAN_OUTSIDE_EVIDENCE",
    "CaseCounts",
    "CoachMarks",
    "ModelMarks",
    "Range",
    "case_scores",
    "count_case",
    "evidence_problems",
    "f1",
    "is_covered",
    "ratio",
    "read_stretches",
    "scored_characters",
    "selection_scores",
]

Range = tuple[int, int]
"""`[start, end)` in code points of the snapshot's normalized text."""

WORD_BREAKS: Final = snapshots.WORD_BREAKS
"""What separates words and is never scored: space, newline and the pilcrow."""

COVERAGE_PERCENT: Final = 80
"""A read stretch is covered when at least this share of its scored characters is underlined."""

EVIDENCE_NOT_SNAPSHOT_TEXT: Final = "EVIDENCE_NOT_SNAPSHOT_TEXT"
SPAN_OUTSIDE_EVIDENCE: Final = "SPAN_OUTSIDE_EVIDENCE"
VERIFIER_PREFIX: Final = "VERIFIER_"

EXPECTED_VERIFIER_CODES: Final = frozenset({"CITATION_UNVERIFIED"})
"""Every golden card's cite is the team's, typed by hand, so no cite field verifies (Deviation 12, t01)."""

EXPECTED_WHEN_REFUSED: Final = frozenset({"CARD_INCOMPLETE"})
"""A refused selection or markup leaves the card without evidence or marks, which the verifier names."""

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
"""Every metric a card is scored on: the ruled ones first, then the three diagnostics."""


@dataclass(frozen=True)
class CoachMarks:
    """The coach's card, from `expected.json`: segments and spans as snapshot ranges."""

    segments: tuple[Range, ...]
    underline: tuple[Range, ...]
    highlight: tuple[Range, ...]


@dataclass(frozen=True)
class ModelMarks:
    """The model's card: its passages and spans mapped onto snapshot ranges, and its alignment label."""

    passages: tuple[Range, ...]
    underline: tuple[Range, ...]
    highlight: tuple[Range, ...]
    need_alignment: str


@dataclass(frozen=True)
class CaseCounts:
    """One card's scored-character counts: everything a score or an aggregate is computed from."""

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
    """The positions inside any of `ranges` whose character is not a word break."""
    return frozenset(
        position
        for start, end in ranges
        for position in range(max(start, 0), min(end, len(text)))
        if text[position] not in WORD_BREAKS
    )


def ratio(part: int, whole: int) -> float:
    """`part / whole`, or 0 when `whole` is 0."""
    return part / whole if whole else 0.0


def f1(precision: float, recall: float) -> float:
    """The harmonic mean of `precision` and `recall`, or 0 when both are 0."""
    return 2 * precision * recall / (precision + recall) if precision + recall else 0.0


def read_stretches(text: str, highlight: Sequence[Range]) -> tuple[Range, ...]:
    """The coach's read stretches: highlight spans joined where only word breaks lie between them."""
    stretches: list[list[int]] = []
    for start, end in sorted(highlight):
        if stretches and all(character in WORD_BREAKS for character in text[stretches[-1][1] : start]):
            stretches[-1][1] = max(stretches[-1][1], end)
        else:
            stretches.append([start, end])
    return tuple((start, end) for start, end in stretches)


def is_covered(text: str, stretch: Range, underline: frozenset[int]) -> bool:
    """Whether at least 80% of `stretch`'s scored characters are in `underline` (whole numbers only)."""
    scored = scored_characters(text, [stretch])
    return bool(scored) and 100 * len(scored & underline) >= COVERAGE_PERCENT * len(scored)


def count_case(text: str, coach: CoachMarks, model: ModelMarks | None) -> CaseCounts:
    """One card's counts: the coach's marks against the model's, or `None` for a refused case."""
    coach_selection = scored_characters(text, coach.segments)
    coach_underline = scored_characters(text, coach.underline)
    coach_highlight = scored_characters(text, coach.highlight)
    stretches = read_stretches(text, coach.highlight)
    if model is None:
        return CaseCounts(
            selection_coach=len(coach_selection),
            underline_coach=len(coach_underline),
            highlight_coach=len(coach_highlight),
            read_stretches=len(stretches),
            refused=True,
        )
    selection = scored_characters(text, model.passages)
    underline = scored_characters(text, model.underline)
    highlight = scored_characters(text, model.highlight)
    return CaseCounts(
        selection_both=len(selection & coach_selection),
        selection_model=len(selection),
        selection_coach=len(coach_selection),
        underline_both=len(underline & coach_underline),
        underline_model=len(underline),
        underline_coach=len(coach_underline),
        underline_coach_in_selection=len(coach_underline & selection),
        highlight_both=len(highlight & coach_highlight),
        highlight_model=len(highlight),
        highlight_coach=len(coach_highlight),
        read_stretches=len(stretches),
        read_stretches_covered=sum(1 for stretch in stretches if is_covered(text, stretch, underline)),
        need_alignment_direct=model.need_alignment == "direct",
    )


def selection_scores(counts: CaseCounts) -> dict[str, float]:
    """The selection's precision, recall and F1 alone, by the names `selection_before_markup` holds."""
    scores = case_scores(counts)
    return {name: scores[f"selection_{name}"] or 0.0 for name in ("precision", "recall", "f1")}


def case_scores(counts: CaseCounts) -> dict[str, float | None]:
    """Every metric of one card; `None` where a metric does not apply to it."""
    has_stretches = counts.read_stretches > 0
    has_highlight = counts.highlight_coach > 0
    if counts.refused:
        scores: dict[str, float | None] = dict.fromkeys(METRICS, 0.0)
        if not has_stretches:
            scores["read_text_completeness"] = None
        if not has_highlight:
            scores["highlight_precision"] = scores["highlight_recall"] = None
        return scores
    selection_precision = ratio(counts.selection_both, counts.selection_model)
    selection_recall = ratio(counts.selection_both, counts.selection_coach)
    return {
        "selection_precision": selection_precision,
        "selection_recall": selection_recall,
        "selection_f1": f1(selection_precision, selection_recall),
        "underline_precision": ratio(counts.underline_both, counts.underline_model),
        "underline_recall": ratio(counts.underline_both, counts.underline_coach),
        "read_text_completeness": (
            ratio(counts.read_stretches_covered, counts.read_stretches) if has_stretches else None
        ),
        "need_alignment_direct": 1.0 if counts.need_alignment_direct else 0.0,
        "underline_recall_within_selection": (
            ratio(counts.underline_both, counts.underline_coach_in_selection)
            if counts.underline_coach_in_selection
            else None
        ),
        "highlight_precision": ratio(counts.highlight_both, counts.highlight_model)
        if has_highlight
        else None,
        "highlight_recall": ratio(counts.highlight_both, counts.highlight_coach) if has_highlight else None,
    }


def evidence_problems(
    text: str,
    passages: Sequence[Range],
    evidence_text: str,
    span_ranges: Sequence[Range],
    verifier_codes: Iterable[str],
    *,
    refused: bool,
) -> tuple[str, ...]:
    """Why a card's evidence is not supported by its snapshot; empty when it is.

    `passages` are the model's, in snapshot ranges; `evidence_text` and `span_ranges` are the card's
    (spans in evidence-text offsets); `verifier_codes` are a fresh verification's reason codes. A
    card that quotes nothing holds no unsupported text, whatever else is wrong with it.
    """
    if not evidence_text:
        return ()
    problems: list[str] = []
    if evidence_text != "".join(text[start:end] for start, end in sorted(passages)):
        problems.append(EVIDENCE_NOT_SNAPSHOT_TEXT)
    if any(start < 0 or end > len(evidence_text) or start >= end for start, end in span_ranges):
        problems.append(SPAN_OUTSIDE_EVIDENCE)
    expected = EXPECTED_VERIFIER_CODES | (EXPECTED_WHEN_REFUSED if refused else frozenset())
    problems.extend(
        f"{VERIFIER_PREFIX}{code}" for code in dict.fromkeys(verifier_codes) if code not in expected
    )
    return tuple(problems)

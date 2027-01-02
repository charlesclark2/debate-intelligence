"""Scores a ranking of the saved searches against the coach's grades (v1-e43-t01, the PM's ruling 6).

A 2 or a 3 is relevant. **Recall in the top 20** is the relevant rows in the ranking's first twenty over all
the sentence's relevant graded rows. **nDCG@10** gains 0, 1, 3 and 7 for the grades 0 to 3, over the best
order of the sentence's graded rows. A row nobody graded gains nothing and is counted, and the figure is then
a lower bound. A sentence with no 2 or 3 has nothing to find and gets neither figure.

**Recall flatters today's ranking**: the pool holds all of today's first twenty and only part of the other
ways'. No later task may compare recall without grading its new rows first.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from statistics import mean
from typing import Any, Final

from tests.evals.find_set.split import EVENTS

__all__ = [
    "RECALL_WARNING",
    "SentenceScore",
    "report_lines",
    "score_sentence",
    "smallest_difference",
    "summed",
]

RELEVANT: Final = 2
RECALL_WARNING: Final = (
    "Recall flatters today's ranking: the pool holds all of its top 20 and only part of the other ways'. "
    "No later task may compare recall without grading its new rows first."
)
NDCG_SPREAD: Final = 0.17
RECALL_SPREAD: Final = 0.21
"""The spread of a paired difference from sentence to sentence, from the proposal's five saved finds."""
_T_95: Final = (
    12.706, 4.303, 3.182, 2.776, 2.571, 2.447, 2.365, 2.306, 2.262, 2.228,
    2.201, 2.179, 2.160, 2.145, 2.131, 2.120, 2.110, 2.101, 2.093,
)  # fmt: skip
"""Student's t at 95%, two-sided, for 1 to 19 degrees of freedom."""


@dataclass(frozen=True, slots=True)
class SentenceScore:
    recall: float
    ndcg: float
    ungraded_top_10: int
    ungraded_top_20: int


def _gain(grade: int) -> int:
    return 2**grade - 1


def _dcg(grades: Sequence[int]) -> float:
    return sum(_gain(grade) / math.log2(place + 2) for place, grade in enumerate(grades[:10]))


def score_sentence(order: Sequence[str], grades: Mapping[str, int]) -> SentenceScore | None:
    """`order`'s score over one sentence's graded rows; None when none of them is relevant."""
    relevant = {row for row, grade in grades.items() if grade >= RELEVANT}
    if not relevant:
        return None
    return SentenceScore(
        recall=len(relevant & set(order[:20])) / len(relevant),
        ndcg=_dcg([grades.get(row, 0) for row in order[:10]]) / _dcg(sorted(grades.values(), reverse=True)),
        ungraded_top_10=sum(row not in grades for row in order[:10]),
        ungraded_top_20=sum(row not in grades for row in order[:20]),
    )


def smallest_difference(sentences: int, spread: float) -> float | None:
    """The smallest mean difference between two rankings this many sentences can show, at 95%."""
    if sentences < 2:
        return None
    return _T_95[min(sentences - 1, len(_T_95)) - 1] * spread / math.sqrt(sentences)


def summed(scores: Mapping[int, SentenceScore | None], events: Mapping[int, str]) -> list[dict[str, Any]]:
    """The mean over sentences, by event and in all: what is printed and committed."""
    rows: list[dict[str, Any]] = []
    for event in (*EVENTS, "all"):
        mine = [score for number, score in scores.items() if event in ("all", events[number])]
        scored = [score for score in mine if score is not None]
        rows.append(
            {
                "event": event,
                "scored": len(scored),
                "nothing_to_find": len(mine) - len(scored),
                "recall_20": round(mean(one.recall for one in scored), 4) if scored else None,
                "ndcg_10": round(mean(one.ndcg for one in scored), 4) if scored else None,
                "ungraded_top_10": sum(one.ungraded_top_10 for one in scored),
                "ungraded_top_20": sum(one.ungraded_top_20 for one in scored),
            }
        )
    return rows


def _figure(value: float | None, ungraded: int, scored: int, spread: float) -> str:
    if value is None:
        return "none scored"
    shows = smallest_difference(scored, spread)
    bound = f", lower bound: {ungraded} ungraded" if ungraded else ""
    return f"{value:.3f} (shows {'nothing alone' if shows is None else f'{shows:.2f}'}{bound})"


def report_lines(part: str, version: str, rows: Sequence[Mapping[str, Any]]) -> list[str]:
    """One table, as Markdown. "Shows" is the smallest difference that many sentences can show."""
    names = {"LD": "LD", "POLICY": "Policy", "all": "All"}
    lines = [
        f"**Today's ranking, {part} sentences, the search {version}**",
        "",
        "| Event | Sentences scored | Nothing to find | nDCG@10 | Recall in the top 20 |",
        "|---|---|---|---|---|",
    ]
    for row in rows:
        ndcg = _figure(row["ndcg_10"], row["ungraded_top_10"], row["scored"], NDCG_SPREAD)
        recall = _figure(row["recall_20"], row["ungraded_top_20"], row["scored"], RECALL_SPREAD)
        lines.append(
            f"| {names[row['event']]} | {row['scored']} | {row['nothing_to_find']} | {ndcg} | {recall} |"
        )
    return [*lines, "", "Sentences with nothing to find: no finds run yet.", ""]

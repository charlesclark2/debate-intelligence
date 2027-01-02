"""Counts how often the card type a find would read matches the one the coach named (v1-e43-t09).

The coach named a type for each test sentence on the grading page. The rule's type is
:func:`~debate_core.application.card_type_choice.find_card_type`'s, for the argument and need kept with the
sentence's saved search. The PM's rulings of 2026-12-31, all made before any count:

* **Right** is the same type, or none from both. **Wrong** is a type the cutter would be told that is not the
  coach's. **Missing** is any other mismatch: the cut is untyped, as every find's cut is today.
* **A kritik is never told** to the cutter, which has no instructions for one, so it can't be wrong.
* **The first way to pass** is 85% of the sentences right, rounded up. **The second** is 60% of them told a
  type, rounded up, and at most one of those wrong. Nothing else passes, and no single type is kept alone.

What is printed is counts, by event and in all, and never a sentence's number.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Collection, Sequence
from dataclasses import dataclass
from enum import StrEnum
from typing import Final

from tests.evals.find_set.split import EVENTS

from debate_core.evidence.card_types import CardType

__all__ = ["Match", "TypedSentence", "count_lines", "needed", "ways_passed"]

_RIGHT_PERCENT: Final = 85
_TOLD_PERCENT: Final = 60
_MOST_WRONG: Final = 1
_EVENT_NAMES: Final = {"LD": "LD", "POLICY": "Policy"}


class Match(StrEnum):
    RIGHT = "right"
    WRONG = "wrong"
    MISSING = "missing"


@dataclass(frozen=True, slots=True)
class TypedSentence:
    """One sentence's two card types. None is no type: the coach's "None of these", or a reading with none."""

    number: int
    event: str
    coach: CardType | None
    rule: CardType | None

    @property
    def told(self) -> CardType | None:
        """The type the cutter would be told."""
        return None if self.rule is CardType.KRITIK else self.rule

    @property
    def match(self) -> Match:
        if self.rule is self.coach:
            return Match.RIGHT
        return Match.MISSING if self.told is None else Match.WRONG


def needed(sentences: int) -> tuple[int, int]:
    """How many must be right for the first way to pass, and how many told a type for the second."""
    right, told = (-(-percent * sentences // 100) for percent in (_RIGHT_PERCENT, _TOLD_PERCENT))
    return right, told


def ways_passed(*, sentences: int, right: int, told: int, wrong: int) -> tuple[bool, bool]:
    """Whether the first way passes, and whether the second does."""
    least_right, least_told = needed(sentences)
    return right >= least_right, told >= least_told and wrong <= _MOST_WRONG


def count_lines(rows: Sequence[TypedSentence], group: Collection[int] | None = None) -> list[str]:
    """The count as it is printed. `group` holds the numbers of sentences also counted on their own; it
    changes nothing else."""
    matches = {
        name: Counter(row.match for row in rows if event in (None, row.event))
        for name, event in [*((_EVENT_NAMES[event], event) for event in EVENTS), ("All", None)]
    }
    lines = [f"{'':8}{'right':>7}{'wrong':>7}{'missing':>9}{'of':>5}"]
    lines += [
        f"{name:8}{counts[Match.RIGHT]:>7}{counts[Match.WRONG]:>7}{counts[Match.MISSING]:>9}{counts.total():>5}"
        for name, counts in matches.items()
    ]
    right, wrong = matches["All"][Match.RIGHT], matches["All"][Match.WRONG]
    told = sum(row.told is not None for row in rows)
    first, second = ways_passed(sentences=len(rows), right=right, told=told, wrong=wrong)
    least_right, least_told = needed(len(rows))
    lines += [
        "",
        f"Told a type: {told} sentences, {wrong} of them wrong",
        f"The first way needs {least_right} right: {_said(first)}",
        f"The second way needs {least_told} told a type and at most {_MOST_WRONG} of them wrong: "
        f"{_said(second)}",
        {
            (True, True): "BOTH WAYS PASSED",
            (True, False): "THE FIRST WAY PASSED",
            (False, True): "THE SECOND WAY PASSED",
            (False, False): "NEITHER WAY PASSED",
        }[first, second],
    ]
    if group is not None:
        lines.append(_group_line([row for row in rows if row.number in group]))
    pairs = Counter((row.coach, row.rule) for row in rows if row.match is not Match.RIGHT)
    unlike = sorted(
        (-count, f"the coach {_named(coach)}, the rule {_named(rule)} ({count})")
        for (coach, rule), count in pairs.items()
    )
    return [*lines, f"Not right: {'; '.join(text for _, text in unlike) or 'none'}"]


def _group_line(rows: Sequence[TypedSentence]) -> str:
    types = Counter(row.told.value for row in rows if row.told is not None)
    which = ", ".join(f"{name} {count}" for name, count in sorted(types.items()))
    told = f"{types.total()} ({which})" if types else "0"
    return f"The group, {len(rows)} sentences: told a type {told}, told none {len(rows) - types.total()}"


def _said(passed: bool) -> str:
    return "passed" if passed else "not passed"


def _named(card_type: CardType | None) -> str:
    return "none" if card_type is None else card_type.value

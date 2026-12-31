"""The coach's test of the positions' summaries: which 20 are drawn, and what passes (`v1-e32-t70` ac5).

**The rule and the seed are here, committed before anything was recorded.** From each event's newest report,
over the positions a report would ask about, :data:`STRATA` says how many of each kind. Within a kind the
order is fixed by the seed and the position's id alone (:func:`fixed_order`), never by anything a model
answered. Where a kind gives two or more, the order starts with one from the half read by fewer teams and
alternates between the halves. A position the model gives no summary is passed over for the next in its
kind's order, and counted. When a kind has no next, its place goes to the same event's other kinds, one from
each in :data:`STRATA`'s order and round again (:func:`spares`). The draw is saved before the first call and
never drawn again (:mod:`debate_core.application.landscape_summary_trial`).

**What passes** (:func:`judged`): all 20 read, none saying something no input says, none naming a person, a
school or a team, and 18 marked right. Unclear counts as not right.
"""

from __future__ import annotations

import hashlib
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from enum import StrEnum
from typing import Final

from debate_core.domain.caselist import Event
from debate_core.domain.landscape import PositionKind

__all__ = [
    "DRAW_SEED",
    "PASS_MARK",
    "STRATA",
    "TEST_SIZE",
    "Judgment",
    "Mark",
    "Stratum",
    "Verdict",
    "fixed_order",
    "judged",
    "spares",
]

DRAW_SEED: Final = "v1-e32-t70 position summaries, 2026-12-30"


@dataclass(frozen=True, slots=True)
class Stratum:
    """How many positions of one kind the test takes from one event's report."""

    event: Event
    kind: PositionKind
    take: int


STRATA: Final = (
    Stratum(Event.POLICY, PositionKind.ADVANTAGE, 2),
    Stratum(Event.POLICY, PositionKind.DA, 3),
    Stratum(Event.POLICY, PositionKind.CP, 2),
    Stratum(Event.POLICY, PositionKind.K, 2),
    Stratum(Event.POLICY, PositionKind.T, 1),
    Stratum(Event.POLICY, PositionKind.THEORY, 1),
    Stratum(Event.LD, PositionKind.AFF, 2),
    Stratum(Event.LD, PositionKind.ADVANTAGE, 2),
    Stratum(Event.LD, PositionKind.DA, 1),
    Stratum(Event.LD, PositionKind.CP, 1),
    Stratum(Event.LD, PositionKind.K, 1),
    Stratum(Event.LD, PositionKind.T, 1),
    Stratum(Event.LD, PositionKind.CRITERION, 1),
)
TEST_SIZE: Final = sum(one.take for one in STRATA)
PASS_MARK: Final = 18


def fixed_order(teams: Mapping[str, int], stratum: Stratum, seed: str = DRAW_SEED) -> tuple[str, ...]:
    """Every position of the stratum, by id with its team count, in the order the test takes them."""

    def by_seed(position_id: str) -> str:
        return hashlib.sha256(f"{seed}|{stratum.event.value}|{position_id}".encode()).hexdigest()

    shuffled = sorted(teams, key=by_seed)
    if stratum.take < 2:
        return tuple(shuffled)
    ranked = sorted(teams, key=lambda one: (teams[one], one))
    fewer = set(ranked[: len(ranked) // 2])
    halves = [[one for one in shuffled if one in fewer], [one for one in shuffled if one not in fewer]]
    order: list[str] = []
    while any(halves):
        order += [half.pop(0) for half in halves if half]
    return tuple(order)


def spares[T](left: Sequence[Sequence[T]]) -> tuple[T, ...]:
    """What takes the place of a kind that ran out: one from each of the event's kinds in turn, `left` being
    what each has not been asked about, in its order."""
    longest = max(map(len, left), default=0)
    return tuple(one[at] for at in range(longest) for one in left if at < len(one))


class Verdict(StrEnum):
    RIGHT = "right"
    WRONG = "wrong"
    UNCLEAR = "unclear"


@dataclass(frozen=True, slots=True)
class Mark:
    """The coach's reading of one summary."""

    position_id: str
    verdict: Verdict
    invented: bool
    """It says something no input says."""
    names_someone: bool


@dataclass(frozen=True, slots=True)
class Judgment:
    """The coach's marks, counted. No note and no position."""

    drawn: int
    read: int
    right: int
    wrong: int
    unclear: int
    invented: int
    names: int

    @property
    def can_still_pass(self) -> bool:
        return not (self.invented or self.names) and self.wrong + self.unclear <= TEST_SIZE - PASS_MARK

    @property
    def passed(self) -> bool:
        return self.drawn == self.read == TEST_SIZE and self.can_still_pass and self.right >= PASS_MARK


def judged(marks: Iterable[Mark], drawn: Sequence[str]) -> Judgment:
    """`marks` of the `drawn` positions, counted; a mark of any other position, or two of one, is refused."""
    listed = list(marks)
    marked = [one.position_id for one in listed]
    if len(set(marked)) != len(marked) or not set(marked) <= set(drawn):
        raise ValueError("the marks are not of this draw: a position is marked twice or was not drawn")
    # A summary marked right with a box ticked is not right.
    right = sum(one.verdict is Verdict.RIGHT and not one.invented and not one.names_someone for one in listed)
    unclear = sum(one.verdict is Verdict.UNCLEAR for one in listed)
    return Judgment(
        drawn=len(drawn),
        read=len(listed),
        right=right,
        wrong=len(listed) - right - unclear,
        unclear=unclear,
        invented=sum(one.invented for one in listed),
        names=sum(one.names_someone for one in listed),
    )

"""Where a golden card stands on its saved page, and every gap it leaves there (`v1-e09-t69`).

Owned by `v1-e09-t69-a-golden-cards-gaps-are-seen-before-it-is-a-case`.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Final

import golden_snapshots as snapshots

__all__ = ["MINIMUM_UNMARKED_WORDS", "Alignment", "LabelProblem", "LabelRefused", "align_stretches"]

#: The fewest whole words a stretch split at a cut the cutter did not mark may have. Shorter runs of
#: words recur in any long page, so a match that short says nothing about where the card's text is.
MINIMUM_UNMARKED_WORDS: Final = 4


class LabelProblem(StrEnum):
    NO_SNAPSHOT_RECORD = "no snapshot record in case.json"
    SNAPSHOT = "the snapshot copy does not verify"
    TEAM_CARD_UNREADABLE = "the team card does not read as one card"
    NOT_FOUND = "a stretch of the card is not in the snapshot"
    BREAK_REFUSED = "a break between the card and the snapshot is too long, or holds a word"
    NOTHING_OMITTED = "an omission marker leaves nothing of the snapshot out"
    MARKUP_REFUSED = "the platform refuses the card's segments or spans"


class LabelRefused(Exception):
    """One case could not be labelled; `detail` holds counts and positions only, never text."""

    def __init__(self, problem: LabelProblem, detail: str = "", *, also: LabelRefused | None = None) -> None:
        super().__init__(f"{problem.value}{f' ({detail})' if detail else ''}{f'; {also}' if also else ''}")
        self.problem = problem
        self.detail = detail


# --------------------------------------------------------------------------------------------
# Aligning the card to the snapshot
# --------------------------------------------------------------------------------------------


@dataclass
class Alignment:
    segments: list[tuple[int, int]] = field(default_factory=list)
    to_snapshot: dict[int, int] = field(default_factory=dict)
    unmarked_cuts: int = 0
    breaks: list[snapshots.TextBreak] = field(default_factory=list)


def _align_through_breaks(snapshot_text: str, stretches: Sequence[snapshots.ComparisonView]) -> Alignment:
    """Each stretch as one passage, straight through its breaks; refused when one is not allowed.

    In the kritik set only, and there only for a card :func:`_align` refuses or would split at a cut the
    cutter did not mark, so no card that matches exactly as one passage is ever labelled through a break.
    """
    page = snapshots.comparison_view(snapshot_text)
    alignment = Alignment()
    cursor = 0
    for number, stretch in enumerate(stretches, start=1):
        try:
            found = snapshots.align_through_breaks(page, stretch, cursor)
        except snapshots.BreakRefused as refused:
            raise LabelRefused(
                LabelProblem.NOT_FOUND, f"stretch {number} of {len(stretches)}, {refused}"
            ) from refused
        over = [one for one in found.breaks if not one.accepted]
        if over:
            each = "; ".join(
                f"{one.summary()}{', which holds letters' if one.holds_letters else ''}" for one in over
            )
            raise LabelRefused(
                LabelProblem.BREAK_REFUSED,
                f"stretch {number} of {len(stretches)}, {len(over)} of {len(found.breaks)} breaks: {each}",
            )
        for index, place in enumerate(found.to_page):
            if place is not None:
                alignment.to_snapshot[stretch.positions[index]] = page.positions[place]
        assert found.to_page[0] is not None
        start, end = page.positions[found.to_page[0]], page.positions[found.page_end - 1] + 1
        if alignment.segments and start <= alignment.segments[-1][1]:
            raise LabelRefused(LabelProblem.NOTHING_OMITTED, f"after stretch {number - 1}")
        alignment.segments.append((start, end))
        alignment.breaks += found.breaks
        cursor = found.page_end
    return alignment


def _align(snapshot_text: str, stretches: Sequence[snapshots.ComparisonView]) -> Alignment:
    """Find each stretch of the card in the snapshot, in order, both in comparison form.

    A stretch the snapshot does not hold whole is matched by its longest prefix of at least
    :data:`MINIMUM_UNMARKED_WORDS` words, and the rest is looked for after it: a cut the cutter did
    not mark. Whitespace is not compared, so a word count is the only measure of how much matched.
    """
    page = snapshots.comparison_view(snapshot_text)
    alignment = Alignment()
    cursor = 0
    for number, stretch in enumerate(stretches, start=1):
        done = 0
        after_unmarked_cut = False
        while done < len(stretch.text):
            remaining = stretch.text[done:]
            ends = [end - done for end in stretch.word_ends if end > done]
            # Both sides of a cut the cutter did not mark need the minimum: a short tail found
            # anywhere after the head is no evidence of where the rest of the card is. (A tail that
            # short has no usable prefix either, so it is refused below.)
            too_short = after_unmarked_cut and len(ends) < MINIMUM_UNMARKED_WORDS
            found = -1 if too_short else page.text.find(remaining, cursor)
            if found >= 0:
                taken = len(remaining)
            else:
                usable = ends[MINIMUM_UNMARKED_WORDS - 1 : -1]
                low, high, best = 0, len(usable) - 1, -1
                while low <= high:
                    middle = (low + high) // 2
                    if page.text.find(remaining[: usable[middle]], cursor) >= 0:
                        best, low = middle, middle + 1
                    else:
                        high = middle - 1
                if best < 0:
                    raise LabelRefused(
                        LabelProblem.NOT_FOUND,
                        f"stretch {number} of {len(stretches)}, "
                        f"{done} of {len(stretch.text)} characters found",
                    )
                taken = usable[best]
                found = page.text.find(remaining[:taken], cursor)
                alignment.unmarked_cuts += 1
                after_unmarked_cut = True
            for index in range(taken):
                alignment.to_snapshot[stretch.positions[done + index]] = page.positions[found + index]
            start, end = page.positions[found], page.positions[found + taken - 1] + 1
            if alignment.segments and start <= alignment.segments[-1][1]:
                # A marker with nothing of the snapshot between its two sides (inside a word): the
                # extractor would join the two into one segment, which no longer reads as the card.
                raise LabelRefused(LabelProblem.NOTHING_OMITTED, f"after stretch {number - 1}")
            alignment.segments.append((start, end))
            cursor = found + taken
            done += taken
    return alignment


def align_stretches(
    snapshot_text: str, stretches: Sequence[snapshots.ComparisonView], *, kritik: bool
) -> Alignment:
    """The exact alignment, or, in the kritik set only, the one through small breaks where it is refused.

    Outside the kritik set this is :func:`_align`, with no second attempt. In it, a stretch is never split
    at a cut the cutter did not mark (the PM's ruling Q3 A, 2026-12-24), so one that would be goes through
    its breaks too, or is refused.
    """
    if not kritik:
        return _align(snapshot_text, stretches)
    try:
        exact = _align(snapshot_text, stretches)
    except LabelRefused as refused:
        if refused.problem is not LabelProblem.NOT_FOUND:
            raise
        try:
            return _align_through_breaks(snapshot_text, stretches)
        except LabelRefused as through:
            raise LabelRefused(refused.problem, refused.detail, also=through) from refused
    if exact.unmarked_cuts:
        return _align_through_breaks(snapshot_text, stretches)
    return exact

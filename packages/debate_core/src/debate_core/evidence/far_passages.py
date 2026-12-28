"""When a selection's passages lie far apart, and when a second answer is better than the first (v1-e09-t73).

A card leaves nothing out of its middle, so a selection of several passages is joined with everything between
them (:mod:`debate_core.evidence.paragraph_edges`). When one of those stretches is very long,
`card.select_again` asks the model once more for one passage. This module says when that is, and whether the
second answer takes the first one's place. It never picks a passage, and it reads no length of a card or of
an answer.

**Far apart** is more than :data:`FAR_APART_CHARACTERS` of the article between two neighbouring passages, in
the largest single gap. The sum of the gaps is not used: a card that is rightly long can have many small
ones.

**A second answer is better** when it names one passage, that passage shares a paragraph with one the first
answer named, it does not hold all the text of a gap that caused the question, and it says the evidence
supports the need no less than the first answer did. When the two answers point to different places, code
cannot say which is right, so the first stands. The rule cannot tell the right half of an argument from the
wrong one.

**A card joins two distant parts** when it still holds such a gap once it is cut, with words of the article on
both sides of it (v1-e42-t22).
"""

from __future__ import annotations

import itertools
from typing import Final

from debate_core.evidence.numbered_snapshot import NumberedSnapshot
from debate_core.evidence.selection_contract import CardSelection, NeedAlignment, SecondSelection

__all__ = [
    "FAR_APART_CHARACTERS",
    "FAR_PASSAGES_REVISION",
    "joins_distant_parts",
    "judge_second_selection",
    "largest_gap",
    "lie_far_apart",
]

FAR_APART_CHARACTERS: Final = 5000
"""More of the article than this between two neighbouring passages is far apart (the PM's ruling of
2026-12-27)."""

FAR_PASSAGES_REVISION: Final = "1"
"""The distance and the rule for a better answer, as one revision. Raise it with any change to either, since a
report made under another says nothing about this one."""

_SUPPORT: Final = {NeedAlignment.TANGENTIAL: 0, NeedAlignment.PARTIAL: 1, NeedAlignment.DIRECT: 2}


def _gaps(selection: CardSelection, numbered: NumberedSnapshot) -> list[tuple[int, int]]:
    """The stretches of the article between neighbouring passages, in the article's order."""
    ranges = sorted(map(numbered.passage_range, selection.passages))
    return [(end, start) for (_, end), (start, _) in itertools.pairwise(ranges)]


def largest_gap(selection: CardSelection, numbered: NumberedSnapshot) -> int:
    """The most characters between two neighbouring passages; 0 for a single passage."""
    return max((stop - start for start, stop in _gaps(selection, numbered)), default=0)


def lie_far_apart(selection: CardSelection, numbered: NumberedSnapshot) -> bool:
    """Whether some gap between `selection`'s passages is over :data:`FAR_APART_CHARACTERS`."""
    return largest_gap(selection, numbered) > FAR_APART_CHARACTERS


def joins_distant_parts(chosen: CardSelection, cut: CardSelection, numbered: NumberedSnapshot) -> bool:
    """Whether a passage of `cut`, which a card is made of, holds a far gap between two passages of `chosen`.

    `chosen` is the answer before its passages were joined. A gap that a later step cut off, so that nothing
    on one side of it is left, does not count. A long passage the model named as one has no gap (v1-e42-t22).
    """
    held = [numbered.passage_range(passage) for passage in cut.passages]
    return any(
        gap_end - gap_start > FAR_APART_CHARACTERS
        and any(start < gap_start and gap_end < end for start, end in held)
        for gap_start, gap_end in _gaps(chosen, numbered)
    )


def judge_second_selection(
    first: CardSelection, second: CardSelection, numbered: NumberedSnapshot, text: str
) -> SecondSelection:
    """:attr:`~SecondSelection.KEPT` when `second` takes `first`'s place, else why it does not.

    Both are as the guard accepted them, `second` already moved to its paragraphs' edges, as it would be cut.
    `text` is the snapshot's. A gap is held when every word in it is: the blank lines at its ends say nothing.
    """
    if len(second.passages) != 1:
        return SecondSelection.SEVERAL_PASSAGES
    (passage,) = second.passages
    if not any(
        passage.first_paragraph <= named.last_paragraph and named.first_paragraph <= passage.last_paragraph
        for named in first.passages
    ):
        return SecondSelection.ELSEWHERE
    start, end = numbered.passage_range(passage)
    for gap_start, gap_end in _gaps(first, numbered):
        if gap_end - gap_start <= FAR_APART_CHARACTERS:
            continue
        gap = text[gap_start:gap_end]
        words_start = gap_start + len(gap) - len(gap.lstrip())
        words_end = gap_end - (len(gap) - len(gap.rstrip()))
        if start <= words_start and words_end <= end:
            return SecondSelection.HOLDS_A_FAR_GAP
    if _SUPPORT[second.tag.need_alignment] < _SUPPORT[first.tag.need_alignment]:
        return SecondSelection.SUPPORTS_LESS
    return SecondSelection.KEPT

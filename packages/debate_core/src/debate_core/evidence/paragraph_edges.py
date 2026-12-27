"""Making a card selection one unbroken passage of whole paragraphs (v1-e09-t25, v1-e09-t43).

NSDA and WDCA rules do not allow a card to leave out text between its first and last words, not even
with a mark, and a model may name several passages. So :func:`join_passages` makes them one, from the
first passage's start to the last one's end, whatever lies between (the PM's ruling of 2026-12-23, the
amendment of ADR-0018). How long that makes the card changes nothing: what it added is counted, for a
person to choose a shorter cut.

A card quotes whole paragraphs: the coach's does, and a cut that starts or ends partway through one
breaks the coach's criterion CQ2. The models mostly answer whole paragraphs and sometimes do not, so
:func:`widen_to_paragraph_edges` moves the cut's start back to its first paragraph's first character
and its end forward to its last paragraph's last one.

**The cut's two outer edges only.** The cut starts at its first passage's start and ends at its last
passage's end, first and last in the snapshot's order whatever order the model wrote them in. A cut is
joined first, so it has no other edge. A selection of several passages is still widened as it always was:
the card span harness replays runs from before the join (`docs/data/card-span-paragraph-edges.md`).

**Never out of its paragraph.** A start moves back inside the paragraph it is in and an end forward
inside its own, so no paragraph is added or dropped, and the order of passages that do not overlap
stays valid: what is added lies before the first passage or after the last one.

**Offsets only** (ADR-0006). What comes back is a :class:`CardSelection` of paragraph numbers and
offsets; the evidence is still sliced from the snapshot at them and verified.
"""

from __future__ import annotations

import itertools

from debate_core.evidence.numbered_snapshot import NumberedSnapshot
from debate_core.evidence.selection_contract import CardSelection

__all__ = [
    "cut_partway_through_a_paragraph",
    "join_passages",
    "passages_touch",
    "widen_to_paragraph_edges",
]


def _outer(selection: CardSelection, numbered: NumberedSnapshot) -> tuple[int, int]:
    """The positions in `selection.passages` of the first and the last passage in the snapshot's order."""
    order = sorted(
        range(len(selection.passages)), key=lambda at: numbered.passage_range(selection.passages[at])
    )
    return order[0], order[-1]


def _partway(selection: CardSelection, numbered: NumberedSnapshot) -> tuple[bool, bool]:
    """Whether the cut starts after its first paragraph's start, and ends before its last one's end."""
    first, last = _outer(selection, numbered)
    end = selection.passages[last]
    return selection.passages[first].start_offset > 0, (
        end.end_offset is not None and end.end_offset < numbered.paragraph_length(end.last_paragraph)
    )


def join_passages(selection: CardSelection, numbered: NumberedSnapshot) -> tuple[CardSelection, int]:
    """`selection` as one passage, and how many of the snapshot's characters lay between its passages.

    The passage runs from the first one's start to the last one's end in the snapshot's order, whatever
    order the model wrote them in; the guard has refused passages that overlap. A selection of one passage
    is returned as it is, so the markup call about it is asked exactly as before.
    """
    if len(selection.passages) == 1:
        return selection, 0
    first, last = (selection.passages[at] for at in _outer(selection, numbered))
    joined = first.model_copy(update={"last_paragraph": last.last_paragraph, "end_offset": last.end_offset})
    start, end = numbered.passage_range(joined)
    quoted = sum(stop - begin for begin, stop in map(numbered.passage_range, selection.passages))
    return selection.model_copy(update={"passages": (joined,)}), end - start - quoted


def passages_touch(selection: CardSelection, numbered: NumberedSnapshot, text: str) -> bool:
    """Whether `selection` has several passages and no word of `text`, the snapshot's, lies between any two
    of them: a break, a space or a sign at most (v1-e09-t57)."""
    ranges = sorted(map(numbered.passage_range, selection.passages))
    between = (text[end:start] for (_, end), (start, _) in itertools.pairwise(ranges))
    return len(ranges) > 1 and not any(sign.isalnum() for gap in between for sign in gap)


def cut_partway_through_a_paragraph(selection: CardSelection, numbered: NumberedSnapshot) -> bool:
    """Whether the cut `selection` names starts or ends partway through a paragraph: the ones
    :func:`widen_to_paragraph_edges` moves."""
    return any(_partway(selection, numbered))


def widen_to_paragraph_edges(selection: CardSelection, numbered: NumberedSnapshot) -> CardSelection:
    """`selection` starting at its first paragraph's start and ending at its last paragraph's end.

    A selection that already does is returned as it is, its end offset as the model wrote it, so the
    markup call about an unmoved cut is asked exactly as before. Otherwise the passages keep the model's
    order, and only the first one's start and the last one's end change; a moved end is null, which the
    contract reads as the paragraph's end.
    """
    starts_partway, ends_partway = _partway(selection, numbered)
    if not starts_partway and not ends_partway:
        return selection
    first, last = _outer(selection, numbered)
    passages = list(selection.passages)
    if starts_partway:
        passages[first] = passages[first].model_copy(update={"start_offset": 0})
    if ends_partway:
        passages[last] = passages[last].model_copy(update={"end_offset": None})
    return selection.model_copy(update={"passages": tuple(passages)})

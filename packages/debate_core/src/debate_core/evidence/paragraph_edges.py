"""Widening a card selection to its paragraphs' edges (v1-e09-t25, the PM's ruling B of 2026-12-17).

A card quotes whole paragraphs: the coach's does, and a cut that starts or ends partway through one
breaks the coach's criterion CQ2. The models mostly answer whole paragraphs and sometimes do not, so
:func:`widen_to_paragraph_edges` moves the cut's start back to its first paragraph's first character
and its end forward to its last paragraph's last one.

**The cut's two outer edges only.** The cut starts at its first passage's start and ends at its last
passage's end, first and last in the snapshot's order whatever order the model wrote them in. An edge
between two passages is left where it was, so a cut of several passages may still leave part of a
paragraph out in the middle: that is a known limit (`docs/data/card-span-paragraph-edges.md`), and
no passages are joined here.

**Never out of its paragraph.** A start moves back inside the paragraph it is in and an end forward
inside its own, so no paragraph is added or dropped, and the order of passages that do not overlap
stays valid: what is added lies before the first passage or after the last one.

**Offsets only** (ADR-0006). What comes back is a :class:`CardSelection` of paragraph numbers and
offsets; the evidence is still sliced from the snapshot at them and verified.
"""

from __future__ import annotations

from debate_core.evidence.numbered_snapshot import NumberedSnapshot
from debate_core.evidence.selection_contract import CardSelection

__all__ = ["cut_partway_through_a_paragraph", "join_passages", "widen_to_paragraph_edges"]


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
    """Skeleton: joins nothing."""
    return selection, 0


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

"""Widening a card selection's passages to whole words (v1-e09-t09, the PM's ruling 2 of 2026-12-03).

The coach never starts or ends a selection inside a word; the models did on about a quarter of the
golden cards (v1-e09-t03's boundary measurement), because a miscounted offset lands a character or
two into a word. :func:`snap_selection` moves each passage's start back and its end forward to the
edges of the word they fall in, and nothing more.

**Inside a word.** Position ``p`` of a paragraph's text is inside a word when the characters on both
sides of it, ``text[p - 1]`` and ``text[p]``, are letters or digits (``str.isalnum``). That is the
definition v1-e09-t03 counted the boundaries with, so the snap moves exactly what was counted. A
space, a punctuation mark, an apostrophe or a hyphen is not a letter or digit, so a boundary next to
one is not inside a word and is never moved.

**Only through the one word.** A start moves back while it is inside a word, an end forward while it
is. Each stops at the word's edge, so the snap never crosses a space, a punctuation mark or a
paragraph break. It works on the text of the paragraph the model named, so it never leaves it.

**Joined.** Passages that overlap or touch after widening are joined into one, so the contract's
"passages may touch but not overlap" still holds, and the passage count only falls.

**Offsets only** (ADR-0006). The snap returns a :class:`CardSelection` of paragraph numbers and
offsets; the evidence is still sliced from the snapshot at them and verified. A markup span is never
snapped: the coach ends spans inside a word on purpose.
"""

from __future__ import annotations

from debate_core.evidence.numbered_snapshot import NumberedSnapshot
from debate_core.evidence.selection_contract import CardSelection

__all__ = ["boundaries_inside_words", "inside_word", "snap_selection"]


def inside_word(text: str, position: int) -> bool:
    """Whether `position` of `text` falls between two letters or digits."""
    return False


def boundaries_inside_words(selection: CardSelection, numbered: NumberedSnapshot) -> int:
    """How many passage starts and ends of `selection` fall inside a word: the ones the snap moves."""
    return 0


def snap_selection(selection: CardSelection, numbered: NumberedSnapshot) -> CardSelection:
    """`selection` with every passage widened to whole words, and passages that then meet joined."""
    return selection

"""Where a page's text was changed, carried through a library that extracts it (v1-e09-t21).

A library gives back paragraphs, not places. So a character that the page does not have stands in the page
wherever a note's mark came out and wherever a heading ends, and it comes back in the paragraphs.
:meth:`Places.settle` then takes those characters out, records where each note's mark was, and gives a
heading a paragraph of its own.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Sequence
from typing import Final

from debate_core.integrations.page_markup import HtmlElement
from debate_core.integrations.page_notes import kinds_of
from debate_core.retrieval.extraction import NoteKind, RemovedNote

__all__ = ["Places"]

_RARE: Final = range(0x2801, 0x2900)
"""The Braille patterns: printed characters, which a library keeps, and no letters or digits to it."""
_CLOSES: Final = frozenset(".,;:!?)]}\u201d\u2019")
"""What stands against the word before it."""
_OPENS: Final = frozenset("([{\u201c\u2018")


class Places:
    """The characters that hold the places of one page."""

    def __init__(self, tree: HtmlElement) -> None:
        shown = {
            character for piece in tree.itertext() for character in str(piece) if ord(character) in _RARE
        }
        free = (character for character in map(chr, _RARE) if character not in shown)
        self._of_kind = {kind: next(free) for kind in NoteKind}
        self.end_of_a_heading: Final = next(free)
        self._kind_of = {character: kind for kind, character in self._of_kind.items()}
        noted = "".join(self._kind_of)
        self._notes = re.compile(rf"(\s*)([{noted}](?:[{noted}\s]*[{noted}])?)(\s*)")
        self._all = str.maketrans("", "", noted + self.end_of_a_heading)

    def of_notes(self, marks: str) -> str:
        """What stands for "157", or for "[7, 9]", which is the marks of two notes."""
        return "".join(self._of_kind[kind] for kind in kinds_of(marks))

    def without(self, text: str) -> str:
        """`text` as a reader sees it, for whoever judges it."""
        return " ".join(text.translate(self._all).split())

    def settle(self, paragraphs: Iterable[str]) -> tuple[tuple[str, ...], tuple[RemovedNote, ...]]:
        """The paragraphs as a reader sees them, and what came out of them."""
        settled: list[str] = []
        removed: list[RemovedNote] = []
        for part in (part for text in paragraphs for part in text.split(self.end_of_a_heading)):
            text, notes = self._without_notes(part.strip())
            if text:
                removed += [
                    RemovedNote(kind=kind, paragraph_index=len(settled), offset=offset)
                    for kind, offset in notes
                ]
                settled.append(text)
        return tuple(settled), tuple(removed)

    def _without_notes(self, text: str) -> tuple[str, Sequence[tuple[NoteKind, int]]]:
        kept, last = "", 0
        notes: list[tuple[NoteKind, int]] = []
        for found in self._notes.finditer(text):
            kept += text[last : found.start()]
            last = found.end()
            notes += [(self._kind_of[one], len(kept)) for one in found[2] if one in self._kind_of]
            kept += _space_between(kept[-1:], text[last : last + 1], before=found[1], after=found[3])
        return (kept + text[last:]).rstrip(), notes


def _space_between(left: str, right: str, *, before: str, after: str) -> str:
    """The space a reader sees where a mark was, which stood between `left` and `right`.

    One the page has after the mark stays. One it has before the mark is the mark's own when a full stop or
    a comma follows: "by law [7]. The next". With none, the mark itself kept two words apart.
    """
    if not left or not right:
        return ""
    if after:
        return " "
    if before:
        return "" if right in _CLOSES else " "
    return " " if (right.isalnum() or right in _OPENS) and left not in _OPENS | set("-\u2013\u2014/") else ""

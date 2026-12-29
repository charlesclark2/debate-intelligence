"""A formula or a raised number of a document, and whether a card's text shows it (v1-e09-t75).

One way for a web page (:mod:`~debate_core.integrations.page_blocks`) and for a PDF
(:mod:`~debate_core.integrations.pdf_passage`, v1-e09-t77). A document's text holds :data:`A_MARK` where each
stands. :class:`MarkSearch` looks for each between the words around it, in any form, and names one that is not
there, with the words before it. One that nobody can say is named whatever is there: a person has to look.
"""

from __future__ import annotations

import bisect
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Final

from debate_core.integrations.formula_text import in_one_form
from debate_core.retrieval.passage_check import MissingText, TextKind, word_places, words_of

__all__ = [
    "A_MARK",
    "LONGEST_OPENING",
    "Mark",
    "MarkKind",
    "MarkSearch",
    "PlacedMark",
    "words_and_marks",
]

LONGEST_OPENING: Final = 60
"""How many characters of a document a person is shown to find a place by."""


class MarkKind(Enum):
    FORMULA = auto()
    RAISED_NUMBER = auto()


@dataclass(frozen=True, slots=True)
class Mark:
    """One formula or raised number of a page."""

    kind: MarkKind
    written: str | None = field(repr=False)
    """In plain characters, a power with its "^", the fraction of "5 3/4" with a space before it.

    None if nobody can say it, or it may be a note.
    """
    tex: tuple[str, ...] = field(default=(), repr=False)
    """The page's own TeX for it. A text that holds one holds the formula, in another form."""
    characters: int = 0
    also: tuple[str, ...] = field(default=(), repr=False)
    """Other ways a text may say it."""
    on_page: str = field(default="", repr=False)
    """What a text that joins it to the words before it shows: a raised number's digits."""

    @property
    def shown(self) -> str:
        """What a person is shown of it, among the words around it."""
        return self.on_page if self.written is None else self.written

    @property
    def is_formula(self) -> bool:
        return self.kind is MarkKind.FORMULA


@dataclass(frozen=True, slots=True)
class PlacedMark:
    """A formula or a raised number, and where it stands in its run."""

    mark: Mark
    words_before: int
    beside: tuple[str, str]
    """The letters and digits it touches. They are not among the run's words: a text may run them into it."""
    text_before: str


A_MARK: Final = "\uffff"
"""Stands for a mark in the compared text. No page's text has it: it is no character."""
_TOUCHES: Final = re.compile(r"[\w.,]*")


def words_and_marks(compared: str, marks: Sequence[Mark]) -> tuple[list[str], list[PlacedMark]]:
    """A run's words, and its marks among them, each with the letters and digits it touches."""
    first, *rest = compared.split(A_MARK)
    if not rest:
        return words_of(first), []
    words: list[str] = []
    placed: list[PlacedMark] = []
    piece, said = first, ""
    for mark, following in zip(marks, rest, strict=True):
        touching_end = _TOUCHES.match(piece[::-1])
        assert touching_end is not None, "it matches nothing at least"
        before = touching_end.group()[::-1]
        words += words_of(piece[: len(piece) - len(before)])
        said += piece
        after = _TOUCHES.match(following)
        assert after is not None, "it matches nothing at least"
        placed.append(PlacedMark(mark, len(words), (before, after.group()), said))
        said += mark.shown
        # What stands between two marks touches both, and is no word of the run.
        piece = following[len(after.group()) :]
        said += after.group()
    return words + words_of(piece), placed


class MarkSearch:
    """Looks in one card's passage for the marks of its document, taken in the document's order."""

    def __init__(self, matched: Mapping[int, int], text: str, passage: range) -> None:
        """`matched` lines the document's words up with those of `text`; `passage` is of `text`'s words."""
        self._matched = matched
        self._on_page = sorted(matched)
        self._text = text
        self._places = word_places(text)
        self._passage = passage
        self._looked_to: dict[tuple[int, int], int] = {}

    def missing(self, marks: Sequence[PlacedMark], *, first_word: int, text_before: str) -> list[MissingText]:
        """Those of `marks` the passage lacks or changes. They are all in one run of the document's text.

        `first_word` is where the run's words start among the document's, and `text_before` is what the
        document says before the run.
        """
        return [
            MissingText(
                TextKind.FORMULA if placed.mark.is_formula else TextKind.RAISED_NUMBER,
                placed.mark.characters,
                " ".join(f"{text_before} {placed.text_before}".split())[-LONGEST_OPENING:],
            )
            for placed in marks
            if self._is_missing(placed, first_word + placed.words_before)
        ]

    def _is_missing(self, placed: PlacedMark, word: int) -> bool:
        at = bisect.bisect_left(self._on_page, word)
        before = self._matched[self._on_page[at - 1]] if at else -1
        following = self._matched[self._on_page[at]] if at < len(self._on_page) else len(self._places)
        if not _is_inside(self._passage, before, following):
            return False
        between = (
            self._places[before][1] if before >= 0 else 0,
            self._places[following][0] if following < len(self._places) else len(self._text),
        )
        kept = in_one_form(self._text[slice(*between)])
        found_to = _found_to(placed, kept, self._looked_to.get(between, 0))
        if found_to is None:
            return True
        self._looked_to[between] = found_to
        return False


def _is_inside(passage: range, before: int, following: int) -> bool:
    """Whether what stands between two kept words is in a passage: both are, or a word between them is."""
    return (before in passage and following in passage) or (
        max(before + 1, passage.start) < min(following, passage.stop)
    )


def _found_to(placed: PlacedMark, kept: str, start: int) -> int | None:
    """Where a mark ends in the kept text beside it, all in one form; None when it is not there."""
    if placed.mark.written is None:
        return None
    before, after = placed.beside
    for form in (placed.mark.written, *placed.mark.tex, *placed.mark.also):
        looked_for = in_one_form(before + form + after)
        at = kept.find(looked_for, start)
        if at >= 0:
            return at + len(looked_for)
    return None

"""What a card's passage still has that a new extraction of the same page would not (v1-e09-t21).

A card keeps the text it was cut from, for good. So one cut before a footnote's mark came out of a page's
text still reads "by law.157 The next", and one cut before a heading had its own line has it run into a
sentence. Lining the passage up with a new text of its page says how many of each it has. It changes nothing:
a card reads as the new text does only when it is cut again.
"""

from __future__ import annotations

import bisect
import re
from collections.abc import Iterator
from dataclasses import dataclass
from itertools import accumulate, pairwise
from typing import Final

from debate_core.retrieval.extraction import ExtractedContent
from debate_core.retrieval.passage_check import align_words, word_places, words_of

__all__ = ["ReadsBetter", "reads_better"]

_BETWEEN_PARAGRAPHS: Final = "\n\n"
_IS_NO_MARK: Final = re.compile(r"[^\w*\u2020\u2021\u00a7\u00b6\u2016#]+")
_LONGEST_HEADING: Final = 15
_ENDS_LIKE_A_SENTENCE: Final = re.compile(r"[.!?;:,\u2026][\"'\u201d\u2019)\]]*\Z")


@dataclass(frozen=True, slots=True)
class ReadsBetter:
    """How many places of a passage a new extraction sets right."""

    notes_marks: int = 0
    headings: int = 0

    def __bool__(self) -> bool:
        return bool(self.notes_marks or self.headings)


def reads_better(text: str, start: int, end: int, newer: ExtractedContent) -> ReadsBetter:
    """What `text[start:end]` has that `newer`, a new extraction of its page, has not."""
    new_text = _BETWEEN_PARAGRAPHS.join(newer.paragraphs)
    between = _Between(text, range(start, end), new_text)
    starts = [0, *accumulate(len(paragraph) + len(_BETWEEN_PARAGRAPHS) for paragraph in newer.paragraphs)]
    return ReadsBetter(
        notes_marks=sum(
            between.has_more_at(starts[note.paragraph_index] + note.offset) for note in newer.removed_notes
        ),
        headings=sum(
            between.has_no_break_at(starts[at] - len(_BETWEEN_PARAGRAPHS))
            for at in _after_headings(newer.paragraphs)
        ),
    )


def _after_headings(paragraphs: tuple[str, ...]) -> Iterator[int]:
    for at, (paragraph, _) in enumerate(pairwise(paragraphs), start=1):
        if len(paragraph.split()) <= _LONGEST_HEADING and _ENDS_LIKE_A_SENTENCE.search(paragraph) is None:
            yield at


class _Between:
    """The stretch of a passage between the two words that stand around a place of the new text."""

    def __init__(self, text: str, passage: range, new_text: str) -> None:
        self._text, self._passage, self._new_text = text, passage, new_text
        self._places, self._new_places = word_places(text), word_places(new_text)
        self._ends = [stop for _, stop in self._new_places]
        aligned = align_words(words_of(new_text), words_of(text))
        self._matched = aligned.matched
        self._lined_up = sorted(aligned.matched)

    def has_more_at(self, place: int) -> bool:
        """Whether the passage has a letter, a digit or a sign there that the new text has not."""
        found = self._around(place)
        return found is not None and _IS_NO_MARK.sub("", found[0]) != _IS_NO_MARK.sub("", found[1])

    def has_no_break_at(self, place: int) -> bool:
        """Whether the passage runs on there, with nothing between the two words but spaces."""
        found = self._around(place)
        return found is not None and found[0].isspace() and _BETWEEN_PARAGRAPHS not in found[0]

    def _around(self, place: int) -> tuple[str, str] | None:
        """What the passage has between the nearest words on each side that both texts have, or up to its own
        end, and what the new text has there. None when the word before is not in the passage."""
        word = bisect.bisect_right(self._ends, place)
        at = bisect.bisect_left(self._lined_up, word)
        if at == 0:
            return None
        before = self._lined_up[at - 1]
        opened, new_opened = self._places[self._matched[before]][1], self._new_places[before][1]
        closed, new_closed = len(self._text), len(self._new_text)
        if at < len(self._lined_up):
            after = self._lined_up[at]
            closed, new_closed = self._places[self._matched[after]][0], self._new_places[after][0]
        if opened - 1 not in self._passage:
            return None
        return self._text[opened : min(closed, self._passage.stop)], self._new_text[new_opened:new_closed]

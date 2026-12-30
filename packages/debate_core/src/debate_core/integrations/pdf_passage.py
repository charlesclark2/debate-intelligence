"""The raised numbers and stacked fractions of a stored PDF that a card lacks or changes (v1-e09-t77).

Nothing else of a PDF is compared with a card: a PDF does not say which of its lines are the article's, so the
card goes on saying that it could not be. These two can be found and pointed at, in the stored file itself, so
a card cut under the older rules is told of them too. :mod:`~debate_core.integrations.marks` does the looking.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Final

from debate_core.integrations.marks import A_MARK, LONGEST_OPENING, MarkSearch, words_and_marks
from debate_core.integrations.pdf_extractor import MarkedPage, read_marked_pages
from debate_core.retrieval.extraction import ExtractionError
from debate_core.retrieval.passage_check import MissingText, align_words, words_of

__all__ = ["marks_a_card_lacks"]

_LEAST_LINED_UP: Final = 0.5
"""The share of a passage's words the PDF must show, in order, before a place in it can be told. A line's end
breaks a word in the PDF that the card has whole, so it is less than a web page's."""
_WORDS_BESIDE: Final = 4
_LONG_RUN: Final = re.compile(r"[^\W\d_]{20,}")


def marks_a_card_lacks(raw: bytes, *, text: str, start: int, end: int) -> tuple[MissingText, ...]:
    """In the PDF's order; none when it cannot be read, or its text cannot be lined up with the card's."""
    try:
        pages = read_marked_pages(raw, spaced=not _runs_together(text))
    except ExtractionError:
        return ()
    if not any(page.marks for page in pages):
        return ()
    read = [words_and_marks(_with_marks(page), [one.mark for one in page.marks]) for page in pages]
    aligned = align_words([word for words, _ in read for word in words], words_of(text))
    before = len(words_of(text[:start]))
    passage = range(before, before + len(words_of(text[start:end])))
    lined_up = sum(at in passage for at in aligned.matched.values())
    if lined_up < _LEAST_LINED_UP * len(passage) or any(
        kept.start < passage.stop and passage.start < kept.stop for _, kept in aligned.not_compared
    ):
        return ()
    search = MarkSearch(aligned.matched, text, passage)
    missing: list[MissingText] = []
    first_word, text_before = 0, ""
    for page, (words, marks) in zip(pages, read, strict=True):
        held = [
            placed
            for one, placed in zip(page.marks, marks, strict=True)
            if not any(one.start in line for line in page.left_out)
            or _is_held(aligned.matched, first_word + placed.words_before)
        ]
        missing += search.missing(held, first_word=first_word, text_before=text_before)
        first_word += len(words)
        text_before = f"{text_before} {page.text}"[-LONGEST_OPENING:]
    return tuple(missing)


def _runs_together(text: str) -> bool:
    """Whether most of an article's text has lost its spaces, as one cut before `pdf-layout-5` may have."""
    return 2 * sum(len(piece) for piece in text.split() if _LONG_RUN.search(piece)) > len(text)


def _is_held(matched: Mapping[int, int], word: int) -> bool:
    """Whether the card's text has the words around a mark that stands in a footnote or a running line."""
    beside = range(word - _WORDS_BESIDE, word + _WORDS_BESIDE)
    return sum(at in matched for at in beside) > _WORDS_BESIDE


def _with_marks(page: MarkedPage) -> str:
    """The page's text with a mark in place of each raised number, and before the top of each fraction."""
    pieces: list[str] = []
    at = 0
    for one in page.marks:
        pieces += [page.text[at : one.start], A_MARK]
        at = one.start if one.mark.is_formula else one.stop
    return "".join((*pieces, page.text[at:]))

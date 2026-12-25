"""Whether a card's passage holds everything its page says between its first and last words (v1-e09-t44).

The coach's rule is that nothing between a card's first and last words may be left out. The verifier
holds a card to its snapshot, so text the extractor never put in the snapshot is invisible to it. The
check compares the page's own readable text with the snapshot instead. This module holds what it finds
and the one step that needs no page: lining two texts up word by word. Reading a page is an adapter's
(`debate_core.integrations.page_blocks`).

A finding is a warning. It changes no card, no status and no file.
"""

from __future__ import annotations

import bisect
import difflib
import re
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Final

__all__ = [
    "MissingCount",
    "MissingText",
    "PassageCheck",
    "PassageCounts",
    "TextKind",
    "Uncheckable",
    "align_words",
    "words_of",
]


class TextKind(StrEnum):
    """What a missing stretch is on its page. Values are stable: a cut job's record holds them."""

    BOX = "BOX"
    QUOTATION = "QUOTATION"
    TABLE = "TABLE"
    HEADING = "HEADING"
    POST = "POST"
    LIST = "LIST"
    PARAGRAPH = "PARAGRAPH"
    WORDS = "WORDS"
    """Words missing from the middle of a paragraph the snapshot has."""
    UNCLEAR = "UNCLEAR"
    """Text that may be the article or may be furniture, which a person decides."""

    @property
    def in_words(self) -> str:
        """What a person is told."""
        return _KINDS_IN_WORDS[self]


_KINDS_IN_WORDS: Final = {
    TextKind.BOX: "boxed text",
    TextKind.QUOTATION: "a set-off quotation",
    TextKind.TABLE: "a table",
    TextKind.HEADING: "a heading",
    TextKind.POST: "a social media post",
    TextKind.LIST: "part of a list",
    TextKind.PARAGRAPH: "a paragraph",
    TextKind.WORDS: "words from inside a paragraph",
    TextKind.UNCLEAR: "text that may not be the article's",
}


class Uncheckable(StrEnum):
    """Why a passage could not be compared with its page. Values are stable, as above."""

    NOT_A_WEB_PAGE = "NOT_A_WEB_PAGE"
    """A PDF, or text a user pasted: there is no markup to read."""
    PAGE_MISSING = "PAGE_MISSING"
    PAGE_UNREADABLE = "PAGE_UNREADABLE"
    PAGE_DOES_NOT_MATCH = "PAGE_DOES_NOT_MATCH"

    @property
    def in_words(self) -> str:
        """What a person is told."""
        return _REASONS_IN_WORDS[self]


_REASONS_IN_WORDS: Final = {
    Uncheckable.NOT_A_WEB_PAGE: "it was cut from a PDF or from pasted text, not from a web page",
    Uncheckable.PAGE_MISSING: "the stored copy of its page is missing or damaged",
    Uncheckable.PAGE_UNREADABLE: "the stored copy of its page could not be read",
    Uncheckable.PAGE_DOES_NOT_MATCH: "the stored copy of its page does not line up with its text",
}


@dataclass(frozen=True, slots=True)
class MissingText:
    """One stretch of the page the passage goes past. `opening` is page text: shown, never recorded."""

    kind: TextKind
    characters: int
    opening: str = field(repr=False)


@dataclass(frozen=True, slots=True)
class PassageCheck:
    """What the page has between the passage's first and last words that the snapshot lacks."""

    missing: tuple[MissingText, ...] = ()
    uncheckable: Uncheckable | None = None

    def counted(self) -> PassageCounts:
        """The finding with no word of the page in it, as a record keeps it."""
        pieces = Counter(stretch.kind for stretch in self.missing)
        characters = Counter[TextKind]()
        for stretch in self.missing:
            characters[stretch.kind] += stretch.characters
        return PassageCounts(
            missing=tuple(
                MissingCount(kind, pieces[kind], characters[kind]) for kind in TextKind if pieces[kind]
            ),
            uncheckable=self.uncheckable,
        )


@dataclass(frozen=True, slots=True)
class MissingCount:
    """How much of one kind of text a passage goes past."""

    kind: TextKind
    pieces: int
    characters: int


@dataclass(frozen=True, slots=True)
class PassageCounts:
    """A :class:`PassageCheck` as a record keeps it: kinds and counts, never the page's words."""

    missing: tuple[MissingCount, ...] = ()
    """One entry a kind, in :class:`TextKind`'s order."""
    uncheckable: Uncheckable | None = None

    @property
    def characters(self) -> int:
        return sum(count.characters for count in self.missing)


_WORD: Final = re.compile(r"[^\W_]+")
_SOFT_HYPHEN: Final = "\u00ad"
_ANCHOR_WORDS: Final = 6
"""How many words in a row make an anchor: enough that two texts of one article share it on purpose."""
_MOST_REPEATS: Final = 6
"""An anchor the page repeats more often than this says nothing about where it belongs."""
_LARGEST_GAP: Final = 6_000_000
"""Word pairs compared between two anchors; a larger gap stays unmatched, so it is reported missing."""


def words_of(text: str) -> list[str]:
    """The words two copies of a text are compared by: letters and digits, whatever their case.

    A soft hyphen only says where a word may be broken, so it does not break one here.
    """
    return [match.group().casefold() for match in _WORD.finditer(text.replace(_SOFT_HYPHEN, ""))]


def align_words(page: Sequence[str], kept: Sequence[str]) -> dict[int, int]:
    """Each word of `page` that is a word of `kept`, both in order: page position to kept position.

    Runs of six words that `kept` holds once anchor the two texts, the longest rising chain of anchors
    wins, and the words between two anchors are matched by difflib. Order is never broken, so a page
    that shows a sentence twice matches it once.
    """
    chain = _rising_chain(_anchors(page, kept))
    matched: dict[int, int] = {}
    last = -1
    for page_start, kept_start in chain:
        for step in range(_ANCHOR_WORDS):
            if kept_start + step > last and page_start + step not in matched:
                matched[page_start + step] = last = kept_start + step
    edges = [(-1, -1), *sorted(matched.items()), (len(page), len(kept))]
    for (page_before, kept_before), (page_after, kept_after) in zip(edges, edges[1:], strict=False):
        _match_between(
            page, kept, range(page_before + 1, page_after), range(kept_before + 1, kept_after), matched
        )
    return matched


def _anchors(page: Sequence[str], kept: Sequence[str]) -> list[tuple[int, int]]:
    once: dict[tuple[str, ...], int] = {}
    for start in range(len(kept) - _ANCHOR_WORDS + 1):
        run = tuple(kept[start : start + _ANCHOR_WORDS])
        once[run] = -1 if run in once else start
    on_page: dict[tuple[str, ...], list[int]] = {}
    for start in range(len(page) - _ANCHOR_WORDS + 1):
        run = tuple(page[start : start + _ANCHOR_WORDS])
        if once.get(run, -1) >= 0:
            on_page.setdefault(run, []).append(start)
    return sorted(
        (
            (start, once[run])
            for run, starts in on_page.items()
            if len(starts) <= _MOST_REPEATS
            for start in starts
        ),
        key=lambda pair: (pair[0], -pair[1]),
    )


def _rising_chain(pairs: Sequence[tuple[int, int]]) -> list[tuple[int, int]]:
    """The longest chain of pairs rising in both positions: patience sorting on the second."""
    ends: list[int] = []
    at: list[int] = []
    before: list[int | None] = []
    for index, (_, kept_start) in enumerate(pairs):
        place = bisect.bisect_left(ends, kept_start)
        if place == len(ends):
            ends.append(kept_start)
            at.append(index)
        else:
            ends[place], at[place] = kept_start, index
        before.append(at[place - 1] if place else None)
    chain: list[tuple[int, int]] = []
    index = at[-1] if at else None
    while index is not None:
        chain.append(pairs[index])
        index = before[index]
    return chain[::-1]


def _match_between(
    page: Sequence[str], kept: Sequence[str], in_page: range, in_kept: range, matched: dict[int, int]
) -> None:
    if not in_page or not in_kept or len(in_page) * len(in_kept) > _LARGEST_GAP:
        return
    ours = [page[index] for index in in_page]
    theirs = [kept[index] for index in in_kept]
    small = min(len(ours), len(theirs)) <= _ANCHOR_WORDS
    for block in difflib.SequenceMatcher(None, ours, theirs, autojunk=False).get_matching_blocks():
        at_an_edge = block.a == 0 or block.a + block.size == len(ours)
        # One or two common words inside a long gap match by chance; against an anchor they do not.
        if block.size >= 3 or block.size == len(theirs) or small or at_an_edge:
            for step in range(block.size):
                matched[in_page[block.a + step]] = in_kept[block.b + step]

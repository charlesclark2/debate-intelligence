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
import itertools
import re
from collections import Counter
from collections.abc import Iterator, Sequence
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Final

__all__ = [
    "MAY_BE_ONLY_AN_ABSTRACT",
    "Alignment",
    "MissingCount",
    "MissingText",
    "PassageCheck",
    "PassageCounts",
    "TextKind",
    "Uncheckable",
    "align_words",
    "word_places",
    "words_of",
]


MAY_BE_ONLY_AN_ABSTRACT: Final = (
    "This card was cut from a short text on the article's page, which may be only its abstract. The whole "
    "article is in a PDF."
)
"""Said beside such a card, in `cut` and on the student's page. The coach approved the words."""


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
    FORMULA = "FORMULA"
    """A formula the card lacks, has changed, or has only as code (v1-e09-t75)."""
    RAISED_NUMBER = "RAISED_NUMBER"
    """A power the card lacks or has joined to the number before it, or a raised number that may be one."""

    @property
    def in_words(self) -> str:
        """What a person is told."""
        return _KINDS_IN_WORDS[self]

    @property
    def is_a_sign(self) -> bool:
        """Whether it stands for a formula or a raised number, which is named by the words before it."""
        return self in {TextKind.FORMULA, TextKind.RAISED_NUMBER}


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
    TextKind.FORMULA: "a formula",
    TextKind.RAISED_NUMBER: "a raised number",
}


class Uncheckable(StrEnum):
    """Why a passage could not be compared with its page. Values are stable, as above."""

    NOT_A_WEB_PAGE = "NOT_A_WEB_PAGE"
    """A PDF, or text a user pasted: there is no markup to read. A PDF's raised numbers and stacked fractions
    are found all the same, and are the only things missing beside this (v1-e09-t77)."""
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
    """One stretch of the page the passage goes past, or a formula it lacks or changes.

    `opening` is page text, shown and never recorded: the stretch's first words, or, for a formula or a raised
    number (:attr:`TextKind.is_a_sign`), the last words before it.
    """

    kind: TextKind
    characters: int
    opening: str = field(repr=False)


@dataclass(frozen=True, slots=True)
class PassageCheck:
    """What the page has between the passage's first and last words that the snapshot lacks."""

    missing: tuple[MissingText, ...] = ()
    uncheckable: Uncheckable | None = None
    may_be_only_an_abstract: bool = False
    """Whether the whole article is in a PDF its page shows or declares, and the text kept from the page is
    an abstract or as short as one (v1-e09-t70). Told of a page that cannot be compared, too."""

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
            may_be_only_an_abstract=self.may_be_only_an_abstract,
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
    may_be_only_an_abstract: bool = False

    @property
    def characters(self) -> int:
        return sum(count.characters for count in self.missing)


_WORD: Final = re.compile(r"[^\W_]+")
_SOFT_HYPHEN: Final = "\u00ad"
_ANCHOR_WORDS: Final = 6
"""How many words in a row make an anchor: enough that two texts of one article share it on purpose."""
_MOST_REPEATS: Final = 6
"""An anchor the page repeats more often than this says nothing about where it belongs."""
_LOOKS_AT_LEAST: Final = 8
"""How many looks a gap is reckoned to need, before one is taken."""
_MOST_WORK: Final = 8_000_000
"""Pairs of equal words one alignment may look at, all its gaps together: under a second's work. An
article uses a few thousand; only words that repeat for pages use it up."""


def words_of(text: str) -> list[str]:
    """The words two copies of a text are compared by: letters and digits, whatever their case.

    A soft hyphen only says where a word may be broken, so it does not break one here.
    """
    return [match.group().casefold() for match in _WORD.finditer(text.replace(_SOFT_HYPHEN, ""))]


_WORD_IN_PLACE: Final = re.compile(rf"[^\W_]+(?:{_SOFT_HYPHEN}+[^\W_]+)*")


def word_places(text: str) -> list[tuple[int, int]]:
    """Where each of :func:`words_of`'s words stands in `text`."""
    return [match.span() for match in _WORD_IN_PLACE.finditer(text)]


@dataclass(frozen=True, slots=True)
class Alignment:
    """Two texts of one article lined up, word by word."""

    matched: dict[int, int]
    """Each word of the page that is a word of the kept text, both in order: position to position."""
    not_compared: tuple[tuple[range, range], ...] = ()
    """Stretches of the page, each with the kept stretch it stands against, that took too long to compare.
    A word unmatched in one of them says nothing: the kept text may hold it."""


def align_words(page: Sequence[str], kept: Sequence[str]) -> Alignment:
    """Line `page` up with `kept`.

    Runs of six words that `kept` holds once anchor the two texts, the longest rising chain of anchors
    wins, and the words between two anchors are matched by difflib. Order is never broken, so a page
    that shows a sentence twice matches it once. The work is bounded: the gaps that cost least go first,
    and what is left when `_MOST_WORK` is used up is reported as not compared.
    """
    chain = _rising_chain(_anchors(page, kept))
    matched: dict[int, int] = {}
    last = -1
    for page_start, kept_start in chain:
        for step in range(_ANCHOR_WORDS):
            if kept_start + step > last and page_start + step not in matched:
                matched[page_start + step] = last = kept_start + step
    edges = [(-1, -1), *sorted(matched.items()), (len(page), len(kept))]
    gaps = [
        _Gap(page, kept, in_page, in_kept)
        for (page_before, kept_before), (page_after, kept_after) in zip(edges, edges[1:], strict=False)
        if (in_page := range(page_before + 1, page_after)) and (in_kept := range(kept_before + 1, kept_after))
    ]
    work_left = _MOST_WORK
    not_compared: list[tuple[range, range]] = []
    for gap in sorted(gaps, key=lambda gap: gap.work):
        work_left -= gap.match(matched, not_compared, work_left)
    return Alignment(matched, tuple(not_compared))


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


class _Gap:
    """The words between two anchors, on the page and in the kept text."""

    def __init__(self, page: Sequence[str], kept: Sequence[str], in_page: range, in_kept: range) -> None:
        self._in_page = in_page
        self._in_kept = in_kept
        self._ours = page[in_page.start : in_page.stop]
        self._theirs = kept[in_kept.start : in_kept.stop]
        held = Counter(self._theirs)
        self._pairs = [0, *itertools.accumulate(held[word] for word in self._ours)]
        """How many pairs of equal words the page's first n words make."""

    @property
    def work(self) -> int:
        """What one look over the whole gap costs: its words, and its pairs of equal ones."""
        return self._cost(0, len(self._ours))

    def _cost(self, start: int, stop: int) -> int:
        return stop - start + self._pairs[stop] - self._pairs[start]

    def match(self, matched: dict[int, int], not_compared: list[tuple[range, range]], work_left: int) -> int:
        """Match what `work_left` allows, report the rest as not compared, and return the work done."""
        start, stop, kept_start, kept_stop = 0, len(self._ours), 0, len(self._theirs)
        if self.work * _LOOKS_AT_LEAST > work_left:
            # Too much to search. What both open and end with needs no search: often it is everything.
            while start < stop and kept_start < kept_stop and self._ours[start] == self._theirs[kept_start]:
                self._pair(matched, start, kept_start, 1)
                start, kept_start = start + 1, kept_start + 1
            while (
                start < stop
                and kept_start < kept_stop
                and self._ours[stop - 1] == self._theirs[kept_stop - 1]
            ):
                stop, kept_stop = stop - 1, kept_stop - 1
                self._pair(matched, stop, kept_stop, 1)
        matcher = difflib.SequenceMatcher(None, self._ours, self._theirs, autojunk=False)
        blocks: list[tuple[int, int, int]] = []
        stretches = [(start, stop, kept_start, kept_stop)]
        done = 0
        while stretches:
            start, stop, kept_start, kept_stop = stretches.pop()
            if start == stop or kept_start == kept_stop or self._pairs[start] == self._pairs[stop]:
                continue  # nothing left to match in it
            cost = self._cost(start, stop)
            if done + cost > work_left:
                not_compared.append((self._in_page[start:stop], self._in_kept[kept_start:kept_stop]))
                continue
            done += cost
            at, kept_at, size = matcher.find_longest_match(start, stop, kept_start, kept_stop)
            if size:
                blocks.append((at, kept_at, size))
                stretches.append((start, at, kept_start, kept_at))
                stretches.append((at + size, stop, kept_at + size, kept_stop))
        small = min(len(self._ours), len(self._theirs)) <= _ANCHOR_WORDS
        for at, kept_at, size in _joined(sorted(blocks)):
            at_an_edge = at == 0 or at + size == len(self._ours)
            # One or two common words inside a long gap match by chance; against an anchor they do not.
            if size >= 3 or size == len(self._theirs) or small or at_an_edge:
                self._pair(matched, at, kept_at, size)
        return done

    def _pair(self, matched: dict[int, int], at: int, kept_at: int, size: int) -> None:
        for step in range(size):
            matched[self._in_page[at + step]] = self._in_kept[kept_at + step]


def _joined(blocks: Sequence[tuple[int, int, int]]) -> Iterator[tuple[int, int, int]]:
    """Blocks that touch in both texts as one."""
    at, kept_at, size = 0, 0, 0
    for next_at, next_kept, next_size in blocks:
        if (at + size, kept_at + size) == (next_at, next_kept):
            size += next_size
            continue
        if size:
            yield at, kept_at, size
        at, kept_at, size = next_at, next_kept, next_size
    if size:
        yield at, kept_at, size

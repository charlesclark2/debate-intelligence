"""Which lines at a page's foot are footnotes, and which only may be (v1-e09-t53).

A footnote is not the article (the coach's ruling, 2026-12-25), and nothing the author wrote in the body may
be lost with one. So a line comes out only when its own page shows what it is, by signs any publisher's page
has: it stands below the body's last line, its type is smaller, and it opens with a number or a symbol that
the body holds as a raised mark. The rules, for a run of small lines at the foot of a column:

* **notes** start at the first line that opens with a mark the page's prose raises, and run to the foot. The
  marks count up, each stands above the notes, and no larger line stands below them;
* **notes set as large as the body** need a raised number at their start as well;
* **notes whose marks were lost,** as a scan loses them, are known by the document's count: each opens with
  the number after the last note's, on one page after another, and no marked note further on has that number;
* **a note that goes on from the page before** is the small lines above the first note, or the whole run, when
  the note before stopped inside a sentence, and they are set where notes are set;
* **a caption** opens with its label and number ("Figure 3.").

A paper with endnotes raises numbers too, and a list of its author's own at a page's foot may answer them. So
no numbered line is a footnote, and no raised number comes out, when **the numbered notes stand elsewhere**:

* at least half of the pages that raise a number have no note of that number at their own foot; or
* fewer than two pages have notes that start with a number the page itself raises, and a list on a later page
  opens with the same numbers. Footnotes are on page after page; an author's list answers a page by chance.

Notes also end at a clear gap: small text far below them that opens no note is something else.

Every other small line there stays, and is named as one that may be a footnote. A block quotation is often set
in the notes' own size, and a table has notes of its own, so size and place are never enough alone.
"""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from enum import Enum, auto
from itertools import pairwise
from typing import Final, Protocol

__all__ = ["FoundNotes", "NoteKind", "RaisedPiece", "find_footnotes"]

_SMALLER: Final = 0.955
"""The most a note's type may be of the body's. Papers set 10.5 under 11, and 10 under 11 and 12."""
_ONE_SIZE: Final = 0.35
_ONE_EDGE: Final = 0.75
"""How far apart, in type sizes, two lines may start and still be set at one edge."""
_WIDEST_STEP: Final = 1.6
"""How far under a note's line its next one is at most, in the notes' own line steps."""
_A_GAP: Final = 3.5
"""How far under a note's line, in its type sizes, a line is no part of it: about three lines."""
_PROSE_WORDS: Final = 4
_FEWEST_PAGES_WITH_NOTES: Final = 2
_FEWEST_PAGES_COUNTED: Final = 3

_SYMBOLS: Final = "*\u2020\u2021\u00a7\u00b6"
_NUMBERS: Final = re.compile(r"[1-9]\d{0,3}")
_ROMAN: Final = re.compile(r"(?=[ivxl])(?:x[lc]|l?x{0,3})(?:i[xv]|v?i{0,3})")
_SYMBOL_MARK: Final = re.compile(rf"[{re.escape(_SYMBOLS)}]{{1,3}}")
_A_LIST: Final = re.compile(r"\d{1,4}(?:\s?[,;\u2013-]\s?\d{1,4})*,?")
_OPENING: Final = re.compile(
    rf"([1-9]\d{{0,3}}|[{re.escape(_SYMBOLS)}]{{1,3}})(?!\d|,\d|\.\d)[.)]?\s*(?=[^\s.,;:)\]])"
)
_LISTED: Final = re.compile(r"[\[(]?([1-9]\d{0,3})[\])]?\.?(?=\s|$)")
"""How else a list at a document's end may number its lines: "[1] Survey", or "1" on a line of its own."""
_CAPTION: Final = re.compile(
    r"(?:fig(?:ure|\.)?|table|chart|map|box|exhibit|graph|plate|photo|image|illustration)\s*"
    r"(?:\d+|[A-Z]|[IVX]+)(?:[.-]\d+)?\s*(?:[.:\u2013\u2014|]\s*\S|$)",
    re.IGNORECASE,
)
_WORD: Final = re.compile(r"[^\W\d_]{2,}")
_SYMBOL_AFTER_A_WORD: Final = re.compile(rf"(?<=[^\W\d_])[{re.escape(_SYMBOLS)}]{{1,3}}(?=[\s,;]|$)")
"""An author's name and its symbol: fonts draw a "*" high already, so nothing need raise it."""
_PUNCTUATION: Final = re.compile(r"[.,;:](?!\d)")
_LEADERS: Final = re.compile(r"(?:\.\s?){5}")
"""The dots a table of contents runs to its page number."""
_ENDS: Final = frozenset(".!?")
_CLOSERS: Final = "\"')]\u201d\u2019"


class NoteKind(Enum):
    FOOTNOTE = auto()
    CAPTION = auto()


@dataclass(frozen=True, slots=True)
class RaisedPiece:
    """Some text of a line that is raised above it."""

    start: int
    stop: int
    """Where it stands in the line's text."""
    text: str
    may_be_a_note: bool = True
    """False for a power, and for what a power may stand after: such a number is never taken out."""


class NotedLine(Protocol):
    """A line of a page, as :mod:`~debate_core.retrieval.pdf_layout` has it."""

    @property
    def text(self) -> str: ...
    @property
    def x(self) -> float: ...
    @property
    def y(self) -> float: ...
    @property
    def main_size(self) -> float:
        """The size most of it is set in."""
        ...

    @property
    def raised(self) -> tuple[RaisedPiece, ...]: ...


@dataclass(frozen=True, slots=True)
class FoundNotes:
    """What one page's lines are, each by its place in the page's sequence."""

    left_out: dict[int, NoteKind]
    unclear: frozenset[int]
    """Lines that stay and may be a footnote."""
    marks: dict[int, tuple[RaisedPiece, ...]]
    """The raised marks of the notes left out, by the line of the body each is in."""


@dataclass(slots=True)
class _Foot:
    """The small lines at the foot of one column: places from `start` up to `stop`."""

    page: int
    start: int
    stop: int
    notes_from: int | None = None
    """The place its first known note opens at."""
    notes_to: int = 0
    """The place after its last known note."""
    last_number: int | None = None


def find_footnotes[Line: NotedLine](pages: Sequence[Sequence[Line]]) -> list[FoundNotes]:
    """What stands at the foot of each page. `pages` holds no running line."""
    return _Reading(pages).found()


class _Reading:
    def __init__(self, pages: Sequence[Sequence[NotedLine]]) -> None:
        self._pages = pages
        self._marks = [_raised_marks(lines) for lines in pages]
        self._numbers_stand_elsewhere = False
        self._disputed: dict[int, list[int]] = {}
        self._body = self._body_size()
        for lines, marks in zip(pages, self._marks, strict=True):
            for number in [mark for mark in marks if mark.isdigit()]:
                marks[number] = [at for at in marks[number] if not self._is_small(lines[at])]
                if not marks[number]:
                    del marks[number]
            _add_symbols(lines, marks)

    def found(self) -> list[FoundNotes]:
        feet = self._find_all_marked()
        if self._do_numbers_stand_elsewhere(feet):
            self._numbers_stand_elsewhere = True
            self._disputed = {page: self._as_large_as_the_body(page) for page in range(len(self._pages))}
            for marks in self._marks:
                for number in [mark for mark in marks if mark.isdigit()]:
                    del marks[number]
            feet = self._find_all_marked()
        else:
            self._add_feet_under_small_text(feet)
            self._find_counted_notes([foot for page_feet in feet for foot in page_feet])
        return [self._on_page(page, feet) for page in range(len(self._pages))]

    def _body_size(self) -> float:
        """The size of the lines that hold the notes' marks, or, with none, of most of the text."""
        of_marks: Counter[float] = Counter()
        of_text: Counter[float] = Counter()
        for lines, marks in zip(self._pages, self._marks, strict=True):
            for line in lines:
                of_text[line.main_size] += len(line.text)
            for places in marks.values():
                of_marks.update(lines[at].main_size for at in places)
        sizes = of_marks or of_text
        return max(sizes, key=lambda size: (sizes[size], size), default=0.0)

    def _is_small(self, line: NotedLine) -> bool:
        return line.main_size <= _SMALLER * self._body

    def _feet(self, page: int) -> Iterator[_Foot]:
        """The runs of small lines that end a column with a line of the body above them."""
        lines = self._pages[page]
        for start, stop in _columns(lines):
            at = stop
            while at > start and self._is_small(lines[at - 1]):
                at -= 1
            if start < at < stop and self._is_lowest(page, at, stop):
                yield _Foot(page, at, stop)

    def _add_feet_under_small_text(self, feet: list[list[_Foot]]) -> None:
        """The feet of columns that hold small text alone, where the notes are smaller than that again.

        A table that fills a page has notes of its own at its foot, so only the document's count can say that
        such lines are footnotes: see :meth:`_find_counted_notes`.
        """
        size = self._notes_size([foot for page_feet in feet for foot in page_feet])
        if size is None:
            return
        for page, lines in enumerate(self._pages):
            for start, stop in _columns(lines):
                if not all(self._is_small(line) for line in lines[start:stop]):
                    continue
                at = stop
                while at > start and lines[at - 1].main_size <= size + _ONE_SIZE:
                    at -= 1
                if start < at < stop and self._is_lowest(page, at, stop):
                    feet[page].append(_Foot(page, at, stop))
            feet[page].sort(key=lambda foot: foot.start)

    def _notes_size(self, feet: Sequence[_Foot]) -> float | None:
        """The size of the notes the pages mark, or None when they mark none."""
        sizes: Counter[float] = Counter()
        for foot in feet:
            if foot.notes_from is not None:
                sizes.update(line.main_size for line in self._notes_of(foot))
        return max(sizes, key=lambda size: (sizes[size], size), default=None)

    def _notes_of(self, foot: _Foot) -> Sequence[NotedLine]:
        """The lines of its known notes."""
        return [] if foot.notes_from is None else self._pages[foot.page][foot.notes_from : foot.notes_to]

    def _set_notes(self, foot: _Foot, first: int) -> None:
        """The foot's notes open at `first`, and run to its end or to what is no part of them."""
        lines = self._pages[foot.page]
        foot.notes_from = first
        foot.notes_to = next(
            (at for at in range(first + 1, foot.stop) if self._ends_the_notes(lines, first, at)), foot.stop
        )
        foot.last_number = _last_number(self._notes_of(foot))

    def _ends_the_notes(self, lines: Sequence[NotedLine], first: int, at: int) -> bool:
        """Whether the line at `at` is far under the notes, or numbered when no numbered note stands there."""
        mark = _opening(lines[at])
        if mark is None:
            return _is_far_under(lines[at], lines[at - 1])
        return self._numbers_stand_elsewhere and mark.isdigit() and _at_one_edge(lines[at], lines[first])

    def _is_lowest(self, page: int, start: int, stop: int) -> bool:
        """Whether no line as large as the body stands below, wherever the page draws it."""
        lines = self._pages[page]
        top, edge = lines[start].y, min(line.x for line in lines[start:stop])
        widest = max(_width(line) for line in lines[start:stop])
        return not any(
            line.y < top and not self._is_small(line) and edge - self._body <= line.x < edge + widest
            for at, line in enumerate(lines)
            if not start <= at < stop
        )

    # ----------------------------------------------------------------------------------------
    # Notes the page marks
    # ----------------------------------------------------------------------------------------

    def _find_all_marked(self) -> list[list[_Foot]]:
        """The feet of each page, with the notes the pages mark."""
        feet = [list(self._feet(page)) for page in range(len(self._pages))]
        last: int | None = None
        for foot in [foot for page_feet in feet for foot in page_feet]:
            self._find_marked_notes(foot, last)
            last = foot.last_number or last
        return feet

    def _find_marked_notes(self, foot: _Foot, last: int | None) -> None:
        """Where the foot's first note opens. `last` is the number of the last note before this foot."""
        lines, marks = self._pages[foot.page], self._marks[foot.page]
        openings = [
            (at, mark)
            for at in range(foot.start, foot.stop)
            if (mark := _opening(lines[at])) is not None
            and any(place < foot.start or place >= foot.stop for place in marks.get(mark, ()))
        ]
        if not openings:
            return
        numbered = [(at, int(mark)) for at, mark in openings if mark.isdigit()]
        first = openings[0][0]
        if numbered:
            first = self._first_of_the_numbered(foot, numbered)
            symbols = [at for at, mark in openings if not mark.isdigit() and at < first]
            first = min([first, *symbols])
        self._set_notes(foot, self._from_the_first_of_the_count(foot, first, last))

    def _first_of_the_numbered(self, foot: _Foot, numbered: Sequence[tuple[int, int]]) -> int:
        """The line that opens the lowest number.

        A list has numbers of its own. One in the body stands above the notes, so the last line is taken; one
        inside a note is set in from it, so a line at the next note's edge is taken before any other.
        """
        lines = self._pages[foot.page]
        least = min(number for _, number in numbered)
        lowest = [at for at, number in numbered if number == least]
        after = [at for at, number in numbered if number == least + 1 and at > lowest[0]]
        at_its_edge = [
            at for at in lowest if after and at < after[-1] and _at_one_edge(lines[at], lines[after[-1]])
        ]
        return max(at_its_edge or lowest)

    def _from_the_first_of_the_count(self, foot: _Foot, first: int, last: int | None) -> int:
        """`first`, or a line above it that opens a note since the `last` one, whose mark was not found."""
        lines = self._pages[foot.page]
        number = _opening(lines[first])
        while number is not None and number.isdigit() and int(number) > (last or 0) + 1:
            before = str(int(number) - 1)
            above = [
                at
                for at in range(foot.start, first)
                if _opening(lines[at]) == before and _at_one_edge(lines[at], lines[first])
            ]
            if not above:
                break
            first, number = above[-1], before
        return first

    # ----------------------------------------------------------------------------------------
    # Whether the numbered notes stand at the pages' feet
    # ----------------------------------------------------------------------------------------

    def _do_numbers_stand_elsewhere(self, feet: Sequence[Sequence[_Foot]]) -> bool:
        """Whether the document's numbered notes are not at its pages' feet: see the top of this module."""
        raising = pages_with_notes = 0
        answered: dict[int, int] = {}
        for page, marks in enumerate(self._marks):
            raised = {int(mark) for mark in marks if mark.isdigit()}
            if not raised:
                continue
            raising += 1
            opened = self._numbers_opened(page, feet[page])
            if own := raised.intersection(opened):
                answered[page] = min(own)
                pages_with_notes += opened[0] in raised
        if 2 * len(answered) <= raising:
            return raising > 0
        return pages_with_notes < _FEWEST_PAGES_WITH_NOTES and self._lists_after(
            min(answered), min(answered.values()), feet
        )

    def _numbers_opened(self, page: int, feet: Sequence[_Foot]) -> list[int]:
        """The numbers that open the notes at a page's foot, from the first of the list they are in."""
        lines = self._pages[page]
        opened: list[int] = []
        for foot in feet:
            if foot.notes_from is None:
                continue
            numbered = [at for at in range(foot.notes_from, foot.notes_to) if _number(lines[at]) is not None]
            for at in range(numbered[0] - 1, foot.start - 1, -1) if numbered else ():
                if _number(lines[at]) == (_number(lines[numbered[0]]) or 0) - 1 and _at_one_edge(
                    lines[at], lines[numbered[0]]
                ):
                    numbered.insert(0, at)
            opened += [number for at in numbered if (number := _number(lines[at])) is not None]
        large = self._as_large_as_the_body(page)
        return opened or [number for at in large if (number := _number(lines[at])) is not None]

    def _lists_after(self, page: int, number: int, feet: Sequence[Sequence[_Foot]]) -> bool:
        """Whether a list that counts from 1 to `number` stands after `page`, and not in a known note."""
        reached = 0
        for later in range(page + 1, len(self._pages)):
            notes = {at for foot in feet[later] for at in range(foot.notes_from or 0, foot.notes_to)}
            for at, line in enumerate(self._pages[later]):
                if at not in notes and str(reached + 1) in (_opening(line), _listed(line)):
                    reached += 1
                    if reached == number:
                        return True
        return False

    # ----------------------------------------------------------------------------------------
    # Notes the document counts
    # ----------------------------------------------------------------------------------------

    def _find_counted_notes(self, feet: Sequence[_Foot]) -> None:
        """Notes with no mark found: they go on the count of the ones known, or make one of their own.

        A number that a marked note has further on was not a note's: a table's own may count from 1 too.
        """
        counted: list[tuple[_Foot, int, int]] = []
        size = self._notes_size(feet)
        last = settled = 0
        for foot in feet:
            if foot.notes_from is not None:
                first = _opening(self._pages[foot.page][foot.notes_from]) or ""
                while len(counted) > settled and first.isdigit() and counted[-1][2] >= int(first):
                    counted.pop()
                settled = len(counted)
                last = foot.last_number or last
                continue
            opened = self._opens_with(foot, last + 1, size)
            if opened is None:
                continue
            last = _last_number(self._pages[foot.page][opened : foot.stop]) or last
            counted.append((foot, opened, last))
        pages = {foot.page for foot in feet if foot.notes_from is not None}
        pages |= {foot.page for foot, _, _ in counted}
        if len(pages) >= _FEWEST_PAGES_COUNTED:
            for foot, opened, _ in counted:
                self._set_notes(foot, opened)

    def _opens_with(self, foot: _Foot, number: int, size: float | None) -> int | None:
        """The line that opens note `number`, when it is in the notes' `size` and only notes stand below."""
        lines = self._pages[foot.page]
        for at in range(foot.start, foot.stop):
            if _opening(lines[at]) != str(number):
                continue
            below = lines[at : foot.stop]
            opened = [mark for line in below if (mark := _opening(line)) and _at_one_edge(line, lines[at])]
            goes_up = opened == [str(number + more) for more in range(len(opened))]
            in_size = size is None or abs(lines[at].main_size - size) <= _ONE_SIZE
            if goes_up and in_size and not any(_LEADERS.search(line.text) for line in below):
                return at
        return None

    # ----------------------------------------------------------------------------------------
    # One page
    # ----------------------------------------------------------------------------------------

    def _on_page(self, page: int, feet: Sequence[Sequence[_Foot]]) -> FoundNotes:
        lines = self._pages[page]
        left_out: dict[int, NoteKind] = {}
        unclear: set[int] = set()
        for foot in feet[page]:
            notes_from = foot.stop if foot.notes_from is None else foot.notes_from
            before = feet[page - 1][-1] if page and feet[page - 1] else None
            goes_on_from = self._goes_on(foot, notes_from, before)
            for at in range(foot.start, foot.stop):
                if goes_on_from <= at < notes_from or notes_from <= at < foot.notes_to:
                    left_out[at] = NoteKind.FOOTNOTE
                else:
                    unclear.add(at)
            caption = range(foot.start, _until_a_gap(lines, foot.start, foot.stop))
            if (
                notes_from == foot.stop
                and foot.start in unclear
                and _is_a_caption(lines[caption.start : caption.stop])
            ):
                left_out |= dict.fromkeys(caption, NoteKind.CAPTION)
                unclear -= set(caption)
        if not left_out:
            large = self._as_large_as_the_body(page)
            left_out |= dict.fromkeys(large, NoteKind.FOOTNOTE)
        unclear |= set(self._disputed.get(page, ())) - set(left_out)
        return FoundNotes(left_out, frozenset(unclear), self._marks_of_notes(page, left_out))

    def _goes_on(self, foot: _Foot, notes_from: int, before: _Foot | None) -> int:
        """Where the rest of the page before's last note starts here; `foot.stop` when there is none."""
        if before is None or before.notes_from is None or before.page != foot.page - 1:
            return foot.stop
        lines, notes = self._pages[foot.page], self._notes_of(before)
        if notes_from == foot.start or _ends_a_sentence(notes[-1].text):
            return foot.stop
        rest = lines[foot.start : notes_from]
        size = Counter(line.main_size for line in notes).most_common(1)[0][0]
        edges = [line.x for line in notes]
        step = _line_step(notes) or _line_step(rest)
        are_notes = all(
            max(line.main_size, size) - min(line.main_size, size) <= _ONE_SIZE or line.main_size < size
            for line in rest
        ) and any(abs(rest[0].x - edge) <= _ONE_EDGE * size for edge in edges)
        together = lines[foot.start : min(notes_from + 1, foot.stop)]
        touches = step is None or all(
            above.y - below.y <= _WIDEST_STEP * step + 0.5 * size for above, below in pairwise(together)
        )
        return foot.start if are_notes and touches else foot.stop

    def _as_large_as_the_body(self, page: int) -> list[int]:
        """The notes of a page that sets them as large as its body: each opens with a raised number."""
        lines, marks = self._pages[page], self._marks[page]
        for start, stop in _columns(lines):
            for at in range(start + 1, stop):
                mark = _raised_opening(lines[at])
                if mark is None or not any(place < at for place in marks.get(mark, ())):
                    continue
                inside = [_raised_opening(line) for line in lines[at:stop]]
                opened = [one for one in inside if one is not None]
                counts = [int(one) for one in opened if one.isdigit()]
                rises = all(after == before + 1 for before, after in pairwise(counts))
                stand_above = all(any(place < at for place in marks.get(one, ())) for one in opened)
                owed = {int(one) for one, places in marks.items() if one.isdigit() and min(places) < at}
                is_whole = not counts or all(one in counts for one in owed if one >= counts[0])
                if rises and stand_above and is_whole and self._is_lowest(page, at, stop):
                    return list(range(at, _until_a_gap(lines, at, stop)))
        return []

    def _marks_of_notes(self, page: int, left_out: dict[int, NoteKind]) -> dict[int, tuple[RaisedPiece, ...]]:
        lines = self._pages[page]
        opened = {
            mark
            for at, kind in left_out.items()
            if kind is NoteKind.FOOTNOTE and (mark := _opening(lines[at])) is not None
        }
        found: dict[int, tuple[RaisedPiece, ...]] = {}
        for at, line in enumerate(lines):
            if at in left_out:
                continue
            pieces = tuple(
                piece
                for piece in line.raised
                if piece.may_be_a_note and (named := _marks_in(piece.text)) and set(named) <= opened
            )
            if pieces:
                found[at] = pieces
        return found


# --------------------------------------------------------------------------------------------
# Lines and marks
# --------------------------------------------------------------------------------------------


def _columns(lines: Sequence[NotedLine]) -> Iterator[tuple[int, int]]:
    """The runs of lines that go down the page, one after another as it draws them."""
    start = 0
    for at in range(1, len(lines) + 1):
        if at == len(lines) or lines[at].y > lines[at - 1].y + lines[at].main_size:
            yield start, at
            start = at


def _is_a_caption(lines: Sequence[NotedLine]) -> bool:
    """Whether they open with a label and number, and say something of it. A label alone may be a heading."""
    label = _CAPTION.match(lines[0].text)
    return label is not None and (label.end() < len(lines[0].text) or len(lines) > 1)


def _width(line: NotedLine) -> float:
    """About how wide it is: letters are half as wide as they are high."""
    return len(line.text) * line.main_size / 2


def _marks_in(raised: str) -> list[str]:
    """The notes a raised text points at: "4,15" at two."""
    raised = raised.strip()
    if _A_LIST.fullmatch(raised):
        return _NUMBERS.findall(raised)
    if _SYMBOL_MARK.fullmatch(raised) or (raised and _ROMAN.fullmatch(raised)):
        return [raised]
    return []


def _raised_marks(lines: Sequence[NotedLine]) -> dict[str, list[int]]:
    """The numbers a page raises in its prose, each with the places of the lines that hold it."""
    marks: dict[str, list[int]] = {}
    for at, line in enumerate(lines):
        for piece in line.raised:
            if piece.start and piece.may_be_a_note:
                names = [name for name in _marks_in(piece.text) if name[0] not in _SYMBOLS]
                if names and _is_prose(lines, at):
                    for name in names:
                        marks.setdefault(name, []).append(at)
    return marks


def _add_symbols(lines: Sequence[NotedLine], marks: dict[str, list[int]]) -> None:
    """The symbols in a page's prose, and those on a title or a name, which is no prose but has it below."""
    for at, line in enumerate(lines):
        raised = [piece.text.strip() for piece in line.raised if piece.start and piece.may_be_a_note]
        symbols = {mark for mark in raised if _SYMBOL_MARK.fullmatch(mark)}
        for symbol in symbols | set(_SYMBOL_AFTER_A_WORD.findall(line.text)):
            if _is_prose(lines, at) or (_is_alone(lines, at) and _has_text_over_its_note(lines, at, symbol)):
                marks.setdefault(symbol, []).append(at)


def _has_text_over_its_note(lines: Sequence[NotedLine], at: int, symbol: str) -> bool:
    """Whether running text larger than the note is over it. A table's notes come straight under its rows."""
    note = next((below for below in range(at + 1, len(lines)) if _opening(lines[below]) == symbol), at)
    return any(
        lines[between].main_size > lines[note].main_size + _ONE_SIZE
        and not _is_a_row(lines[between])
        and _is_prose(lines, between)
        for between in range(at + 1, note)
    )


def _is_prose(lines: Sequence[NotedLine], at: int) -> bool:
    """Whether a line is of running text, and no row of a table, whose notes are the table's own.

    A line of few words is, when it goes on from running text and has a sentence's punctuation.
    """
    line = lines[at]
    if len(_WORD.findall(line.text)) >= _PROSE_WORDS:
        return True
    above = lines[at - 1] if at else None
    return (
        above is not None
        and _PUNCTUATION.search(line.text) is not None
        and len(_WORD.findall(above.text)) >= _PROSE_WORDS
        and abs(above.main_size - line.main_size) <= _ONE_SIZE
        and abs(above.x - line.x) <= 3 * line.main_size
    )


def _is_a_row(line: NotedLine) -> bool:
    """Whether it holds a number that is not raised, and no sentence's punctuation: a table's row does so."""
    text, at = "", 0
    for piece in line.raised:
        text, at = text + line.text[at : piece.start], piece.stop
    text += line.text[at:]
    return any(character.isdigit() for character in text) and _PUNCTUATION.search(text) is None


def _is_alone(lines: Sequence[NotedLine], at: int) -> bool:
    """Whether a line is no part of a table's row: nothing stands beside it, and it does not read as one."""
    if _is_a_row(lines[at]):
        return False
    height = lines[at].main_size / 2
    return not any(abs(other.y - lines[at].y) < height for place, other in enumerate(lines) if place != at)


def _at_one_edge(line: NotedLine, other: NotedLine) -> bool:
    return abs(line.x - other.x) <= _ONE_EDGE * max(line.main_size, other.main_size)


def _is_far_under(line: NotedLine, above: NotedLine) -> bool:
    return above.y - line.y > _A_GAP * above.main_size


def _until_a_gap(lines: Sequence[NotedLine], start: int, stop: int) -> int:
    """The end of the lines from `start` that no clear gap parts, unless the next opens a note."""
    return next(
        (
            at
            for at in range(start + 1, stop)
            if _is_far_under(lines[at], lines[at - 1]) and _opening(lines[at]) is None
        ),
        stop,
    )


def _raised_opening(line: NotedLine) -> str | None:
    if line.raised and line.raised[0].start == 0 and len(names := _marks_in(line.raised[0].text)) == 1:
        return names[0]
    return None


def _opening(line: NotedLine) -> str | None:
    """The number or symbol a line opens with, raised or not."""
    raised = _raised_opening(line)
    if raised is not None:
        return raised
    opening = _OPENING.match(line.text)
    return opening[1] if opening is not None else None


def _number(line: NotedLine) -> int | None:
    """The number a line opens with, raised or not."""
    mark = _opening(line)
    return int(mark) if mark is not None and mark.isdigit() else None


def _listed(line: NotedLine) -> str | None:
    listed = _LISTED.match(line.text)
    return listed[1] if listed is not None else None


def _last_number(lines: Sequence[NotedLine]) -> int | None:
    """How far the notes that open on `lines` count, from the first of them."""
    last: int | None = None
    for line in lines:
        mark = _opening(line)
        if mark is not None and mark.isdigit() and (last is None or int(mark) == last + 1):
            last = int(mark)
    return last


def _line_step(lines: Sequence[NotedLine]) -> float | None:
    steps = sorted(above.y - below.y for above, below in pairwise(lines) if above.y > below.y)
    return steps[len(steps) // 2] if steps else None


def _ends_a_sentence(text: str) -> bool:
    return text.rstrip(_CLOSERS)[-1:] in _ENDS

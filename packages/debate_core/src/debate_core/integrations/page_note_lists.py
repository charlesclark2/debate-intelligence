"""Raised numbers with no link that are marks of notes, by the list of notes their page ends in (v1-e09-t21).

Nothing about "law.<sup>3</sup>" says that the 3 is a note's. The page as a whole may: its raised numbers rise
in order from 1, and it ends in a numbered list with a note for each. The PM's ruling of 2026-12-29 asks for
both, and when either fails every such number on the page stays.

## The list

It is an `<ol>`, or lines that open with 1, 2, 3 and so on: "[1]", "1." or a raised 1. An article may end in
a numbered list of its own, so something must call this one notes: the line before it ("Notes", "References"),
or the name the page gives it. It stands after the marks, and no mark with no link stands after it.

## The order

Each number is the one after the last. A mark that is a link counts too, and it may be used again, since its
own link says what it is. A number with no link that comes twice breaks the order: the second may be the power
of a unit that :data:`_A_UNIT` does not know. One after a year, a bracket, a letter or a sign may be a power
or a note (:class:`~debate_core.integrations.raised_numbers.After`), so it is a note only where the order has
a gap for it, and is otherwise passed over.
"""

from __future__ import annotations

import re
from collections.abc import Iterator, Sequence
from dataclasses import dataclass, replace
from typing import Final

from debate_core.integrations.page_markup import (
    BLOCKS,
    NOT_SHOWN,
    ZERO_WIDTH,
    HtmlElement,
    name_of,
    shown_text,
    tag_of,
)
from debate_core.integrations.page_notes import FOOTNOTE_NAME

__all__ = ["RaisedNumber", "marks_a_list_explains", "numbers_in"]


@dataclass(frozen=True, slots=True)
class RaisedNumber:
    """A raised number that no rule reads as a power."""

    element: HtmlElement
    numbers: tuple[int, ...]
    """What it says: "1,2" is two."""
    has_a_link: bool
    """Whether the page marks it as a note, or as something else, by itself."""
    may_be_a_power: bool


_NUMBERS: Final = re.compile(r"\[?\s*(\d{1,4}(?:\s*[,;\u2013\u2014-]\s*\d{1,4})*)\s*\]?")
_LONGEST_RANGE: Final = 20


def numbers_in(raised: str) -> tuple[int, ...]:
    """The notes that a raised text may be the marks of: 1, 2 and 3 for "1-3"; empty when it says more."""
    found = _NUMBERS.fullmatch(raised.strip())
    if found is None:
        return ()
    numbers: list[int] = []
    for sign, digits in re.findall(r"([,;\u2013\u2014-]?)\s*(\d+)", found[1]):
        number = int(digits)
        if numbers and sign not in {",", ";"} and 1 < number - numbers[-1] <= _LONGEST_RANGE:
            numbers += range(numbers[-1] + 1, number)
        numbers.append(number)
    return tuple(numbers)


def marks_a_list_explains(tree: HtmlElement, raised: Sequence[RaisedNumber]) -> set[HtmlElement]:
    """The elements of `raised`, in the page's order, with no link that are the marks of a list's notes."""
    if all(one.has_a_link or one.may_be_a_power for one in raised):
        return set()
    page = _Page(tree)
    for notes in page.lists_of_notes():
        marks = _counted_to(notes, raised, page)
        if marks:
            return marks
    return set()


@dataclass(frozen=True, slots=True)
class _ListOfNotes:
    count: int
    first: int
    """Its place on the page, and its last."""
    last: int


def _counted_to(notes: _ListOfNotes, raised: Sequence[RaisedNumber], page: _Page) -> set[HtmlElement]:
    """The marks with no link before a list, when all of them together count from 1 to one of its notes."""
    before = [one for one in raised if page.place_of[one.element] < notes.first]
    after = [one for one in raised if page.place_of[one.element] > notes.last]
    if any(not one.has_a_link and not one.may_be_a_power for one in after):
        return set()
    last = 0
    marks: set[HtmlElement] = set()
    for at, one in enumerate(before):
        following = next((o.numbers[0] for o in before[at + 1 :] if not o.may_be_a_power), None)
        if one.may_be_a_power and following is not None and following <= one.numbers[-1]:
            continue
        if one.numbers == tuple(range(last + 1, last + 1 + len(one.numbers))):
            if one.may_be_a_power and one.numbers[-1] > notes.count:
                continue
            last = one.numbers[-1]
            if not one.has_a_link:
                marks.add(one.element)
        elif not one.may_be_a_power and not (one.has_a_link and one.numbers[-1] <= last):
            return set()
    return marks if last <= notes.count else set()


# --------------------------------------------------------------------------------------------
# The lists of notes of a page
# --------------------------------------------------------------------------------------------

_NAMED_NOTES: Final = re.compile(r"(?:^|\s)(?:notes|citations|sources)(?=$|\s)", re.IGNORECASE)
_A_HEADING: Final = (
    r"(?:(?:substantive|explanatory|author'?s) )?(?:(?:foot|end)[ -]?)?notes?|references?|citations?|"
    r"sources?|bibliography|(?:works|sources|references|literature) cited"
)
_CALLS_IT_NOTES: Final = re.compile(
    rf"(?:{_A_HEADING})(?:\s*(?:and|&|/)\s*(?:{_A_HEADING}))?\s*[:.]?", re.IGNORECASE
)
_OPENS_A_NOTE: Final = re.compile(
    r"(?:\[(\d{1,4})\]|\((\d{1,4})\)|(\d{1,4})(?!\d|[.,]\d|st\b|nd\b|rd\b|th\b)[.):\]]?)\s*(?=\S)"
)
_A_WORD: Final = re.compile(r"[^\W\d_]")
_HOLDS_THE_ARTICLE: Final = frozenset({"body", "html", "main", "article"})


@dataclass(slots=True)
class _Line:
    text: str
    place: int
    element: HtmlElement
    """What holds its first words."""

    @property
    def number(self) -> int | None:
        found = _OPENS_A_NOTE.match(self.text)
        if found is None or _A_WORD.search(self.text, found.end()) is None:
            return None
        return int(found[1] or found[2] or found[3])


class _Page:
    """A page's lines in order, and the place of each element among them."""

    def __init__(self, tree: HtmlElement) -> None:
        self.place_of: dict[HtmlElement, int] = {}
        self._end_of: dict[HtmlElement, int] = {}
        self._lines: list[_Line] = []
        self._is_new = True
        self._walk(tree)

    def _walk(self, element: HtmlElement) -> None:
        tag = tag_of(element)
        if tag is None or tag in NOT_SHOWN:
            return
        place = self.place_of[element] = len(self.place_of)
        if tag in BLOCKS:
            self._is_new = True
        self._add(element.text, element, place)
        for child in element:
            self._walk(child)
            self._add(child.tail, element, len(self.place_of))
        self._end_of[element] = len(self.place_of) - 1
        if tag in BLOCKS:
            self._is_new = True

    def _add(self, text: str | None, element: HtmlElement, place: int) -> None:
        text = ZERO_WIDTH.sub("", text or "")
        if self._is_new:
            text = text.lstrip()
            if not text:
                return
            self._lines.append(_Line("", place, element))
            self._is_new = False
        self._lines[-1].text += text

    def lists_of_notes(self) -> Iterator[_ListOfNotes]:
        previous: _Line | None = None
        for at, line in enumerate(self._lines):
            around = next((one for one in _with_ancestors(line.element) if tag_of(one) == "ol"), None)
            if around is not None:
                if previous is None or previous.place < self.place_of[around]:  # its first line
                    yield from self._notes_from(around, previous, self._notes_of(around))
            elif line.number == 1:
                yield from self._notes_from(line.element, previous, self._counted_from(at))
            previous = line

    def _notes_from(
        self, element: HtmlElement, previous: _Line | None, notes: _ListOfNotes | None
    ) -> Iterator[_ListOfNotes]:
        """A list that begins at an element, if something calls it notes."""
        if notes is None:
            return
        if previous is not None and _CALLS_IT_NOTES.fullmatch(previous.text.strip()):
            yield notes
            return
        first_item = next((item for item in element if tag_of(item) == "li"), element)
        named = [one for one in _with_ancestors(first_item) if _is_named_notes(one)]
        if named:  # all of what is named is the notes', so a mark inside it is no mark of them
            yield replace(notes, first=min(notes.first, self.place_of[named[-1]]))

    def _notes_of(self, listed: HtmlElement) -> _ListOfNotes | None:
        if listed.get("start", "1") != "1" or listed.get("reversed") is not None:
            return None
        count = 0
        for item in listed:
            if tag_of(item) != "li":
                continue
            if _A_WORD.search(shown_text(item)) is None:
                break
            count += 1
        return _ListOfNotes(count, self.place_of[listed], self._end_of[listed])

    def _counted_from(self, at: int) -> _ListOfNotes:
        """The notes whose lines open with 1, 2, 3, and go on for more lines or not."""
        count, last = 0, at
        for place in range(at, len(self._lines)):
            if self._lines[place].number == count + 1:
                count, last = count + 1, place
        after = self._lines[last + 1].place if last + 1 < len(self._lines) else len(self.place_of)
        return _ListOfNotes(count, self._lines[at].place, after - 1)


def _is_named_notes(element: HtmlElement) -> bool:
    return tag_of(element) not in _HOLDS_THE_ARTICLE and (
        element.get("role") == "doc-endnotes"
        or FOOTNOTE_NAME.search(name_of(element)) is not None
        or _NAMED_NOTES.search(name_of(element)) is not None
    )


def _with_ancestors(element: HtmlElement) -> Iterator[HtmlElement]:
    yield element
    yield from element.iterancestors()

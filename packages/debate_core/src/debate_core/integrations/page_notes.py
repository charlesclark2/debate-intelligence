"""What on a page is the mark of a note: the "157" after "by law." that leads to the notes (v1-e09-t21).

The one place that says it. Two callers ask two questions:

* :func:`find_notes` gives the marks that come out of the text. The PM's rulings of 2026-12-28 are the rule;
* :func:`is_marked_as_a_note` says whether anything tells that a raised number is a note and no power
  (:mod:`~debate_core.integrations.page_formulas`). It asks for less, since such a number only stays as it is.

## What comes out

A mark says nothing but numbers, letters, symbols or labels such as "Footnote 105", in brackets or not. It
comes out when each link in it leads to a note on the same page, or when the page's markup names it: a class,
an id or a role such as `footnote-ref`. A numbered entry of the page's reference list is a note too.

Two kinds lead to no note on the page (the PM's rulings of 2026-12-29):

* a raised or bracketed mark whose link names a note the page does not have: "#fn88", or the
  "notes.html#note-4" of a book's own page of notes. Another address shows nothing by itself, since an article
  may send its reader to another's note; it is this article's when the page's marks count its notes up from 1;
* a raised number with no link, where the page ends in a list of notes that it counts
  (:mod:`~debate_core.integrations.page_note_lists`).

## What stays

* what leads to a figure, a table, a section or a page of a book, whatever its class;
* a year: "(Quell, 2020)" is a citation in words, and the link in it may hold the year alone;
* a mark that is a word of its sentence, "set out in [7], and", or that opens it;
* one that is written like any other number, neither raised nor in brackets nor a label, and stands as a word
  of its own: "killed 157 people". It comes out only when it touches what is before it, "by law.157 The next",
  or stands between two sentences, "by law. 3 The next";
* one whose link leads to another article, or to a place that is no note, when nothing else names it;
* one with its note's whole text beside it in the sentence: with no number there, that text would read as the
  article's own;
* everything in a note itself, its own number and the way back among it.
"""

from __future__ import annotations

import re
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from enum import Enum, auto
from typing import Final
from urllib.parse import unquote, urlsplit

from lxml import etree

from debate_core.integrations.page_markup import (
    BLOCKS,
    NOT_SHOWN,
    HtmlElement,
    is_raised,
    name_of,
    says_only,
    shown_pieces,
    shown_text,
    tag_of,
    take_out,
)
from debate_core.integrations.raised_numbers import LABELS
from debate_core.retrieval.extraction import NoteKind

__all__ = [
    "FOOTNOTE_NAME",
    "find_notes",
    "is_a_note_inside_a_sentence",
    "is_hidden",
    "is_marked_as_a_note",
    "kinds_of",
    "whole_notes_in_sentences",
]

# --------------------------------------------------------------------------------------------
# Names
# --------------------------------------------------------------------------------------------

_A_NOTES_NAME: Final = re.compile(
    r"foot-?note|end-?note|note-?ref|fn-?ref|ftn|edn|ltx_note|cite|citation|tooltip|popover|"
    r"(?:^|[\s_-])(?:fn|refs?|references?|notes?)(?:$|[\s_:\d-])",
    re.IGNORECASE,
)
_A_NOTES_ATTRIBUTE: Final = re.compile(
    r"note|^(?:onclick|title|aria-describedby)$|"
    r"^data-(?:[a-z]+-)*(?:fn|refs?|refid|reference|cite|citation|tooltip)(?:-|$)"
)
"""What a page gives a number that opens or explains a note. No page gives a power one."""
_A_MARKS_NAME: Final = re.compile(
    r"foot-?note|end-?note|note-?ref|fn-?ref|ftn|edn|ltx_note|"
    r"(?:^|[\s_-])(?:fn|cite|citation|notes?)(?:$|[\s_:\d-])",
    re.IGNORECASE,
)
"""What a page calls the mark of a note, and nothing else: a tooltip, or a "ref", may be a figure's."""
_THE_WAY_BACK: Final = re.compile(r"(?:^|[\s_-])(?:back|return)", re.IGNORECASE)
_A_NOTES_ADDRESS: Final = re.compile(
    r"foot-?note|end-?note|cite_note|(?:^|[\W_\d])(?:t?fn|ftn|edn|notes?)(?:[\W_]*\d|[\W_]+\w)|"
    r"(?:^|[\W_\d])(?:refs?|references?|bib[a-z]*)[\W_]*(?:cr)?\d|\A(?:en|cr|[rnb])[\W_]*\d+\Z",
    re.IGNORECASE,
)
_A_MARKS_ADDRESS: Final = re.compile(
    r"(?:fn|ftn|edn|note|cite|en)[\W_]*(?:ref|mark|anchor|back|return|call)", re.IGNORECASE
)
"""Where the way back from a note leads: "fnref3", "cite_ref-3"."""
FOOTNOTE_NAME: Final = re.compile(
    r"(?:^|[\s_-])(?:foot-?notes?|end-?notes?|ltx_note|fn\d*|references?|reflist|ref-list|bibliography|"
    r"ltx_bibliography)(?:$|[\s_-])",
    re.IGNORECASE,
)
"""What a page calls a note, or its list of them."""
_LONGEST_NOTE_NUMBER: Final = 20


def is_hidden(element: HtmlElement) -> bool:
    style = (element.get("style") or "").replace(" ", "").lower()
    return (
        element.get("hidden") is not None
        or "display:none" in style
        or "visibility:hidden" in style
        or element.get("aria-hidden") == "true"
    )


def is_a_note_inside_a_sentence(element: HtmlElement) -> bool:
    """A footnote's whole text set where its number stands, which a page hides or floats; not the number."""
    return (
        FOOTNOTE_NAME.search(name_of(element)) is not None
        and sum(len(str(piece)) for piece in element.itertext()) > _LONGEST_NOTE_NUMBER
    )


def is_marked_as_a_note(element: HtmlElement, text: str) -> bool:
    """Whether anything about a raised `element`, which says `text`, tells that it is a note and no power."""
    around: list[HtmlElement] = []
    for above in element.iterancestors():
        if tag_of(above) in BLOCKS or not says_only(above, text):
            break  # a link around the whole sum marks no note
        around.append(above)
    return any(
        tag_of(one) in {"a", "button"}
        or one.get("role") in {"doc-noteref", "doc-footnote", "doc-endnote"}
        or _A_NOTES_NAME.search(name_of(one)) is not None
        or any(_A_NOTES_ATTRIBUTE.search(str(name)) for name in one.attrib)
        for one in (*element.iter(), *around)
        if tag_of(one) is not None
    )


# --------------------------------------------------------------------------------------------
# What a mark says
# --------------------------------------------------------------------------------------------

_KINDS: Final = {
    NoteKind.LABEL: r"(?i:(?:foot|end)?notes?\s*\d{1,4})",
    NoteKind.NUMBER: r"\d{1,4}",
    NoteKind.LETTER: r"(?i:[ivxl]{1,6}|[a-z])",
    NoteKind.SYMBOL: r"(?:[*\u2020\u2021\u00a7\u00b6\u2016#]{1,3})",
}
_ONE: Final = "|".join(f"(?P<{kind.name}>{pattern})" for kind, pattern in _KINDS.items())
_BETWEEN: Final = r"\s*[,;\u2013\u2014-]?\s*"
_ANY: Final = "|".join(_KINDS.values())
_A_MARK: Final = re.compile(rf"\s*(?:{_ANY})(?:\s*[,;\u2013\u2014-]\s*(?:{_ANY}))*\s*")
_IN_BRACKETS: Final = re.compile(r"\s*(?:\[(.*)\]|\((.*)\))\s*", re.DOTALL)
_LONGEST_MARK: Final = 40
_A_YEAR: Final = re.compile(r"(?<!\d)(?:1[5-9]|20)\d\d(?!\d)")


def kinds_of(marks: str) -> list[NoteKind]:
    """What each mark in "[7, 9]" is, one by one."""
    return [NoteKind[found.lastgroup] for found in re.finditer(_ONE, marks) if found.lastgroup is not None]


def _says_a_mark(text: str) -> bool:
    inside = _IN_BRACKETS.fullmatch(text)
    said = text if inside is None else inside[1] or inside[2] or ""
    return _A_MARK.fullmatch(said) is not None and _A_YEAR.search(said) is None


# --------------------------------------------------------------------------------------------
# Where a mark leads
# --------------------------------------------------------------------------------------------


class _LeadsTo(Enum):
    A_NOTE = auto()
    A_NOTE_IT_LACKS = auto()
    """This article's, by its address, at a place the page does not have."""
    SOMETHING_ELSE = auto()
    """On the same page."""
    UNKNOWN = auto()
    """A place the page does not have, another page, or nothing."""


class _Page:
    """What a page's links lead to."""

    def __init__(self, tree: HtmlElement) -> None:
        self._own_paths = {"", *_own_paths(tree)}
        self._at: dict[str, HtmlElement] = {}
        links: list[HtmlElement] = []
        for element in tree.iter():
            tag = tag_of(element)
            if tag is None:
                continue
            for name in (element.get("id"), element.get("name") if tag == "a" else None):
                if name:
                    self._at.setdefault(name, element)
            if tag == "a" and "#" in (element.get("href") or ""):
                links.append(element)
        self._other_pages_of_notes = _other_pages_of_notes(links)
        self.notes: set[HtmlElement] = set()
        """The page's notes, each with everything in it."""
        for link in links:
            target = self._target(link)
            if target is not None and self.leads_to(link) is _LeadsTo.A_NOTE:
                block = next((e for e in _with_ancestors(target) if tag_of(e) in BLOCKS), target)
                if block in link.iterancestors():
                    self.notes.add(target)
                elif not _stands_inside_a_sentence(target):
                    self.notes.add(block)

    def _target(self, link: HtmlElement) -> HtmlElement | None:
        place = self._place(link)
        return self._at.get(place) if place is not None else None

    def _place(self, link: HtmlElement) -> str | None:
        """The place on this page that a link names, there or not."""
        try:
            address = urlsplit((link.get("href") or "").strip())
        except ValueError:
            return None
        if address.scheme not in {"", "http", "https"} or address.path.rstrip("/") not in self._own_paths:
            return None
        return unquote(address.fragment) or None

    def leads_to(self, link: HtmlElement) -> _LeadsTo:
        target = self._target(link)
        place = self._place(link)
        if place is None:
            address, _, place = (link.get("href") or "").strip().partition("#")
            is_its_own = address in self._other_pages_of_notes and _names_a_note(unquote(place))
            return _LeadsTo.A_NOTE_IT_LACKS if is_its_own else _LeadsTo.UNKNOWN
        if target is None:
            return _LeadsTo.A_NOTE_IT_LACKS if _names_a_note(place) else _LeadsTo.UNKNOWN
        is_a_note = target.get("role") in {"doc-footnote", "doc-endnote"} or _names_a_note(place)
        return _LeadsTo.A_NOTE if is_a_note else _LeadsTo.SOMETHING_ELSE

    def is_a_mark(self, element: HtmlElement, text: str) -> bool:
        """Whether the page shows that an element, which says `text`, is the mark of a note or of several."""
        if not _says_a_mark(text):
            return False
        inside = [one for one in element.iter() if tag_of(one) is not None]
        links = [one for one in inside if tag_of(one) == "a" and one.get("href")]
        lead_to = [self.leads_to(link) for link in links]
        if _LeadsTo.SOMETHING_ELSE in lead_to:
            return False
        if lead_to and all(one is _LeadsTo.A_NOTE for one in lead_to):
            linked = sum(len(kinds_of(shown_text(link))) for link in links)
            if linked == len(kinds_of(text)):
                return True
        names = [name_of(one) for one in inside]
        return any(one.get("role") == "doc-noteref" for one in inside) or (
            any(map(_A_MARKS_NAME.search, names)) and not any(map(_THE_WAY_BACK.search, names))
        )

    def leads_to_a_note_it_lacks(self, element: HtmlElement, text: str) -> bool:
        """Whether all that shows an element to be a mark is the address of a note that is not on the page."""
        links = [one for one in element.iter() if tag_of(one) == "a" and one.get("href")]
        return (
            _says_a_mark(text)
            and bool(links)
            and {self.leads_to(link) for link in links} <= {_LeadsTo.A_NOTE, _LeadsTo.A_NOTE_IT_LACKS}
            and sum(len(kinds_of(shown_text(link))) for link in links) == len(kinds_of(text))
        )


def _names_a_note(place: str) -> bool:
    return _A_NOTES_ADDRESS.search(place) is not None and _A_MARKS_ADDRESS.search(place) is None


_A_PAGE_OF_NOTES: Final = re.compile(r"(?:\A|[\W_])(?:(?:foot|end)[\W_]?)?notes(?:[\W_]|\Z)", re.IGNORECASE)
_FEWEST_THAT_COUNT_UP: Final = 3


def _other_pages_of_notes(links: Sequence[HtmlElement]) -> set[str]:
    """The addresses, but for the place on them, of other pages that hold this article's notes.

    One beside it is called "notes.html". Any other is known by the marks that lead there, which count its
    notes from 1 with none left out, as the links of a page do that is an article's second home.
    """
    leading_to: dict[str, list[str]] = {}
    for link in links:
        address, _, place = (link.get("href") or "").strip().partition("#")
        said = shown_text(link)
        if address and _says_a_mark(said) and _names_a_note(unquote(place)):
            leading_to.setdefault(address, []).append(said)
    return {address for address, marks in leading_to.items() if _holds_its_notes(address, marks)}


def _holds_its_notes(address: str, marks: Sequence[str]) -> bool:
    try:
        parts = urlsplit(address)
    except ValueError:
        return False
    if not parts.netloc and _A_PAGE_OF_NOTES.search(parts.path.rpartition("/")[2]) is not None:
        return True
    counted = 0
    for number in (int(digits) for said in marks for digits in re.findall(r"\d+", said)):
        if number > counted + 1:
            return False
        counted = max(counted, number)
    return counted >= _FEWEST_THAT_COUNT_UP


def _stands_inside_a_sentence(target: HtmlElement) -> bool:
    """Whether words stand before `target` on its line. The way back from a note leads to such a place,
    whatever its address says; a note begins its line, or has its number alone before it."""
    before = ""
    element = target
    while tag_of(element) not in BLOCKS:
        previous = element.getprevious()
        while previous is not None and tag_of(previous) not in BLOCKS:
            before = shown_text(previous) + (previous.tail or "") + before
            previous = previous.getprevious()
        if previous is not None:
            before = (previous.tail or "") + before
            break
        above = element.getparent()
        if above is None:
            break
        before = (above.text or "") + before
        element = above
    return bool(before.strip()) and not _says_a_mark(before.strip().rstrip(".:"))


def _own_paths(tree: HtmlElement) -> Iterator[str]:
    """The paths a page gives as its own address. A link to one of them stays on the page."""
    addresses = [
        *(link.get("href") for link in tree.iter("link") if "canonical" in (link.get("rel") or "").lower()),
        *(meta.get("content") for meta in tree.iter("meta") if meta.get("property") == "og:url"),
    ]
    for address in filter(None, addresses):
        try:
            path = urlsplit(address.strip()).path.rstrip("/")
        except ValueError:
            continue
        if path:
            yield path


def _with_ancestors(element: HtmlElement) -> Iterator[HtmlElement]:
    yield element
    yield from element.iterancestors()


# --------------------------------------------------------------------------------------------
# A line of the page, and the marks in it
# --------------------------------------------------------------------------------------------


@dataclass(slots=True)
class _Piece:
    """A stretch of a line's text, or a mark in it."""

    text: str
    element: HtmlElement
    """The mark, or the element that holds the text."""
    is_tail: bool = False
    is_mark: bool = False
    must_stand_out: bool = False
    """Whether it is a mark only when it is raised or in brackets."""

    def keep(self, text: str) -> None:
        self.text = text
        if self.is_tail:
            self.element.tail = text
        else:
            self.element.text = text


_A_FORMULA: Final = "\ufffb"


class _Lines:
    """Walks a page once and collects its lines."""

    def __init__(self, page: _Page, formulas: set[HtmlElement], counted: set[HtmlElement]) -> None:
        self._page = page
        self._formulas = formulas
        self._counted = counted
        self.lines: list[list[_Piece]] = [[]]

    def walk(self, element: HtmlElement, *, in_a_note: bool = False) -> None:
        tag = tag_of(element)
        if tag is None or tag in NOT_SHOWN:
            return
        line = self.lines[-1]
        if element in self._formulas:
            line.append(_Piece(_A_FORMULA, element))
            return
        in_a_note = in_a_note or element in self._page.notes or element.get("role") == "doc-endnotes"
        if tag in BLOCKS:
            self.lines.append([])
        elif not in_a_note:
            text = _short_text(element)
            if text is not None and (element in self._counted or self._page.is_a_mark(element, text)):
                line.append(_Piece(text, element, is_mark=True))
                return
            if text is not None and self._page.leads_to_a_note_it_lacks(element, text):
                line.append(_Piece(text, element, is_mark=True, must_stand_out=True))
                return
        self._add(element.text, element, is_tail=False)
        for child in element:
            self.walk(child, in_a_note=in_a_note)
            self._add(child.tail, child, is_tail=True)
        if tag in BLOCKS:
            self.lines.append([])

    def _add(self, text: str | None, element: HtmlElement, *, is_tail: bool) -> None:
        if text:
            self.lines[-1].append(_Piece(text, element, is_tail=is_tail))


def _short_text(element: HtmlElement) -> str | None:
    """What an element shows, when it is no longer than a mark may be."""
    said = ""
    for piece in shown_pieces(element):
        said += piece
        if len(said.strip()) > _LONGEST_MARK:
            return None
    return said


_WORDS_BEFORE_A_NAME: Final = re.compile(
    r"\b(?:about|above|across|after|against|also|among|an?|and|as|at|because|before|below|between|both|but|by|"
    r"cf|compare|contra|during|either|e\.g|following|for|from|how|i\.e|if|in|into|like|namely|nor|of|on|or|"
    r"over|per|see|since|than|that|the|this|through|to|under|until|using|versus|via|vs|when|where|whereas|"
    r"which|while|with|within|without)\.?,?\s+\Z",
    re.IGNORECASE,
)
"""After one of these a mark is what the sentence speaks of: "as set out in [7]"."""
_A_LABEL_BEFORE: Final = re.compile(
    rf"\b(?:{LABELS}|(?i:(?:foot|end)?notes?|n|nn|no|nos|refs?|references?|supplement\w*))(?:\.\s*|\s+)\Z"
)
_IS_NO_WORD: Final = re.compile(r"[.!?][\"'\u201d\u2019)\]]*\s+\Z")
_A_YEAR_BEFORE: Final = re.compile(r"(?<!\d)(?:1[5-9]|20)\d\d(?:[a-z](?:\s*,\s*[a-z])*)?\s*,?\s*\Z")
"""The "b" of "(Quell 2024a,b)" is a word of its citation."""
_INSIDE_A_SENTENCE: Final = re.compile(r"[,;:(\[\u2013\u2014-]\s*\Z")


_A_SHORT_WORD_BEFORE: Final = re.compile(
    r"(?:\b[^\W\d_]|\b(?i:mrs?|ms|dr|prof|sen|rep|gov|gen|col|lt|sgt|capt|st|jr|sr|al|vs|approx|est|"
    r"jan|feb|mar|apr|jun|jul|aug|sept?|oct|nov|dec))\.\s+\Z"
)
"""Its stop ends no sentence: "the U.S. 157", "Sept. 11"."""
_TOUCHES_A_WORD: Final = re.compile(r"[\w\ufffb][.,;:!?\u2026\"'\u201d\u2019\u00bb)\]]*\Z")
"""A word, a formula or their closing marks. An opening quotation mark or a "$" is none of them."""


def _is_a_word_of_its_sentence(before: str, after: str, *, raised: bool, plain: bool) -> bool:
    """Whether the sentence would lack something with the mark gone, or may.

    A `plain` mark looks like any other number: it is not raised, not in brackets and not a label.
    """
    if not before.strip() or _A_LABEL_BEFORE.search(before) is not None:
        return True
    if raised:
        return False
    following = after.lstrip()[:1]
    if before.rstrip()[-1] in "([":
        return True
    if not before[-1].isspace():
        # It touches what is before it, as a mark does. A letter that touches both sides is a word's.
        if plain and _TOUCHES_A_WORD.search(before) is None:
            return True
        return before[-1].isalnum() and after[:1].isalpha()
    if after[:1] in {"'", "\u2019", "-"}:
        return True
    if plain:
        between_sentences = _IS_NO_WORD.search(before) and not _A_SHORT_WORD_BEFORE.search(before)
        return not between_sentences or bool(after[:1].strip()) or following.islower()
    if _IS_NO_WORD.search(before) is not None:
        return following.islower()
    return _WORDS_BEFORE_A_NAME.search(before) is not None or _INSIDE_A_SENTENCE.search(before) is not None


def _its_note_beside_it(mark: HtmlElement) -> HtmlElement | None:
    """Its note, when the note's whole text stands in the sentence, around the mark or straight after it."""
    element = mark
    while True:
        above = element.getparent()
        if above is None or tag_of(above) in BLOCKS:
            break
        if is_a_note_inside_a_sentence(above):
            return above
        element = above
    element = mark
    while not (element.tail or "").strip():
        following = element.getnext()
        if following is None:
            following = element.getparent()
            if following is None or tag_of(following) in BLOCKS:
                return None
        elif tag_of(following) in BLOCKS:
            return None
        elif is_a_note_inside_a_sentence(following):
            return None if is_hidden(following) else following
        elif tag_of(following) is not None and shown_text(following):
            return None
        element = following
    return None


def whole_notes_in_sentences(tree: HtmlElement) -> list[str]:
    """What each note says whose whole text a page sets where its number stands, in the page's order."""
    notes: dict[HtmlElement, None] = {}
    for element in tree.iter():
        if tag_of(element) is None or tag_of(element) in BLOCKS | NOT_SHOWN:
            continue
        text = _short_text(element)
        if text is None or not _says_a_mark(text):
            continue
        note = _its_note_beside_it(element)
        if (
            note is not None
            and not _says_a_mark(shown_text(note))  # a label, with the spaces of the page's source in it
            and notes.keys().isdisjoint(_with_ancestors(note))
            and _stands_inside_a_sentence(note)
        ):
            notes.setdefault(note)
    return [shown_text(note) for note in notes]


@dataclass(slots=True)
class _Group:
    """Marks that stand together: "[7, 9]" is two, and a reader sees one."""

    line: list[_Piece]
    first: int
    last: int
    in_brackets: bool = False

    @property
    def before(self) -> str:
        return "".join(piece.text for piece in self.line[: self.first] if not piece.is_mark)

    @property
    def after(self) -> str:
        return "".join(piece.text for piece in self.line[self.last + 1 :] if not piece.is_mark)

    @property
    def marks(self) -> list[HtmlElement]:
        return [piece.element for piece in self.line[self.first : self.last + 1] if piece.is_mark]

    @property
    def kinds(self) -> list[NoteKind]:
        return [kind for mark in self.marks for kind in kinds_of(shown_text(mark))]

    def goes(self) -> bool:
        before, after = self.before, self.after
        raised = any(map(_is_raised_in_its_line, self.marks))
        opened, closed = before.rstrip()[-1:], after.lstrip()[:1]
        self.in_brackets = opened != "" and opened + closed in {"[]", "()"}
        if self.in_brackets:
            before, after = before.rstrip()[:-1], after.lstrip()[1:]
        elif opened and opened in "[(" and not raised:
            return False  # other words share its brackets
        if not raised and _A_YEAR_BEFORE.search(before) and NoteKind.LETTER in self.kinds:
            return False
        stands_out = raised or self.in_brackets or all(map(_is_in_its_own_brackets, self.marks))
        if not stands_out and any(piece.must_stand_out for piece in self.line[self.first : self.last + 1]):
            return False
        plain = not raised and not self.in_brackets and any(map(_is_plain, self.marks))
        return not _is_a_word_of_its_sentence(before, after, raised=raised, plain=plain) and all(
            _its_note_beside_it(mark) is None for mark in self.marks
        )

    def set_apart(self) -> HtmlElement:
        """The marks, what is between them and the brackets around them as one element of the page."""
        said = "".join(piece.text for piece in self.line[self.first : self.last + 1])
        for piece in self.line[self.first : self.last]:
            if not piece.is_mark:
                piece.keep("")
        if self.in_brackets:
            opened = self._cut_the_bracket(self.line[: self.first][::-1], closing=False)
            said = opened + said + self._cut_the_bracket(self.line[self.last + 1 :], closing=True)
        whole = etree.Element("span")
        whole.text = " ".join(said.split())
        first, *others = self.marks
        first.addprevious(whole)
        for mark in (*others[::-1], first):
            take_out(mark)
        return whole

    def _cut_the_bracket(self, nearest_first: Sequence[_Piece], *, closing: bool) -> str:
        for piece in nearest_first:
            text = piece.text.lstrip() if closing else piece.text.rstrip()
            if text:
                piece.keep(text[1:] if closing else text[:-1])
                return text[0] if closing else text[-1]
            piece.keep("")
        raise AssertionError("the bracket was seen in one of them")


def _is_raised_in_its_line(mark: HtmlElement) -> bool:
    return any(map(is_raised, (*mark.iter(), *_inline_around(mark))))


def _is_in_its_own_brackets(mark: HtmlElement) -> bool:
    return _IN_BRACKETS.fullmatch(shown_text(mark)) is not None


def _is_plain(mark: HtmlElement) -> bool:
    """Whether a mark is written like any other number. The brackets around it, if any, are not its own."""
    return (
        not _is_in_its_own_brackets(mark)
        and NoteKind.LABEL not in kinds_of(shown_text(mark))
        and not _is_raised_in_its_line(mark)
    )


def _inline_around(element: HtmlElement) -> Iterator[HtmlElement]:
    for above in element.iterancestors():
        if tag_of(above) in BLOCKS:
            return
        yield above


def _groups(line: list[_Piece]) -> Iterator[_Group]:
    """The marks of a line, those that stand together as one. The 30 of "in dry years3 30 wards" is alone."""
    at = 0
    while at < len(line):
        if not line[at].is_mark:
            at += 1
            continue
        last, between = at, ""
        in_brackets = "".join(piece.text for piece in line[:at]).rstrip()[-1:] in {"[", "("}
        for later in range(at + 1, len(line)):
            if not line[later].is_mark:
                between += line[later].text
            if re.fullmatch(_BETWEEN, between) is None:
                break
            if line[later].is_mark:
                has_a_space = re.search(r"\s", between) is not None
                if has_a_space and not in_brackets and _is_plain(line[later].element):
                    break
                last, between = later, ""
        yield _Group(line, at, last)
        at = last + 1


def find_notes(tree: HtmlElement, formulas: set[HtmlElement], counted: set[HtmlElement]) -> list[HtmlElement]:
    """The marks that come out of `tree`'s text, in order, each set apart in an element of its own.

    Such an element holds the whole of what a reader sees as one mark: "157", or "[7, 9]" with its
    brackets. Nothing else about `tree` changes. `formulas` are elements that hold no mark, and `counted` are
    marks that nothing about them shows to be one.
    """
    lines = _Lines(_Page(tree), formulas, counted)
    lines.walk(tree)
    found: list[HtmlElement] = []
    for line in lines.lines:
        going = [group for group in _groups(line) if group.goes()]
        # The last first: a mark that is taken out gives the text after it to what is before.
        found += [group.set_apart() for group in reversed(going)][::-1]
    return found

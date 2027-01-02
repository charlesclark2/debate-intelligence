"""The formulas and raised numbers of a page, and how each reads in plain characters (v1-e09-t75).

An extractor joins a raised number to the number before it, "1.05" and "8" as "1.058", and drops most
formulas. Two uses, one reading of the page:

* :func:`write_plainly` puts each into the page in plain characters before a library extracts it;
* :func:`mark_page` puts a :class:`~debate_core.integrations.document_marks.Mark` in the place of each, for
  the check of a card's passage.

Both do the same for the marks of the page's notes (:mod:`~debate_core.integrations.page_notes`): a note's
mark is taken out of the page a library reads (v1-e09-t21).

## Formulas

A page may hold one formula two or three times: to see, for a screen reader, and as its TeX. All of them
are one mark, written once, from the first that plain characters can say
(:mod:`~debate_core.integrations.formula_text`): its MathML, its TeX note, its label, its alt text. The
markup read is MathML, KaTeX, MathJax 2, MathJax 3, MathJax drawn by a server, MathJax's scripts, an image
that is a formula, and TeX typed into the page. One that cannot be said is never guessed: its own TeX stays
in the text, if the page has it, and nothing of ours takes its place.

## Raised numbers

`10<sup>4</sup>` is "10^4", and `ended.<sup>12</sup>` is a note. What the number stands after decides, with
what the page says about it (:mod:`~debate_core.integrations.raised_numbers`):

* one the page marks as a note is a note: a link of its own, or a note's name or role;
* so is one on the count of a list of notes that the page ends in
  (:mod:`~debate_core.integrations.page_note_lists`);
* one after a word, a full stop or a comma is a note, or a unit's power, and is left alone;
* one after a number, a bracket around a sum, or a symbol is a power, unless it may go on the count of the
  page's unmarked notes or stands after a year. Then nobody can tell: it is left alone, and it is named.

An ordinal's ending and a lowered number are not raised numbers here.
"""

from __future__ import annotations

import copy
import re
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass
from functools import partial
from typing import Final

from lxml import etree

from debate_core.integrations.document_marks import Mark, MarkKind
from debate_core.integrations.formula_text import (
    CannotSay,
    label_in_plain_text,
    mathml_in_plain_text,
    tex_in_plain_text,
)
from debate_core.integrations.page_markup import (
    BLOCKS,
    NOT_SHOWN,
    ZERO_WIDTH,
    HtmlElement,
    add_before,
    classes_of,
    is_raised,
    parent_of,
    shown_pieces,
    shown_text,
    tag_of,
    take_out,
)
from debate_core.integrations.page_note_lists import RaisedNumber, marks_a_list_explains, numbers_in
from debate_core.integrations.page_notes import find_notes, is_marked_as_a_note
from debate_core.integrations.page_places import Places
from debate_core.integrations.raised_numbers import (
    RAISED_BEFORE,
    SLASH,
    After,
    RaisedReading,
    is_a_unit,
    needs_a_space_after,
)

__all__ = ["is_written_formula", "mark_number", "mark_page", "write_plainly"]

_WRITTEN: Final = "data-written-formula"
_MARKED: Final = "data-marked-formula"
_TYPED: Final = "data-typed-formula"

_NOT_TEX: Final = NOT_SHOWN | {"code", "pre", "kbd", "samp", "math", "svg"}
_CAN_BE_HOLLOW: Final = frozenset(
    {
        "a", "abbr", "b", "bdi", "bdo", "big", "cite", "code", "del", "dfn", "em", "font", "i", "img", "ins",
        "kbd", "mark", "picture", "q", "s", "samp", "small", "source", "span", "strike", "strong", "sub",
        "sup", "svg", "time", "tt", "u", "var",
    }
)  # fmt: skip
"""What may stand in a sentence and show no words."""


@dataclass(frozen=True, slots=True)
class _Found:
    mark: Mark
    elements: tuple[HtmlElement, ...]
    """Its copies on the page, side by side."""


def write_plainly(tree: HtmlElement, places: Places) -> HtmlElement:
    """A copy of `tree` for a library to read, or `tree` itself when nothing in it changes.

    Every formula and power is in plain characters, in its own place, and an element that shows no words is
    gone from the middle of a sentence, which the library would end there (:func:`_drop_hollow_elements`).
    The mark of a note is gone too, and one of `places`' characters stands where it was.
    """
    page = copy.deepcopy(tree)
    found = _find(page)
    for one in found:  # first, so that nothing is kept apart from a mark that goes
        if one.mark.kind is MarkKind.NOTE:
            take_out(one.elements[0], places.of_notes(one.mark.on_page))
    for one in found:
        if one.mark.kind is MarkKind.NOTE:
            continue
        if one.mark.is_formula:
            _write_formula(one)
        elif one.mark.written is not None:
            add_before(one.elements[0], one.mark.written[0])
            _keep_apart(one.elements[-1], one.mark.written)
    return page if _drop_hollow_elements(page) or found else tree


def mark_page(tree: HtmlElement) -> list[Mark]:
    """The marks of `tree`, and in `tree` an empty element for each in its place (:func:`mark_number`)."""
    found = _find(tree)
    for number, one in enumerate(found):
        _replace(one.elements, etree.Element("span", {_MARKED: str(number)}))
    return [one.mark for one in found]


def mark_number(element: HtmlElement) -> int | None:
    """Which of :func:`mark_page`'s marks an element stands for."""
    number = element.get(_MARKED)
    return int(number) if number is not None else None


def is_written_formula(element: HtmlElement) -> bool:
    """Whether :func:`write_plainly` wrote this element's text."""
    return element.get(_WRITTEN) is not None


def _find(tree: HtmlElement) -> list[_Found]:
    _wrap_typed_tex(tree)
    formulas = list(_formulas(tree))
    inside = {element for one in formulas for element in one.elements}
    lines = _Lines(inside)
    lines.walk(tree)
    counted = marks_a_list_explains(tree, list(_may_be_notes(lines.raised)))
    for one in lines.raised:
        one.is_marked = one.is_marked or one.elements[0] in counted
    raised = list(_read(lines.raised))
    return [*formulas, *raised, *_notes(tree, inside, counted)]


def _notes(tree: HtmlElement, formulas: set[HtmlElement], counted: set[HtmlElement]) -> Iterator[_Found]:
    for element in find_notes(tree, formulas, counted):
        said = shown_text(element)
        yield _Found(Mark(MarkKind.NOTE, "", (), len(said), also=(said,), on_page=said), (element,))


# --------------------------------------------------------------------------------------------
# The tree
# --------------------------------------------------------------------------------------------


def _replace(elements: Sequence[HtmlElement], instead: HtmlElement) -> None:
    elements[0].addprevious(instead)
    instead.tail = elements[-1].tail
    for element in elements:
        element.tail = None
        parent_of(element).remove(element)


def _write_formula(one: _Found) -> None:
    text = one.mark.written
    if text is None and one.mark.tex:
        text = one.mark.tex[0]
        text = text if text.startswith(("\\(", "\\[", "$")) else f"\\({text}\\)"
    span = etree.Element("span", {_WRITTEN: ""})
    span.text = text
    _replace(one.elements, span)
    if text is None:
        take_out(span)
    else:
        _keep_apart(span, text)


def _keep_apart(element: HtmlElement, written: str) -> None:
    """A space after a power that a letter or a digit follows: a note's "5" after "1.05^8" is not its.

    A digit after the fraction of a mixed number is not its either.
    """
    following = _character_after(element)
    if following.isdigit() if written[0] == " " else needs_a_space_after(written, following):
        element.tail = " " + (element.tail or "")


def _character_after(element: HtmlElement) -> str:
    """The first character shown after an element, in the same block; empty when there is none."""
    while True:
        text = ZERO_WIDTH.sub("", element.tail or "")
        if text:
            return text[0]
        following = element.getnext()
        if following is None:
            following = element.getparent()
            if following is None or tag_of(following) in BLOCKS:
                return ""
        elif tag_of(following) in BLOCKS:
            return ""
        elif text := next(filter(None, shown_pieces(following)), ""):
            return text[0]
        element = following


def _drop_hollow_elements(page: HtmlElement) -> bool:
    """Take out each element that shows no words and has words after it in its sentence.

    trafilatura deletes an empty `b`, `i` or `span` with the text after it, and ends a paragraph at a drawing.
    """
    elements = list(page.iter())
    hollow: set[HtmlElement] = set()
    for element in reversed(elements):  # a child before its parent
        if tag_of(element) == "svg":
            is_hollow = not shown_text(element)
        else:
            is_hollow = (
                tag_of(element) in _CAN_BE_HOLLOW
                and not (element.text or "").strip()
                and all(
                    (child in hollow or tag_of(child) is None) and not (child.tail or "").strip()
                    for child in element
                )
            )
        if is_hollow:
            hollow.add(element)
    dropped = False
    for element in reversed(elements):  # the last of two in a row gives the first its text, and then goes it
        if element in hollow and (element.tail or "").strip() and parent_of(element) not in hollow:
            has_space = any(str(piece).isspace() for piece in element.itertext())
            take_out(element, " " if has_space else "")
            dropped = True
    return dropped


# --------------------------------------------------------------------------------------------
# Formulas
# --------------------------------------------------------------------------------------------

_MATHJAX_PREVIEW: Final = "MathJax_Preview"
_MATHJAX: Final = frozenset(
    {
        "MathJax", "MathJax_Display", "MathJax_SVG", "MathJax_SVG_Display", "MathJax_CHTML",
        "MathJax_CHTML_Display", "MJXc-display", "mjx-chtml", "mjpage",
    }
)  # fmt: skip
_WIKI: Final = "mwe-math-element"
_IMAGE_CLASSES: Final = frozenset(
    {"latex", "tex", "math", "equation", "mathtex", "mwe-math-fallback-image-inline"}
)
_IMAGE_SOURCE: Final = re.compile(
    r"latex\.php|codecogs|mathtex|mimetex|/math/render/|[?&]cht=tx", re.IGNORECASE
)
_FORMULA_SIGN: Final = re.compile("[=^\\\\\u2248\u00d7\u221a]")

_TYPED_TEX: Final = re.compile(
    r"\\\((?=\S).{1,1000}?\\\)|\\\[.{1,2000}?\\\]|\$\$[^$]{1,2000}\$\$"
    # A dollar sign is money first: one that opens TeX has no space after it, one that closes it has none
    # before it and no digit after it, and there is a TeX sign between them.
    r"|(?<![\w$\\])\$(?=[^\s$][^$\n]{0,200}\$)(?=[^$]*[\\^_])[^$\n]*[^\s$\\]\$(?![\w$])",
    re.DOTALL,
)
_MATH_SCRIPT: Final = re.compile(r"\s*math/(tex|mml)\b", re.IGNORECASE)


def _wrap_typed_tex(tree: HtmlElement) -> None:
    """Put each formula typed into the page's text in an element of its own."""

    def visit(element: HtmlElement) -> None:
        if tag_of(element) in _NOT_TEX:
            return
        children = list(element)
        if tag_of(element) is not None:
            if element.text and _TYPED_TEX.search(element.text):
                text, element.text = element.text, None
                element.text, wrapped = _wrapped(text)
                for at, span in enumerate(wrapped):
                    element.insert(at, span)
            for child in children:
                visit(child)
        for child in children:
            if child.tail and _TYPED_TEX.search(child.tail):
                child.tail, wrapped = _wrapped(child.tail)
                for at, span in enumerate(wrapped, start=element.index(child) + 1):
                    element.insert(at, span)

    visit(tree)


def _wrapped(text: str) -> tuple[str, list[HtmlElement]]:
    """The text before the first formula, and an element for each with the text after it."""
    spans: list[HtmlElement] = []
    found = list(_TYPED_TEX.finditer(text))
    for at, one in enumerate(found):
        span = etree.Element("span", {_TYPED: ""})
        span.text = one.group()
        span.tail = text[one.end() : found[at + 1].start() if at + 1 < len(found) else None]
        spans.append(span)
    return text[: found[0].start()], spans


def _formulas(element: HtmlElement) -> Iterator[_Found]:
    """The formulas in an element, each found at the outermost element that is one."""
    taken: set[HtmlElement] = set()
    for child in element:
        if child in taken or tag_of(child) is None:
            continue
        elements = _copies_of_one_formula(child)
        mark = _formula(elements) if elements else None
        if mark is not None:
            taken.update(elements)
            yield _Found(mark, elements)
        elif tag_of(child) not in NOT_SHOWN:
            yield from _formulas(child)


def _copies_of_one_formula(element: HtmlElement) -> tuple[HtmlElement, ...]:
    """The element, with what stands beside it for the same formula; empty for one that is no formula."""
    tag, classes = tag_of(element), classes_of(element)
    if (
        tag in {"math", "mjx-container"}
        or classes & {"katex", _WIKI}
        or element.get(_TYPED) is not None
        or element.get("role") == "math"
        or (tag == "img" and _is_a_formulas_image(element))
        or (tag == "script" and _MATH_SCRIPT.match(element.get("type") or ""))
    ):
        return (element,)
    rank = _rank_in_mathjax(element)
    if rank is None or element.find(".//p") is not None:
        return ()
    copies = [element]
    while not (copies[-1].tail or "").strip():
        following = copies[-1].getnext()
        next_rank = _rank_in_mathjax(following) if following is not None else None
        if following is None or next_rank is None or next_rank <= rank:
            break
        copies.append(following)
        rank = next_rank
    return tuple(copies)


def _rank_in_mathjax(element: HtmlElement) -> int | None:
    """MathJax 2 writes a formula as a preview, then its drawing, then its script."""
    if _MATHJAX_PREVIEW in classes_of(element):
        return 0
    if classes_of(element) & _MATHJAX:
        return 1
    return 2 if tag_of(element) == "script" and _MATH_SCRIPT.match(element.get("type") or "") else None


def _is_a_formulas_image(image: HtmlElement) -> bool:
    if classes_of(image) & _IMAGE_CLASSES or _IMAGE_SOURCE.search(image.get("src") or ""):
        return True
    alt = image.get("alt") or ""
    return _FORMULA_SIGN.search(alt) is not None and _said(partial(label_in_plain_text, alt)) is not None


def _is_text_in_a_formulas_role(element: HtmlElement) -> bool:
    """Whether a formula's role is all that makes an element one, and it holds text a page shows and says."""
    return (
        element.get("role") == "math"
        and tag_of(element) not in {"math", "mjx-container", "svg", "img"}
        and not classes_of(element) & {"katex", _WIKI, _MATHJAX_PREVIEW, *_MATHJAX}
        and any(any(map(str.isalnum, piece)) for piece in shown_pieces(element, spoken=True))
    )


def _said(say: Callable[[], str]) -> str | None:
    try:
        return say()
    except CannotSay:
        return None


def _formula(copies: Sequence[HtmlElement]) -> Mark | None:
    """The formula that `copies` hold; None for an element that only bears a formula's role."""
    mathml: list[HtmlElement] = []
    tex: list[str] = []
    labels: list[str] = []
    for element in (inside for one in copies for inside in one.iter()):
        tag = tag_of(element)
        if tag is None:
            continue
        script = _MATH_SCRIPT.match(element.get("type") or "") if tag == "script" else None
        if tag == "math":
            mathml.append(element)
            tex.append(element.get("alttext") or "")
        elif script is not None and script[1].lower() == "mml":
            mathml += _parsed_mathml(element.text or "")
        elif (
            script is not None
            or element.get(_TYPED) is not None
            or (tag == "annotation" and "tex" in (element.get("encoding") or "").lower())
        ):
            tex.append(element.text or "")
        elif tag == "title":
            labels.append(element.text or "")  # of a drawing: MathJax puts the TeX there
        mathml += _parsed_mathml(element.get("data-mathml") or "")
        labels += [element.get("aria-label") or "", element.get("data-latex") or ""]
        if tag == "img":
            labels.append(element.get("alt") or "")
    tex = [source.strip() for source in tex if source.strip()]
    labels = [label.strip() for label in labels if label.strip()]
    ways: list[Callable[[], str]] = [
        *(partial(mathml_in_plain_text, math) for math in mathml),
        *(partial(tex_in_plain_text, source) for source in tex),
        *(partial(label_in_plain_text, label) for label in labels),
    ]
    written = next((said for way in ways if (said := _said(way)) is not None), None)
    own_tex = tuple(dict.fromkeys([*tex, *(label for label in labels if "\\" in label or "^" in label)]))
    if written is None and not own_tex and not mathml and _is_text_in_a_formulas_role(copies[0]):
        return None
    longest = max((len(source) for source in (*tex, *labels)), default=0)
    return Mark(MarkKind.FORMULA, written, own_tex, len(written) if written is not None else longest)


def _parsed_mathml(markup: str) -> list[HtmlElement]:
    if "<math" not in markup:
        return []
    fragment = etree.fromstring(f"<div>{markup}</div>", etree.HTMLParser())
    return list(fragment.iter("math"))


# --------------------------------------------------------------------------------------------
# Raised numbers
# --------------------------------------------------------------------------------------------

_LOWERED_STYLE: Final = re.compile(r"vertical-align:\s*sub(?!\w)", re.IGNORECASE)
_FORMULA_BEFORE: Final = "\ufffb"
_A_RAISED_NUMBER_AND_A_SLASH: Final = re.compile(rf"{RAISED_BEFORE}\s*[{SLASH}]\s*\Z")
_LONGEST_LINE: Final = 300


@dataclass(slots=True)
class _Raised:
    elements: list[HtmlElement]
    text: str
    line: str
    """What its line shows before it."""
    is_marked: bool
    is_in_a_formula: bool
    """Whether the page gives what it is in a formula's role."""
    lowered: HtmlElement | None = None
    """The number under it, when it is the top of a fraction."""

    @property
    def has_a_lowered_number(self) -> bool:
        return self.lowered is not None

    @property
    def following(self) -> str:
        return self.elements[-1].tail or ""


class _Lines:
    """Walks a page once and collects its raised texts, each with the line before it."""

    def __init__(self, formulas: set[HtmlElement]) -> None:
        self._formulas = formulas
        self._line = ""
        self.raised: list[_Raised] = []

    def walk(self, element: HtmlElement) -> None:
        tag = tag_of(element)
        if tag is None or tag in NOT_SHOWN:
            return
        if element in self._formulas:
            self._line += _FORMULA_BEFORE
            return
        if is_raised(element):
            self._add(element)
            return
        if _is_lowered(element, tag) and _A_RAISED_NUMBER_AND_A_SLASH.search(ZERO_WIDTH.sub("", self._line)):
            top = self.raised[-1]
            if top.text.isdecimal() and shown_text(element).isdecimal():
                top.lowered = element
        is_block = tag in BLOCKS
        if is_block:
            self._line = ""
        self._line += element.text or ""
        for child in element:
            self.walk(child)
            self._line = (self._line + (child.tail or ""))[-_LONGEST_LINE:]
        if is_block:
            self._line = ""

    def _add(self, element: HtmlElement) -> None:
        text = shown_text(element)
        if not text:
            return
        line = ZERO_WIDTH.sub("", self._line)
        before = self.raised[-1] if self.raised and line.endswith(RAISED_BEFORE) else None
        if before is not None and before.text in {"-", "+", "\u2212", "\u2013"} and _touch(before, element):
            before.elements.append(element)  # a page may raise a sign and its number one by one
            before.text += text
        else:
            self.raised.append(
                _Raised(
                    [element],
                    text,
                    line,
                    is_marked=is_marked_as_a_note(element, text),
                    is_in_a_formula=any(above.get("role") == "math" for above in element.iterancestors()),
                )
            )
        self._line += RAISED_BEFORE


def _touch(before: _Raised, element: HtmlElement) -> bool:
    return before.elements[-1].getnext() is element and not before.elements[-1].tail


def _is_lowered(element: HtmlElement, tag: str) -> bool:
    return (
        tag == "sub"
        or "subscript" in classes_of(element)
        or _LOWERED_STYLE.search(element.get("style") or "") is not None
    )


_A_UNIT_OR_A_LETTER_OF_A_SUM: Final = re.compile(
    r"(?:\d\s*|/\s?|\bper\s)(?:[kcdm\u00b5\u03bcn]?m|ft|in|mi|yds?|s|sec|hr?|miles?|feet|met(?:er|re)s?)\Z|"
    r"[=+*\u00d7\u00b7]\s*[A-Za-z]{1,3}\Z"
)
"""What a 2 after it is a power of, though a word may end so: "90 km", "E = mc"."""


_OPENS_A_FRACTION: Final = re.compile(rf"\s*[{SLASH}]\s*\d")
"""What follows the 1 of "1/2 of the water" on a page that raises it alone."""
_INSIDE_A_SENTENCE: Final = re.compile(r"[\w,;:(]\s+\Z")
"""A space after a word. The 1 of "used 1H spectra" touches only what follows it, so it is no mark."""


def _may_be_notes(raised: Sequence[_Raised]) -> Iterator[RaisedNumber]:
    """The raised numbers that no rule reads as powers, and whether one may still be one."""
    reading = RaisedReading(raised)
    for at, one in enumerate(raised):
        after, numbers = reading.after[at], numbers_in(one.text)
        if not numbers or one.has_a_lowered_number or reading.is_a_power(at):
            continue
        if not one.is_marked and (
            _OPENS_A_FRACTION.match(one.following) is not None
            or (_INSIDE_A_SENTENCE.search(one.line) is not None and one.following[:1].isalpha())
            or after in {After.NUMBER, After.TEN, After.SUM, After.SYMBOL}
            or is_a_unit(one)
            or _A_UNIT_OR_A_LETTER_OF_A_SUM.search(one.line) is not None
        ):
            continue
        yield RaisedNumber(
            one.elements[0],
            numbers,
            has_a_link=one.is_marked,
            may_be_a_power=not one.is_marked and after not in {After.WORDS, After.NOTHING},
        )


def _read(raised: Sequence[_Raised]) -> Iterator[_Found]:
    reading = RaisedReading(raised)
    for at, one in enumerate(raised):
        is_power = reading.is_a_power(at)
        if one.lowered is not None and not one.is_marked and one.line[-1:].isdigit():
            yield _the_rest_of_a_mixed_number(one, one.lowered)
        elif is_power is not None:
            written = f"^{one.text}" if is_power else None
            mark = Mark(MarkKind.RAISED_NUMBER, written, (), len(one.text), on_page=one.text)
            yield _Found(mark, tuple(one.elements))


def _the_rest_of_a_mixed_number(top: _Raised, bottom: HtmlElement) -> _Found:
    """The "3/4" of a "5 3/4" a page shows as 5, a raised 3, a slash and a lowered 4, all in one element."""
    said = f"{top.text}/{shown_text(bottom)}"
    raised = top.elements[0]
    _blank_between(raised, bottom)
    take_out(bottom)
    for child in list(raised):
        raised.remove(child)
    raised.text = said
    mark = Mark(MarkKind.RAISED_NUMBER, f" {said}", (), len(said), also=(f"-{said}",), on_page=said)
    return _Found(mark, (raised,))


def _blank_between(first: HtmlElement, last: HtmlElement) -> None:
    """Take out the text between two elements of one line, `first` before `last`."""
    element = first
    while True:
        element.tail = None
        following = element.getnext()
        if following is None:
            element = parent_of(element)
            continue
        while following is not last and last in following.iterdescendants():
            following.text = None
            following = following[0]
        if following is last:
            return
        for inside in following.iter():
            inside.text = None
            if inside is not following:
                inside.tail = None
        element = following

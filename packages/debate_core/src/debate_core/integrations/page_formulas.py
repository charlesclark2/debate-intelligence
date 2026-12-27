"""The formulas and raised numbers of a page, and how each reads in plain characters (v1-e09-t75).

An extractor joins a raised number to the number before it, "1.05" and "8" as "1.058", and drops most
formulas. Two uses, one reading of the page:

* :func:`write_plainly` puts each into the page in plain characters before a library extracts it;
* :func:`mark_page` puts a :class:`Mark` in the place of each, for the check of a card's passage.

## Formulas

A page may hold one formula two or three times: to see, for a screen reader, and as its TeX. All of them
are one :class:`Mark`, written once, from the first that plain characters can say
(:mod:`~debate_core.integrations.formula_text`): its MathML, its TeX note, its label, its alt text. The
markup read is MathML, KaTeX, MathJax 2, MathJax 3, MathJax drawn by a server, MathJax's scripts, an image
that is a formula, and TeX typed into the page. One that cannot be said is never guessed: its own TeX stays
in the text, if the page has it, and nothing of ours takes its place.

## Raised numbers

`10<sup>4</sup>` is "10^4", and `ended.<sup>12</sup>` is a note. What the number stands after decides, with
what the page says about it (:class:`_Reading`):

* one the page marks as a note is a note: a link of its own, or a note's name or role;
* one after a word, a full stop or a comma is a note, or a unit's power, and is left alone;
* one after a number, a bracket around a sum, or a symbol is a power, unless it may go on the count of the
  page's unmarked notes or stands after a year. Then nobody can tell: it is left alone, and it is named.

An ordinal's ending and a lowered number are not raised numbers here.
"""

from __future__ import annotations

import copy
import re
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass, field
from enum import Enum, auto
from functools import partial
from typing import Final, cast

from lxml import etree

from debate_core.integrations.formula_text import (
    CannotSay,
    label_in_plain_text,
    mathml_in_plain_text,
    tex_in_plain_text,
)
from debate_core.integrations.page_markup import HtmlElement

__all__ = ["Mark", "MarkKind", "is_written_formula", "mark_number", "mark_page", "write_plainly"]

_WRITTEN: Final = "data-written-formula"
_MARKED: Final = "data-marked-formula"
_TYPED: Final = "data-typed-formula"

_BLOCKS: Final = frozenset(
    {
        "address", "article", "aside", "blockquote", "body", "br", "center", "dd", "details", "dialog", "div",
        "dl", "dt", "fieldset", "figcaption", "figure", "footer", "form", "h1", "h2", "h3", "h4", "h5", "h6",
        "header", "hr", "html", "li", "main", "nav", "ol", "p", "section", "table", "tbody", "td", "tfoot",
        "th", "thead", "tr", "ul",
    }
)  # fmt: skip
_NOT_SHOWN: Final = frozenset(
    {"head", "script", "style", "noscript", "template", "textarea", "select", "title", "desc", "metadata"}
)
_NOT_TEX: Final = _NOT_SHOWN | {"code", "pre", "kbd", "samp", "math", "svg"}
_CAN_BE_HOLLOW: Final = frozenset(
    {
        "a", "abbr", "b", "bdi", "bdo", "big", "cite", "code", "del", "dfn", "em", "font", "i", "img", "ins",
        "kbd", "mark", "picture", "q", "s", "samp", "small", "source", "span", "strike", "strong", "sub",
        "sup", "svg", "time", "tt", "u", "var",
    }
)  # fmt: skip
"""What may stand in a sentence and show no words."""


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
class _Found:
    mark: Mark
    elements: tuple[HtmlElement, ...]
    """Its copies on the page, side by side."""


def write_plainly(tree: HtmlElement) -> HtmlElement:
    """A copy of `tree` for a library to read, or `tree` itself when nothing in it changes.

    Every formula and power is in plain characters, in its own place, and an element that shows no words is
    gone from the middle of a sentence, which the library would end there (:func:`_drop_hollow_elements`).
    """
    page = copy.deepcopy(tree)
    found = _find(page)
    for one in found:
        if one.mark.is_formula:
            _write_formula(one)
        elif one.mark.written is not None:
            _add_before(one.elements[0], one.mark.written[0])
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
    return [*formulas, *_raised_numbers(tree, inside)]


# --------------------------------------------------------------------------------------------
# The tree
# --------------------------------------------------------------------------------------------


def _tag(element: HtmlElement) -> str | None:
    tag = cast(object, element.tag)  # a comment's tag is a function; the stubs say str
    return tag.rpartition("}")[2].lower() if isinstance(tag, str) else None


def _classes(element: HtmlElement) -> set[str]:
    return set((element.get("class") or "").split())


_ZERO_WIDTH: Final = re.compile("[\u200b\u2060\ufeff\u00ad]")


def _shown_pieces(element: HtmlElement, *, spoken: bool = False) -> Iterator[str]:
    """An element's text, piece by piece; `spoken` leaves out what a page hides from a screen reader."""
    if _tag(element) is None or _tag(element) in _NOT_SHOWN:
        return
    if spoken and element.get("aria-hidden") == "true":
        return
    yield _ZERO_WIDTH.sub("", element.text or "")
    for child in element:
        yield from _shown_pieces(child, spoken=spoken)
        yield _ZERO_WIDTH.sub("", child.tail or "")


def _shown_text(element: HtmlElement) -> str:
    """An element's words, without the space around them."""
    return "".join(_shown_pieces(element)).strip()


def _says_only(element: HtmlElement, text: str) -> bool:
    """Whether an element says `text` and nothing more, but for brackets around it."""
    said = ""
    for piece in _shown_pieces(element):  # no further than it takes: it may be the whole article
        said += piece
        if len(said.strip("[]() \n\t")) > len(text):
            return False
    return said.strip("[]() \n\t") == text.strip("[]() \n\t")


def _parent(element: HtmlElement) -> HtmlElement:
    parent = element.getparent()
    assert parent is not None, "what is inside a sentence is inside an element"
    return parent


def _add_before(element: HtmlElement, text: str) -> None:
    previous = element.getprevious()
    if previous is not None:
        previous.tail = (previous.tail or "") + text
    else:
        parent = _parent(element)
        parent.text = (parent.text or "") + text


def _remove(element: HtmlElement, instead: str = "") -> None:
    """Take an element out and leave the text after it."""
    _add_before(element, instead + (element.tail or ""))
    element.tail = None
    _parent(element).remove(element)


def _replace(elements: Sequence[HtmlElement], instead: HtmlElement) -> None:
    elements[0].addprevious(instead)
    instead.tail = elements[-1].tail
    for element in elements:
        element.tail = None
        _parent(element).remove(element)


def _write_formula(one: _Found) -> None:
    text = one.mark.written
    if text is None and one.mark.tex:
        text = one.mark.tex[0]
        text = text if text.startswith(("\\(", "\\[", "$")) else f"\\({text}\\)"
    span = etree.Element("span", {_WRITTEN: ""})
    span.text = text
    _replace(one.elements, span)
    if text is None:
        _remove(span)
    else:
        _keep_apart(span, text)


_ENDS_IN_A_SCRIPT: Final = re.compile(r"[\^_][-+\u2212\u2013]?[^\W_][^\s^_()]*\Z")


def _keep_apart(element: HtmlElement, written: str) -> None:
    """A space after a power that a letter or a digit follows: a note's "5" after "1.05^8" is not its.

    A digit after the fraction of a mixed number is not its either.
    """
    following = _character_after(element)
    if (
        following.isdigit()
        if written[0] == " "
        else _ENDS_IN_A_SCRIPT.search(written) and following.isalnum()
    ):
        element.tail = " " + (element.tail or "")


def _character_after(element: HtmlElement) -> str:
    """The first character shown after an element, in the same block; empty when there is none."""
    while True:
        text = _ZERO_WIDTH.sub("", element.tail or "")
        if text:
            return text[0]
        following = element.getnext()
        if following is None:
            following = element.getparent()
            if following is None or _tag(following) in _BLOCKS:
                return ""
        elif _tag(following) in _BLOCKS:
            return ""
        elif text := next(filter(None, _shown_pieces(following)), ""):
            return text[0]
        element = following


def _drop_hollow_elements(page: HtmlElement) -> bool:
    """Take out each element that shows no words and has words after it in its sentence.

    trafilatura deletes an empty `b`, `i` or `span` with the text after it, and ends a paragraph at a drawing.
    """
    elements = list(page.iter())
    hollow: set[HtmlElement] = set()
    for element in reversed(elements):  # a child before its parent
        if _tag(element) == "svg":
            is_hollow = not _shown_text(element)
        else:
            is_hollow = (
                _tag(element) in _CAN_BE_HOLLOW
                and not (element.text or "").strip()
                and all(
                    (child in hollow or _tag(child) is None) and not (child.tail or "").strip()
                    for child in element
                )
            )
        if is_hollow:
            hollow.add(element)
    dropped = False
    for element in reversed(elements):  # the last of two in a row gives the first its text, and then goes it
        if element in hollow and (element.tail or "").strip() and _parent(element) not in hollow:
            has_space = any(str(piece).isspace() for piece in element.itertext())
            _remove(element, " " if has_space else "")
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
        if _tag(element) in _NOT_TEX:
            return
        children = list(element)
        if _tag(element) is not None:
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
        if child in taken or _tag(child) is None:
            continue
        elements = _copies_of_one_formula(child)
        mark = _formula(elements) if elements else None
        if mark is not None:
            taken.update(elements)
            yield _Found(mark, elements)
        elif _tag(child) not in _NOT_SHOWN:
            yield from _formulas(child)


def _copies_of_one_formula(element: HtmlElement) -> tuple[HtmlElement, ...]:
    """The element, with what stands beside it for the same formula; empty for one that is no formula."""
    tag, classes = _tag(element), _classes(element)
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
    if _MATHJAX_PREVIEW in _classes(element):
        return 0
    if _classes(element) & _MATHJAX:
        return 1
    return 2 if _tag(element) == "script" and _MATH_SCRIPT.match(element.get("type") or "") else None


def _is_a_formulas_image(image: HtmlElement) -> bool:
    if _classes(image) & _IMAGE_CLASSES or _IMAGE_SOURCE.search(image.get("src") or ""):
        return True
    alt = image.get("alt") or ""
    return _FORMULA_SIGN.search(alt) is not None and _said(partial(label_in_plain_text, alt)) is not None


def _is_text_in_a_formulas_role(element: HtmlElement) -> bool:
    """Whether a formula's role is all that makes an element one, and it holds text a page shows and says."""
    return (
        element.get("role") == "math"
        and _tag(element) not in {"math", "mjx-container", "svg", "img"}
        and not _classes(element) & {"katex", _WIKI, _MATHJAX_PREVIEW, *_MATHJAX}
        and any(any(map(str.isalnum, piece)) for piece in _shown_pieces(element, spoken=True))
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
        tag = _tag(element)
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

_RAISED_STYLE: Final = re.compile(r"vertical-align:\s*super", re.IGNORECASE)
_LOWERED_STYLE: Final = re.compile(r"vertical-align:\s*sub(?!\w)", re.IGNORECASE)
_LONGEST_NOTE_NUMBER: Final = 4
_NUMBER: Final = re.compile(r"([-+\u2212\u2013]?)(\d{1,3}(?:,\d{3})+|\d+)(\.\d+)?")
_ONE_LETTER: Final = re.compile(r"(?!o\Z)[-+\u2212]?\d*[i-zN](?:[-+\u2212]\d+)?")
"""A power such as n or t+1. The letters before i are what tables number their notes with; o is a degree."""
_SLASH: Final = "/\u2044\u2215"
_A_FRACTION: Final = re.compile(rf"\d*[\u00bc-\u00be\u2150-\u215e]|\d+[{_SLASH}]\d+")
"""Raised whole after a number: a power, or the rest of a mixed number."""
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
_RAISED_BEFORE: Final = "\ufffc"
"""Stands in a line for a raised number before another."""
_FORMULA_BEFORE: Final = "\ufffb"
_A_RAISED_NUMBER_AND_A_SLASH: Final = re.compile(rf"{_RAISED_BEFORE}\s*[{_SLASH}]\s*\Z")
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


class _Lines:
    """Walks a page once and collects its raised texts, each with the line before it."""

    def __init__(self, formulas: set[HtmlElement]) -> None:
        self._formulas = formulas
        self._line = ""
        self.raised: list[_Raised] = []

    def walk(self, element: HtmlElement) -> None:
        tag = _tag(element)
        if tag is None or tag in _NOT_SHOWN:
            return
        if element in self._formulas:
            self._line += _FORMULA_BEFORE
            return
        if _is_raised(element, tag):
            self._add(element)
            return
        if _is_lowered(element, tag) and _A_RAISED_NUMBER_AND_A_SLASH.search(_ZERO_WIDTH.sub("", self._line)):
            top = self.raised[-1]
            if top.text.isdecimal() and _shown_text(element).isdecimal():
                top.lowered = element
        is_block = tag in _BLOCKS
        if is_block:
            self._line = ""
        self._line += element.text or ""
        for child in element:
            self.walk(child)
            self._line = (self._line + (child.tail or ""))[-_LONGEST_LINE:]
        if is_block:
            self._line = ""

    def _add(self, element: HtmlElement) -> None:
        text = _shown_text(element)
        if not text:
            return
        line = _ZERO_WIDTH.sub("", self._line)
        before = self.raised[-1] if self.raised and line.endswith(_RAISED_BEFORE) else None
        if before is not None and before.text in {"-", "+", "\u2212", "\u2013"} and _touch(before, element):
            before.elements.append(element)  # a page may raise a sign and its number one by one
            before.text += text
        else:
            self.raised.append(
                _Raised(
                    [element],
                    text,
                    line,
                    is_marked=_is_marked_as_a_note(element, text),
                    is_in_a_formula=any(above.get("role") == "math" for above in element.iterancestors()),
                )
            )
        self._line += _RAISED_BEFORE


def _touch(before: _Raised, element: HtmlElement) -> bool:
    return before.elements[-1].getnext() is element and not before.elements[-1].tail


def _is_raised(element: HtmlElement, tag: str) -> bool:
    return (
        tag == "sup"
        or "superscript" in _classes(element)
        or _RAISED_STYLE.search(element.get("style") or "") is not None
    )


def _is_lowered(element: HtmlElement, tag: str) -> bool:
    return (
        tag == "sub"
        or "subscript" in _classes(element)
        or _LOWERED_STYLE.search(element.get("style") or "") is not None
    )


def _is_marked_as_a_note(element: HtmlElement, text: str) -> bool:
    around: list[HtmlElement] = []
    for above in element.iterancestors():
        if _tag(above) in _BLOCKS or not _says_only(above, text):
            break  # a link around the whole sum marks no note
        around.append(above)
    return any(
        _tag(one) in {"a", "button"}
        or one.get("role") in {"doc-noteref", "doc-footnote", "doc-endnote"}
        or _A_NOTES_NAME.search(f"{one.get('class') or ''} {one.get('id') or ''}") is not None
        or any(_A_NOTES_ATTRIBUTE.search(str(name)) for name in one.attrib)
        for one in (*element.iter(), *around)
        if _tag(one) is not None
    )


class _After(Enum):
    """What a raised text stands after."""

    NOTHING = auto()
    NUMBER = auto()
    TEN = auto()
    NOT_RAISED = auto()
    """A number no formula raises, so a note's is likelier: a year, a price, a day, a label."""
    SUM = auto()
    """A closing bracket around what a formula raises: a decimal, or a sum of numbers and single letters."""
    BRACKET = auto()
    SYMBOL = auto()
    """What a formula raises: a Greek letter, a closing bar, infinity."""
    LETTER = auto()
    SIGN = auto()
    WORDS = auto()


_TEN: Final = re.compile(r"(?<![\d.,])10\Z")
_YEAR_OR_PRICE: Final = re.compile(r"(?:(?<![\d.,])(?:1[5-9]|20)\d\d|[$\u20ac\u00a3]\s?[\d.,]*\d)\Z")
_MONTHS: Final = (
    r"Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|June?|July?|Aug(?:ust)?|Sept?(?:ember)?|Oct(?:ober)?|"
    r"Nov(?:ember)?|Dec(?:ember)?"
)
_LABELS: Final = (
    r"(?i:fig(?:ure)?s?|tab(?:le)?s?|charts?|sec(?:tion|t)?s?|ch(?:apter|ap)?s?|pages?|pp?(?=\.))|"
    r"Parts?|Articles?|Art|Title|Volume|Vol|Nos?(?=\.)|Equations?|Eqs?|Appendix|App|Annex|Exhibit|Box|Step|Phase|"
    r"Item|Rule|Act|Amendment|Resolution|Proposition"
)
_A_DAY_OR_LABEL: Final = re.compile(
    rf"(?:\b(?:{_MONTHS}|{_LABELS})(?:\.\s*|\s+)|\u00a7\s*)[\d.]*\d"
    r"(?:(?:\s*[,&\u2013-]\s*|\s+(?:and|or|to)\s+)[\d.]*\d)*\Z"
)
"""The number, or the last of several: "September 11", "Fig. 3.2", "pages 12 and 13"."""
_OF_WHOLE_NUMBERS: Final = re.compile(
    r"\d[/:\u2010\u2011\u2013-]\d+\Z|(?:[A-Z]|[^\W\d_]{2})[\u2010\u2011-]?\d+\Z"
)
"""A date, a time, a range or a name: "9/11", "10:30", "45-50", "COVID-19"."""
_SYMBOL: Final = re.compile("(?<![^\\W\\d_])[\u0370-\u03ff]\\Z|[|\u2016\u221e\u2202\u2207]\\Z")
_LETTER: Final = re.compile(r"(?<![\w'\u2019])[A-Za-z]\Z")
_SIGN: Final = re.compile("[<>=+$\u20ac\u00a3\u00b0\u2122\u00ae\u00d7\u00f7\u2248]\\Z")
_BRACKETED: Final = re.compile(r"[(\[{]([^()\[\]{}]*(?:\([^()]*\)[^()\[\]{}]*)*)[)\]}]\Z")
_DECIMAL: Final = re.compile(r"\d*\.\d+")
_HAS_A_SIGN_OF_A_SUM: Final = re.compile(r"[+*/\u2212\u2013\u00d7\u00b7\u00f7-]")
_IS_NO_SUM: Final = re.compile(
    r"[^\W\d_]{2}|[%=<>\u2264\u2265\u2248\u2260~\u00b1$\u20ac\u00a3;:]|,(?!\d{3}(?!\d))|[A-Z][\u2010\u2011-]\d"
)
"""A word, a share, a price, a list, or what a text says of a number: "(n = 45)"."""
_ONE_NUMBER: Final = re.compile(r"[-+\u2212\u2013]?\s*[\d.]+")
_WHOLE_BY_WHOLE: Final = re.compile(r"\d+(?:\s*[-\u2010-\u2015\u2212/]\s*\d+)+")
_RANGE: Final = re.compile(r"(\d*\.?\d+)\s*[-\u2010-\u2015\u2212]\s*(\d*\.?\d+)")


def _is_a_sum(inside: str) -> bool:
    """Whether what brackets hold is what a formula raises: "(0.99)", "(1 + r)", "(1 - 0.1)", "(v/c)"."""
    inside = inside.strip()
    if _DECIMAL.fullmatch(inside):
        return True
    span = _RANGE.fullmatch(inside)
    return (
        _HAS_A_SIGN_OF_A_SUM.search(inside) is not None
        and _IS_NO_SUM.search(inside) is None
        and _ONE_NUMBER.fullmatch(inside) is None
        and _WHOLE_BY_WHOLE.fullmatch(inside) is None
        and (span is None or float(span[1]) > float(span[2]))  # "1.1-1.4" is a range, and "1 - 0.1" is not
    )


def _what_is_before(line: str) -> _After:
    line = line.rstrip("\u00a0") if line.endswith("\u00a0") else line
    if not line.strip():
        return _After.NOTHING
    if line[-1].isdigit():
        if _A_DAY_OR_LABEL.search(line):
            return _After.NOT_RAISED
        if _TEN.search(line):  # "$10^9" too
            return _After.TEN
        is_name = _YEAR_OR_PRICE.search(line) or _OF_WHOLE_NUMBERS.search(line)
        return _After.NOT_RAISED if is_name else _After.NUMBER
    if line[-1] in ")]}":
        inside = _BRACKETED.search(line)
        if line[-1] == "]" and inside is not None and inside[1].strip().isdigit():
            return _After.WORDS  # "[11]" is a note
        return _After.SUM if inside is not None and _is_a_sum(inside[1]) else _After.BRACKET
    for pattern, kind in ((_SYMBOL, _After.SYMBOL), (_LETTER, _After.LETTER), (_SIGN, _After.SIGN)):
        if pattern.search(line):
            return kind
    return _After.WORDS


_A_UNIT: Final = re.compile(r"(?:\d\s|/\s?)m\Z")


def _is_a_unit(one: _Raised) -> bool:
    """Whether it is the 2 of "1,200 m²" or "kg/m²", which reads "m2" as "km²" reads "km2"."""
    return one.text in {"2", "3"} and _A_UNIT.search(one.line) is not None


_A_WHOLE_NUMBER: Final = re.compile(r"(?<![\d.])(?:\d{1,3}(?:,\d{3})+|\d+)\Z")
_A_DENOMINATOR: Final = re.compile(rf"\s*[{_SLASH}]\s*(\d{{1,3}})(?![\d.,]*\d)")


def _may_be_a_mixed_number(one: _Raised, plain: int) -> bool:
    """Whether "5³/4" may be five and three quarters, on a page that does not lower the 4."""
    under = _A_DENOMINATOR.match(one.elements[-1].tail or "")
    return under is not None and plain < int(under[1]) and _A_WHOLE_NUMBER.search(one.line) is not None


class _Reading:
    """Which raised numbers are powers, which may be, and which are notes, by all of the page's.

    The unmarked notes of a page count up. A number that goes on that count is one of them, or may be. The
    marked ones say nothing here: a page that links its notes links them all.
    """

    def __init__(self, raised: Sequence[_Raised]) -> None:
        self._raised = raised
        self._after = [_what_is_before(one.line) for one in raised]
        self._numbers = [
            int(one.text)
            if one.text.isascii()
            and one.text.isdigit()
            and len(one.text) <= _LONGEST_NOTE_NUMBER
            and not one.is_marked
            and one.lowered is None
            and not _is_a_unit(one)
            else None
            for one in raised
        ]
        notes = [
            number if after is _After.WORDS else None
            for number, after in zip(self._numbers, self._after, strict=True)
        ]
        self._notes = {number for number in notes if number is not None}
        self._note_before = _last_before(notes)
        self._note_after = _last_before(notes[::-1])[::-1]
        self._count_before = _counted_before(notes, self._numbers, 1)
        self._count_after = _counted_before(notes[::-1], self._numbers[::-1], -1)[::-1]
        self._counted_to = self._all_seen_from_one()

    def read(self) -> Iterator[_Found]:
        for at, one in enumerate(self._raised):
            is_power = None if one.is_marked else self._is_a_power(at, one)
            if one.lowered is not None and not one.is_marked and one.line[-1:].isdigit():
                yield _the_rest_of_a_mixed_number(one, one.lowered)
            elif is_power is not None:
                written = f"^{one.text}" if is_power else None
                mark = Mark(MarkKind.RAISED_NUMBER, written, (), len(one.text), on_page=one.text)
                yield _Found(mark, tuple(one.elements))

    def _is_a_power(self, at: int, one: _Raised) -> bool | None:
        """True, or False for one that may be a note; None for a note, and for one to leave alone."""
        after = self._after[at]
        if one.is_in_a_formula and one.lowered is None and _NUMBER.fullmatch(one.text):
            return True
        if after in {_After.WORDS, _After.NOTHING}:
            return None
        if one.lowered is not None:
            return None if one.line[-1].isspace() else False  # "x" and a fraction that touches it
        if _is_a_unit(one):
            return None
        if _NUMBER.fullmatch(one.text) is None:
            may_be = (
                after in {_After.NUMBER, _After.TEN, _After.SUM} and _ONE_LETTER.fullmatch(one.text)
            ) or (after not in {_After.LETTER, _After.SIGN} and _A_FRACTION.fullmatch(one.text))
            return False if may_be else None
        plain = self._numbers[at]
        if plain is None:  # a sign, a comma or a point is in no note's number
            return after not in {_After.LETTER, _After.BRACKET, _After.SIGN}
        if self._goes_on_the_count(at, plain) and after not in {
            _After.NUMBER,
            _After.TEN,
            _After.NOT_RAISED,
        }:
            return None
        if after in {_After.NOT_RAISED, _After.BRACKET, _After.SIGN, _After.LETTER} or plain < 2:
            return False
        if after is _After.TEN:
            return not self._is_in_the_count(at, plain)
        return not (
            self._is_in_the_count(at, plain)
            or plain in self._notes
            or plain <= self._counted_to[at] + 1
            or _may_be_a_mixed_number(one, plain)
        )

    def _goes_on_the_count(self, at: int, number: int) -> bool:
        return self._note_before[at] == number - 1 or self._note_after[at] == number + 1

    def _is_in_the_count(self, at: int, number: int) -> bool:
        """Whether it goes on the count, notes after numbers among them, or lies between two notes."""
        before, after = self._note_before[at], self._note_after[at]
        return (
            self._count_before[at] == number - 1
            or self._count_after[at] == number + 1
            or (before is not None and after is not None and before < number < after)
        )

    def _all_seen_from_one(self) -> list[int]:
        """For each raised text, how far the numbers before it count from 1 with none left out."""
        seen: set[int] = set()
        counted_to, upto = 0, list[int]()
        for number in self._numbers:
            upto.append(counted_to)
            if number is not None:
                seen.add(number)
            while counted_to + 1 in seen:
                counted_to += 1
        return upto


def _last_before(notes: Sequence[int | None]) -> list[int | None]:
    """For each place, the last note's number before it."""
    last: int | None = None
    found: list[int | None] = []
    for note in notes:
        found.append(last)
        last = note if note is not None else last
    return found


def _counted_before(
    notes: Sequence[int | None], numbers: Sequence[int | None], step: int
) -> list[int | None]:
    """As :func:`_last_before`, but the next number is on a count of notes whatever it stands after."""
    last: int | None = None
    found: list[int | None] = []
    for note, number in zip(notes, numbers, strict=True):
        found.append(last)
        if note is not None or (last is not None and number == last + step):
            last = number
    return found


def _the_rest_of_a_mixed_number(top: _Raised, bottom: HtmlElement) -> _Found:
    """The "3/4" of a "5 3/4" a page shows as 5, a raised 3, a slash and a lowered 4, all in one element."""
    said = f"{top.text}/{_shown_text(bottom)}"
    raised = top.elements[0]
    _blank_between(raised, bottom)
    _remove(bottom)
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
            element = _parent(element)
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


def _raised_numbers(tree: HtmlElement, formulas: set[HtmlElement]) -> Iterator[_Found]:
    lines = _Lines(formulas)
    lines.walk(tree)
    return _Reading(lines.raised).read()

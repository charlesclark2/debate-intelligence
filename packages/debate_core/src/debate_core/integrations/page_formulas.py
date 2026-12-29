"""The formulas and raised numbers of a page, and how each reads in plain characters (v1-e09-t75).

An extractor joins a raised number to the number before it, "1.05" and "8" as "1.058", and drops most
formulas. Two uses, one reading of the page:

* :func:`write_plainly` puts each into the page in plain characters before a library extracts it;
* :func:`mark_page` puts a :class:`~debate_core.integrations.document_marks.Mark` in the place of each, for
  the check of a card's passage.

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
from typing import Final, cast

from lxml import etree

from debate_core.integrations.document_marks import Mark, MarkKind
from debate_core.integrations.formula_text import (
    CannotSay,
    label_in_plain_text,
    mathml_in_plain_text,
    tex_in_plain_text,
)
from debate_core.integrations.page_markup import HtmlElement
from debate_core.integrations.raised_numbers import (
    RAISED_BEFORE,
    SLASH,
    RaisedReading,
    needs_a_space_after,
)

__all__ = ["is_written_formula", "mark_number", "mark_page", "write_plainly"]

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
                    is_marked=_is_marked_as_a_note(element, text),
                    is_in_a_formula=any(above.get("role") == "math" for above in element.iterancestors()),
                )
            )
        self._line += RAISED_BEFORE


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
    return _read(lines.raised)

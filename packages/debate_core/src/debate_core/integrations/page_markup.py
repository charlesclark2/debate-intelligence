"""A web page's bytes as text, its text as a tree, and what an element of it shows (v1-e04-t04; its own
module since v1-e09-t44).

The bytes are decoded strictly, by their byte-order mark, else the `Content-Type` charset, else the page's
own `<meta charset>`, else UTF-8, with the WHATWG reading of `iso-8859-1` and `ascii` as windows-1252. No
character is ever guessed or replaced: a page that does not decode, or does not parse, raises
:class:`~debate_core.retrieval.extraction.UnreadableDocument`.
"""

from __future__ import annotations

import codecs
import re
from collections.abc import Iterator
from typing import Final, cast

from lxml import etree

from debate_core.retrieval.extraction import UnreadableDocument

__all__ = [
    "BLOCKS",
    "NOT_SHOWN",
    "ZERO_WIDTH",
    "HtmlElement",
    "add_before",
    "classes_of",
    "decode_page",
    "is_raised",
    "name_of",
    "parent_of",
    "parse_page",
    "says_only",
    "shown_pieces",
    "shown_text",
    "tag_of",
    "take_out",
]

_XML_DECLARATION: Final = re.compile(r"\A\s*<\?xml[^>]*\?>")
_META_CHARSET: Final = re.compile(rb"""<meta[^>]+charset\s*=\s*["']?\s*([A-Za-z0-9_.:-]+)""", re.IGNORECASE)
_HEADER_CHARSET: Final = re.compile(r"""charset\s*=\s*["']?([A-Za-z0-9_.:-]+)""", re.IGNORECASE)
_WINDOWS_1252_LABELS: Final = frozenset(
    {"iso-8859-1", "iso8859-1", "latin1", "latin-1", "l1", "us-ascii", "ascii", "windows-1252", "cp1252"}
)
_BOMS: Final = (
    (codecs.BOM_UTF8, "utf-8"),
    (codecs.BOM_UTF16_LE, "utf-16-le"),
    (codecs.BOM_UTF16_BE, "utf-16-be"),
)

#: One element of a parsed page. lxml publishes no non-underscored name for it (as in docx_parser).
type HtmlElement = etree._Element  # pyright: ignore[reportPrivateUsage]


def decode_page(body: bytes, content_type: str | None) -> str:
    """The page's text, without an XML declaration; raises `UnreadableDocument` when it does not decode."""
    return _XML_DECLARATION.sub("", _decode_body(body, content_type))


def _decode_body(body: bytes, content_type: str | None) -> str:
    for bom, encoding in _BOMS:
        if body.startswith(bom):
            return _strict_decode(body[len(bom) :], encoding)
    declared = _HEADER_CHARSET.search(content_type or "")
    meta = _META_CHARSET.search(body[:2048])
    label = (declared[1] if declared else meta[1].decode("ascii") if meta else "utf-8").lower()
    return _strict_decode(body, "cp1252" if label in _WINDOWS_1252_LABELS else label)


def _strict_decode(body: bytes, encoding: str) -> str:
    try:
        return body.decode(encoding, errors="strict")
    except LookupError as error:
        raise UnreadableDocument(f"the page names an unknown character encoding ({encoding})") from error
    except UnicodeDecodeError as error:
        raise UnreadableDocument(f"the page is not valid {encoding}; no character is guessed") from error


def parse_page(markup: str) -> HtmlElement:
    try:
        tree = etree.fromstring(markup, etree.HTMLParser()) if markup.strip() else None
    except (etree.LxmlError, ValueError) as error:
        raise UnreadableDocument(f"the page could not be parsed ({type(error).__name__})") from error
    # lxml answers None, not an error, for markup with no element in it at all.
    return tree if tree is not None else etree.fromstring("<html><body></body></html>", etree.HTMLParser())


# --------------------------------------------------------------------------------------------
# What an element shows
# --------------------------------------------------------------------------------------------

BLOCKS: Final = frozenset(
    {
        "address", "article", "aside", "blockquote", "body", "br", "center", "dd", "details", "dialog", "div",
        "dl", "dt", "fieldset", "figcaption", "figure", "footer", "form", "h1", "h2", "h3", "h4", "h5", "h6",
        "header", "hr", "html", "li", "main", "nav", "ol", "p", "section", "table", "tbody", "td", "tfoot",
        "th", "thead", "tr", "ul",
    }
)  # fmt: skip
"""What ends a line of text."""
NOT_SHOWN: Final = frozenset(
    {"head", "script", "style", "noscript", "template", "textarea", "select", "title", "desc", "metadata"}
)
ZERO_WIDTH: Final = re.compile("[\u200b\u2060\ufeff\u00ad]")
_RAISED_STYLE: Final = re.compile(r"vertical-align:\s*super", re.IGNORECASE)


def tag_of(element: HtmlElement) -> str | None:
    tag = cast(object, element.tag)  # a comment's tag is a function; the stubs say str
    return tag.rpartition("}")[2].lower() if isinstance(tag, str) else None


def classes_of(element: HtmlElement) -> set[str]:
    return set((element.get("class") or "").split())


def name_of(element: HtmlElement) -> str:
    """An element's class and its id, which is what a page calls it."""
    return f"{element.get('class') or ''} {element.get('id') or ''}"


def shown_pieces(element: HtmlElement, *, spoken: bool = False) -> Iterator[str]:
    """An element's text, piece by piece; `spoken` leaves out what a page hides from a screen reader."""
    if tag_of(element) is None or tag_of(element) in NOT_SHOWN:
        return
    if spoken and element.get("aria-hidden") == "true":
        return
    yield ZERO_WIDTH.sub("", element.text or "")
    for child in element:
        yield from shown_pieces(child, spoken=spoken)
        yield ZERO_WIDTH.sub("", child.tail or "")


def shown_text(element: HtmlElement) -> str:
    """An element's words, without the space around them."""
    return "".join(shown_pieces(element)).strip()


def says_only(element: HtmlElement, text: str) -> bool:
    """Whether an element says `text` and nothing more, but for brackets around it."""
    said = ""
    for piece in shown_pieces(element):  # no further than it takes: it may be the whole article
        said += piece
        if len(said.strip("[]() \n\t")) > len(text):
            return False
    return said.strip("[]() \n\t") == text.strip("[]() \n\t")


def is_raised(element: HtmlElement) -> bool:
    return (
        tag_of(element) == "sup"
        or "superscript" in classes_of(element)
        or _RAISED_STYLE.search(element.get("style") or "") is not None
    )


# --------------------------------------------------------------------------------------------
# Changing a tree
# --------------------------------------------------------------------------------------------


def parent_of(element: HtmlElement) -> HtmlElement:
    parent = element.getparent()
    assert parent is not None, "what is inside a sentence is inside an element"
    return parent


def add_before(element: HtmlElement, text: str) -> None:
    previous = element.getprevious()
    if previous is not None:
        previous.tail = (previous.tail or "") + text
    else:
        parent = parent_of(element)
        parent.text = (parent.text or "") + text


def take_out(element: HtmlElement, instead: str = "") -> None:
    """Take an element out and leave the text after it."""
    add_before(element, instead + (element.tail or ""))
    element.tail = None
    parent_of(element).remove(element)

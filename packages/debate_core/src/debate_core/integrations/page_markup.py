"""A web page's bytes as text, and its text as a tree (v1-e04-t04; its own module since v1-e09-t44).

The bytes are decoded strictly, by their byte-order mark, else the `Content-Type` charset, else the page's
own `<meta charset>`, else UTF-8, with the WHATWG reading of `iso-8859-1` and `ascii` as windows-1252. No
character is ever guessed or replaced: a page that does not decode, or does not parse, raises
:class:`~debate_core.retrieval.extraction.UnreadableDocument`.
"""

from __future__ import annotations

import codecs
import re
from typing import Final

from lxml import etree

from debate_core.retrieval.extraction import UnreadableDocument

__all__ = ["HtmlElement", "decode_page", "parse_page"]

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

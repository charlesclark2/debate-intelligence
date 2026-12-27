"""A web page that shows its article as a PDF, and the site's own words around it (v1-e09-t70).

A journal's page may hold no article text: a frame shows the PDF, and beside it the site says how to open,
download and print one. An extractor takes those words for the article. Three questions are answered here:

* :func:`find_pdf`: does the page **show** a PDF (a frame whose type or address is a PDF's or a PDF
  viewer's) or **declare** one of its article (`citation_pdf_url`, a `<link>` of type PDF, a PDF in its
  JSON-LD)? An ordinary link to a PDF is neither: every site has some.
* :func:`without_help`, for such a page alone: the page without the blocks that only say how to use a PDF.
  They would otherwise be the article, or push its abstract out of it.
* :func:`may_be_only_an_abstract`: is the text kept from such a page an abstract by the page's own markup,
  or as short as one?

The help is told by its English words, so a page in another language keeps it. Which page is refused is
:class:`~debate_core.retrieval.access.AccessClassifier`'s to decide.
"""

from __future__ import annotations

import copy
import re
from collections.abc import Iterator, Sequence
from itertools import groupby
from typing import Any, Final, cast
from urllib.parse import unquote, urljoin, urlsplit

from debate_core.integrations.page_markup import HtmlElement
from debate_core.retrieval.extraction import ArticlePdf
from debate_core.retrieval.json_ld import json_ld_nodes
from debate_core.retrieval.passage_check import words_of

__all__ = ["SHORT_TEXT_CHARACTERS", "find_pdf", "help_characters", "may_be_only_an_abstract", "without_help"]

_PDF_TYPE: Final = "application/pdf"
_FRAMES: Final = frozenset({"iframe", "embed", "object"})
_PDF_ADDRESS: Final = re.compile(
    r"\.pdf(?:$|[?&#])|/pdf(?:$|[/?#])|/viewfile/|pdf\.?js|viewer\.html?\?(?:[^#]*&)?file=|"
    r"[?&]file=[^&]*(?:download|pdf)",
    re.IGNORECASE,
)
"""A PDF's address, or a viewer's, with nothing left percent-encoded. A journal names its PDF by a path such
as `/article/download/7/9`, which says nothing alone: the viewer given it does."""

_BLOCKS: Final = frozenset(
    {"p", "li", "div", "td", "dd", "h1", "h2", "h3", "h4", "h5", "h6", "section", "blockquote"}
)
_SENTENCE_END: Final = re.compile(r"(?<=[.!?])\s+")
_PDF_WORD: Final = re.compile(r"\bPDFs?\b", re.IGNORECASE)
_USING_A_FILE: Final = re.compile(
    r"\b(?:download\w*|open(?:s|ed)?|load(?:s|ed)?|view(?:er|ing)?|browser\w*|plug-?ins?|reader|print\w*|"
    r"display\w*|click\w*|full.?text)\b",
    re.IGNORECASE,
)
_LINKS_BACK: Final = re.compile(r"\brefbacks?\b", re.IGNORECASE)
_ABOUT_THE_BROWSER: Final = re.compile(
    r"\byour (?:web )?browser\b|\bplug-?ins?\b|\bdownload link\b|\bfull.?screen\b", re.IGNORECASE
)
_LONGEST_HELP: Final = 60
"""Words. A longer sentence says more than how to open a file."""

SHORT_TEXT_CHARACTERS: Final = 2500
"""A page's text no longer than this may be only an abstract, when its article is in a PDF.

Of the stored pages that show or declare a PDF, 17 hold only an abstract and 16 of those are this short. The
shortest text on any of the others is 14,825 characters (docs/data/pages-that-show-a-pdf.md)."""
_LONGEST_ABSTRACT: Final = 5000
"""Characters. No box is believed to be an abstract past this: some sites name the whole article's for one."""
_MOST_OF_THE_TEXT: Final = 0.75
_ABSTRACT: Final = re.compile("abstract", re.IGNORECASE)
_WHOLE_PAGE: Final = frozenset({"html", "body", "main", "article"})


def find_pdf(tree: HtmlElement, page_url: str) -> ArticlePdf | None:
    """The PDF `tree` shows or declares, with the address it declares, or None when it does neither."""
    declared = list(_declared(tree))
    if not declared and not any(_shows_a_pdf(frame) for frame in tree.iter(*_FRAMES)):
        return None
    return ArticlePdf(address=next(filter(None, (_link(address, page_url) for address in declared)), None))


def _shows_a_pdf(frame: HtmlElement) -> bool:
    if (frame.get("type") or "").strip().lower().startswith(_PDF_TYPE):
        return True
    address = frame.get("data") or frame.get("src") or frame.get("data-src") or ""
    return _PDF_ADDRESS.search(unquote(unquote(address))) is not None


def _declared(tree: HtmlElement) -> Iterator[str]:
    """Every PDF the page says its article has, as it gives its address: empty when it gives none."""
    for meta in tree.iter("meta"):
        address = (meta.get("content") or "").strip()
        if (meta.get("name") or "").strip().lower() == "citation_pdf_url" and address:
            yield address
    for link in tree.iter("link"):
        if (link.get("type") or "").strip().lower() == _PDF_TYPE:
            yield (link.get("href") or "").strip()
    scripts = (
        script.text
        for script in tree.iter("script")
        if (script.get("type") or "").strip().lower() == "application/ld+json" and script.text
    )
    for node in json_ld_nodes(scripts):
        yield from _declared_in(node)


def _declared_in(value: object) -> Iterator[str]:
    if isinstance(value, dict):
        node = cast(dict[str, Any], value)
        kinds = (node.get("encodingFormat"), node.get("fileFormat"))
        if any(isinstance(kind, str) and kind.strip().lower() == _PDF_TYPE for kind in kinds):
            address = node.get("contentUrl") or node.get("url")
            yield address.strip() if isinstance(address, str) else ""
        for child in node.values():
            yield from _declared_in(child)
    elif isinstance(value, list):
        for child in cast(list[object], value):
            yield from _declared_in(child)


def _link(address: str, page_url: str) -> str | None:
    """`address` as a link a person can open, or None."""
    try:
        whole = urljoin(page_url, address)
        parts = urlsplit(whole)
        usable = parts.scheme in {"http", "https"} and parts.hostname and parts.username is None
    except ValueError:
        return None
    return whole if address and usable and whole.isprintable() and " " not in whole else None


# --------------------------------------------------------------------------------------------
# The site's own words about the PDF
# --------------------------------------------------------------------------------------------


def _help_among(kinds: Sequence[int]) -> list[bool]:
    """Which of these, in page order, are help: a run of them with one that is about the PDF itself.

    A word on the browser is help beside a word on the PDF, and an article's own anywhere else.
    """
    marked: list[bool] = []
    for may_be, run in groupby(kinds, key=bool):
        members = list(run)
        marked += [may_be and 2 in members] * len(members)
    return marked


def _kind(sentence: str) -> int:
    """2 for a sentence about using a PDF or the links back to a page, 1 about the browser, else 0."""
    if len(sentence.split()) > _LONGEST_HELP:
        return 0
    if (_PDF_WORD.search(sentence) and _USING_A_FILE.search(sentence)) or _LINKS_BACK.search(sentence):
        return 2
    return 1 if _ABOUT_THE_BROWSER.search(sentence) else 0


def _sentences(text: str) -> list[str]:
    return [sentence for sentence in _SENTENCE_END.split(" ".join(text.split())) if sentence]


def help_characters(paragraphs: Sequence[str]) -> int:
    """How many characters of the kept text are still the site's words about its PDF."""
    sentences = [sentence for paragraph in paragraphs for sentence in _sentences(paragraph)]
    marked = _help_among([_kind(sentence) for sentence in sentences])
    return sum(len(sentence) for sentence, is_help in zip(sentences, marked, strict=True) if is_help)


def without_help(tree: HtmlElement) -> HtmlElement:
    """A copy of `tree` without the blocks that only say how to use its PDF, or `tree` when it has none."""
    page = copy.deepcopy(tree)
    blocks: list[HtmlElement] = []
    kinds: list[int] = []
    for block in _smallest_blocks(page):
        found = [_kind(sentence) for sentence in _sentences(_shown(block))]
        if found:
            blocks.append(block)
            kinds.append(0 if 0 in found else max(found))
    marked = _help_among(kinds)
    for block, is_help in zip(blocks, marked, strict=True):
        if is_help:
            _take_out(block)
    return page if any(marked) else tree


def _smallest_blocks(page: HtmlElement) -> list[HtmlElement]:
    return [
        block
        for block in page.iter(*_BLOCKS)
        if next(block.iterdescendants(*_BLOCKS), None) is None and block.getparent() is not None
    ]


def _shown(element: HtmlElement) -> str:
    """The element's text, a line break as a space, with no script, style or comment."""
    pieces: list[str] = []
    for part in element.iter():
        if isinstance(cast(object, part.tag), str) and part.tag not in {"script", "style"}:
            pieces += [" " if part.tag == "br" else "", part.text or ""]
        if part is not element:
            pieces.append(part.tail or "")
    return "".join(pieces)


def _take_out(block: HtmlElement) -> None:
    parent, before, after = block.getparent(), block.getprevious(), block.tail or ""
    assert parent is not None
    if before is not None:
        before.tail = (before.tail or "") + after
    else:
        parent.text = (parent.text or "") + after
    block.tail = None
    parent.remove(block)


# --------------------------------------------------------------------------------------------
# An abstract
# --------------------------------------------------------------------------------------------


def may_be_only_an_abstract(tree: HtmlElement, text: str) -> bool:
    """Whether `text`, kept from a page that shows or declares its article as a PDF, is an abstract by the
    page's own markup or as short as one. Never by a heading alone: whole articles have those too."""
    if find_pdf(tree, "") is None:
        return False
    if len(text) <= SHORT_TEXT_CHARACTERS:
        return True
    if len(text) > _LONGEST_ABSTRACT:
        return False
    abstract = " ".join(word for box in tree.iter() if _is_an_abstract(box) for word in words_of(_shown(box)))
    held = sum(len(kept) for kept in text.split("\n\n") if " ".join(words_of(kept)) in abstract)
    return held >= _MOST_OF_THE_TEXT * len(text)


def _is_an_abstract(box: HtmlElement) -> bool:
    if not isinstance(cast(object, box.tag), str) or box.tag in _WHOLE_PAGE:
        return False
    return any(_ABSTRACT.search(box.get(name) or "") for name in ("class", "id", "property", "role"))

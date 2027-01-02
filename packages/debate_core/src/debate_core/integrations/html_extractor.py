"""The HTML article extractor: trafilatura first, readability-lxml when it finds too little (v1-e04-t04).

:class:`TrafilaturaExtractor` implements the
:class:`~debate_core.application.ports.providers.ContentExtractor` port for web pages.

## How a page becomes paragraphs

1. **Refusals first.** A document that is not HTML raises
   :class:`~debate_core.retrieval.extraction.UnsupportedContentType`; more bytes than `max_bytes`
   raises :class:`~debate_core.retrieval.extraction.DocumentTooLarge`; a page whose schema.org markup
   says `isAccessibleForFree: false` raises
   :class:`~debate_core.retrieval.extraction.PaywallMarkerFound`. That is the one paywall marker read
   here, because it sits in the JSON-LD this extractor parses for hints anyway; the full list of
   markers, versioned, is the access classifier's (v1-e04-t03).
2. **Decoding without guessing.** The bytes are decoded strictly, by their byte-order mark, else the
   `Content-Type` charset, else the page's own `<meta charset>`, else UTF-8, with the WHATWG reading
   of `iso-8859-1` and `ascii` as windows-1252. A page that does not decode raises
   :class:`~debate_core.retrieval.extraction.UnreadableDocument`; no character is ever replaced.
   A page that shows or declares its article as a PDF loses the blocks that only say how to open one
   (`html-4`, v1-e09-t70), and its PDF is reported as `article_pdf`
   (:mod:`~debate_core.integrations.page_pdf`). No other page loses a word.
3. **trafilatura** finds the main text, favouring precision, with its own fallbacks off (`fast`),
   comments, tables, images and links left out. It decides where the article is.
4. **readability-lxml** runs when trafilatura's text is shorter than `minimum_characters`. Its text
   is used when it is longer; either way `fallback_used` is true, and `extractor_name` says which
   library's text was kept.
   Both libraries read the page with its formulas and powers in plain characters (`html-3`, v1-e09-t75):
   "1.05^8", where a browser raises the 8, and none lost
   (:func:`~debate_core.integrations.page_formulas.write_plainly`). The marks of the page's notes, the
   "157" after "by law.", are out of it (`html-5`, v1-e09-t21), by what
   :mod:`~debate_core.integrations.page_notes` says is one, and each is recorded in `removed_notes`. Since
   `html-6` they include marks that lead to no note on the page.
5. **What the library dropped is put back** (`html-2`, v1-e09-t44): boxed stories, sidebars, epigraphs,
   pull quotes, tables, headings, posts and list items that stand among the article's own paragraphs, by
   :func:`~debate_core.integrations.page_blocks.put_back`. The library's paragraphs are neither changed
   nor repeated, and `extractor_name` still names it.

Paragraphs are the leaf blocks of the chosen tree in document order (paragraphs, headings, list
items, quotations), with the page's `h1`, the title, left out: it is reported as the title hint.
Inside a paragraph, a line break and every run of whitespace become one space, as a browser renders
them. A bold heading that a line break sets off from the sentence after it is a paragraph of its own
(:mod:`~debate_core.integrations.page_headings`). Beside a formula, a power and the mark of a note, no other
character is touched.

## Metadata hints

Raw strings as the page states them, unverified: the title from the article's JSON-LD `headline`
(or `name`), else `og:title`, else `<title>`; authors from its JSON-LD `author`, else
`<meta name="author">`; the date from `datePublished`, else `article:published_time`; the site from
`og:site_name`, else the JSON-LD publisher; and `rel=canonical` resolved against the final URL.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from datetime import UTC, date, datetime
from importlib.metadata import version
from typing import Any, Final, cast
from urllib.parse import urljoin

import htmldate  # pyright: ignore[reportMissingTypeStubs]
import lxml.html
import trafilatura
from lxml import etree
from readability import Document as ReadabilityDocument  # pyright: ignore[reportMissingTypeStubs]

from debate_core.domain.enums import CitationFieldSource, DatePrecision
from debate_core.integrations.library_logs import silence
from debate_core.integrations.page_blocks import put_back
from debate_core.integrations.page_formulas import write_plainly
from debate_core.integrations.page_headings import heading_ends, with_heading_ends
from debate_core.integrations.page_markup import HtmlElement, decode_page, parse_page
from debate_core.integrations.page_pdf import find_pdf, help_characters, without_help
from debate_core.integrations.page_places import Places
from debate_core.retrieval.citation_harvest import CitationCandidates, Harvested
from debate_core.retrieval.content_sniffing import sniff_content_type
from debate_core.retrieval.extraction import (
    DocumentKind,
    DocumentTooLarge,
    ExtractedContent,
    ExtractionQuality,
    PaywallMarkerFound,
    UnsupportedContentType,
    UnverifiedMetadataHints,
    document_kind,
    document_kind_of,
)
from debate_core.retrieval.fetch_types import FetchResult
from debate_core.retrieval.json_ld import json_ld_nodes, json_ld_types
from debate_core.retrieval.stated_dates import days_written_in, says_the_period

__all__ = [
    "DEFAULT_MAX_BYTES",
    "DEFAULT_MINIMUM_CHARACTERS",
    "HTML_RULES_VERSION",
    "HtmlDateReader",
    "TrafilaturaExtractor",
]

silence("trafilatura", "readability", "htmldate", "courlan")

PRIMARY_NAME: Final = "trafilatura"
FALLBACK_NAME: Final = "readability-lxml"
HTML_RULES_VERSION: Final = "html-6"
"""Bumped whenever this module changes what text a page produces with the same libraries.

A recently fetched page stored under a lower number is extracted again from its stored bytes, as a new
snapshot (:meth:`TrafilaturaExtractor.is_outdated`)."""
_RULES_IN_A_VERSION: Final = re.compile(r"/html-(\d+)\+")
"""The rules' number in a snapshot's `extractor_version`: `<library>/html-<number>+<libraries>`."""

DEFAULT_MINIMUM_CHARACTERS: Final = 250
"""trafilatura's own minimum extracted size; below it the fallback runs."""
DEFAULT_MAX_BYTES: Final = 10 * 1024 * 1024

_TRAFILATURA_BLOCKS: Final = frozenset(
    {"p", "head", "item", "quote", "code", "list", "table", "row", "cell", "div"}
)
_TRAFILATURA_TITLE: Final = "h1"
_HTML_BLOCKS: Final = frozenset(
    {
        "p", "h1", "h2", "h3", "h4", "h5", "h6", "li", "ul", "ol", "dl", "dt", "dd", "blockquote", "pre",
        "figcaption", "div", "section", "article", "main", "header", "footer", "aside",
        "table", "tr", "td", "th",
    }
)  # fmt: skip
_LINE_BREAKS: Final = frozenset({"lb", "br"})
_NOT_TEXT: Final = frozenset({"script", "style", "noscript", "template"})

_ARTICLE_TYPES: Final = frozenset(
    {
        "Article", "NewsArticle", "AnalysisNewsArticle", "OpinionNewsArticle", "ReportageNewsArticle",
        "BlogPosting", "Report", "ScholarlyArticle", "TechArticle", "WebPage",
    }
)  # fmt: skip


class TrafilaturaExtractor:
    """Readable article text from a web page, with a readability-lxml fallback."""

    def __init__(
        self, *, minimum_characters: int = DEFAULT_MINIMUM_CHARACTERS, max_bytes: int = DEFAULT_MAX_BYTES
    ) -> None:
        self._minimum_characters = minimum_characters
        self._max_bytes = max_bytes

    @property
    def name(self) -> str:
        return PRIMARY_NAME

    @property
    def version(self) -> str:
        """This module's rules and every library that decides the text, each at its version."""
        return (
            f"{HTML_RULES_VERSION}+trafilatura-{version('trafilatura')}"
            f"+readability-lxml-{version('readability-lxml')}+lxml-{version('lxml')}"
        )

    def is_outdated(self, extractor_version: str) -> bool:
        """Whether `extractor_version` names an older version of these rules, whatever its libraries."""
        made_under = _RULES_IN_A_VERSION.search(extractor_version)
        return made_under is not None and int(made_under[1]) < int(HTML_RULES_VERSION.removeprefix("html-"))

    def extract(self, fetched: FetchResult) -> ExtractedContent:
        if document_kind(fetched) is not DocumentKind.HTML:
            raise UnsupportedContentType(fetched.content_type, sniff_content_type(fetched.body))
        if len(fetched.body) > self._max_bytes:
            raise DocumentTooLarge(len(fetched.body), self._max_bytes)
        markup = decode_page(fetched.body, fetched.content_type)
        tree = parse_page(markup)
        json_ld = list(_json_ld_nodes(tree))
        marker = _paywall_marker(tree, json_ld)
        if marker is not None:
            raise PaywallMarkerFound(marker)

        pdf = find_pdf(tree, fetched.final_url)
        places = Places(tree)
        page = write_plainly(tree if pdf is None else without_help(tree), places)
        if heading_ends(page):
            page = with_heading_ends(page, places.end_of_a_heading)
        if page is not tree:
            markup = etree.tostring(page, encoding="unicode", method="html")
        paragraphs, extractor_name = _primary_paragraphs(markup, fetched.final_url), PRIMARY_NAME
        fallback_used = _length(paragraphs) < self._minimum_characters
        if fallback_used:
            fallback = _fallback_paragraphs(markup, fetched.final_url)
            if _length(fallback) > _length(paragraphs):
                paragraphs, extractor_name = fallback, FALLBACK_NAME
        paragraphs, removed_notes = places.settle(put_back(page, paragraphs, places))
        if pdf is not None:
            beside = _length(paragraphs) - help_characters(paragraphs)
            pdf = pdf.evolve(characters_beside_it=max(0, beside))
        visible = _visible_characters(tree)
        return ExtractedContent(
            paragraphs=paragraphs,
            extractor_name=extractor_name,
            extractor_version=self.version,
            metadata_hints=_metadata_hints(tree, json_ld, fetched.final_url),
            quality=ExtractionQuality(
                character_count=_length(paragraphs),
                paragraph_count=len(paragraphs),
                fallback_used=fallback_used,
                boilerplate_ratio=max(0.0, 1 - _length(paragraphs) / visible) if visible else None,
            ),
            removed_notes=removed_notes,
            article_pdf=pdf,
        )


def _length(paragraphs: tuple[str, ...]) -> int:
    return sum(len(paragraph) for paragraph in paragraphs)


# --------------------------------------------------------------------------------------------
# Paragraphs
# --------------------------------------------------------------------------------------------


def _primary_paragraphs(markup: str, url: str) -> tuple[str, ...]:
    document = trafilatura.bare_extraction(
        markup,
        url=url,
        fast=True,
        favor_precision=True,
        include_comments=False,
        include_tables=False,
        include_images=False,
        include_links=False,
        include_formatting=False,
        with_metadata=False,
    )
    body: object = getattr(document, "body", None)
    if not isinstance(body, etree._Element):  # pyright: ignore[reportPrivateUsage]
        return ()
    return tuple(
        text
        for block in _leaf_blocks(body, _TRAFILATURA_BLOCKS)
        if not (block.tag == "head" and block.get("rend") == _TRAFILATURA_TITLE)
        if (text := _rendered_text(block))
    )


def _fallback_paragraphs(markup: str, url: str) -> tuple[str, ...]:
    try:
        summary = cast(str, ReadabilityDocument(markup, url=url).summary(html_partial=True))  # pyright: ignore[reportUnknownMemberType]
    except Exception:
        # readability raises its own Unparseable, and lxml's errors, on a page with nothing to read.
        # Finding nothing is the answer then: the primary extractor's text stands.
        return ()
    fragment = parse_page(f"<div>{summary}</div>")
    return tuple(
        text
        for block in _leaf_blocks(fragment, _HTML_BLOCKS)
        if _tag(block) != "h1"
        if (text := _rendered_text(block))
    )


def _tag(element: HtmlElement) -> str | None:
    """The element's tag name; None for a comment or processing instruction, whose `tag` is a function."""
    tag = cast(object, element.tag)  # the stubs say str; lxml gives a comment the Comment function
    return tag if isinstance(tag, str) else None


def _leaf_blocks(root: HtmlElement, blocks: frozenset[str]) -> Iterator[HtmlElement]:
    """The block elements under `root` that contain no other block, in document order."""
    for element in root.iter():
        if element is root or _tag(element) not in blocks:
            continue
        if not any(_tag(child) in blocks for child in element.iterdescendants()):
            yield element


def _rendered_text(element: HtmlElement) -> str:
    """The element's text as a browser shows it: a line break and any whitespace run are one space."""
    return " ".join("".join(_text_pieces(element)).split())


def _text_pieces(element: HtmlElement) -> Iterator[str]:
    if _tag(element) is None or _tag(element) in _NOT_TEXT:
        return
    if element.text:
        yield element.text
    for child in element:
        if _tag(child) in _LINE_BREAKS:
            yield " "
        else:
            yield from _text_pieces(child)
        if child.tail:
            yield child.tail


def _visible_characters(tree: HtmlElement) -> int:
    body = tree.find("body")
    return len(_rendered_text(body)) if body is not None else 0


# --------------------------------------------------------------------------------------------
# JSON-LD, the paywall marker and the metadata hints
# --------------------------------------------------------------------------------------------


def _json_ld_nodes(tree: HtmlElement) -> Iterator[dict[str, Any]]:
    """Every top-level JSON-LD node on the page, `@graph` members included; malformed blocks skipped."""
    return json_ld_nodes(
        script.text
        for script in tree.iter("script")
        if (script.get("type") or "").strip().lower() == "application/ld+json" and script.text
    )


def _paywall_marker(tree: HtmlElement, json_ld: list[dict[str, Any]]) -> str | None:
    if any(_says_not_free(node) for node in json_ld):
        return "isAccessibleForFree=false in JSON-LD"
    for meta in tree.iter("meta"):
        if (
            meta.get("itemprop") == "isAccessibleForFree"
            and (meta.get("content") or "").strip().lower() == "false"
        ):
            return "isAccessibleForFree=false in microdata"
    return None


def _says_not_free(value: object) -> bool:
    """Whether a JSON-LD value, at any depth (`hasPart` included), declares isAccessibleForFree false."""
    if isinstance(value, dict):
        node = cast(dict[str, Any], value)
        flag = node.get("isAccessibleForFree")
        if flag is False or (isinstance(flag, str) and flag.strip().lower() == "false"):
            return True
        return any(_says_not_free(child) for child in node.values())
    if isinstance(value, list):
        return any(_says_not_free(child) for child in cast(list[object], value))
    return False


def _metadata_hints(
    tree: HtmlElement, json_ld: list[dict[str, Any]], final_url: str
) -> UnverifiedMetadataHints:
    none: dict[str, Any] = {}
    article = next((node for node in json_ld if _ARTICLE_TYPES & json_ld_types(node)), none)
    title_element = tree.find(".//title")
    return UnverifiedMetadataHints(
        title=_first(
            _string(article.get("headline")),
            _string(article.get("name")),
            _meta(tree, "property", "og:title"),
            _rendered_text(title_element) if title_element is not None else None,
        ),
        authors=_names(article.get("author")) or tuple(filter(None, [_meta(tree, "name", "author")])),
        published_at=_first(
            _string(article.get("datePublished")), _meta(tree, "property", "article:published_time")
        ),
        site_name=_first(_meta(tree, "property", "og:site_name"), *_names(article.get("publisher"))),
        canonical_url=_canonical(tree, final_url),
    )


def _string(value: object) -> str | None:
    return (value.strip() or None) if isinstance(value, str) else None


def _first(*values: str | None) -> str | None:
    return next((value.strip() for value in values if value and value.strip()), None)


def _names(value: object) -> tuple[str, ...]:
    """Names from a JSON-LD person or organization, a list of them, or plain strings, in order."""
    items = cast(list[object], value) if isinstance(value, list) else [value]
    names: list[str] = []
    for item in items:
        name = _string(cast(dict[str, Any], item).get("name")) if isinstance(item, dict) else _string(item)
        if name is not None:
            names.append(name)
    return tuple(names)


def _meta(tree: HtmlElement, attribute: str, key: str) -> str | None:
    for meta in tree.iter("meta"):
        if (meta.get(attribute) or "").strip().lower() == key:
            return _string(meta.get("content"))
    return None


def _canonical(tree: HtmlElement, final_url: str) -> str | None:
    for link in tree.iter("link"):
        if "canonical" in (link.get("rel") or "").lower().split() and (link.get("href") or "").strip():
            return urljoin(final_url, (link.get("href") or "").strip())
    return None


class HtmlDateReader:
    """A web page's original publication date as htmldate finds it (v1-e09-t20): the
    :class:`~debate_core.application.ports.page_metadata.PageMetadataReader` for pages.

    htmldate reads the page's elements for a date the harvester's sources do not state: a `<time>`
    outside any byline, an element classed as a date, a date in the URL. It is asked for the original
    date, with its fast search only (the extensive search's one extra answer on the golden pages was
    wrong), and for no date after the day the page was retrieved, so a replay gives the same answer on
    any later day. It is handed the page already decoded and parsed, never a string, because it
    downloads a string that starts with "http".

    The page's reference list is taken out of that tree first (:data:`_REFERENCE_LISTS`, `v1-e09-t41`): the
    day an author read a source ("Accessed: 2025-02-05") was once printed as the paper's own date.

    **Its day is kept only when the page states that very day** in a form that reads one way: in words, or
    as year, month and day (`v1-e09-t72`). From a month alone htmldate makes the day on which it runs, and it
    reads "4/8/2016" as either day. When the page states only the month, the month is kept; else nothing is.

    The date is a heuristic day; `raw` names htmldate, its version and the date. A page that is not
    HTML, does not decode, or that htmldate cannot read gives no candidate and no error. htmldate may
    take a page's modified date when the page states no published date in its metadata.
    """

    def read(
        self, raw: bytes, *, content_type: str | None, retrieved_url: str, retrieved_at: datetime
    ) -> CitationCandidates:
        try:
            if document_kind_of(raw, content_type) is not DocumentKind.HTML:
                return CitationCandidates()
            markup = decode_page(raw, content_type)
            tree = lxml.html.document_fromstring(  # pyright: ignore[reportUnknownMemberType]
                markup.encode("utf-8"), parser=lxml.html.HTMLParser(encoding="utf-8")
            )
            _drop_reference_lists(tree)
            found = htmldate.find_date(
                tree,
                url=retrieved_url,
                original_date=True,
                extensive_search=False,
                outputformat=_HTMLDATE_FORMAT,
                max_date=retrieved_at.date().isoformat(),
            )
        except Exception:
            # Every failure here costs a candidate, never the cite: htmldate and lxml raise their own.
            return CitationCandidates()
        if not isinstance(found, str):
            return CitationCandidates()
        stated = datetime.strptime(found, _HTMLDATE_FORMAT).replace(tzinfo=UTC)
        said = _said_in(tree)
        if stated.date() in days_written_in(said) or _in_figures(markup + retrieved_url, stated.date()):
            day = Harvested(stated, CitationFieldSource.HEURISTIC, f"{_HTMLDATE}: {found}")
            return CitationCandidates(published_at=(day,))
        month = stated.replace(day=1)
        if says_the_period(said, month.date(), DatePrecision.MONTH):
            said_as = f"{_HTMLDATE}: {month:%Y-%m}"
            return CitationCandidates(
                published_months=(Harvested(month, CitationFieldSource.HEURISTIC, said_as),)
            )
        return CitationCandidates()


def _in_figures(text: str, day: date) -> bool:
    """Whether `text` holds `day` as year, month and day, in any of the forms sites write."""
    forms = (
        f"{day:%Y-%m-%d}", f"{day:%Y/%m/%d}", f"{day:%Y%m%d}",
        f"{day.year}/{day.month}/{day.day}", f"{day.year}-{day.month}-{day.day}",
    )  # fmt: skip
    return any(form in text for form in forms)


def _said_in(tree: HtmlElement) -> str:
    """What a page may state a date in: the values of its tags and times, and its text."""
    said: list[str] = []
    for element in tree.iter():
        if _tag(element) is not None:
            said += [element.get("content") or "", element.get("datetime") or "", element.text or ""]
        said.append(element.tail or "")
    return " ".join(" ".join(said).split()).replace(" ,", ",")


_REFERENCE_LISTS: Final = frozenset(
    {
        "bibliography", "citation-list", "endnote", "endnotes", "footnote", "footnotes", "ltx_bibliography",
        "ref-list", "reference", "references", "reflist",
    }
)  # fmt: skip
"""The classes and ids a page gives its reference list or notes, lower-cased."""


def _drop_reference_lists(tree: HtmlElement) -> None:
    for element in list(tree.iter()):
        if _tag(element) is None or element.getparent() is None:
            continue
        names = f"{element.get('class') or ''} {element.get('id') or ''}".lower().split()
        if _REFERENCE_LISTS.intersection(names):
            cast(Any, element).drop_tree()  # lxml.html's own method, which keeps the text after it


_HTMLDATE_FORMAT: Final = "%Y-%m-%d"
_HTMLDATE: Final = f"htmldate {version('htmldate')}"

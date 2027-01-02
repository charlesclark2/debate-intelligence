"""Cite fields as a stored page states them, each with where it was read (v1-e06-t01).

:func:`harvest_page` reads a snapshot's raw bytes, exactly as the publisher sent them, and returns
:class:`CitationCandidates`: for each cite field, every value the page states, tagged with its
:class:`~debate_core.domain.enums.CitationFieldSource` and the text it was read out of. It chooses
nothing. Which candidate becomes the cite, and whether it counts as verified, is
:class:`~debate_core.application.citation_service.CitationService`'s decision, by a fixed precedence.
Nothing here is guessed by a model, and nothing is fetched.

Candidates come in source order, JSON-LD, meta tags, OpenGraph, byline, retrieval, heuristic, and within one
source in the order of the lists below. The same value from the same source is listed once.

## The sources

* **JSON-LD** (`json_ld`): the page's article node, the first node typed as an article, report or
  blog post, else the first `WebPage` node. Title from `headline`, then `name`; authors from `author`
  (people and untyped entries by `name`, or plain strings), and organization authors from an `author`
  typed `Organization` or one of its subtypes (:data:`ORGANIZATION_TYPES`); publication from `isPartOf`, then
  `publisher`; date from `datePublished`; URL from `url`, then `mainEntityOfPage`; DOIs from
  `identifier` and `sameAs`. The nodes come from :func:`~debate_core.retrieval.json_ld.json_ld_nodes`,
  the walk the access classifier and the HTML extractor share.
* **Meta tags** (`meta_tag`), by `name` or `property`, in any case: title from `citation_title`,
  `dc.title`, `dcterms.title`; authors from `citation_author` (one author per tag), `dc.creator`,
  `dcterms.creator`, `author`, `article:author`; publication from `citation_journal_title`,
  `citation_conference_title`, `citation_publisher`, `dc.publisher`, `dcterms.publisher`; date from
  `citation_publication_date`, `citation_date`, `citation_online_date`, `article:published_time`,
  `dc.date`, `dcterms.date`, `dc.date.issued`, `dcterms.issued`, `date`; URL from the
  `<link rel="canonical">`, `citation_public_url`, `citation_abstract_html_url`; DOIs from
  `citation_doi`, `dc.identifier`, `dcterms.identifier`, `prism.doi`, `bepress_citation_doi`. The
  canonical link is not strictly a meta tag, but it is the same kind of statement: the page's own
  head declaring something about itself. **The author tag** `cXenseParse:author`, whose
  `data-separator` says what stands between its names, is read here too. News sites fill it with the
  writers where their JSON-LD names an editor, so its names are also `leading_authors`, which the
  citation service takes over every source but Crossref (`v1-e09-t41`). It leads only when each name is
  a full one and none is the page's publication or a typed organization, and JSON-LD's and the bios'
  credentials are then kept only for the people it names.
* **OpenGraph** (`opengraph`): `og:title`, `og:site_name` as the publication, `og:url`.
* **Byline** (`byline`): the first element classed `byline`, `byline-author`, `author`, `authors`,
  `author-name`, `article-author` or `contributor` that names anyone, else the `rel="author"` links, else the
  `itemprop="author"` elements. Names are its `itemprop="name"` parts, else its links, else its text with a
  leading "By" dropped, cut at the first bar, middle dot or dash, and split on commas, "and", "&" and ";".
  Behind a comma only a person's full name counts (`v1-e09-t94`,
  :func:`~debate_core.retrieval.author_line.people_marked`), so the outlet of "Mara Quell, Associated Press"
  comes off, and one with a link of its own is nobody beside a person. A sign before a name ("+
  Quell, M") is dropped, and so is the text of a link beside one ("More by this author"), from any source
  (`v1-e09-t41`). So "By Dana Whitfield, Science Correspondent" names Dana Whitfield and nothing else. The
  date is a `<time datetime>` inside a byline of the page's own, or an `itemprop="datePublished"`. **When
  several classed elements name people beside the title** (`v1-e09-t72`), all of them are read. They count
  when the page's author line names them all; with no such line they may be a commission's members, and are a
  guess. **Where a name stands decides whether it counts** (:mod:`~debate_core.retrieval.author_place`,
  `v1-e09-t71`): one away from the article's title is kept with the source `heuristic`, and one from a menu, a
  footer, comments or a box about other articles is not read. A page that names nobody in any other way is
  cited to the people its own "how to cite" line names (:mod:`~debate_core.retrieval.own_citation`,
  `v1-e09-t71`). **Author credentials** come from an explicit author bio: an element classed `author-bio`,
  `author-bios`, `bio`, `about-author`, `about-the-author`, `contributor-bio` or `author-description`, whose
  paragraphs are kept verbatim when they name one of the page's authors in full.
* **The site's name after the title** (`v1-e09-t72`), "Silt Rises | Harbor News", is the publication of a page
whose
  metadata names none, by the same rule as an encyclopedia's.
* **What an encyclopedia's entry shows of itself** (`v1-e09-t82`). A page whose metadata names no
  publication may name it in its `<title>` and in its own header or copyright line: `byline`, the page's own
  visible statement, when the title and one of the others agree, else `heuristic`
  (:mod:`~debate_core.retrieval.own_publication`). An entry that states a substantive revision beside its
  first publication has that as its `revision` (:mod:`~debate_core.retrieval.entry_revision`), which the
  citation service takes over every other date. A title in the JSON-LD or the meta tags that differs from
  the page's heading only in characters that are no letters or digits is left out when `og:title` is exactly
  that heading, so the cite takes the heading's.
* **The day printed beside the title** (`v1-e09-t72`) is no candidate: :attr:`CitationCandidates.printed_day`
holds
  it (:mod:`~debate_core.retrieval.printed_date`), and the citation service sets it against the date that won.
  :attr:`CitationCandidates.period` is the year or month that is all the metadata states.
* **Heuristic** (`heuristic`), never verified: the `<title>` element, which usually carries the
  site's name too, and a date in the URL's path (`/2026/03/14/` or `2026-03-14`, a whole date only).
* **Retrieval** (`retrieval`): the retrieved URL itself, canonicalized, as the URL of last resort. It
  is the platform's own record of where it retrieved the text, not a guess, so it is not a heuristic
  (`v1-e06-t02`); the citation service verifies it when the platform retrieved the text.

**A site's account** ("admin", a login) that stands where an author's name belongs is found last of all
(`v1-e09-t64`, :mod:`~debate_core.retrieval.account_names`), and
:attr:`CitationCandidates.without_accounts` says what the page states without it.

**What a source wrote wrongly is put right** (`v1-e09-t72`): two people in one name ("Mara Quell and Tobin
Asher") are two authors; a role that stands for a writer ("Harbor staff reporter") is left out when the
metadata names people elsewhere; a mark left at the end of a publication's name comes off; and an English
page's publication in another script gives way to the name the page states in English, or is a guess when it
states none. :attr:`CitationCandidates.not_people` says which author names are an organization's, the site's
or an account's.

**Organization authors** are kept apart from people (`v1-e06-t02`): the citation service lets one
stand as the author only when no source names a person. They come only from a JSON-LD `author` typed
as an organization; a site name, `og:site_name`, a publisher or a publication is never an author.

Credentials are read from the bio and from JSON-LD's `jobTitle` and `affiliation` of each person
author (as "Name, job title, affiliation"; authors joined with "; "), and from nothing else: not a job
title after a byline, not a `description`, not `citation_author_institution` (ac3). Crossref's
affiliations are the third source; they reach the service through its DOI lookup, not this module.

## What is not read

A document that is not HTML (a PDF, a user's plain text) has no markup to read, so only
:func:`harvest_url` applies to it. Nor does a page whose bytes do not decode: by its byte-order mark,
else the `Content-Type` charset, else its `<meta charset>`, else UTF-8, strictly, with no character
guessed. DOIs are read from the metadata and the URLs, never from the body text, where a reference
list would name other works'.

The page is parsed by :mod:`debate_core.retrieval.page_tree`, with the standard library's `html.parser`.
"""

from __future__ import annotations

import codecs
import html
import re
import unicodedata
from collections.abc import Callable, Iterable, Iterator, Sequence
from dataclasses import dataclass, field, replace
from datetime import UTC, date, datetime
from functools import cached_property
from typing import Any, Final, cast
from urllib.parse import unquote, urljoin, urlsplit

from debate_core.domain.enums import CitationFieldSource, DatePrecision
from debate_core.retrieval.account_names import SpelledOut, account_in, bare_body, opening_name
from debate_core.retrieval.author_line import (
    Bodies,
    labels_another,
    only_behind_a_comma,
    people_marked,
    people_on,
    read_author_line,
)
from debate_core.retrieval.author_names import (
    is_link_text,
    is_one_full_name,
    natural_order,
    person_key,
    without_sign,
)
from debate_core.retrieval.author_place import AuthorPlaces, NamedElement, Place
from debate_core.retrieval.bio_sentences import without_thanks
from debate_core.retrieval.canonical_url import InvalidUrlError, canonicalize_url
from debate_core.retrieval.content_sniffing import sniff_content_type
from debate_core.retrieval.cover_sheet import CoverSheet
from debate_core.retrieval.day_label import PageNames
from debate_core.retrieval.entry_revision import read_revision
from debate_core.retrieval.first_page_doi import PageDoi
from debate_core.retrieval.identifiers import detect_identifiers
from debate_core.retrieval.joined_by import up_to_its_footnote
from debate_core.retrieval.json_ld import (
    json_ld_nodes,
    json_ld_people,
    json_ld_publishers,
    json_ld_types,
)
from debate_core.retrieval.own_citation import read_own_citation
from debate_core.retrieval.own_column import OwnColumn, PageLine, read_own_column
from debate_core.retrieval.own_publication import read_name_after_the_title, read_own_publication
from debate_core.retrieval.page_title import letters
from debate_core.retrieval.page_tree import BLOCKS, HEADINGS, NOT_TEXT, Element, parse_page
from debate_core.retrieval.person_names import (
    names_a_body,
    names_an_institution,
    people_in_one_string,
    reads_as_a_person,
    same_person,
    states_an_office,
)
from debate_core.retrieval.printed_credentials import PrintedNames
from debate_core.retrieval.printed_date import DatesForMachines, PrintedDay, read_printed_day
from debate_core.retrieval.stated_dates import (
    StatedDate,
    address_date,
    parse_stated_date,
    period_of,
    says_the_period,
)

__all__ = [
    "ORGANIZATION_TYPES",
    "CitationCandidates",
    "Harvested",
    "PageFacts",
    "PageText",
    "StatedDate",
    "WithoutAccounts",
    "combine_candidates",
    "harvest_page",
    "harvest_url",
    "organization_name",
    "page_facts",
    "page_meta",
    "page_text",
    "parse_stated_date",
]

_JSON_LD: Final = CitationFieldSource.JSON_LD
_META_TAG: Final = CitationFieldSource.META_TAG
_OPENGRAPH: Final = CitationFieldSource.OPENGRAPH
_BYLINE: Final = CitationFieldSource.BYLINE
_HEURISTIC: Final = CitationFieldSource.HEURISTIC
_RETRIEVAL: Final = CitationFieldSource.RETRIEVAL
_METADATA: Final = frozenset({_JSON_LD, _META_TAG})
_OTHERS: Final = Place.OTHERS


@dataclass(frozen=True, slots=True)
class Harvested[ValueT]:
    """One value for one cite field, the source it was read from, and the text it was read out of."""

    value: ValueT
    source: CitationFieldSource
    raw: str


@dataclass(frozen=True, slots=True)
class WithoutAccounts:
    """What a page states of its author once its accounts are left out (`v1-e09-t64`)."""

    accounts: tuple[tuple[str, str], ...]
    """Each name that gives an account, and the account it gives ("Posted by admin", "admin")."""
    authors: tuple[Harvested[tuple[str, ...]], ...] = ()
    """The page's author candidates without them, in source order, none empty."""
    organization_authors: tuple[Harvested[tuple[str, ...]], ...] = ()
    """The organizations typed as authors that are not the site, the publication or the publisher."""
    next_authors: tuple[Harvested[tuple[str, ...]], ...] = ()
    """Who may be the author in an account's place, best first: only names that read as people's."""
    author_credentials: Harvested[str] | None = None
    """The credentials the page states for anybody but the accounts."""


@dataclass(frozen=True, slots=True)
class CitationCandidates:
    """Every value a page and its URL state for each cite field, in source order."""

    authors: tuple[Harvested[tuple[str, ...]], ...] = ()
    """People, and authors no source types: names the cite can take as they stand."""
    organization_authors: tuple[Harvested[tuple[str, ...]], ...] = ()
    """Organizations a source types as an author: the cite's author only when no person is named."""
    leading_authors: tuple[Harvested[tuple[str, ...]], ...] = ()
    """Authors the page's own author tag names, also in `authors`: they rank above every source but
    Crossref (the PM's ruling P5, `v1-e09-t41`)."""
    author_credentials: tuple[Harvested[str], ...] = ()
    title: tuple[Harvested[str], ...] = ()
    publication: tuple[Harvested[str], ...] = ()
    published_at: tuple[Harvested[datetime], ...] = ()
    published_months: tuple[Harvested[datetime], ...] = ()
    """Months stated with no day, each at its first day: a cite's date at month precision, taken only
    when no source states a day and Crossref deposits no month or year (`v1-e09-t20`)."""
    unprinted_months: tuple[datetime, ...] = ()
    """Those of them that a web page's address gives and whose year the page never prints (`v1-e09-t72`): the
    folder may be only the upload's. They are offered to `cite.choose`, and are never the cite's date
    by themselves."""
    revision: Harvested[datetime] | None = None
    """When a revised entry says it was revised (`v1-e09-t82`): the cite's date, over every other one."""
    revision_precision: DatePrecision = DatePrecision.DAY
    period: Harvested[datetime] | None = None
    """The year or month that is all the page's metadata states, when the page prints it too, at its first day
    (`v1-e09-t72`): a guess, but a better one than a day the metadata does not state."""
    period_precision: DatePrecision = DatePrecision.YEAR
    printed_day: PrintedDay | None = None
    """The day printed beside the title (:mod:`~debate_core.retrieval.printed_date`, `v1-e09-t72`)."""
    canonical_url: tuple[Harvested[str], ...] = ()
    dois: tuple[str, ...] = ()
    """Bare lowercase DOIs the metadata and the URLs state, in order, once each."""
    without_accounts: WithoutAccounts | None = None
    """Set when an author name is a site's account (`v1-e09-t64`); the other fields still hold it."""
    not_people: tuple[str, ...] = ()
    """The names among `authors` that are no writer's: an organization's, the site's or an account's
    (`v1-e09-t72`)."""
    marked_beside_the_title: tuple[str, ...] = ()
    """The people whom elements classed as a byline name with the title, when the page's author line does not
    show that they are its authors (`v1-e09-t87`)."""
    marked_alone: tuple[str, ...] = ()
    """The names that an element marked as an author's beside the title holds with nothing else: no role, no
    outlet and no other name (`v1-e09-t94`). Any other mark only repeats what its line says."""
    marked_behind_a_comma: tuple[str, ...] = ()
    """The names that only a comma adds to such an element, which may be an outlet's
    (:func:`~debate_core.retrieval.author_line.only_behind_a_comma`)."""
    may_be_marked: tuple[tuple[tuple[str, ...], ...], ...] = ()
    """For each element marked as an author's with the title that may be run together: the people of each way
    to read it, who are no candidates (`v1-e09-t91`)."""
    footnotes: tuple[str, ...] = ()
    """What a PDF's first pages say at their feet (`v1-e09-t53`). No candidate: a text an author's credentials
    may be in, which the article's own text leaves out."""
    printed_names: PrintedNames | None = None
    """The names a PDF's first pages print, and what stands with each (`v1-e09-t102`). No candidate either."""
    unprinted_days: tuple[datetime, ...] = ()
    """The days a PDF's address gives when its first page does not state their year, or gives a date of its
    own (`v1-e09-t88`). As with `unprinted_months`, which holds such months, none is the cite's date."""
    cover: CoverSheet | None = None
    """The cover sheet a PDF opens with (`v1-e09-t88`): what it states is set against Crossref's answer."""
    page_doi: PageDoi | None = None
    """The one DOI a PDF's first page states, looked up only when nothing else gives one (`v1-e09-t88`)."""


def combine_candidates(first: CitationCandidates, more: CitationCandidates) -> CitationCandidates:
    """`first`'s candidates, then each of `more`'s that `first` does not list from the same source.

    How a second reader's candidates join the harvester's (`v1-e09-t20`): after them, so the precedence
    and the first-of-equals rule keep choosing what the page itself states.
    """
    return CitationCandidates(
        authors=_once((*first.authors, *more.authors)),
        organization_authors=_once((*first.organization_authors, *more.organization_authors)),
        leading_authors=_once((*first.leading_authors, *more.leading_authors)),
        author_credentials=_once((*first.author_credentials, *more.author_credentials)),
        title=_once((*first.title, *more.title)),
        publication=_once((*first.publication, *more.publication)),
        published_at=_once((*first.published_at, *more.published_at)),
        published_months=_once((*first.published_months, *more.published_months)),
        unprinted_months=tuple(dict.fromkeys((*first.unprinted_months, *more.unprinted_months))),
        revision=first.revision or more.revision,
        revision_precision=(first if first.revision is not None else more).revision_precision,
        period=first.period or more.period,
        period_precision=(first if first.period is not None else more).period_precision,
        printed_day=first.printed_day or more.printed_day,
        canonical_url=_once((*first.canonical_url, *more.canonical_url)),
        dois=tuple(dict.fromkeys((*first.dois, *more.dois))),
        without_accounts=first.without_accounts or more.without_accounts,
        not_people=tuple(dict.fromkeys((*first.not_people, *more.not_people))),
        marked_beside_the_title=first.marked_beside_the_title or more.marked_beside_the_title,
        marked_alone=first.marked_alone or more.marked_alone,
        marked_behind_a_comma=first.marked_behind_a_comma or more.marked_behind_a_comma,
        may_be_marked=first.may_be_marked or more.may_be_marked,
        footnotes=first.footnotes or more.footnotes,
        printed_names=first.printed_names or more.printed_names,
        unprinted_days=tuple(dict.fromkeys((*first.unprinted_days, *more.unprinted_days))),
        cover=first.cover or more.cover,
        page_doi=first.page_doi or more.page_doi,
    )


# --------------------------------------------------------------------------------------------
# The URL alone
# --------------------------------------------------------------------------------------------


_URL_PATH_DATE: Final = re.compile(r"(?:^|/)(\d{4})[/-](\d{2})[/-](\d{2})(?=$|[/-])")
_URL_PATH_MONTH: Final = re.compile(r"(?:^|/)(\d{4})/(\d{2})/(?!\d{1,2}(?:$|[/-]))(?=[^/])")
"""A year folder and a month folder with more path after them, the next segment not a day."""


def harvest_url(retrieved_url: str) -> CitationCandidates:
    """What the retrieved URL alone suggests: itself as the URL, a date in its path, its DOIs."""
    return _with_url_heuristics(CitationCandidates(), retrieved_url, ())


def _with_url_heuristics(
    found: CitationCandidates, retrieved_url: str, title_element: tuple[Harvested[str], ...]
) -> CitationCandidates:
    stated_urls = [retrieved_url, *(candidate.value for candidate in found.canonical_url)]
    path_dates = (_path_date(url) for url in stated_urls)
    path_months = (_path_month(url) for url in stated_urls)
    return replace(
        found,
        title=_once((*found.title, *title_element)),
        published_at=_once((*found.published_at, *(stated for stated in path_dates if stated is not None))),
        published_months=_once(
            (*found.published_months, *(stated for stated in path_months if stated is not None))
        ),
        canonical_url=_once(
            (*found.canonical_url, Harvested(_canonical(retrieved_url), _RETRIEVAL, retrieved_url))
        ),
        dois=tuple(dict.fromkeys((*found.dois, *detect_identifiers(retrieved_url).dois))),
    )


def _path_date(url: str) -> Harvested[datetime] | None:
    match = _URL_PATH_DATE.search(urlsplit(url).path)
    stated = parse_stated_date("-".join(match.groups())) if match else None
    return (
        None
        if stated is None or match is None
        else Harvested(stated.moment, _HEURISTIC, match[0].lstrip("/"))
    )


def _path_month(url: str) -> Harvested[datetime] | None:
    """The month a URL's year and month folders name (`/2024/06/`), at its first day (`v1-e09-t20`)."""
    match = _URL_PATH_MONTH.search(urlsplit(url).path)
    if match is None or not 1 <= int(match[2]) <= 12:
        return None
    return Harvested(
        datetime(int(match[1]), int(match[2]), 1, tzinfo=UTC), _HEURISTIC, f"{match[1]}/{match[2]}"
    )


def _canonical(url: str) -> str:
    try:
        return canonicalize_url(url)
    except InvalidUrlError:
        return url


# --------------------------------------------------------------------------------------------
# The page
# --------------------------------------------------------------------------------------------


def harvest_page(raw: bytes, *, content_type: str | None, retrieved_url: str) -> CitationCandidates:
    """Every cite value the page in `raw`, retrieved from `retrieved_url`, states; see the module docstring.

    A document that is not HTML, or that does not decode, yields what :func:`harvest_url` does.
    """
    markup = _decode(raw, content_type) if _is_html(raw, content_type) else None
    if markup is None:
        return harvest_url(retrieved_url)
    page = _Page(markup, retrieved_url)
    json_ld = page.json_ld()
    meta = page.meta_tags()
    opengraph = page.opengraph()
    byline = page.byline()
    tagged = page.author_tag()
    found = CitationCandidates(
        authors=_writers_first(_once((*json_ld.authors, *tagged, *meta.authors, *byline.authors))),
        organization_authors=json_ld.organization_authors,
        title=_once((*page.ungarbled((*json_ld.title, *meta.title)), *opengraph.title)),
        publication=page.publications((*json_ld.publication, *meta.publication, *opengraph.publication)),
        published_at=_once((*json_ld.published_at, *meta.published_at, *byline.published_at)),
        canonical_url=_once((*json_ld.canonical_url, *meta.canonical_url, *opengraph.canonical_url)),
        dois=tuple(dict.fromkeys((*meta.dois, *json_ld.dois))),
    )
    if not found.authors and not found.organization_authors:
        found = replace(found, authors=page.own_citation(found))
    credentials = json_ld.author_credentials
    leading = tagged if _lead(tagged, found) else ()
    if leading:
        people = {person_key(name) for candidate in leading for name in candidate.value}
        if any(person_key(name) not in people for candidate in json_ld.authors for name in candidate.value):
            credentials = ()
    names = {name for candidate in (leading or found.authors) for name in candidate.value}
    found = replace(
        found, leading_authors=leading, author_credentials=_once((*credentials, *page.bios(names)))
    )
    if not found.publication:
        found = replace(found, publication=page.own_publication(found))
    found = replace(found, without_accounts=page.without_accounts(found))
    found = replace(
        found,
        not_people=page.not_people(found),
        marked_beside_the_title=page.marked_beside_the_title(),
        marked_alone=page.marked_alone(),
        marked_behind_a_comma=page.marked_behind_a_comma(),
        may_be_marked=page.may_be_marked(),
    )
    found = page.with_its_revision(found)
    found = page.with_its_period(replace(found, printed_day=page.printed_day(found)))
    return page.without_unprinted_months(_with_url_heuristics(found, retrieved_url, page.title_element()))


def _writers_first(
    stated: tuple[Harvested[tuple[str, ...]], ...],
) -> tuple[Harvested[tuple[str, ...]], ...]:
    """`stated` without a role or an institution ("Harbor staff reporter") that stands where a writer's name
    belongs, when another place in the page's metadata names people (`v1-e09-t72`)."""

    def names_people(candidate: Harvested[tuple[str, ...]]) -> bool:
        return candidate.source in _METADATA and all(
            reads_as_a_person(natural_order(name)) for name in candidate.value
        )

    if not any(map(names_people, stated)):
        return stated
    return tuple(
        candidate
        for candidate in stated
        if candidate.source not in _METADATA
        or not all(states_an_office(name) and not reads_as_a_person(name) for name in candidate.value)
    )


def _lead(tagged: tuple[Harvested[tuple[str, ...]], ...], found: CitationCandidates) -> bool:
    """Whether the author tag's names are people's: full names, none the site's or an organization's."""
    bodies = {candidate.value.casefold() for candidate in found.publication}
    bodies |= {name.casefold() for candidate in found.organization_authors for name in candidate.value}
    names = [name for candidate in tagged for name in candidate.value]
    return bool(names) and all(is_one_full_name(name) and name.casefold() not in bodies for name in names)


@dataclass(frozen=True, slots=True)
class PageText:
    """What a page shows a reader about its author, for `cite.choose` (`v1-e09-t20`): the text of each of its
    own bylines and of each author bio, in page order, and the page's visible text, every whitespace run one
    space."""

    bylines: tuple[str, ...]
    """Never one from a menu, or from a box about other articles (`v1-e09-t71`)."""
    bios: tuple[str, ...]
    visible: str
    holds_a_byline: bool = False
    """Whether an element anywhere on the page is classed as a byline, whosever it is."""


def page_text(raw: bytes, *, content_type: str | None) -> PageText | None:
    """The bylines, bios and visible text of the page in `raw`; None for a document that is not HTML,
    or that does not decode."""
    markup = _decode(raw, content_type) if _is_html(raw, content_type) else None
    if markup is None:
        return None
    page = _Page(markup, "")
    bylines = _outermost(page.root, _BYLINE_TOKENS)
    return PageText(
        bylines=tuple(
            text
            for element, text in bylines
            if page.places.of(element, page.byline_names(element)) is not _OTHERS
        ),
        bios=tuple(text for _, text in _outermost(page.root, _BIO_TOKENS)),
        visible=page.root.text(spaced_blocks=True),
        holds_a_byline=bool(bylines),
    )


def page_meta(raw: bytes, *, content_type: str | None) -> dict[str, list[str]]:
    """Every meta tag's contents by its lower-cased name, in page order; none for a document that is not
    HTML, or that does not decode."""
    markup = _decode(raw, content_type) if _is_html(raw, content_type) else None
    return {} if markup is None else _Page(markup, "").meta


@dataclass(frozen=True, slots=True)
class PageFacts:
    """What :mod:`debate_core.retrieval.author_notes` reads of a page (`v1-e09-t42`)."""

    blocks: tuple[str, ...]
    """Its visible text, one entry for each line or paragraph a browser sets apart, none empty."""
    links: tuple[tuple[str, str], ...]
    """Each link's text and `href`, in page order."""
    json_ld: tuple[str, ...]
    """Each JSON-LD block's source."""
    meta: dict[str, list[str]]
    own_lines: tuple[PageLine, ...] = ()
    """The lines outside the page's head, menus, footers, sidebars and boxes about other articles."""
    places: AuthorPlaces | None = field(default=None, repr=False, compare=False)
    """Where the names on those lines stand."""
    headings_and_links: tuple[str, ...] = ()
    """The text of every heading and link of the article's own column, and of none in a menu there
    (`v1-e09-t87`)."""
    headings: tuple[tuple[str, int], ...] = ()
    """The text and rank of every heading, 1 to 6, and of every name of a field in a list or table, below
    them all (`v1-e09-t101`)."""
    canonical: str | None = None
    """The page's own `rel="canonical"` address, as it writes it."""
    tagged_institutions: tuple[tuple[str, str], ...] = ()
    """Each author its `citation_author` tags name, with an institution the tags after the name give
    (`v1-e09-t103`)."""


def page_facts(raw: bytes, *, content_type: str | None) -> PageFacts | None:
    """The lines, links and JSON-LD of the page in `raw`; None for a document that is not HTML, or that
    does not decode."""
    markup = _decode(raw, content_type) if _is_html(raw, content_type) else None
    if markup is None:
        return None
    page = _Page(markup, "")
    elements = list(page.root.iter())
    lines = (" ".join(line.split()) for line in "".join(_lines(page.root)).split("\n"))
    return PageFacts(
        blocks=tuple(line for line in lines if line),
        links=tuple(
            (element.text(spaced_blocks=True), element.get("href"))
            for element in elements
            if element.tag == "a" and element.get("href")
        ),
        json_ld=tuple(
            element.raw_text()
            for element in elements
            if element.tag == "script" and element.get("type").lower() == "application/ld+json"
        ),
        meta=page.meta,
        own_lines=page.places.lines,
        places=page.places,
        headings_and_links=tuple(
            element.text(spaced_blocks=True)
            for element in elements
            if (element.tag == "a" or element.tag in HEADINGS) and page.places.is_in_the_article(element)
        ),
        headings=tuple(
            (
                " ".join(element.text(spaced_blocks=True).split()),
                int(element.tag[1]) if element.tag in HEADINGS else _A_FIELD,
            )
            for element in elements
            if element.tag in HEADINGS or element.tag in ("dt", "th")
        ),
        canonical=page.canonical_link(),
        tagged_institutions=_tagged_institutions(elements),
    )


def _tagged_institutions(elements: Iterable[Element]) -> tuple[tuple[str, str], ...]:
    """Each tagged author with each institution in the tags between that name and the next. None at all where
    the tags list the names first and the institutions after them: they then say nobody's."""
    authors: list[tuple[str, list[str]]] = []
    for element in elements:
        if element.tag != "meta":
            continue
        kind, content = element.get("name").lower(), " ".join(element.get("content").split())
        if kind.endswith("citation_author") and content:
            authors.append((content, []))
        elif kind.endswith("citation_author_institution") and content and authors:
            authors[-1][1].append(content)
    with_one = [name for name, institutions in authors if institutions]
    if len(authors) > 1 and with_one == [authors[-1][0]]:
        return ()
    return tuple(dict.fromkeys((name, one) for name, institutions in authors for one in institutions))


_A_FIELD: Final = 7
"""The rank of a field's name: below every heading's."""


def _lines(element: Element) -> Iterator[str]:
    """`element`'s text with a line break wherever a browser starts a new line, and nowhere else."""
    for child in element.children:
        if isinstance(child, str):
            yield child.replace("\n", " ")
        elif child.tag not in NOT_TEXT:
            apart = "\n" if child.tag == "br" or child.tag in BLOCKS else ""
            yield apart
            yield from _lines(child)
            yield apart


def _outermost(root: Element, tokens: frozenset[str]) -> tuple[tuple[Element, str], ...]:
    """Each element, with its text, carrying one of `tokens` that is not inside another, in page order."""
    found: list[tuple[Element, str]] = []
    waiting: list[Element] = [root]
    while waiting:
        element = waiting.pop()
        if element.tag in NOT_TEXT:
            continue
        if element.tokens & tokens:
            if text := element.text(spaced_blocks=True):
                found.append((element, text))
            continue
        waiting.extend(reversed([child for child in element.children if isinstance(child, Element)]))
    return tuple(found)


def _once[ValueT](candidates: Iterable[Harvested[ValueT]]) -> tuple[Harvested[ValueT], ...]:
    """`candidates` in order, each value listed once per source."""
    seen: set[tuple[object, CitationFieldSource]] = set()
    kept: list[Harvested[ValueT]] = []
    for candidate in candidates:
        key = (candidate.value, candidate.source)
        if key not in seen:
            seen.add(key)
            kept.append(candidate)
    return tuple(kept)


# Decoding --------------------------------------------------------------------------------------

_HTML_TYPES: Final = frozenset({"text/html", "application/xhtml+xml"})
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


def _is_html(raw: bytes, content_type: str | None) -> bool:
    """HTML by the bytes' own signature, or by the declared type when the bytes have no opinion."""
    sniffed = sniff_content_type(raw)
    declared = (content_type or "").split(";", 1)[0].strip().lower()
    return sniffed == "text/html" or (sniffed in (None, "application/xml") and declared in _HTML_TYPES)


def _decode(raw: bytes, content_type: str | None) -> str | None:
    for bom, encoding in _BOMS:
        if raw.startswith(bom):
            return _strict(raw[len(bom) :], encoding)
    declared = _HEADER_CHARSET.search(content_type or "")
    meta = _META_CHARSET.search(raw[:2048])
    label = (declared[1] if declared else meta[1].decode("ascii") if meta else "utf-8").lower()
    return _strict(raw, "cp1252" if label in _WINDOWS_1252_LABELS else label)


def _strict(raw: bytes, encoding: str) -> str | None:
    try:
        return raw.decode(encoding, errors="strict")
    except (LookupError, UnicodeDecodeError):
        return None


# The parsed page -----------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class _FromOneSource:
    authors: tuple[Harvested[tuple[str, ...]], ...] = ()
    organization_authors: tuple[Harvested[tuple[str, ...]], ...] = ()
    author_credentials: tuple[Harvested[str], ...] = ()
    title: tuple[Harvested[str], ...] = ()
    publication: tuple[Harvested[str], ...] = ()
    published_at: tuple[Harvested[datetime], ...] = ()
    published_months: tuple[Harvested[datetime], ...] = ()
    """Months stated with no day, each at its first day: a cite's date at month precision, taken only
    when no source states a day and Crossref deposits no month or year (`v1-e09-t20`)."""
    canonical_url: tuple[Harvested[str], ...] = ()
    dois: tuple[str, ...] = ()


_ARTICLE_TYPES: Final = frozenset(
    {
        "Article", "NewsArticle", "AnalysisNewsArticle", "OpinionNewsArticle", "ReportageNewsArticle",
        "BlogPosting", "Report", "ScholarlyArticle", "TechArticle",
    }
)  # fmt: skip
_WEB_PAGE: Final = "WebPage"
ORGANIZATION_TYPES: Final = frozenset(
    {
        "Organization", "Airline", "Consortium", "Cooperative", "Corporation", "EducationalOrganization",
        "CollegeOrUniversity", "FundingScheme", "GovernmentOrganization", "LibrarySystem", "LocalBusiness",
        "MedicalOrganization", "NGO", "NewsMediaOrganization", "OnlineBusiness", "PerformingGroup",
        "PoliticalParty", "Project", "FundingAgency", "ResearchProject", "ResearchOrganization",
        "SearchRescueOrganization", "SportsOrganization", "WorkersUnion",
    }
)  # fmt: skip
"""schema.org's `Organization` and the subtypes of it a cite's issuing body is typed with."""

_META_TITLE: Final = ("citation_title", "dc.title", "dcterms.title")
_META_AUTHORS_ONE_PER_TAG: Final = (
    "citation_author",
    "dc.creator",
    "dcterms.creator",
    "author",
    "article:author",
)
_AUTHOR_TAG: Final = "cxenseparse:author"
_META_PUBLICATION: Final = (
    "citation_journal_title", "citation_conference_title", "citation_publisher",
    "dc.publisher", "dcterms.publisher",
)  # fmt: skip
_META_DATE: Final = (
    "citation_publication_date", "citation_date", "citation_online_date", "article:published_time",
    "dc.date", "dcterms.date", "dc.date.issued", "dcterms.issued", "date",
)  # fmt: skip
_BEPRESS_DATE: Final = "bepress_citation_date"
"""Where a repository puts the year or month of a paper's publication; its other tags hold the upload's
day."""
_OF_ITS_PUBLICATION: Final = re.compile(
    r"publish|publication|issued|pub-?date|article-date|submitted|^(?:date|dc\.date|dcterms\.date)$|citation.*date"
)
"""The names of tags that say when a page was published, in whatever form (`v1-e09-t72`)."""
_OF_ITS_CHANGE: Final = re.compile(r"modif|updat|lastdate|revis")
_PERIOD_LINE_CHARS: Final = 250
_COPYRIGHT: Final = re.compile(r"copyright|\u00a9|\(c\)", re.IGNORECASE)
_IN_AN_APP: Final = ("!", "/")
"""How the marker on an address begins when it says which page an app shows. Any other marks a place on the
page, or names the page's typed data ("#webpage"), and is no part of a cite's address (`v1-e09-t72`)."""
_META_URL: Final = ("citation_public_url", "citation_abstract_html_url")
_META_DOI: Final = (
    "citation_doi",
    "dc.identifier",
    "dcterms.identifier",
    "prism.doi",
    "bepress_citation_doi",
)

_BYLINE_TOKENS: Final = frozenset(
    {"byline", "byline-author", "author", "authors", "author-name", "article-author", "contributor"}
)
_BIO_TOKENS: Final = frozenset(
    {
        "author-bio",
        "author-bios",
        "bio",
        "about-author",
        "about-the-author",
        "contributor-bio",
        "author-description",
    }
)
_BY: Final = re.compile(r"^(?:(?:written|story|report|reporting)\s+)?by\b[\s:]*", re.IGNORECASE)
_BYLINE_END: Final = re.compile(r"\s*(?:,|\||·|•|—|–|\s-\s)")
_NAME_SEPARATOR: Final = re.compile(r"\s+(?:and|&)\s+|\s*;\s*", re.IGNORECASE)
_AFTER_A_NAME: Final = re.compile(r"\s+[-–—|·:]+$")


class _Page:
    """One parsed page and the readings of it each source makes."""

    def __init__(self, markup: str, retrieved_url: str) -> None:
        self.root = parse_page(markup)
        self._elements = list(self.root.iter())
        self._url = retrieved_url
        self.meta = self._read_meta()

    def _read_meta(self) -> dict[str, list[str]]:
        meta: dict[str, list[str]] = {}
        for element in self._elements:
            if element.tag != "meta" or not element.get("content"):
                continue
            for attribute in ("name", "property"):
                if key := element.get(attribute).lower():
                    meta.setdefault(key, []).append(element.get("content"))
        return meta

    def _first_meta(self, key: str) -> str | None:
        values = self.meta.get(key)
        return values[0] if values else None

    # JSON-LD ------------------------------------------------------------------------------------

    @cached_property
    def _json_ld_blocks(self) -> list[str]:
        return [
            element.raw_text()
            for element in self._elements
            if element.tag == "script" and element.get("type").lower() == "application/ld+json"
        ]

    @cached_property
    def _article_node(self) -> dict[str, Any] | None:
        """The typed data the page gives of its article, else of itself."""
        nodes = list(json_ld_nodes(self._json_ld_blocks))
        return next((node for node in nodes if _ARTICLE_TYPES & json_ld_types(node)), None) or next(
            (node for node in nodes if _WEB_PAGE in json_ld_types(node)), None
        )

    def json_ld(self) -> _FromOneSource:
        node = self._article_node
        if node is None:
            return _FromOneSource()
        stated = _listed(node.get("author"))
        authors = _json_ld_names([item for item in stated if not _is_organization(item)])
        organizations = _json_ld_names([item for item in stated if _is_organization(item)])
        return _FromOneSource(
            title=_texts(_JSON_LD, node.get("headline"), node.get("name"), unescape=True),
            authors=(Harvested(authors, _JSON_LD, ", ".join(authors)),) if authors else (),
            organization_authors=(
                (Harvested(organizations, _JSON_LD, ", ".join(organizations)),) if organizations else ()
            ),
            author_credentials=_json_ld_credentials(node.get("author")),
            publication=_texts(_JSON_LD, *_json_ld_first_names(node.get("isPartOf"), node.get("publisher"))),
            published_at=_dates(_JSON_LD, node.get("datePublished")),
            canonical_url=self._urls(_JSON_LD, node.get("url"), _id_of(node.get("mainEntityOfPage"))),
            dois=_dois(_json_ld_strings(node.get("identifier")), _json_ld_strings(node.get("sameAs"))),
        )

    # Meta tags and OpenGraph ----------------------------------------------------------------------

    def meta_tags(self) -> _FromOneSource:
        authors = (
            names
            for key in _META_AUTHORS_ONE_PER_TAG
            if (
                names := tuple(
                    name
                    for value in self.meta.get(key, [])
                    for part in value.split(";")
                    for one in people_in_one_string(_BY.sub("", part))
                    if (name := _as_name(one))
                )
            )
        )
        return _FromOneSource(
            title=_texts(_META_TAG, *map(self._first_meta, _META_TITLE)),
            authors=tuple(Harvested(names, _META_TAG, ", ".join(names)) for names in authors),
            publication=_texts(_META_TAG, *map(self._first_meta, _META_PUBLICATION)),
            published_at=_dates(_META_TAG, *map(self._first_meta, _META_DATE)),
            canonical_url=self._urls(_META_TAG, self.canonical_link(), *map(self._first_meta, _META_URL)),
            dois=_dois(*(self.meta.get(key, []) for key in _META_DOI)),
        )

    def author_tag(self) -> tuple[Harvested[tuple[str, ...]], ...]:
        """The names in the `cXenseParse:author` tags, split at the separator each tag states."""
        names = _distinct_names(
            part
            for element in self._elements
            if element.tag == "meta"
            and _AUTHOR_TAG in (element.get("name").lower(), element.get("property").lower())
            for part in element.get("content").split(element.get("data-separator") or ";")
        )
        return (Harvested(names, _META_TAG, ", ".join(names)),) if names else ()

    def opengraph(self) -> _FromOneSource:
        return _FromOneSource(
            title=_texts(_OPENGRAPH, self._first_meta("og:title")),
            publication=_texts(_OPENGRAPH, self._first_meta("og:site_name")),
            canonical_url=self._urls(_OPENGRAPH, self._first_meta("og:url")),
        )

    def canonical_link(self) -> str | None:
        for element in self._elements:
            if (
                element.tag == "link"
                and "canonical" in element.get("rel").lower().split()
                and element.get("href")
            ):
                return element.get("href")
        return None

    def _urls(self, source: CitationFieldSource, *stated: object) -> tuple[Harvested[str], ...]:
        found: list[Harvested[str]] = []
        for value in stated:
            if isinstance(value, str) and value.strip():
                resolved = urljoin(self._url, value.strip())
                parts = urlsplit(resolved)
                if (
                    parts.scheme in ("http", "https")
                    and parts.netloc
                    and not any(c.isspace() for c in resolved)
                ):
                    if not parts.fragment.startswith(_IN_AN_APP):
                        resolved = resolved.partition("#")[0]
                    found.append(Harvested(resolved, source, value.strip()))
        return tuple(found)

    def title_element(self) -> tuple[Harvested[str], ...]:
        title = next((element for element in self._elements if element.tag == "title"), None)
        text = title.text() if title is not None else ""
        return (Harvested(text, _HEURISTIC, text),) if text else ()

    # Byline and bios ----------------------------------------------------------------------------------

    @cached_property
    def _titles(self) -> tuple[str, ...]:
        """Every title the page states of itself."""
        titles = (*self.json_ld().title, *self.meta_tags().title, *self.opengraph().title)
        return tuple(title.value for title in (*titles, *self.title_element()))

    @cached_property
    def places(self) -> AuthorPlaces:
        named = [named for kind in self._may_name_the_author for named in kind]
        return AuthorPlaces(self.root, self._titles, named, self._column)

    @cached_property
    def _column(self) -> OwnColumn:
        return read_own_column(self.root)

    @cached_property
    def _may_name_the_author(self) -> tuple[tuple[NamedElement, ...], ...]:
        """The elements that name somebody as an author: those classed as a byline, then the `rel="author"`
        links, then the `itemprop="author"` elements, each kind in page order."""
        kinds = (
            (NamedElement(e, self.byline_names(e)) for e in self._elements if e.tokens & _BYLINE_TOKENS),
            (
                NamedElement(e, self._names_marked(e.text()))
                for e in self._elements
                if e.tag == "a" and "author" in e.get("rel").lower().split()
            ),
            (
                NamedElement(e, self._names_marked(_itemprop_name(e)))
                for e in self._elements
                if e.get("itemprop") == "author"
            ),
        )
        return tuple(tuple(named for named in kind if named.names) for kind in kinds)

    def byline_names(self, byline: Element) -> tuple[str, ...]:
        """The names an element classed as a byline holds; nobody when they may run into the next words."""
        if parts := _name_parts(byline):
            names = _distinct_names(name for part in parts for name in self._names_marked(part.text()))
            return names[:1] + tuple(name for name in names[1:] if not names_a_body(name))
        said = byline.text(leaving_out=frozenset({"time"}))
        text = _BY.sub("", self._name_alone(said))
        names = _distinct_names(people_marked(text, self._bodies) or _up_to_a_comma(text))
        return _with_its_footnote(names, _up_to_a_comma(_BY.sub("", said))[0])

    def _names_marked(self, text: str) -> tuple[str, ...]:
        """The names of `text`, which an element marked as an author's gives as one: the people it lists,
        else the whole."""
        alone = _BY.sub("", self._name_alone(text))
        names = _distinct_names(people_marked(alone, self._bodies) or [alone])
        return _with_its_footnote(names, _BY.sub("", text))

    @cached_property
    def _bodies(self) -> Bodies:
        """The page's site, publication and publisher, and the organizations it types as its author."""
        read = (self.json_ld(), self.meta_tags(), self.opengraph())
        organizations = (name for one in read[0].organization_authors for name in one.value)
        publications = (stated.value for one in read for stated in one.publication)
        return Bodies([*publications, *self.meta.get("application-name", []), *organizations])

    def _name_alone(self, text: str) -> str:
        """`text`, an element marked as an author's, up to the words after its names; nothing when they may go
        on into something unknown (:mod:`~debate_core.retrieval.joined_by`)."""
        return self._column.joined_by.names_alone(text)

    @cached_property
    def _marked_as(self) -> tuple[tuple[tuple[str, ...], str], ...]:
        """The names of each element marked as an author's that stands with the title, and its text."""
        return tuple(
            (named.names, _BY.sub("", named.element.text(leaving_out=frozenset({"time"}))).strip())
            for kind in self._may_name_the_author
            for named in kind
            if self.places.of(named.element, named.names) is Place.OWN
        )

    def marked_alone(self) -> tuple[str, ...]:
        return tuple(dict.fromkeys(text for names, text in self._marked_as if names == (text,)))

    def marked_behind_a_comma(self) -> tuple[str, ...]:
        return tuple(dict.fromkeys(name for _, text in self._marked_as for name in only_behind_a_comma(text)))

    def may_be_marked(self) -> tuple[tuple[tuple[str, ...], ...], ...]:
        """For each element marked as an author's that stands with the title and whose names may go on into
        the next words: the people of each way to read it (`v1-e09-t91`)."""
        joined_by = self._column.joined_by
        found: list[tuple[tuple[str, ...], ...]] = []
        for element in self._elements:
            by_its_mark = element.tag == "a" and "author" in element.get("rel").lower().split()
            if not (element.tokens & _BYLINE_TOKENS or by_its_mark or element.get("itemprop") == "author"):
                continue
            text = element.text(leaving_out=frozenset({"time"}))
            ways = joined_by.may_be_marked(text)
            readings = tuple(people_on(_BY.sub("", said), a_byline=True) for said in ways)
            if not (readings := readings or joined_by.may_name(text)):
                continue
            said = ((text,), readings[0]) if ways else ((text,),)
            if any(self.places.of(element, names) is Place.OWN for names in said):
                found.append(readings)
        return tuple(found)

    def byline(self) -> _FromOneSource:
        """The authors the page's own byline names, and its date. A name that stands away from the title is
        kept as a guess, and one from a menu or a box about other articles is not read (`v1-e09-t71`)."""
        names, source = self._bylined(Place.OWN), _BYLINE
        if names and self._may_name_the_author[0]:
            names, whole = self._co_authors(names)
            source = _BYLINE if whole else _HEURISTIC
        if not names:
            names, source = self._bylined(Place.ELSEWHERE), _HEURISTIC
        bylines = [
            element
            for element in self._elements
            if element.tokens & _BYLINE_TOKENS
            and self.places.of(element, self.byline_names(element)) is not _OTHERS
        ]
        times = [
            e.get("datetime") or e.get("content")
            for e in self._elements
            if (e.tag == "time" and any(e in byline.iter() for byline in bylines))
            or e.get("itemprop") == "datePublished"
        ]
        return _FromOneSource(
            authors=(Harvested(names, source, ", ".join(names)),) if names else (),
            published_at=_dates(_BYLINE, *times)[:1],
        )

    def marked_beside_the_title(self) -> tuple[str, ...]:
        """The people whom the elements classed as a byline name with the title; nobody when the page's author
        line names them all. An element that holds more than names ("Global Affairs") is left out."""
        names = [
            named.names
            for named in self._may_name_the_author[0]
            if all(map(reads_as_a_person, named.names))
            and self.places.of(named.element, named.names) is Place.OWN
        ]
        if not names:
            return ()
        marked, whole = self._co_authors(names[0])
        everyone = {name for one in names for name in one}
        return () if whole else tuple(name for name in marked if name in everyone)

    def own_citation(self, found: CitationCandidates) -> tuple[Harvested[tuple[str, ...]], ...]:
        """The authors the page's own "how to cite" line names, for a page that names none in any other way
        (:mod:`~debate_core.retrieval.own_citation`)."""
        bodies = [*(candidate.value for candidate in found.publication), urlsplit(self._url).netloc]
        stated = read_own_citation(self.places.lines, self._titles, bodies=bodies)
        return () if stated is None else (Harvested(stated.names, _BYLINE, stated.text),)

    def publications(self, stated: Iterable[Harvested[str]]) -> tuple[Harvested[str], ...]:
        """The publications the metadata states, without a mark left at a name's end ("Harbor Review -").
        For an English page, one in another script gives way to the page's own English name, and is a guess
        when it states none (`v1-e09-t72`)."""
        names = _once(
            replace(one, value=bare)
            for one in stated
            if (bare := _AFTER_A_NAME.sub("", one.value)) and any(c.isalnum() for c in bare)
        )
        title = next(iter(self._titles), "")
        if not _is_latin(title) or not any(map(_is_in_another_script, (one.value for one in names))):
            return names
        in_english = tuple(one for one in names if not _is_in_another_script(one.value))
        title_element = next((title.value for title in self.title_element()), "")
        after = read_name_after_the_title(self.root, title_element, self._titles, url=self._url)
        if not in_english and after is not None and after.confirmed:
            in_english = (Harvested(after.name, _BYLINE, after.text),)
        return in_english or tuple(replace(one, source=_HEURISTIC) for one in names)

    def ungarbled(self, titles: Iterable[Harvested[str]]) -> tuple[Harvested[str], ...]:
        """`titles` without those that garble the page's heading, when `og:title` is that heading."""
        stated = {title.value for title in self.opengraph().title}
        headings = {e.text(spaced_blocks=True) for e in self._elements if e.tag in ("h1", "h2")} & stated
        spelled = {_spelled(heading) for heading in headings} - {""}
        return tuple(
            title for title in titles if title.value in headings or _spelled(title.value) not in spelled
        )

    def own_publication(self, found: CitationCandidates) -> tuple[Harvested[str], ...]:
        """The publication the page names in its title, header or copyright line alone
        (:mod:`~debate_core.retrieval.own_publication`)."""
        title_element = next((title.value for title in self.title_element()), "")
        authors = {natural_order(name) for candidate in found.authors for name in candidate.value}
        stated = read_own_publication(
            self.root, title_element, [title.value for title in found.title], url=self._url, authors=authors
        )
        if stated is None or not stated.confirmed:
            after = read_name_after_the_title(
                self.root, title_element, self._titles, url=self._url, authors=authors
            )
            stated = after or stated
        if stated is None:
            return ()
        return (Harvested(stated.name, _BYLINE if stated.confirmed else _HEURISTIC, stated.text),)

    def with_its_revision(self, found: CitationCandidates) -> CitationCandidates:
        """`found` with the revision the entry states (:mod:`~debate_core.retrieval.entry_revision`)."""
        published = [
            stated.calendar_date
            for candidate in found.published_at
            if (stated := parse_stated_date(candidate.raw)) is not None
        ]
        lines = [line.text for line in self.places.lines]
        revision = read_revision(lines, self.places.title_line, published)
        if revision is None:
            return found
        moment = datetime(revision.day.year, revision.day.month, revision.day.day, tzinfo=UTC)
        return replace(
            found,
            revision=Harvested(moment, _BYLINE, revision.text),
            revision_precision=revision.precision,
        )

    def printed_day(self, found: CitationCandidates) -> PrintedDay | None:
        """The day printed beside the title (:mod:`~debate_core.retrieval.printed_date`)."""
        nodes = list(json_ld_nodes(self._json_ld_blocks))
        kinds = [kind for node in nodes for kind in json_ld_types(node)]
        addresses = (self._url, *(candidate.value for candidate in found.canonical_url))
        stated = DatesForMachines(
            published=(
                *(node["datePublished"] for node in nodes if isinstance(node.get("datePublished"), str)),
                *self._meta_dates(_OF_ITS_PUBLICATION),
                *(address for url in addresses if (address := address_date(url)) is not None),
            ),
            changed=(
                *(node["dateModified"] for node in nodes if isinstance(node.get("dateModified"), str)),
                *self._meta_dates(_OF_ITS_CHANGE),
            ),
            is_an_event=any(kind.endswith("Event") for kind in kinds)
            or any("event" in kind.lower() for kind in self.meta.get("og:type", [])),
        )
        times = [element for element in self._elements if element.tag == "time" and element.get("datetime")]
        return read_printed_day(self.places, times, stated, self._names_beside_a_day(found, nodes))

    def _names_beside_a_day(self, found: CitationCandidates, nodes: Sequence[dict[str, Any]]) -> PageNames:
        """What the page states of itself that may stand before its day too
        (:mod:`~debate_core.retrieval.day_label`)."""
        typed = [section for node in nodes for section in _listed(node.get("articleSection"))]
        in_menus = [
            element.text(spaced_blocks=True)
            for element in self._elements
            if element.tag == "a" and self.places.is_in_a_menu(element)
        ]
        descriptions = ("description", "og:description", "twitter:description")
        return PageNames(
            authors=tuple(name for candidate in found.authors for name in candidate.value),
            sites=tuple(candidate.value for candidate in found.publication),
            sections=(
                *(section for section in typed if isinstance(section, str)),
                *self.meta.get("article:section", ()),
                *in_menus,
            ),
            descriptions=tuple(text for name in descriptions for text in self.meta.get(name, ())),
            address=self._url,
        )

    def _meta_dates(self, names: re.Pattern[str]) -> Iterator[str]:
        for name, values in self.meta.items():
            if names.search(name) and not (names is _OF_ITS_PUBLICATION and _OF_ITS_CHANGE.search(name)):
                yield from (value for value in values if "://" not in value)

    def with_its_period(self, found: CitationCandidates) -> CitationCandidates:
        """`found` with the year or month that is all its metadata states, when its own column prints it."""
        published = (self._article_node or {}).get("datePublished")
        said = [published, *map(self._first_meta, (*_META_DATE, _BEPRESS_DATE))]
        statements = [one for one in said if isinstance(one, str)]
        for statement in statements:
            if (period := period_of(statement)) is None:
                continue
            first, precision = period
            if self._prints(first, precision):
                source = Harvested(
                    datetime(first.year, first.month, 1, tzinfo=UTC), _HEURISTIC, statement.strip()
                )
                return replace(found, period=source, period_precision=precision)
        return found

    def _prints(self, first: date, precision: DatePrecision) -> bool:
        """Whether a short line of the page's own column, no copyright line, holds the period."""
        return any(
            len(line.text) <= _PERIOD_LINE_CHARS
            and _COPYRIGHT.search(line.text) is None
            and says_the_period(line.text, first, precision)
            for line in self.places.lines
        )

    def without_unprinted_months(self, found: CitationCandidates) -> CitationCandidates:
        """`found`, whose months are its address's alone, saying of which the page never prints the year."""
        months = (month.value for month in found.published_months)
        return replace(
            found,
            unprinted_months=tuple(
                month for month in months if not self._prints(month.date(), DatePrecision.YEAR)
            ),
        )

    def _bylined(self, place: Place) -> tuple[str, ...]:
        """The names standing at `place`: the first element's classed as a byline, else every `rel="author"`
        link's, else every `itemprop="author"` element's. Away from the title, only names of people."""
        for index, kind in enumerate(self._may_name_the_author):
            found = [
                named.names
                for named in kind
                if (place is Place.OWN or all(reads_as_a_person(natural_order(name)) for name in named.names))
                and self.places.of(named.element, named.names) is place
            ]
            if found:
                return found[0] if index == 0 else _distinct_names(name for names in found for name in names)
        return ()

    def _co_authors(self, first: tuple[str, ...]) -> tuple[tuple[str, ...], bool]:
        """`first`, the names of the first element classed as a byline, with everybody else such an element
        names beside the title; and whether the page's author line shows that they are its authors
        (`v1-e09-t72`). A commission's members are each marked too, and so is a photographer."""
        marked = list(first)
        for named in self._may_name_the_author[0]:
            line = self.places.line_of(named.element)
            if line is None or labels_another(self.places.lines, line):
                continue
            if self.places.of(named.element, named.names) is Place.OWN:
                marked += [
                    name
                    for name in named.names
                    if reads_as_a_person(name) and not any(same_person(name, other) for other in marked)
                ]
        if len(marked) == len(first):
            return first, True
        line = read_author_line(self.places.lines, next(iter(self._titles), None), places=self.places)
        shown = line.names if line is not None and line.doubt is None else ()
        return tuple(marked), all(any(same_person(name, other) for other in shown) for name in marked)

    # The site's accounts ------------------------------------------------------------------------------

    def without_accounts(self, found: CitationCandidates) -> WithoutAccounts | None:
        """What the page states of its author without its accounts, or None when no author it names is one
        (:mod:`~debate_core.retrieval.account_names`)."""
        stated = _once((*found.leading_authors, *found.authors))
        names = [name for candidate in stated for name in candidate.value]
        suspects = [account for name in names if (account := account_in(name, SpelledOut())) is not None]
        if not suspects:
            return None
        typed = {name for candidate in found.organization_authors for name in candidate.value}
        site = self._site_names(found)
        bodies = site | {bare_body(name) for name in typed}
        spelled_out = SpelledOut(self._full_names(suspects), bodies)
        accounts = {name: account for name in names if (account := account_in(name, spelled_out, typed))}
        if not accounts:
            return None
        authors = _leaving_out(stated, lambda name: name in accounts)
        address = {letters(label) for label in (urlsplit(self._url).hostname or "").split(".")}
        organizations = _leaving_out(
            found.organization_authors, lambda name: bare_body(name) in site | address
        )
        in_their_place = tuple(
            candidate
            for candidate in authors
            if all(
                reads_as_a_person(natural_order(name)) and bare_body(name) not in bodies
                for name in candidate.value
            )
        )
        if not in_their_place and not organizations:
            in_their_place = self.own_citation(found)
        stands = any(name not in accounts for name in stated[0].value)
        about = (found.leading_authors or found.authors) if stands else in_their_place[:1]
        credited = [name for candidate in about for name in candidate.value if name not in accounts]
        article = self._article_node or {}
        credentials = (*_json_ld_credentials(article.get("author"), of=credited), *self.bios(set(credited)))
        return WithoutAccounts(
            accounts=tuple(accounts.items()),
            authors=authors,
            organization_authors=organizations,
            next_authors=in_their_place,
            author_credentials=next(iter(credentials), None),
        )

    def not_people(self, found: CitationCandidates) -> tuple[str, ...]:
        """The names among `found`'s authors that are an organization's, the site's or an account's."""

        def named_as_a_body(name: str) -> bool:
            return names_a_body(name) or names_an_institution(name)

        site = self._site_names(found)
        typed = {name for candidate in found.organization_authors for name in candidate.value}
        accounts = dict(found.without_accounts.accounts) if found.without_accounts is not None else {}
        return tuple(
            dict.fromkeys(
                name
                for candidate in found.authors
                for name in candidate.value
                if name in typed or name in accounts or bare_body(name) in site or named_as_a_body(name)
            )
        )

    def _site_names(self, found: CitationCandidates) -> frozenset[str]:
        """The site's, the publication's and the publisher's names, by :func:`bare_body`."""
        nodes = list(json_ld_nodes(self._json_ld_blocks))
        sites = [node for node in nodes if "WebSite" in json_ld_types(node)]
        named = (organization_name(node) for node in (*sites, *json_ld_publishers(nodes)))
        return frozenset(
            bare_body(name)
            for name in (
                *(candidate.value for candidate in found.publication),
                *self.meta.get("application-name", []),
                *filter(None, named),
            )
        )

    def _full_names(self, logins: Sequence[str]) -> tuple[str, ...]:
        """The names in full, with the letters of one of `logins`, that stand where a name counts.

        With the article's title (`v1-e09-t71`), the whole text of an element that names the author, or of a
        link to that login's own page; and the opening of the bio typed data gives that login."""
        spelled = {letters(login) for login in logins}
        naming = [named.element for kind in self._may_name_the_author for named in kind]
        naming += [e for e in self._elements if e.tag == "a" and _last_folder(e.get("href")) in spelled]
        found = [
            text
            for element in naming
            if letters(text := _BY.sub("", element.text(spaced_blocks=True))) in spelled
            and self.places.of(element, (text,)) is Place.OWN
        ]
        for person in json_ld_people(self._json_ld_blocks):
            name, bio = person.get("name"), person.get("description")
            if isinstance(name, str) and isinstance(bio, str) and html.unescape(name).strip() in logins:
                found += filter(None, [opening_name(html.unescape(bio), html.unescape(name))])
        return tuple(dict.fromkeys(found))

    def bios(self, author_names: set[str]) -> tuple[Harvested[str], ...]:
        """The first author bio's paragraphs that name one of `author_names`, verbatim but for whom they
        thank."""
        for element in self._elements:
            if not element.tokens & _BIO_TOKENS:
                continue
            paragraphs = [e.text() for e in element.iter() if e.tag == "p"] or [
                element.text(leaving_out=HEADINGS)
            ]
            naming = [text for text in paragraphs if any(_names_in(name, text) for name in author_names)]
            if bio := " ".join(filter(None, map(without_thanks, naming))):
                return (Harvested(bio, _BYLINE, " ".join(naming)),)
        return ()


def _leaving_out(
    candidates: Iterable[Harvested[tuple[str, ...]]], left_out: Callable[[str], bool]
) -> tuple[Harvested[tuple[str, ...]], ...]:
    """`candidates` without the names that are `left_out`, and without those that then name nobody."""
    kept = (
        replace(candidate, value=tuple(name for name in candidate.value if not left_out(name)))
        for candidate in candidates
    )
    return tuple(candidate for candidate in kept if candidate.value)


def _last_folder(address: str) -> str:
    """The letters of the last part of an address's path: "maraquell" for "/author/mara-quell/"."""
    path = re.split(r"[?#]", address, maxsplit=1)[0]
    return letters(unquote(path.rstrip("/").rpartition("/")[2]))


def _is_latin(text: str) -> bool:
    """Whether any letter of `text` is of the Latin script, as an English title's and name's are."""
    return any(unicodedata.name(character, "").startswith("LATIN") for character in text)


def _is_in_another_script(text: str) -> bool:
    return any(character.isalpha() for character in text) and not _is_latin(text)


def _spelled(title: str) -> str:
    """`title`'s letters and digits alone."""
    return "".join(character for character in title if character.isalnum())


def _names_in(name: str, text: str) -> bool:
    """Whether `text` names `name` in full, as whole words."""
    return re.search(rf"(?<!\w){re.escape(name)}(?!\w)", text) is not None


# Reading values ------------------------------------------------------------------------------------


def _texts(
    source: CitationFieldSource, *values: object, unescape: bool = False
) -> tuple[Harvested[str], ...]:
    """Each string of `values` with its white space made single; with `unescape`, its HTML entities
    read as the characters they stand for, `raw` keeping them as written (JSON-LD, `v1-e09-t20`)."""
    stripped = (" ".join(value.split()) for value in values if isinstance(value, str))
    return tuple(
        Harvested(" ".join(html.unescape(text).split()) if unescape else text, source, text)
        for text in stripped
        if text
    )


def _dates(source: CitationFieldSource, *values: object) -> tuple[Harvested[datetime], ...]:
    found: list[Harvested[datetime]] = []
    for value in values:
        if isinstance(value, str) and (stated := parse_stated_date(value)) is not None:
            found.append(Harvested(stated.moment, source, value.strip()))
    return tuple(found)


def _dois(*groups: Iterable[str]) -> tuple[str, ...]:
    return tuple(
        dict.fromkeys(doi for group in groups for value in group for doi in detect_identifiers(value).dois)
    )


def _as_name(value: str) -> str | None:
    """`value` as an author's name, or `None` when it is not one: a URL, an address, a number, or the
    text of a link beside a name. A sign before the name is dropped."""
    name = without_sign(" ".join(_BY.sub("", value).split()))
    if not name or len(name) > 100 or "@" in name or "://" in name or name.startswith("www."):
        return None
    if not any(character.isalpha() for character in name) or any(character.isdigit() for character in name):
        return None
    return None if is_link_text(name) else name


def _distinct_names(values: Iterable[str]) -> tuple[str, ...]:
    return tuple(dict.fromkeys(name for value in values if (name := _as_name(value))))


def _name_parts(byline: Element) -> list[Element]:
    """The parts of an element classed as a byline that each hold a name; none when its text holds them."""
    named = [e for e in byline.iter() if e.get("itemprop") == "name"]
    return named or [e for e in byline.iter() if e.tag == "a"]


def _with_its_footnote(names: tuple[str, ...], said: str) -> tuple[str, ...]:
    """`names` as the page has them, `said`, when they are one name and what runs into its footnote's mark:
    "Mara Quell*Affiliation". The cite's name ends at the mark
    (:mod:`~debate_core.application.credited_authors`)."""
    said = " ".join(said.split())
    return (said,) if len(names) == 1 and names[0] != said and up_to_its_footnote(said) == names[0] else names


def _up_to_a_comma(text: str) -> list[str]:
    return _NAME_SEPARATOR.split(_BYLINE_END.split(text, maxsplit=1)[0])


def _itemprop_name(element: Element) -> str:
    named = next((e for e in element.iter() if e is not element and e.get("itemprop") == "name"), None)
    return (named or element).get("content") or (named or element).text()


def _mapping(value: object) -> dict[str, Any] | None:
    return cast(dict[str, Any], value) if isinstance(value, dict) else None


def _listed(value: object) -> list[object]:
    return cast(list[object], value) if isinstance(value, list) else [value]


def _json_ld_names(value: object) -> tuple[str, ...]:
    """Names from a JSON-LD person or organization, a list of them, or plain strings, in order.

    A name's HTML entities are read as the characters they stand for, before it is judged a name: some
    writers escape JSON-LD as if it were markup, and "O&#8217;Brien" holds digits (`v1-e09-t20`).
    """
    names = (
        mapping.get("name") if (mapping := _mapping(item)) is not None else item for item in _listed(value)
    )
    return _distinct_names(
        one for name in names if isinstance(name, str) for one in people_in_one_string(html.unescape(name))
    )


def _json_ld_first_names(*values: object) -> Iterator[str]:
    """The name of each of `values` (an organization or periodical, or a list of them), in order."""
    for value in values:
        names = _json_ld_names(value)
        if names:
            yield names[0]


def organization_name(node: dict[str, Any]) -> str | None:
    """A JSON-LD node's name as text, its HTML entities read; None when it states none."""
    name = node.get("name")
    return (" ".join(html.unescape(name).split()) or None) if isinstance(name, str) else None


def _is_organization(author: object) -> bool:
    """Whether a JSON-LD `author` entry is typed as an organization (and not also as a person)."""
    mapping = _mapping(author)
    if mapping is None:
        return False
    types = json_ld_types(mapping)
    return bool(types & ORGANIZATION_TYPES) and "Person" not in types


def _json_ld_credentials(authors: object, *, of: Sequence[str] | None = None) -> tuple[Harvested[str], ...]:
    """'Name, job title, affiliation' for each JSON-LD person author that states either, joined by '; '; with
    `of`, for those people alone."""
    people = None if of is None else {person_key(name) for name in of}
    stated: list[str] = []
    for item in _listed(authors):
        if _is_organization(item):
            continue
        author = _mapping(item)
        name = (
            _as_name(html.unescape(author.get("name", "")))
            if author is not None and isinstance(author.get("name"), str)
            else None
        )
        if author is None or name is None or (people is not None and person_key(name) not in people):
            continue
        job_title = _texts(_JSON_LD, author.get("jobTitle"))
        affiliations = [
            mapping.get("name") if (mapping := _mapping(entry)) is not None else entry
            for entry in _listed(author.get("affiliation"))
        ]
        parts = [
            *(candidate.value for candidate in job_title),
            *(c.value for c in _texts(_JSON_LD, *affiliations)),
        ]
        if parts:
            stated.append(", ".join((name, *parts)))
    credentials = "; ".join(stated)
    return (Harvested(credentials, _JSON_LD, credentials),) if credentials else ()


def _json_ld_strings(value: object) -> list[str]:
    """Strings in a JSON-LD `identifier` or `sameAs`: plain, a PropertyValue's `value`, or a list."""
    found: list[str] = []
    for item in _listed(value):
        mapping = _mapping(item)
        inner = mapping.get("value") if mapping is not None else item
        if isinstance(inner, str):
            found.append(inner)
    return found


def _id_of(value: object) -> object:
    mapping = _mapping(value)
    return value if mapping is None else mapping.get("@id") or mapping.get("url")

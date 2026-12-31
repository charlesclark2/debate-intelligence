"""CitationService: a card's cite, each field with its source and whether that verifies it (v1-e06-t01).

:meth:`CitationService.resolve` turns an article and one of its snapshots into a
:class:`~debate_core.domain.Citation`. Nothing in it is written or guessed by a model (architecture
proposal §8, §19): each field is a value some source states, or it is missing. The one exception is
optional and dev-only: a model's choice among the harvested values (below, `v1-e09-t20`).

## Where values come from

1. **The page.** For a snapshot the platform retrieved, the stored raw bytes are read by
   :func:`~debate_core.retrieval.citation_harvest.harvest_page`: JSON-LD, meta tags, OpenGraph,
   bylines and author bios, and the URL's own heuristics. A snapshot of any other provenance (a
   user's pasted text) holds no markup, so only its URL is read
   (:func:`~debate_core.retrieval.citation_harvest.harvest_url`), and the title the user gave the
   article, which is a heuristic.
2. **Crossref, by DOI.** The first DOI the page's metadata or URL states, else the article's own, is
   looked up through the :class:`~debate_core.application.ports.doi_metadata.DoiMetadataSource` port,
   once per DOI (the adapter caches). Crossref gives the title, the container title as the
   publication, the first whole date (a year or a month alone is never completed, `v1-e06-t13`: with
   no whole date anywhere, its first month, else its first year, is taken at that precision), the
   authors, and each author's deposited affiliations as credentials. A lookup that fails is logged
   and the cite is resolved from the page: a Crossref outage never fails a cite. The outcome is on the
   :class:`CitationResolution` (:class:`CrossrefOutcome`).

   **The one DOI on a PDF's first page** (`v1-e09-t88`) is looked up when nothing else gives one, and it may
   be a cited work's. Crossref's answer is used only when its title is the page's title and the surname of one
   of its authors is on the page (:mod:`~debate_core.retrieval.first_page_doi`); otherwise none of it is. No
   source is ever looked up twice.

   **A PDF's cover sheet** (`v1-e09-t88`) verifies each field that its reference and another of its lines
   agree on (:mod:`~debate_core.retrieval.cover_sheet`), with the source `byline`. A field on which the cover
   and Crossref disagree is not verified (:mod:`debate_core.application.cover_and_deposit`).

3. **An arXiv paper's abstract page** (`v1-e09-t41`). arXiv's HTML and PDF copies, and ar5iv's, state no
   author or date a rule can trust, so for a link that opens a paper there the authors, title, publication
   and date are the abstract page's (:mod:`debate_core.retrieval.arxiv_abstract`) in place of the page's
   own, and no DOI is looked up: the card quotes the copy on arXiv, not a journal's. A snapshot of the
   abstract page is read as it is. For any other copy the page comes through
   :class:`~debate_core.application.ports.cite_pages.CitePages`, saved copy first; a service built with
   none reads none. An abstract page that cannot be read leaves the cite as the source states it, and
   :attr:`CitationResolution.page_warning` says why. Citing a stored card again never requests the page.

## Which value wins, and what verifies it

Per field, the candidate from the highest source in :data:`SOURCE_PRECEDENCE` wins: Crossref, then
JSON-LD, meta tags, OpenGraph, byline, the platform's retrieval record, heuristic; within one
source, the first found. One exception: the authors a page's own author tag names
(`leading_authors`, `v1-e09-t41`) win over its JSON-LD, and lose only to Crossref. A field with no
candidate is `missing`. The publication date is chosen at the finest precision any source states
(`v1-e06-t13`): a day from any source, by that precedence, before a Crossref year or month, which is
taken only when no source states a day. No year or month is ever completed to a day. When the page's metadata
states a year or a month alone, and the page prints it, a guessed day gives way to it (`v1-e09-t72`).

**The day a page prints beside its title** (`v1-e09-t72`) is then set against the date that won. It is the
cite's, verified, when no source gave one that verifies and nothing the page states disagrees. When two dates
disagree, nothing is verified (:mod:`~debate_core.application.printed_dates`). Never a paper's copy on arXiv,
a revised entry, or a date from Crossref. A day under a label that is none of publication, "Comments due", is
shown and never verified (`v1-e09-t87`).

**A revised encyclopedia entry** (`v1-e09-t82`) is dated by the substantive revision it states beside its
first publication, over every other date, Crossref's included: the text a card quotes is the revision's (the
coach's ruling of 2026-12-27).

**The page's own author line** (`v1-e09-t59`), "By ..." or "Authors: ..." under the article's title, is then
set against the authors that won. When the two share nobody, the metadata named somebody else, such as the
journal's editor, and the line's names are the cite's, unverified. When the metadata names nobody, or no
person, the line's names are verified, and so are names in links to their writers' own pages; a line that
names more than the metadata wins whole (`v1-e09-t72`, :mod:`~debate_core.application.credited_authors`).
Crossref's authors and arXiv's are never set against it. **Where the page's places name different numbers of
authors** (`v1-e09-t87`), the list that holds all the others wins, and with no such list nobody is verified.

**A site's account** (`v1-e09-t64`), "admin" or a login, that stands where the page names its author is then
left out with its credentials. Its place goes to whoever else the page names, never to the site
(:func:`~debate_core.application.credited_authors.leave_out_the_accounts`). With nobody found the cite has no
author, and :attr:`CitationResolution.author_note` quotes the account. Only a retrieved page's own names are
judged: not Crossref's, arXiv's or a user's.

**The site's name at the end of a title** is dropped (`v1-e09-t59`): "Title | Site", when what follows the
last separator is exactly the cite's publication. The field's `raw` keeps the whole.

A value is **verified** when its source is an explicit statement (anything but `heuristic`) and the
platform retrieved the source itself (`PUBLISHER_RETRIEVED`). A heuristic is never verified, and
nothing about a user's pasted text is: not even Crossref's answer for a DOI in its URL, because
nothing shows the text is that work. The provenance mode travels on the resolution and into the
formatted cite, so it stays visible.

**Credentials** are only ever an explicit author bio on the page, JSON-LD's `jobTitle` and
`affiliation`, or Crossref's affiliations (ac3), each of a person author. Otherwise the field is
missing and the cite carries no qualification.

**An organization as the author** (`v1-e06-t02`). When no source names a person, an organization a
typed source names as the author stands in: a JSON-LD `author` typed `Organization` or a subtype, or
a Crossref contributor deposited with a whole name and no family name. The cite marks it
(`authors_are_organizations`), and its short cite keeps the name whole. Beside a named person an
organization is not an author, and nothing else ever makes one: not a site name, `og:site_name`, a
publisher or the publication. With no typed organization, `authors` stays missing, but for one case:

**An organization's own statement** (`v1-e09-t59`), an open letter or a press release that names no writer, is
the organization's, when `cite.choose` was asked, answered and named nobody either, and the page shows whose
it is (:mod:`debate_core.retrieval.own_statement`). It is never verified, and
:attr:`CitationResolution.author_note` asks the coach to check it.

**The platform's retrieval record** (`retrieval`, `v1-e06-t02`) is the accessed date, the snapshot's
`retrieved_at` with the timestamp as `raw`, and the URL of last resort: the retrieved URL,
canonicalized, when the page declares no canonical URL of its own. The retrieved URL is the
snapshot's `retrieved_url`, or for a snapshot stored before `v1-e04-t10` its `canonical_url`, which
held it then; a user's text has no retrieved URL, and its snapshot's `canonical_url` stands in.
Like any explicit source it is verified exactly when the platform retrieved the text, so an
open-access PDF, or a page with no canonical link, can verify; under any other provenance it is a
record of what the user said.

## A model's choice among the harvested values (`v1-e09-t20`)

A service built with a :class:`~debate_core.application.cite_choice.CiteChooser` (dev's `cut`, by
:func:`~debate_core.application.cite_choice.cite_chooser`) shows `cite.choose` the cite the rules derived for
a page the platform retrieved, every author and date candidate the page and its metadata readers state, and a
few regions of the page and its stored text (:mod:`debate_core.retrieval.cite_regions`). The model may pick
another listed candidate, name the authors as a region writes them, and paraphrase each author's quals
from the regions; every field it changes has the source `model`, is never verified, and names the prompt
version and candidate or regions in `raw`. A choice that fails for any reason, an unexpected error
included, falls open to the derived cite, and the resolution says why
(:attr:`CitationResolution.choice_warning`). Only an unexpected error's type is logged.
A user's own text is never shown to it. The regions include what
:class:`~debate_core.application.author_sources.AuthorSources` reads about each author (`v1-e09-t42`): the
page's own passages, and only when none states a role, the author's page the article links to or a paper's
full text, saved copy first. :attr:`CitationResolution.authors_without_credentials` names the authors for whom
all of that gave nothing.

**For a student's web card** (`v1-e42-t10`) a service takes less. With `credentials_only`, the model is asked
only when a person is confirmed as the author and the page's metadata gives no credentials. Every other field
stays as the page states it, and an organization is never credited after the answer. Without `linked_pages`,
the regions come from the article alone; an arXiv paper's abstract page is still read for its cite.

## A student's edits (ac5)

A student may change a cite field through
:class:`~debate_core.application.card_edit_service.CardEditService`, which stores it unverified.
:meth:`CitationService.re_resolve` resolves the card's snapshot again and, when the card's edit log
holds a cite edit, keeps what the student wrote (:func:`keep_student_edits`): a field whose value
equals the derived one takes the derived field, verified exactly when the derivation is; a field
that differs keeps the student's value, unverified, and is named in
:attr:`CitationResolution.student_fields`. A field the student cleared is recorded on the cite
(`cleared_by_student`, by the edit policy) and stays empty, named there too, and is never filled
again by re-resolution (`v1-e06-t02`): a required one leaves the card UNVERIFIED, with the
verifier's ``CITATION_UNVERIFIED`` naming it. A card no student has cite-edited takes the derived
cite whole. Saving the card, and re-verifying it, is the caller's step.

## Cite fields a user stated (`v1-e06-t12`)

A user who stores their own copy with `fetch --paste` may state its title, authors, publication and
date. :func:`stated_citation` records them as the snapshot's
:attr:`~debate_core.domain.SourceSnapshot.stated_citation`, each `heuristic` and unverified, and
:meth:`CitationService.resolve` applies them to the derived cite exactly as a student's cite edit is
kept (:func:`keep_student_edits`): a stated field that differs from the derived one replaces it,
unverified, and is named in :attr:`CitationResolution.stated_fields`; a field the user did not state
is derived as before. Nothing about user-supplied text verifies, so a card cut from it stays
UNVERIFIED for its cite (``CITATION_UNVERIFIED``), and the cite marks each field as it marks any
unverified field. The date may be a year (`YYYY`), a month (`YYYY-MM`) or a day (`YYYY-MM-DD`), and is
recorded at that precision (`v1-e06-t13`).

## Formatting (ac4)

:func:`format_cite` writes the short cite, "Lastname YY" (the first author's last name, both of two authors',
"et al." from three on, `v1-e09-t59`; an organization's name whole; with no author the publication, then the
title; "ND" with no date), and the full cite line:
authors with their credentials in parentheses (first name first, whichever way the source writes them,
and past ten the first with "et al.", `v1-e09-t41`; an organization's as its source writes it, a comma in it
too, `v1-e09-t88`), the title in quotes, the publication, the date at
the precision its source states it (`September 14, 2026`, `September 2026` or `2026`, `v1-e06-t13`;
the short cite's "YY" is the year at any precision), the URL, the accessed date, and where the text
came from when the platform did not retrieve it. A web cut names the parts nobody could confirm, and each
has a mark in its place (:mod:`debate_core.application.cite_gaps`, `v1-e42-t26`), until the person who cut the
card has answered it (:mod:`debate_core.application.cite_answers`, `v1-e42-t27`): then what they typed stands
there, or "no author given" or "no date", and the cite's last words name the parts added by hand. A role two
years old or more has its year after it, "(as of 2018)" (:mod:`debate_core.application.credential_years`,
`v1-e09-t52`): it is printed here and stored nowhere, and changes no mark. Team
conventions are format profiles' business (`v1-e06-t03`). The returned :class:`FormattedCite` names every
field that is shown unverified, and every field that is missing, so an export can mark them.
"""

from __future__ import annotations

import logging
import re
from collections.abc import Sequence
from dataclasses import dataclass, replace
from datetime import UTC, date, datetime
from enum import StrEnum
from typing import Any, Final

from debate_core.application.author_sources import AuthorSources, authors_without_credentials
from debate_core.application.cite_answers import GapAnswer, with_answers
from debate_core.application.cite_choice import (
    MAX_AUTHORS_WITH_QUALS,
    ChoiceOutcome,
    CiteChooser,
    cite_offer,
)
from debate_core.application.cite_gaps import GAP_MARKS, YEAR_MARK, added_by_hand_note, without_gaps
from debate_core.application.cover_and_deposit import without_what_they_dispute
from debate_core.application.credential_years import (
    CredentialYear,
    credential_years,
    date_the_credentials,
    with_their_years,
)
from debate_core.application.credited_authors import (
    ISSUER_NOTE,
    PrintedAuthors,
    account_note,
    credit_the_author_line,
    credit_the_issuer,
    leave_out_the_accounts,
)
from debate_core.application.errors import ProviderUnavailable, error_code_of
from debate_core.application.ports.card_edit_log import CardEditLog
from debate_core.application.ports.cite_pages import CitePages, CitePageUnavailable
from debate_core.application.ports.doi_metadata import DoiMetadataSource, DoiWork
from debate_core.application.ports.page_metadata import PageMetadataReader
from debate_core.application.ports.persistence import ArticleRepository
from debate_core.application.printed_dates import credit_the_printed_day
from debate_core.application.snapshot_service import LoadedSnapshot, SnapshotService
from debate_core.domain import Article, Card, Citation, CitationField, ProvenanceMode, SourceSnapshot
from debate_core.domain.citation import CITATION_FIELD_NAMES
from debate_core.domain.enums import CitationFieldSource, DatePrecision
from debate_core.domain.provenance import GeneratedArtifactMetadata
from debate_core.evidence.edits import EditKind
from debate_core.retrieval.arxiv_abstract import ArxivLink, arxiv_link, read_arxiv_abstract
from debate_core.retrieval.author_line import (
    is_a_book_review,
    labelled_editors,
    labelled_otherwise,
    read_author_line,
)
from debate_core.retrieval.author_names import natural_order
from debate_core.retrieval.author_notes import names_in_full, read_page
from debate_core.retrieval.citation_harvest import (
    CitationCandidates,
    Harvested,
    PageFacts,
    combine_candidates,
    harvest_page,
    harvest_url,
    page_facts,
    page_text,
    parse_stated_date,
)
from debate_core.retrieval.cite_regions import EDGE_PARAGRAPHS, cite_regions
from debate_core.retrieval.linked_names import read_linked_names
from debate_core.retrieval.own_statement import Issuer, is_a_statement, issuer_of, shows_a_writer, signers

__all__ = [
    "CITATION_FIELD_NAMES",
    "SOURCE_PRECEDENCE",
    "STATED_DATE_FORMS",
    "CitationResolution",
    "CitationService",
    "CrossrefOutcome",
    "FormattedCite",
    "InvalidStatedCite",
    "format_cite",
    "undated_or_old_credentials",
    "keep_student_edits",
    "resolve_citation",
    "stated_citation",
    "stated_day",
]

logger = logging.getLogger(__name__)

SOURCE_PRECEDENCE: Final = (
    CitationFieldSource.CROSSREF,
    CitationFieldSource.JSON_LD,
    CitationFieldSource.META_TAG,
    CitationFieldSource.OPENGRAPH,
    CitationFieldSource.BYLINE,
    CitationFieldSource.RETRIEVAL,
    CitationFieldSource.HEURISTIC,
)
"""Which source's value a field takes when several state one, highest first."""

_RANK: Final = {source: rank for rank, source in enumerate(SOURCE_PRECEDENCE)}
_CROSSREF: Final = CitationFieldSource.CROSSREF
_HEURISTIC: Final = CitationFieldSource.HEURISTIC
_RETRIEVAL: Final = CitationFieldSource.RETRIEVAL


class CrossrefOutcome(StrEnum):
    """What came of looking the source's DOI up."""

    NO_DOI = "no_doi"
    """The source states no DOI, so nothing was looked up."""

    NOT_CONFIGURED = "not_configured"
    """A DOI was found, but no DOI lookup is wired."""

    FOUND = "found"
    """Crossref holds the DOI, and its answer was used."""

    NOT_REGISTERED = "not_registered"
    """Crossref holds no record for the DOI; the page's metadata stands."""

    ANOTHER_WORK = "another_work"
    """The DOI a PDF's first page states is registered for a work whose title or authors are not the page's
    (`v1-e09-t88`), so nothing of the answer was used."""

    FAILED = "failed"
    """The lookup failed (timeout, transport, error answer); the page's metadata stands."""


@dataclass(frozen=True, slots=True)
class CitationResolution:
    """A resolved cite, the provenance of the text it is for, and how the DOI lookup went."""

    citation: Citation
    provenance_mode: ProvenanceMode
    """The snapshot's provenance mode, kept beside the cite so a reader can tell whose text it is."""

    doi: str | None
    """The DOI looked up, or that would have been."""

    crossref: CrossrefOutcome
    student_fields: tuple[str, ...] = ()
    """Fields that keep a student's value, unverified, because it differs from the source's (ac5)."""
    stated_fields: tuple[str, ...] = ()
    """Fields that take the value the user stated for their copy, unverified, because it differs from
    what the rules derived (`v1-e06-t12`)."""
    chosen_fields: tuple[str, ...] = ()
    """Fields `cite.choose` changed, each from the source `model`, unverified (`v1-e09-t20`)."""
    choice_warning: str | None = None
    """Why the choice fell open and the deterministic cite stands; None when it did not."""
    choice_code: str | None = None
    """The error code the choice fell open on, when it did."""
    choice_model: GeneratedArtifactMetadata | None = None
    """The call that chose, when one did."""
    page_warning: str | None = None
    """Why the page that states this source's cite could not be read, so the cite is what the source itself
    states (`v1-e09-t41`); None when it was read, or no such page exists."""
    authors_without_credentials: tuple[str, ...] = ()
    """The authors a credential was looked for and not found, of the first three (`v1-e09-t42`)."""
    authors_past_the_credentials_limit: int | None = None
    """How many authors the cite has, when credentials were looked for only for the first three; None when
    it has no more, or a source states a later author's too (`v1-e09-t59`)."""
    author_note: str | None = None
    """What a coach must check about the author the cite credits (`v1-e09-t59`); None when nothing."""


@dataclass(frozen=True, slots=True)
class FormattedCite:
    """A cite as text, and the fields an export must mark."""

    short_cite: str
    """"Lastname YY", as "Smith 26"."""

    full_cite: str
    """The short cite and the bracketed cite line, accessed date included."""

    unverified_fields: tuple[str, ...]
    """Fields shown in the cite whose value is not verified, in cite order."""

    missing_fields: tuple[str, ...]
    """Fields with no value, in cite order; the cite shows nothing for them."""

    provenance_mode: ProvenanceMode


# --------------------------------------------------------------------------------------------
# Choosing each field
# --------------------------------------------------------------------------------------------


def resolve_citation(
    candidates: CitationCandidates,
    work: DoiWork | None,
    *,
    provenance_mode: ProvenanceMode,
    accessed_at: datetime,
) -> Citation:
    """The cite `candidates` and the Crossref `work` make, by :data:`SOURCE_PRECEDENCE`.

    A value is verified only when its source is not `heuristic` and `provenance_mode` is
    PUBLISHER_RETRIEVED; see the module docstring.
    """
    deposit = _deposit_candidates(work)
    verifies = provenance_mode is ProvenanceMode.PUBLISHER_RETRIEVED
    days = (*deposit.published_at, *candidates.published_at)
    if candidates.period is not None:
        days = tuple(day for day in days if day.source is not _HEURISTIC)
    of_a_folder = set(candidates.unprinted_days)
    days = tuple(day for day in days if day.source is not _HEURISTIC or day.value not in of_a_folder)
    published_at, precision = _chosen(days, verifies), DatePrecision.DAY
    if not published_at and (partial := _deposit_partial_date(work)) is not None:
        published_at, precision = _chosen((partial[0],), verifies), partial[1]
    if not published_at and candidates.period is not None:
        published_at, precision = _chosen((candidates.period,), verifies), candidates.period_precision
    unprinted = candidates.unprinted_months
    months = tuple(month for month in candidates.published_months if month.value not in unprinted)
    if not published_at and months:
        published_at, precision = _chosen(months, verifies), DatePrecision.MONTH
    if candidates.revision is not None:
        published_at, precision = _chosen((candidates.revision,), verifies), candidates.revision_precision
    people = (*deposit.authors, *(candidates.leading_authors or candidates.authors))
    organizations = (*deposit.organization_authors, *candidates.organization_authors)
    publication = _chosen((*deposit.publication, *candidates.publication), verifies)
    title = _chosen((*deposit.title, *candidates.title), verifies)
    if title and publication:
        title["value"] = without_the_sites_name(title["value"], publication["value"])
    citation = Citation.model_validate(
        {
            "authors": _chosen(people or organizations, verifies),
            "authors_are_organizations": not people and bool(organizations),
            "author_credentials": _chosen(
                (*deposit.author_credentials, *candidates.author_credentials), verifies
            ),
            "title": title,
            "publication": publication,
            "published_at": published_at,
            "published_at_precision": precision,
            "canonical_url": _chosen(candidates.canonical_url, verifies),
            "accessed_at": {
                "value": accessed_at,
                "source": _RETRIEVAL,
                "verified": verifies,
                "raw": accessed_at.isoformat(),
            },
        }
    )
    if work is None or candidates.cover is None:
        return citation
    return without_what_they_dispute(citation, candidates.cover)


_SITE_SEPARATOR: Final = re.compile(r"\s*[|·•]\s*|\s+[-–—]\s+")


def without_the_sites_name(title: str, publication: str) -> str:
    """`title` without the site's name at its end ("Silt Rises | Harbor News"): only when what follows its
    last separator, a bar, a dot or a spaced dash, is exactly the cite's publication, and something is left
    (the PM's ruling of 2026-12-26, `v1-e09-t59`)."""
    separators = list(_SITE_SEPARATOR.finditer(title))
    if not separators or title[separators[-1].end() :] != publication:
        return title
    return title[: separators[-1].start()] or title


def _chosen(candidates: Sequence[Harvested[Any]], verifies: bool) -> dict[str, Any]:
    """The highest-ranked candidate as a citation field's data; the first of equals; missing when none."""
    if not candidates:
        return {}
    best = min(candidates, key=lambda candidate: _RANK[candidate.source])
    return {
        "value": best.value,
        "source": best.source,
        "verified": verifies and best.source is not _HEURISTIC,
        "raw": best.raw,
    }


def _deposit_candidates(work: DoiWork | None) -> CitationCandidates:
    """What a Crossref work states, as candidates from `crossref`."""
    if work is None:
        return CitationCandidates()
    people = tuple(author for author in work.authors if author.family is not None)
    names = tuple(name for author in people if (name := author.display_name) is not None)
    organizations = tuple(
        author.name for author in work.authors if author.family is None and author.name is not None
    )
    credentials = "; ".join(
        ", ".join((name, *author.affiliations))
        for author in people
        if (name := author.display_name) is not None and author.affiliations
    )
    day = next((stated.whole_date for stated in work.dates if stated.whole_date is not None), None)
    return CitationCandidates(
        authors=(Harvested(names, _CROSSREF, ", ".join(names)),) if names else (),
        organization_authors=(
            (Harvested(organizations, _CROSSREF, ", ".join(organizations)),) if organizations else ()
        ),
        author_credentials=(Harvested(credentials, _CROSSREF, credentials),) if credentials else (),
        title=(Harvested(work.title, _CROSSREF, work.title),) if work.title else (),
        publication=(Harvested(work.container_title, _CROSSREF, work.container_title),)
        if work.container_title
        else (),
        published_at=(
            (Harvested(datetime(day.year, day.month, day.day, tzinfo=UTC), _CROSSREF, day.isoformat()),)
            if day is not None
            else ()
        ),
    )


def _deposit_partial_date(work: DoiWork | None) -> tuple[Harvested[datetime], DatePrecision] | None:
    """A deposit's finest date without a day: its first month, else its first year, at the period's start.

    Read only when no source states a whole date (`v1-e06-t13`). Nothing is added to it: a year stays
    a year, and a month is never given a day.
    """
    if work is None:
        return None
    months = [(stated.year, month) for stated in work.dates if (month := stated.month) and stated.day is None]
    if months:
        year, month = months[0]
        moment = datetime(year, month, 1, tzinfo=UTC)
        return Harvested(moment, _CROSSREF, f"{year:04d}-{month:02d}"), DatePrecision.MONTH
    years = [stated.year for stated in work.dates if stated.month is None]
    if years:
        return Harvested(
            datetime(years[0], 1, 1, tzinfo=UTC), _CROSSREF, f"{years[0]:04d}"
        ), DatePrecision.YEAR
    return None


def keep_student_edits(stored: Citation, derived: Citation) -> tuple[Citation, tuple[str, ...]]:
    """`derived`, keeping each of `stored`'s fields a student changed away from the source (ac5).

    For each field: a field the student cleared (`stored.cleared_by_student`, `v1-e06-t02`) stays
    empty, whatever the source says. Otherwise, when `stored` has no value, or the same value as
    `derived`, the derived field is taken, verified exactly when the derivation is. A stored value
    marked verified is the service's own from an earlier resolution (a student's changed field never
    arrives verified), so the derivation replaces it. Any other stored value is the student's: it is
    kept as stored, with `verified` false. The names of the cleared and kept fields are returned with
    the cite, in cite order.

    A date is the same only at the same precision: a stated year is not a derived first of January. A
    kept date keeps its own precision, and a derived one the derivation's (`v1-e06-t13`).
    """
    kept: dict[str, CitationField[Any]] = {}
    for name in CITATION_FIELD_NAMES:
        mine: CitationField[Any] = getattr(stored, name)
        theirs: CitationField[Any] = getattr(derived, name)
        same = mine.value == theirs.value and (
            name != "published_at" or stored.published_at_precision is derived.published_at_precision
        )
        if name in stored.cleared_by_student or (mine.is_present and not mine.verified and not same):
            kept[name] = mine
    marked: dict[str, object] = {}
    if "authors" in kept:
        marked["authors_are_organizations"] = stored.authors_are_organizations
    if "published_at" in kept:
        marked["published_at_precision"] = stored.published_at_precision
    return derived.evolve(**kept, **marked, cleared_by_student=stored.cleared_by_student), tuple(kept)


class InvalidStatedCite(ValueError):
    """A cite field a user stated that the cite cannot take; nothing is stored."""

    def __init__(self, field: str, detail: str) -> None:
        self.field = field
        """The cite field refused: `title`, `authors`, `publication` or `published_at`."""
        self.detail = detail
        """What is wrong with it, for a person."""
        super().__init__(f"{field}: {detail}")


_STATED_DATE: Final = re.compile(r"(?P<year>\d{4})(?:-(?P<month>\d{2})(?:-(?P<day>\d{2}))?)?")
"""`YYYY`, `YYYY-MM` or `YYYY-MM-DD`: the forms `fetch --paste --date` takes (`v1-e06-t13`)."""
STATED_DATE_FORMS: Final = "YYYY, YYYY-MM or YYYY-MM-DD"


def stated_citation(
    *,
    title: str | None = None,
    authors: Sequence[str] = (),
    publication: str | None = None,
    published_on: str | None = None,
) -> Citation | None:
    """The cite fields a user states for a copy they supplied, or `None` when they state none (`v1-e06-t12`).

    Each value is stripped and recorded with its source `heuristic` and `verified` false, as the title a
    user gives an article already is: a statement nothing checked, which the domain refuses ever to mark
    verified. The authors stay in the order given. The date is a year, `YYYY`, a month, `YYYY-MM`, or a
    day, `YYYY-MM-DD`, recorded at that precision and never completed (`v1-e06-t13`); anything else is
    refused, never guessed at.
    Raises :class:`InvalidStatedCite` for an empty value or another form of date.
    """
    stated: dict[str, CitationField[Any]] = {}
    if title is not None:
        stated["title"] = _stated_text("title", title)
    names = tuple(_stated_text("authors", name).value or "" for name in authors)
    if names:
        stated["authors"] = CitationField[tuple[str, ...]](
            value=names, source=_HEURISTIC, raw="; ".join(names)
        )
    if publication is not None:
        stated["publication"] = _stated_text("publication", publication)
    precision = DatePrecision.DAY
    if published_on is not None:
        stated["published_at"], precision = _stated_date(published_on)
    if not stated:
        return None
    return Citation.model_validate({**stated, "published_at_precision": precision})


def _stated_text(name: str, text: str) -> CitationField[str]:
    value = text.strip()
    if not value:
        raise InvalidStatedCite(name, "is empty; give the value, or leave the option out")
    return CitationField[str](value=value, source=_HEURISTIC, raw=value)


def _stated_date(text: str) -> tuple[CitationField[datetime], DatePrecision]:
    """The date `text` states at the start of the year, month or day it names, and that precision."""
    value = text.strip()
    match = _STATED_DATE.fullmatch(value)
    try:
        if match is None:
            raise ValueError(value)
        year, month, day = int(match["year"]), match["month"], match["day"]
        if month is None:
            moment, precision = datetime(year, 1, 1, tzinfo=UTC), DatePrecision.YEAR
        elif day is None:
            moment, precision = datetime(year, int(month), 1, tzinfo=UTC), DatePrecision.MONTH
        else:
            moment, precision = datetime(year, int(month), int(day), tzinfo=UTC), DatePrecision.DAY
    except ValueError:
        raise InvalidStatedCite(
            "published_at",
            f"{text!r} is not a date in the form {STATED_DATE_FORMS}, such as 2026, 2026-09 or 2026-09-14",
        ) from None
    return CitationField[datetime](value=moment, source=_HEURISTIC, raw=value), precision


# --------------------------------------------------------------------------------------------
# The service
# --------------------------------------------------------------------------------------------


class CitationService:
    """Resolves cites from stored snapshots and Crossref. Holds no state between calls."""

    def __init__(
        self,
        *,
        articles: ArticleRepository,
        snapshots: SnapshotService,
        edit_log: CardEditLog,
        doi_metadata: DoiMetadataSource | None = None,
        page_metadata: PageMetadataReader | None = None,
        chooser: CiteChooser | None = None,
        cite_pages: CitePages | None = None,
        credentials_only: bool = False,
        linked_pages: bool = True,
    ) -> None:
        """With `chooser`, a retrieved page's cite is put to `cite.choose`. `credentials_only` takes nothing
        but credentials from it, and `linked_pages` says whether an author's own page or a paper's full
        text may be read for it (`v1-e42-t10`)."""
        self._cite_pages = cite_pages
        self._author_sources = AuthorSources(cite_pages if linked_pages else None)
        self._credentials_only = credentials_only
        self._page_metadata = page_metadata
        self._chooser = chooser
        self._articles = articles
        self._snapshots = snapshots
        self._edit_log = edit_log
        self._doi_metadata = doi_metadata

    async def resolve(
        self, article: Article, source: LoadedSnapshot, *, may_fetch: bool = True
    ) -> CitationResolution:
        """The cite for a card cut from `source`, a checked load of one of `article`'s snapshots.

        With `may_fetch` false, a page that states the source's cite is read only from its saved copy.
        Raises :class:`ValueError` when `source` is a snapshot of another article. A failed DOI
        lookup does not raise: it is logged, and the resolution says so.
        """
        snapshot = source.snapshot
        if snapshot.article_id != article.article_id:
            raise ValueError(
                f"snapshot {snapshot.snapshot_id} was taken of article {snapshot.article_id}, "
                f"not {article.article_id}"
            )
        mode = snapshot.provenance_mode
        page_warning: str | None = None
        paper: ArxivLink | None = None
        abstract: CitationCandidates | None = None
        dois = tuple(filter(None, [article.identifiers.doi]))
        if mode is ProvenanceMode.PUBLISHER_RETRIEVED:
            candidates = harvest_page(
                source.raw_bytes, content_type=snapshot.content_type, retrieved_url=_retrieved_url(snapshot)
            )
            if self._page_metadata is not None:
                read = self._page_metadata.read(
                    source.raw_bytes,
                    content_type=snapshot.content_type,
                    retrieved_url=_retrieved_url(snapshot),
                    retrieved_at=snapshot.retrieved_at,
                )
                candidates = combine_candidates(candidates, read)
            if (paper := arxiv_link(_retrieved_url(snapshot))) is not None:
                abstract, page_warning = await self._arxiv_abstract(paper, source, may_fetch=may_fetch)
                if abstract is not None:
                    candidates, dois = _cited_from(abstract, candidates), ()
        else:
            candidates = harvest_url(snapshot.canonical_url)
            if article.title != article.canonical_url:
                named = Harvested(article.title, _HEURISTIC, article.title)
                candidates = replace(candidates, title=(*candidates.title, named))
        doi = next(iter((*candidates.dois, *dois)), None)
        # A paper on arXiv is cited from its abstract page, never from the DOI of its journal's version.
        page_doi = candidates.page_doi if doi is None and paper is None else None
        if page_doi is not None:
            doi = page_doi.doi
        work, outcome = await self._look_up(doi)
        if page_doi is not None and work is not None:
            surnames = [author.family for author in work.authors if author.family is not None]
            if not page_doi.is_of(work.title, surnames):
                work, outcome = None, CrossrefOutcome.ANOTHER_WORK
        citation = resolve_citation(candidates, work, provenance_mode=mode, accessed_at=snapshot.retrieved_at)
        choice = ChoiceOutcome(citation=citation)
        author_note: str | None = None
        accounts = candidates.without_accounts
        if mode is ProvenanceMode.PUBLISHER_RETRIEVED:
            page = _PageAuthors.read(source, citation, candidates)
            if paper is None and candidates.revision is None:
                citation = credit_the_printed_day(
                    citation, candidates.printed_day, snapshot.retrieved_at.astimezone(UTC).date()
                )
            if abstract is None:
                citation = credit_the_author_line(citation, page.printed)
            if accounts is not None:
                citation = leave_out_the_accounts(citation, accounts, page.printed)
                candidates = replace(
                    candidates,
                    authors=accounts.authors,
                    organization_authors=accounts.organization_authors,
                )
            revised = candidates.revision is not None
            asked = None
            if self._chooser is not None and (not self._credentials_only or _lacks_credentials(citation)):
                try:
                    asked = await self._chosen(
                        citation,
                        candidates,
                        source,
                        page,
                        may_fetch=may_fetch,
                        names_an_account=accounts is not None,
                    )
                except Exception as failure:
                    asked = _harvested_after(failure, citation, source, revised=revised)
            if asked is not None:
                citation, choice, author_note = asked
            else:
                choice = ChoiceOutcome(citation=citation)
                citation = _dated(citation, choice, source, revised=revised)
        stated_fields: tuple[str, ...] = ()
        if snapshot.stated_citation is not None:
            citation, stated_fields = keep_student_edits(snapshot.stated_citation, citation)
        if accounts is not None and not citation.authors.is_present:
            author_note = account_note(accounts)
        looked_for = mode is ProvenanceMode.PUBLISHER_RETRIEVED and self._chooser is not None
        return CitationResolution(
            citation=citation,
            provenance_mode=mode,
            doi=doi,
            crossref=outcome,
            stated_fields=stated_fields,
            chosen_fields=choice.fields,
            choice_warning=choice.warning,
            choice_code=choice.code,
            choice_model=choice.model,
            page_warning=page_warning,
            authors_without_credentials=authors_without_credentials(citation) if looked_for else (),
            authors_past_the_credentials_limit=_past_the_limit(citation) if looked_for else None,
            author_note=author_note,
        )

    async def _arxiv_abstract(
        self, paper: ArxivLink, source: LoadedSnapshot, *, may_fetch: bool
    ) -> tuple[CitationCandidates | None, str | None]:
        """What `paper`'s abstract page states, or None and the sentence that says why it was not read.

        None and no sentence when this service reads no page but the source's own.
        """
        snapshot, address = source.snapshot, paper.abstract_url
        if paper.is_abstract_page:
            stated = read_arxiv_abstract(source.raw_bytes, content_type=snapshot.content_type, paper=paper)
            return stated, None if stated is not None else _page_warning(_NOT_THE_ABSTRACT)
        if self._cite_pages is None:
            return None, None
        page = self._cite_pages.saved(address)
        if page is not None and (
            stated := read_arxiv_abstract(page.body, content_type=page.content_type, paper=paper)
        ):
            return stated, None
        if not may_fetch:
            return None, _page_warning("it is not saved on this machine")
        try:
            page = await self._cite_pages.fetch(address)
        except CitePageUnavailable as failure:
            return None, _page_warning(failure.reason)
        stated = read_arxiv_abstract(page.body, content_type=page.content_type, paper=paper)
        if stated is None:
            return None, _page_warning(_NOT_THE_ABSTRACT)
        self._cite_pages.keep(page)
        return stated, None

    async def _chosen(
        self,
        citation: Citation,
        candidates: CitationCandidates,
        source: LoadedSnapshot,
        page: _PageAuthors,
        *,
        may_fetch: bool,
        names_an_account: bool,
    ) -> tuple[Citation, ChoiceOutcome, str | None]:
        """The cite after `cite.choose`, its credentials dated, with the choice and the note on its author."""
        choice, named = await self._choose(citation, candidates, source, page, may_fetch=may_fetch)
        citation, note = choice.citation, None
        answered = choice.model is not None and choice.warning is None and not names_an_account
        if answered and not named and not citation.authors.is_present:
            issuer = page.issuer(citation)
            if issuer is not None:
                citation, note = credit_the_issuer(citation, issuer), ISSUER_NOTE
        return _dated(citation, choice, source, revised=candidates.revision is not None), choice, note

    async def _choose(
        self,
        citation: Citation,
        candidates: CitationCandidates,
        source: LoadedSnapshot,
        page: _PageAuthors,
        *,
        may_fetch: bool,
    ) -> tuple[ChoiceOutcome, bool]:
        """`cite.choose`'s choice for a page the platform retrieved (`v1-e09-t20`), shown the regions of
        its bytes and its stored text that name, or may name, its authors; and whether a rule found anybody
        the page names as its author."""
        assert self._chooser is not None
        snapshot, text = source.snapshot, source.normalized
        url = _retrieved_url(snapshot)
        found = await self._author_sources.read(
            source, url, citation, candidates, line=page.names, signers=page.signers, may_fetch=may_fetch
        )
        names = [
            *(citation.authors.value or ()),
            *(name for candidate in candidates.authors for name in candidate.value),
        ]
        regions = cite_regions(
            page_text(source.raw_bytes, content_type=snapshot.content_type),
            [text.text[paragraph.start : paragraph.end] for paragraph in text.paragraphs],
            names,
            found=found.regions,
        )
        offer = cite_offer(citation, found.candidates, regions, signers=page.signers)
        choice = await self._chooser.choose(citation, offer, url=url, credentials_only=self._credentials_only)
        return choice, bool(offer.authors)

    async def re_resolve(self, card: Card) -> CitationResolution:
        """`card`'s cite resolved again from its snapshot, keeping a student's changed fields (ac5).

        Raises :class:`ValueError` for a card that quotes no snapshot. ``NotFound`` and
        ``SnapshotIntegrityError`` from reading its article or snapshot propagate.
        """
        if card.snapshot_id is None:
            raise ValueError(f"card {card.card_id} quotes no snapshot, so no source states its cite")
        article = await self._articles.get(card.article_id)
        loaded = await self._snapshots.load(await self._articles.get_snapshot(card.snapshot_id))
        derived = await self.resolve(article, loaded, may_fetch=False)
        entries = await self._edit_log.entries_for(card.card_id)
        if not any(entry.edit_kind is EditKind.EDIT_CITE for entry in entries):
            return derived
        citation, student_fields = keep_student_edits(card.citation, derived.citation)
        return replace(derived, citation=citation, student_fields=student_fields)

    async def _look_up(self, doi: str | None) -> tuple[DoiWork | None, CrossrefOutcome]:
        if doi is None:
            return None, CrossrefOutcome.NO_DOI
        if self._doi_metadata is None:
            return None, CrossrefOutcome.NOT_CONFIGURED
        try:
            work = await self._doi_metadata.lookup(doi)
        except ProviderUnavailable as failure:
            logger.warning(
                "DOI lookup failed; the cite is resolved from the page's own metadata",
                extra={"doi": doi, "provider": failure.provider, "reason": str(failure)},
            )
            return None, CrossrefOutcome.FAILED
        if work is None:
            return None, CrossrefOutcome.NOT_REGISTERED
        return work, CrossrefOutcome.FOUND


# --------------------------------------------------------------------------------------------
# Formatting
# --------------------------------------------------------------------------------------------

_MONTH_NAMES: Final = (
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
)  # fmt: skip
_NAME_SUFFIXES: Final = frozenset({"jr", "sr", "ii", "iii", "iv", "phd", "md"})
_PROVENANCE_NOTES: Final = {
    ProvenanceMode.USER_SUPPLIED: "user-supplied text",
    ProvenanceMode.PASTED: "pasted text",
    ProvenanceMode.FILE_IMPORT: "imported from a debate file",
}
NO_AUTHOR: Final = "[no author]"
NO_DATE: Final = "ND"
NO_AUTHOR_GIVEN: Final = "no author given"
NO_DATE_GIVEN: Final = "no date"
"""What a web cut's full cite says where a person answered that the article gives none (`v1-e42-t27`)."""
MAX_LISTED_AUTHORS: Final = 10
"""The most authors the full cite names one by one (the coach's ruling C3, `v1-e09-t41`)."""


_NOT_THE_ABSTRACT: Final = "it is not the abstract page of this paper"


def _lacks_credentials(citation: Citation) -> bool:
    """Whether a person is confirmed as `citation`'s author and the page's metadata gives no credentials."""
    return (
        citation.authors.is_present
        and citation.authors.verified
        and not citation.authors_are_organizations
        and not citation.author_credentials.is_present
    )


def _dated(citation: Citation, choice: ChoiceOutcome, source: LoadedSnapshot, *, revised: bool) -> Citation:
    """`citation` with a year for each credential its page gives one, when it has credentials."""
    if not citation.author_credentials.is_present:
        return citation
    snapshot = source.snapshot
    return date_the_credentials(
        citation,
        read_page(source.raw_bytes, content_type=snapshot.content_type, url=_retrieved_url(snapshot)),
        choice.quals,
        published=stated_day(citation.published_at),
        fetched=snapshot.retrieved_at.astimezone(UTC).date(),
        in_a_paper=revised,
    )


def _harvested_after(
    failure: Exception, citation: Citation, source: LoadedSnapshot, *, revised: bool
) -> tuple[Citation, ChoiceOutcome, None]:
    """The harvested cite, after `cite.choose`'s step failed in a way nobody expected.

    Only the error's type is said or logged: its text can hold the page's words."""
    said, code = "cite.choose's step failed; the cite keeps its harvested values", error_code_of(failure)
    logger.warning("%s: %s", said, type(failure).__name__)
    choice = ChoiceOutcome(citation=citation, warning=f"{said} ({code})", code=code)
    return _dated(citation, choice, source, revised=revised), choice, None


def _page_warning(reason: str) -> str:
    warning = f"arXiv's abstract page could not be read: {reason}"
    logger.warning("the cite is resolved from the source alone", extra={"reason": warning})
    return warning


@dataclass(frozen=True, slots=True)
class _PageAuthors:
    """What a retrieved page shows of who wrote it, besides its metadata (`v1-e09-t59`)."""

    source: LoadedSnapshot
    facts: PageFacts | None
    printed: PrintedAuthors = PrintedAuthors()
    signers: tuple[str, ...] = ()
    """Who signs the statement the page is, by its title; nobody for any other page."""

    @classmethod
    def read(cls, source: LoadedSnapshot, citation: Citation, candidates: CitationCandidates) -> _PageAuthors:
        facts = page_facts(source.raw_bytes, content_type=source.snapshot.content_type)
        if facts is None or facts.places is None:
            return cls(source, None)
        title, publication = citation.title.value, citation.publication.value
        bodies = [*candidates.not_people, *([publication] if publication is not None else [])]
        if citation.authors_are_organizations:
            bodies += citation.authors.value or ()
        statement = is_a_statement(title) or issuer_of(facts, title, publication) is not None
        line = read_author_line(facts.own_lines, title, bodies=bodies, places=facts.places)
        linked = None
        if line is None or not line.names:
            linked = read_linked_names(facts.places, _retrieved_url(source.snapshot))
        elif is_a_book_review(facts.headings_and_links, facts.json_ld, line.names):
            line = replace(line, doubt=line.doubt or "the page is a review of a book")
        printed = PrintedAuthors.of(
            candidates,
            line,
            linked,
            editors=labelled_editors(facts.own_lines),
            otherwise=labelled_otherwise(facts.own_lines),
        )
        return cls(
            source,
            facts,
            printed,
            signers=signers([line.text for line in facts.own_lines]) if statement else (),
        )

    @property
    def names(self) -> tuple[str, ...]:
        return self.printed.line.names if self.printed.line is not None else ()

    def issuer(self, citation: Citation) -> Issuer | None:
        """The organization whose own statement the page is, when nothing on it shows a writer."""
        if self.facts is None or self.printed.line is not None:
            return None
        text = self.source.normalized
        closing = [
            " ".join(text.text[paragraph.start : paragraph.end].split())
            for paragraph in text.paragraphs[-EDGE_PARAGRAPHS:]
        ]
        shown = page_text(self.source.raw_bytes, content_type=self.source.snapshot.content_type)
        if shows_a_writer(self.facts, shown, closing, self.signers):
            return None
        return issuer_of(self.facts, citation.title.value, citation.publication.value)


def _past_the_limit(citation: Citation) -> int | None:
    """How many people the cite names, when it gives credentials to the first three alone for the limit's
    sake: never when Crossref, or a page, states them for all."""
    names, credentials = citation.authors.value or (), citation.author_credentials
    if citation.authors_are_organizations or len(names) <= MAX_AUTHORS_WITH_QUALS:
        return None
    later = names[MAX_AUTHORS_WITH_QUALS:]
    if credentials.source is _CROSSREF or (
        credentials.value is not None and any(names_in_full(name, credentials.value) for name in later)
    ):
        return None
    return len(names)


def _cited_from(abstract: CitationCandidates, page: CitationCandidates) -> CitationCandidates:
    """`page`'s candidates with everything the paper's abstract page is the source for taken from it."""
    return replace(
        page,
        authors=abstract.authors,
        organization_authors=(),
        leading_authors=(),
        title=abstract.title,
        publication=abstract.publication,
        published_at=abstract.published_at,
        published_months=(),
        unprinted_months=(),
        unprinted_days=(),
        cover=None,
        page_doi=None,
        revision=None,
        period=None,
        printed_day=None,
        dois=(),
        without_accounts=None,
    )


def _retrieved_url(snapshot: SourceSnapshot) -> str:
    """The URL a publisher snapshot's bytes were read from: before `v1-e04-t10`, its `canonical_url`."""
    return snapshot.retrieved_url if snapshot.retrieved_url is not None else snapshot.canonical_url


def format_cite(
    citation: Citation,
    *,
    provenance_mode: ProvenanceMode,
    gaps: Sequence[str] = (),
    answers: Sequence[GapAnswer] = (),
) -> FormattedCite:
    """The short cite and the full cite line for `citation`; see the module docstring.

    `gaps` names the parts a web cut could not confirm (:mod:`~debate_core.application.cite_gaps`,
    `v1-e42-t26`): each one's value is taken out before anything is written, and its mark stands in its
    place. `answers` are what the person who cut the card answered for those gaps (`v1-e42-t27`), and each
    stands where its mark did. One for a part that is no gap is ignored: nobody types over a part the site
    read.
    """
    answered = {answer.part: answer for answer in answers if answer.part in gaps}
    citation = with_answers(without_gaps(citation, gaps), tuple(answered.values()))
    marks = {name: GAP_MARKS[name] for name in gaps if name not in answered}
    none_given = {name for name, answer in answered.items() if answer.gives_none}
    day = stated_day(citation.published_at)
    year = f"{day.year % 100:02d}" if day is not None else NO_DATE
    short = (
        f"{marks.get('authors') or _short_name(citation)} {YEAR_MARK if 'published_at' in marks else year}"
    )
    precision = citation.published_at_precision
    parts: list[str] = []
    names, credentials = citation.authors.value, citation.author_credentials.value
    dated = undated_or_old_credentials(citation)
    if "authors" in marks:
        parts.append(marks["authors"])
    elif "authors" in none_given:
        parts.append(NO_AUTHOR_GIVEN)
    elif names:
        # An organization's comma is part of its name; a person's sets the surname before the first name.
        listed = _in_a_row(names) if citation.authors_are_organizations else _listed(names)
        parts.append(_with_credentials(listed, credentials, dated) if credentials else listed)
    elif credentials:
        parts.append(f"({with_their_years(credentials, dated)})")
    if title := marks.get("title") or citation.title.value:
        parts.append(f'"{title}"')
    if publication := marks.get("publication") or citation.publication.value:
        parts.append(publication)
    if "published_at" in marks:
        parts.append(marks["published_at"])
    elif "published_at" in none_given:
        parts.append(NO_DATE_GIVEN)
    elif day is not None:
        parts.append(_date_at(day, precision))
    if citation.canonical_url.value:
        parts.append(citation.canonical_url.value)
    if citation.accessed_at.value is not None:
        parts.append(f"accessed {_long_date(citation.accessed_at.value.astimezone(UTC).date())}")
    if (note := _PROVENANCE_NOTES.get(provenance_mode)) is not None:
        parts.append(note)
    if by_hand := [name for name in gaps if name in answered and name not in none_given]:
        parts.append(added_by_hand_note(by_hand))
    fields: list[tuple[str, CitationField[Any]]] = [
        (name, getattr(citation, name)) for name in CITATION_FIELD_NAMES
    ]
    return FormattedCite(
        short_cite=short,
        full_cite=f"{short} [{'; '.join(parts)}]" if parts else short,
        unverified_fields=tuple(name for name, field in fields if field.is_present and not field.verified),
        missing_fields=tuple(name for name, field in fields if not field.is_present),
        provenance_mode=provenance_mode,
    )


def undated_or_old_credentials(citation: Citation) -> tuple[CredentialYear, ...]:
    """The credentials of `citation` a cite prints a year with, and those whose year nobody can tell
    (`v1-e09-t52`): what `cut` asks a person to check."""
    return credential_years(citation, stated_day(citation.published_at))


def _with_credentials(author: str, credentials: str, dated: Sequence[CredentialYear]) -> str:
    """The authors and their credentials: in parentheses, or after a comma for one author whose role has a
    year, as the coach words it ("Mara Quell, senior fellow at the Harbor Institute (as of 2018)")."""
    shown = with_their_years(credentials, dated)
    if shown == credentials or len(dated) > 1 or dated[0].author != author or credentials[-1] in ".!?":
        return f"{author} ({shown})"
    return shown if credentials.startswith(f"{author}, ") else f"{author}, {shown}"


def _short_name(citation: Citation) -> str:
    names = citation.authors.value
    if names:
        shown = names if citation.authors_are_organizations else [_last_name(name) for name in names[:2]]
        if len(names) == 2:
            return f"{shown[0]} and {shown[1]}"
        return shown[0] + (" et al." if len(names) > 2 else "")
    return citation.publication.value or citation.title.value or NO_AUTHOR


def _last_name(name: str) -> str:
    """'Smith' from 'Jane Smith', 'Smith, Jane' and 'Jane Smith Jr.'."""
    before, comma, after = name.partition(",")
    if comma and after.strip().rstrip(".").lower() not in _NAME_SUFFIXES:
        return before.strip() or name
    words = [word for word in before.split() if word.rstrip(".,").lower() not in _NAME_SUFFIXES]
    return words[-1] if words else name


def _listed(names: Sequence[str]) -> str:
    """The authors as a cite prints them: first name first, and past ten only the first and "et al."."""
    return _in_a_row([natural_order(name) for name in names])


def _in_a_row(names: Sequence[str]) -> str:
    if len(names) > MAX_LISTED_AUTHORS:
        return f"{names[0]} et al."
    if len(names) <= 2:
        return " and ".join(names)
    return f"{', '.join(names[:-1])}, and {names[-1]}"


def stated_day(published: CitationField[datetime]) -> date | None:
    """The day the source named: the stated date's own day when the raw text is a date that gives
    this instant (a late-evening time west of UTC is the next day in UTC), else the UTC day."""
    if published.value is None:
        return None
    stated = parse_stated_date(published.raw) if published.raw is not None else None
    if stated is not None and stated.moment == published.value:
        return stated.calendar_date
    return published.value.astimezone(UTC).date()


def _long_date(day: date) -> str:
    return f"{_MONTH_NAMES[day.month - 1]} {day.day}, {day.year}"


def _date_at(day: date, precision: DatePrecision) -> str:
    """The date as far as its source states it: "September 14, 2026", "September 2026" or "2026"."""
    if precision is DatePrecision.YEAR:
        return f"{day.year}"
    if precision is DatePrecision.MONTH:
        return f"{_MONTH_NAMES[day.month - 1]} {day.year}"
    return _long_date(day)

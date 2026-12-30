"""Which year an author's role is as of, and which of them a cite prints (v1-e09-t52).

A cite gave the role an article states as if it were today's, however old the article. Now a role that is two
years old or more is printed with its year, "senior fellow at the Harbor Institute (as of 2018)", in the
coach's wording of 2026-12-30, and `cut` asks for a check.

## Which year (the PM's ruling, 2026-12-30)

"As of" has to be true wherever it can be told. The first of these that fits:

1. the role was read on the author's own linked page: no year, because it is as of the day of the fetch;
2. the role is a past one ("former ..."): no year, because it stays true;
3. the page prints a date for the bio itself: that year;
4. the role is printed with a paper, a PDF or a revised encyclopedia entry: the year the cite gives, which
   for an entry is its revision's;
5. the bio on the article's page names a year after the article's: the latest such year;
6. any other bio on the article's page: the article's year.

:func:`date_the_credentials` finds which of them fits when a cite is resolved, because only then is the page
at hand, and records it beside the credential (:class:`~debate_core.domain.citation.DatedCredential`). The
credential itself never holds a year.

## Whether it is printed

:func:`credential_years` decides that each time a cite is written, from the cite alone: the year is printed
once two years have passed, to the day, between it and the day the source was fetched. A date known only to
its year has passed two years when two whole calendar years have followed it, and one known to its month
likewise. Two kinds of role have no year, and `cut` says why: one whose cite has no date, and one in an old
article that only the page's hidden data gives, when the bio the page shows says something else and names no
later year. Nobody can tell which of those two is the older.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, date
from typing import Final

from debate_core.application.cite_choice import WrittenQuals
from debate_core.domain import Citation, CitationField, DatedCredential
from debate_core.domain.enums import CitationFieldSource, DatePrecision
from debate_core.retrieval.author_names import natural_order
from debate_core.retrieval.author_notes import SourcePage, author_notes
from debate_core.retrieval.cite_regions import LinkedPage
from debate_core.retrieval.credential_dates import (
    Said,
    names_only_past_roles,
    roles_as_the_page_dates_them,
    year_of_the_bio,
)
from debate_core.retrieval.person_names import same_person

__all__ = [
    "YEARS_UNTIL_OLD",
    "CredentialYear",
    "credential_years",
    "date_the_credentials",
    "with_their_years",
]

YEARS_UNTIL_OLD: Final = 2
"""How old a role is before a cite says as of which year it is (the PM's ruling, 2026-12-30)."""
_JOINED: Final = "; "


@dataclass(frozen=True, slots=True)
class CredentialYear:
    """One author's part of a cite's credentials, and the year it is as of."""

    credentials: str
    author: str | None
    year: int | None
    """None when nothing says how old the role is."""
    the_shown_bio_differs: bool = False
    """Why there is no year: only the page's hidden data gives the role, and the bio it shows gives another.
    False when it is because the cite has no date."""


# --------------------------------------------------------------------------------------------
# When a cite is resolved
# --------------------------------------------------------------------------------------------


def date_the_credentials(
    citation: Citation,
    page: SourcePage | None,
    written: Sequence[WrittenQuals],
    *,
    published: date | None,
    fetched: date,
    in_a_paper: bool,
) -> Citation:
    """`citation`, saying for each author's credentials what year they are as of; see the module docstring.

    `page` is the source as a web page, None for a PDF. `written` are the quals a model wrote, with where
    it read them; without any, the credentials are the page's own metadata or bio, or Crossref's. `in_a_paper`
    is True for a source whose own date is its text's: a revised encyclopedia entry.
    """
    if citation.authors_are_organizations or not citation.author_credentials.is_present:
        return citation
    parts: list[DatedCredential] = []
    if citation.author_credentials.source is CitationFieldSource.MODEL:
        for quals in written:
            credentials, author = _as_written(citation, quals)
            if quals.names_only_past_roles or quals.read_on is LinkedPage.AUTHORS_OWN:
                continue
            of_a_bio = page is not None and not in_a_paper and quals.read_on is None
            year = _bio_year(page, author, quals.passages, published, fetched) if of_a_bio else None
            undated = of_a_bio and year is None and quals.the_shown_bio_differs
            parts.append(
                DatedCredential(credentials=credentials, author=author, bio_year=year, undated=undated)
            )
        return citation.evolve(credentials_dated=tuple(parts))
    if page is not None and citation.author_credentials.source is CitationFieldSource.JSON_LD:
        citation = _as_the_visible_bio_has_them(citation, page)
    of_a_bio = not in_a_paper and citation.author_credentials.source is not CitationFieldSource.CROSSREF
    for credentials, author in _parts(citation):
        said = _said_on(page, author, citation)
        stated = _without_name(credentials, author)
        if names_only_past_roles(stated, said):
            continue
        passages = (*said.passages_with(stated), stated)
        year = _bio_year(page, author, passages, published, fetched) if of_a_bio else None
        undated = of_a_bio and year is None and said.is_only_hidden(stated)
        parts.append(DatedCredential(credentials=credentials, author=author, bio_year=year, undated=undated))
    return citation.evolve(credentials_dated=tuple(parts))


def _bio_year(
    page: SourcePage | None,
    author: str | None,
    passages: Sequence[str],
    published: date | None,
    fetched: date,
) -> int | None:
    if page is None:
        return None
    year = published.year if published is not None else None
    return year_of_the_bio(page, author, passages, published=year, fetched=fetched.year)


def _as_written(citation: Citation, quals: WrittenQuals) -> tuple[str, str]:
    """The part of the cite's credentials that holds `quals`, and whose it is, as the cite prints the name."""
    names = citation.authors.value or ()
    author = natural_order(next((name for name in names if same_person(name, quals.author)), quals.author))
    return (quals.quals if len(names) == 1 else f"{author}, {quals.quals}"), author


def _parts(citation: Citation) -> list[tuple[str, str | None]]:
    """The credentials a source states, one part for each author it names, or whole otherwise."""
    credentials = citation.author_credentials.value or ""
    names = [natural_order(name) for name in citation.authors.value or ()]
    if len(names) == 1:
        return [(credentials, names[0])]
    parts = credentials.split(_JOINED)
    owners = [
        next((name for name in names if same_person(name, part.partition(",")[0])), None) for part in parts
    ]
    if None in owners or len(set(owners)) < len(owners):
        return [(credentials, None)]
    return list(zip(parts, owners, strict=True))


def _without_name(credentials: str, author: str | None) -> str:
    name, comma, stated = credentials.partition(", ")
    return stated if comma and author is not None and same_person(name, author) else credentials


def _said_on(page: SourcePage | None, author: str | None, citation: Citation) -> Said:
    """What `page` says about `author`, seen and unseen."""
    if page is None or author is None:
        return Said()
    notes = author_notes(page, author, citation.authors.value or ())
    return Said(
        "\n".join(note.text for note in notes if not note.is_hidden),
        "\n".join(note.text for note in notes if note.is_hidden),
    )


def _as_the_visible_bio_has_them(citation: Citation, page: SourcePage) -> Citation:
    """`citation` with a job its page's JSON-LD gives as present, and the bio it shows as past, as "former".

    Without it when the two cannot be told apart. What is changed so is unverified: no source states it so."""
    kept: list[str] = []
    parts = _parts(citation)
    for credentials, author in parts:
        stated = _without_name(credentials, author)
        told = roles_as_the_page_dates_them(
            stated, _said_on(page, author, citation), here=citation.publication.value
        )
        if told is not None:
            kept.append(credentials.removesuffix(stated) + told)
    if kept == [credentials for credentials, _ in parts]:
        return citation
    if not kept:
        return citation.evolve(author_credentials=CitationField[str]())
    credentials = _JOINED.join(kept)
    raw = f"{citation.author_credentials.raw} (a former role, by the bio the page shows)"
    return citation.evolve(
        author_credentials=CitationField[str](value=credentials, source=CitationFieldSource.BYLINE, raw=raw)
    )


# --------------------------------------------------------------------------------------------
# When it is written
# --------------------------------------------------------------------------------------------


def credential_years(citation: Citation, published: date | None) -> tuple[CredentialYear, ...]:
    """The credentials of `citation` that are old, each with the year it is as of, and those nothing dates.

    `published` is the day the cite's source names (`stated_day`).
    """
    credentials, accessed = citation.author_credentials.value, citation.accessed_at.value
    if credentials is None or accessed is None:
        return ()
    fetched = accessed.astimezone(UTC).date()
    found: list[CredentialYear] = []
    for dated in citation.credentials_dated:
        if _place(credentials, dated.credentials) is None:
            continue
        if dated.bio_year is not None:
            day, precision = date(dated.bio_year, 1, 1), DatePrecision.YEAR
        elif published is not None:
            day, precision = published, citation.published_at_precision
        else:
            found.append(CredentialYear(dated.credentials, dated.author, None))
            continue
        if fetched >= _old_from(day, precision):
            year = None if dated.undated else day.year
            found.append(CredentialYear(dated.credentials, dated.author, year, dated.undated))
    return tuple(found)


def with_their_years(credentials: str, years: Sequence[CredentialYear]) -> str:
    """`credentials` with "(as of 2018)" after each part that has a year to print."""
    for old in years:
        if old.year is not None and (at := _place(credentials, old.credentials)) is not None:
            end = at + len(old.credentials)
            credentials = f"{credentials[:end]} (as of {old.year}){credentials[end:]}"
    return credentials


def _place(credentials: str, part: str) -> int | None:
    """Where `part` stands in `credentials` as one whole author's part of them."""
    at = f"{_JOINED}{credentials}{_JOINED}".find(f"{_JOINED}{part}{_JOINED}")
    return at if at >= 0 else None


def _old_from(day: date, precision: DatePrecision) -> date:
    """The first day on which :data:`YEARS_UNTIL_OLD` years have passed since `day`, as far as it is known."""
    if precision is DatePrecision.YEAR:
        return date(day.year + 1 + YEARS_UNTIL_OLD, 1, 1)
    if precision is DatePrecision.MONTH:
        after = date(day.year + day.month // 12, day.month % 12 + 1, 1)
        return after.replace(year=after.year + YEARS_UNTIL_OLD)
    try:
        return day.replace(year=day.year + YEARS_UNTIL_OLD)
    except ValueError:  # 29 February, in a year without one
        return date(day.year + YEARS_UNTIL_OLD, 3, 1)

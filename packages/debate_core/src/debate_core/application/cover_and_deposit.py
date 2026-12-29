"""A PDF's cover sheet set against Crossref's answer for its DOI (v1-e09-t88; the PM's ruling of 2026-12-28).

Two sources that disagree on a field confirm nothing, so neither verifies it. The cite keeps the value that
ranks higher, Crossref's, and shows it unverified. The cover counts here with everything it states, in one
line or in two. A field that only one of the two states is no disagreement.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from debate_core.domain import Citation, CitationField
from debate_core.domain.enums import CitationFieldSource
from debate_core.retrieval.cover_sheet import CoverSheet, same_publication
from debate_core.retrieval.page_title import letters
from debate_core.retrieval.person_names import same_person

__all__ = ["disputed_fields", "without_what_they_dispute"]


def disputed_fields(citation: Citation, cover: CoverSheet) -> tuple[str, ...]:
    """The fields that `citation` has from Crossref and `cover` states otherwise."""
    title, publication = citation.title.value, citation.publication.value
    published = citation.published_at.value
    disputes = {
        "authors": (cover.people or cover.organization)
        and cover.names_everyone
        and not _are_the_same_authors(citation.authors.value or (), cover),
        "title": cover.title and letters(cover.title) != letters(title or ""),
        "publication": cover.publication and not _are_one(cover.publication, publication or ""),
        "published_at": cover.year and published is not None and published.year != cover.year,
    }
    return tuple(
        name
        for name, disputed in disputes.items()
        if disputed and _field(citation, name).source is CitationFieldSource.CROSSREF
    )


def without_what_they_dispute(citation: Citation, cover: CoverSheet) -> Citation:
    """`citation` with no field verified that Crossref and `cover` state differently."""
    fields = {name: _field(citation, name) for name in disputed_fields(citation, cover)}
    return citation.evolve(
        **{
            name: CitationField[Any](value=field.value, source=field.source, raw=field.raw)
            for name, field in fields.items()
        }
    )


def _field(citation: Citation, name: str) -> CitationField[Any]:
    return getattr(citation, name)


def _are_the_same_authors(deposited: Sequence[str], cover: CoverSheet) -> bool:
    if cover.organization is not None:
        return [letters(name) for name in deposited] == [letters(cover.organization)]
    return len(deposited) == len(cover.people) and all(map(same_person, deposited, cover.people))


def _are_one(first: str, second: str) -> bool:
    return same_publication(first, second) or same_publication(second, first)

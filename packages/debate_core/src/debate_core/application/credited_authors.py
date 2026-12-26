"""Who a cite credits when its page's own statements disagree, or name nobody (v1-e09-t59).

Two rules on top of the precedence :mod:`~debate_core.application.citation_service` takes each field by,
both ruled on by the PM on 2026-12-26. Neither ever verifies an author.

:func:`credit_the_author_line`: **an editor is not an author.** The page's author line
(:mod:`debate_core.retrieval.author_line`) is set against the authors the page's metadata names.

* They share nobody: the line's names are the cite's authors, and the credentials, which were the other
  person's, are dropped. The metadata's names stay among `cite.choose`'s candidates.
* They share somebody, and the metadata names more: all of them stay, unverified, since our reading of the
  line may be cut short. Only somebody the page itself labels its editor is dropped.
* They name the same people, or a typed organization and the line are one body ("The Associated Press", "By
  Associated Press"): nothing changes. "Editor" in a bio is a role, and drops nobody.

Crossref's authors, and arXiv's abstract page's, are never set against a line.

:func:`credit_the_issuer`: **an organization's own statement is the organization's**, when nobody is named
anywhere (:mod:`debate_core.retrieval.own_statement`). :data:`ISSUER_NOTE` tells the coach to check it.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from typing import Final

from debate_core.domain import Citation, CitationField
from debate_core.domain.enums import CitationFieldSource
from debate_core.retrieval.author_line import AuthorLine, shares_a_person
from debate_core.retrieval.author_notes import names_in_full, same_person
from debate_core.retrieval.own_statement import Issuer

__all__ = ["ISSUER_NOTE", "credit_the_author_line", "credit_the_issuer"]

ISSUER_NOTE: Final = (
    "The page names no writer. The cite names the organization that published it: check that it is theirs."
)
"""Why a statement's card is UNVERIFIED, for the coach (the PM's ruling of 2026-12-26)."""


def credit_the_author_line(
    citation: Citation, line: AuthorLine | None, editors: Sequence[str] = ()
) -> Citation:
    """`citation` with its authors set against the page's author `line`; see the module docstring."""
    stated = citation.authors
    if line is None or not line.names or stated.value is None:
        return citation
    if stated.source is CitationFieldSource.CROSSREF:
        return citation
    if citation.authors_are_organizations and any(
        _is_the_same_body(body, name) for body in stated.value for name in line.names
    ):
        return citation
    left_out = [name for name in stated.value if not _is_one_of(name, line.names)]
    if citation.authors_are_organizations or len(left_out) == len(stated.value):
        return citation.evolve(
            authors=CitationField[tuple[str, ...]](
                value=line.names, source=CitationFieldSource.BYLINE, raw=line.text
            ),
            authors_are_organizations=False,
            author_credentials=CitationField[str](),
        )
    if not left_out:
        return citation
    dropped = [name for name in left_out if any(same_person(name, editor) for editor in editors)]
    kept = tuple(name for name in stated.value if name not in dropped)
    credentials = citation.author_credentials
    if credentials.value is not None and any(names_in_full(name, credentials.value) for name in dropped):
        credentials = CitationField[str]()
    return citation.evolve(
        authors=CitationField[tuple[str, ...]](value=kept, source=stated.source, raw=stated.raw),
        author_credentials=credentials,
    )


def _is_one_of(name: str, people: Sequence[str]) -> bool:
    return any(shares_a_person(name, other) for other in people)


def _is_the_same_body(first: str, second: str) -> bool:
    """Whether two names are one body's: "the" aside, all the words of one are in the other."""
    mine, theirs = (set(re.findall(r"\w+", name.casefold())) - {"the"} for name in (first, second))
    return bool(mine and theirs) and (mine <= theirs or theirs <= mine)


def credit_the_issuer(citation: Citation, issuer: Issuer) -> Citation:
    """`citation`, which names nobody, credited to the organization whose own statement the page is."""
    source = CitationFieldSource.JSON_LD if issuer.typed else citation.publication.source
    return citation.evolve(
        authors=CitationField[tuple[str, ...]](
            value=(issuer.name,), source=source, raw=f"the publisher of its own statement: {issuer.name}"
        ),
        authors_are_organizations=True,
    )

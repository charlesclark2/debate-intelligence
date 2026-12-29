"""Who a cite credits when its page's own statements disagree, or name nobody (v1-e09-t59, v1-e09-t64,
v1-e09-t72, v1-e09-t87, v1-e09-t91, v1-e09-t92, v1-e09-t94).

Rules on top of the precedence :mod:`~debate_core.application.citation_service` takes each field by, ruled on
by the PM from 2026-12-26 to 2026-12-29. The last one never verifies an author.

:func:`credit_the_author_line`: **what the page prints under its title says who wrote it.** The page's author
line (:mod:`debate_core.retrieval.author_line`), or with none the names in links to their writers' own pages
(:mod:`debate_core.retrieval.linked_names`), is set against the authors the page's metadata names.

* The metadata names nobody, or shares nobody with the line: the line's names are the cite's authors, and the
  credentials, which were another person's, are dropped. The metadata's names stay among `cite.choose`'s
  candidates. A linked byline does this only where nobody is named.
* The line holds everybody the metadata names, each the same person, and somebody more: the longer list wins.
* They share somebody, and the metadata names more: all of them stay, unverified, since our reading of the
  line may be cut short. Only somebody the page itself labels its editor is dropped.
* They name the same people, or a typed organization and the line are one body ("The Associated Press", "By
  Associated Press"): nothing changes. "Editor" in a bio is a role, and drops nobody.

* **The line is two words and a role, and the metadata names a different person: the metadata's name is kept,
  unverified** (`v1-e09-t94`). "Harbor Silt" in "By Harbor Silt Correspondent" may be a place, and no list
  holds every one. This takes a right name out of the cite where the line does name its writer, "By Mara Quell
  Contributor", and the metadata whoever runs the site. When both name one person, nothing changes, and a line
  with no role right after two words follows the rules above. A link that holds the role too only repeats the
  line, so it changes nothing. One that holds the two words alone shows that they are a name.
* **Only a comma adds somebody to whom the metadata names: all are shown, unverified** (`v1-e09-t94`).
  "Silt Tides" in "Mara Quell, Silt Tides" may be her outlet, and no list holds every one. It needs metadata
  that names exactly the first of them, no "and", and no link or mark that holds the second name alone
  (:meth:`PrintedAuthors.may_hold_an_outlet`).

**The line verifies its authors** when nothing on the page speaks against it (:attr:`AuthorLine.doubt`) and
the metadata names nobody else: nobody, only the site, an organization or an account, or in one of its
places the same people and in no place them and somebody more (:meth:`PrintedAuthors.verifies`). A surname
alone is never the same person. A longer list verifies only when the page labels none of its names an
editor, a reviewer, a translator or a photographer.

**A page may state its authors in several places** (`v1-e09-t87`): its structured data, each of its tags,
and its byline. Before the line is read, and unless a line that verifies settles it, they are set against
each other (:func:`_from_every_place`):

* One list holds everybody the others name, and somebody more: that list is the cite's, whichever place it
  stands in. It is verified only when each name on it reads as a person's and the page labels none an
  editor, a reviewer, a translator or a photographer.
* No list holds all the others: nothing is verified.
* Two people marked beside the title, whom no line names as the authors, are never verified, and neither is
  one of them alone.

A person spelled two ways, or named twice, is one, and so is a writer's own handle beside the name. A desk, a
body, the site and an account are nobody.

**A line that can be read more than one way** ("BYMARA QUELL", "By Mara QuellHarbor", "By Mara Quell in Port
City") credits nobody, and neither does an element marked as the author's (`v1-e09-t91`, `v1-e09-t92`). The
metadata's name beside it stays verified only when it is a name the line may give.

A name ends at its footnote's mark, "Mara J. Quell*Affiliation", wherever the page states it (`v1-e09-t94`).

Crossref's authors, and arXiv's abstract page's, are never set against a line or another place.

:func:`leave_out_the_accounts`: **a site's account is not an author**
(:mod:`debate_core.retrieval.account_names`). It comes after the author line, so whoever stands beside an
account keeps the status they had. An account that stood alone gives its place to the first of these:

* the next place on the page that names people, with that place's own status, or unverified beside a line that
  can be read more than one way and names somebody else;
* the page's "how to cite" line;
* an organization typed as an author that is not the site, the publication or the publisher;
* nobody, and :func:`account_note` says which account the page names.

A login that is a person of the author line, as we read it, gives way to the line's names, verified as above.

:func:`credit_the_issuer`: **an organization's own statement is the organization's**, when nobody is named
anywhere (:mod:`debate_core.retrieval.own_statement`). :data:`ISSUER_NOTE` tells the coach to check it.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass, replace
from typing import Final

from debate_core.domain import Citation, CitationField
from debate_core.domain.enums import CitationFieldSource
from debate_core.retrieval.author_line import AuthorLine, shares_a_person
from debate_core.retrieval.author_names import natural_order
from debate_core.retrieval.author_notes import names_in_full
from debate_core.retrieval.citation_harvest import CitationCandidates, Harvested, WithoutAccounts
from debate_core.retrieval.joined_by import up_to_its_footnote
from debate_core.retrieval.own_statement import Issuer
from debate_core.retrieval.page_title import letters
from debate_core.retrieval.person_names import (
    name_words,
    names_nobody,
    reads_as_a_person,
    reads_as_a_writer,
    same_person,
)

__all__ = [
    "ISSUER_NOTE",
    "PrintedAuthors",
    "account_note",
    "credit_the_author_line",
    "credit_the_issuer",
    "leave_out_the_accounts",
]

_BYLINE: Final = CitationFieldSource.BYLINE
_HEURISTIC: Final = CitationFieldSource.HEURISTIC
_A_CROWD: Final = 100
"""How many authors are too many to compare each with every other: a physics paper has thousands."""
_SURNAME_CHARS: Final = 4
"""How long a surname is before a handle that ends in it says whose it is."""
ISSUER_NOTE: Final = (
    "The page names no writer. The cite names the organization that published it: check that it is theirs."
)
"""Why a statement's card is UNVERIFIED, for the coach (the PM's ruling of 2026-12-26)."""


@dataclass(frozen=True, slots=True)
class PrintedAuthors:
    """What a page prints under its title of who wrote it, set beside what its metadata says."""

    line: AuthorLine | None = None
    linked: AuthorLine | None = None
    """The names in links to their writers' own pages, for a page with no readable author line."""
    editors: tuple[str, ...] = ()
    otherwise: tuple[str, ...] = ()
    """Whom the page labels its editor, reviewer, translator or photographer."""
    stated: tuple[Harvested[tuple[str, ...]], ...] = ()
    """The names each place in the page's metadata and marks gives."""
    marked: tuple[str, ...] = ()
    """Whom elements classed as a byline name with the title, when no line shows that they are the authors."""
    not_people: tuple[str, ...] = ()
    """Those of them that are an organization's, the site's or an account's."""
    marked_alone: tuple[str, ...] = ()
    """The names that a mark beside the title holds with nothing else (`v1-e09-t94`)."""
    marked_behind_a_comma: tuple[str, ...] = ()
    """Those that only a comma adds to a mark, which may be an outlet's."""
    may_be_marked: tuple[tuple[tuple[str, ...], ...], ...] = ()
    """The people of each way to read an unclear mark beside the title (`v1-e09-t91`)."""

    @classmethod
    def of(
        cls,
        candidates: CitationCandidates,
        line: AuthorLine | None = None,
        linked: AuthorLine | None = None,
        *,
        editors: tuple[str, ...] = (),
        otherwise: tuple[str, ...] = (),
    ) -> PrintedAuthors:
        stated = tuple(
            replace(one, value=tuple(map(up_to_its_footnote, one.value)))
            for one in candidates.authors
            if one.source is not CitationFieldSource.HEURISTIC
        )
        return cls(
            line,
            linked,
            editors,
            otherwise,
            stated,
            marked=candidates.marked_beside_the_title,
            not_people=candidates.not_people,
            marked_alone=candidates.marked_alone,
            marked_behind_a_comma=candidates.marked_behind_a_comma,
            may_be_marked=candidates.may_be_marked,
        )

    def in_the_metadata(self) -> PrintedAuthors:
        """The same page without what its marks say."""
        return replace(self, stated=tuple(one for one in self.stated if one.source is not _BYLINE))

    def may_hold_an_outlet(self, names: Sequence[str]) -> bool:
        """Whether one of `names` may be an outlet: nothing but a comma adds it, no mark holds it alone, and
        the metadata names exactly the first of them (the PM's ruling of 2026-12-29, `v1-e09-t94`)."""
        after_a_comma = (*self.marked_behind_a_comma, *(self.line.behind_a_comma if self.line else ()))
        others = [name for name in names[1:] if name in after_a_comma and name not in self.marked_alone]
        stated = [people for one in self.in_the_metadata().stated if (people := self.people_in(one.value))]
        return bool(others and stated) and all(
            len(people) == 1 and same_person(people[0], names[0]) for people in stated
        )

    def people_in(self, names: Sequence[str]) -> tuple[str, ...]:
        """Those of `names` that may be a writer's, each person once."""
        people: list[str] = []
        everyone = [
            name
            for name in names
            if name not in self.not_people and (reads_as_a_writer(name) or not names_nobody(name))
        ]
        if len(everyone) > _A_CROWD:
            return tuple({_as_spelled(name): name for name in reversed(everyone)}.values())[::-1]
        for name in everyone:
            if not any(_is_the_same_writer(name, other) for other in people):
                people.append(name)
        return tuple(people)

    def verifies(self, line: AuthorLine) -> bool:
        """Whether `line` is the page's whole answer: nothing speaks against it, and the metadata names nobody
        else, or names the same people in one of its places. Never when one of them names somebody beside a
        person of the line."""
        if line.doubt is not None or self.may_hold_an_outlet(line.names):
            return False
        stated = [one.value for one in self.stated]
        people = [[name for name in names if name not in self.not_people] for names in stated]
        if all(_are_among(names, line.names) for names in people):
            return True
        others = [self.people_in(names) for names in stated]
        others = [names for names in others if not _are_among(names, line.names)]
        return any(
            _are_among(names, line.names) and _are_among(line.names, names) for names in people
        ) and not any(same_person(name, other) for names in others for name in names for other in line.names)


def credit_the_author_line(citation: Citation, printed: PrintedAuthors) -> Citation:
    """`citation` with its authors set against what the page prints; see the module docstring."""
    stated = citation.authors
    if stated.source is CitationFieldSource.CROSSREF:
        return citation
    if stated.value is not None and (names := tuple(map(up_to_its_footnote, stated.value))) != stated.value:
        citation = citation.evolve(
            authors=CitationField[tuple[str, ...]](
                value=tuple(dict.fromkeys(names)),
                source=stated.source,
                verified=stated.verified,
                raw=stated.raw,
            )
        )
    return _beside_an_unclear_line(_by_the_line(citation, printed), printed)


def _by_the_line(citation: Citation, printed: PrintedAuthors) -> Citation:
    line = printed.line
    if line is None or not line.names or not printed.verifies(line):
        citation = _from_every_place(citation, printed)
    stated = citation.authors
    if line is None or not line.names:
        linked = printed.linked
        if linked is None or not (stated.value is None or _holds_everyone(linked, citation)):
            return citation
        line = linked
    if stated.value is None:
        return _credited_to(citation, line, printed.verifies(line))
    if citation.authors_are_organizations and any(
        _is_the_same_body(body, name) for body in stated.value for name in line.names
    ):
        return citation
    left_out = [name for name in stated.value if not _is_one_of(name, line.names)]
    beside = printed if line.names[0] in printed.marked_alone else printed.in_the_metadata()
    if line.before_a_role and not beside.verifies(line) and _names_another(citation, beside, line):
        return citation.evolve(authors=_unverified(stated.value, stated))
    if citation.authors_are_organizations or len(left_out) == len(stated.value):
        return _credited_to(citation, line, printed.verifies(line))
    if not left_out:
        if _holds_everyone(line, citation):
            another = any(same_person(name, other) for name in line.names for other in printed.otherwise)
            return _credited_to(citation, line, not another and printed.verifies(line), keep_credentials=True)
        if len(line.names) > len(stated.value):
            return citation.evolve(authors=_unverified(stated.value, stated))
        same = len(line.names) == len(stated.value) and _are_among(stated.value, line.names)
        if not stated.verified and same and printed.verifies(line):
            return _credited_to(citation, line, True, keep_credentials=True)
        return citation
    dropped = [name for name in left_out if any(same_person(name, editor) for editor in printed.editors)]
    kept = tuple(name for name in stated.value if name not in dropped)
    credentials = citation.author_credentials
    if credentials.value is not None and any(names_in_full(name, credentials.value) for name in dropped):
        credentials = CitationField[str]()
    return citation.evolve(authors=_unverified(kept, stated), author_credentials=credentials)


def _names_another(citation: Citation, printed: PrintedAuthors, line: AuthorLine) -> bool:
    """Whether the cite names a person, and no place on the page names anybody of `line`."""
    named = printed.people_in(citation.authors.value or ())
    everyone = (*named, *(name for one in printed.stated for name in one.value))
    return (
        not citation.authors_are_organizations
        and any(reads_as_a_writer(natural_order(name)) for name in named)
        and not any(_is_one_of(name, line.names) for name in everyone)
    )


def _from_every_place(citation: Citation, printed: PrintedAuthors) -> Citation:
    """`citation` by the one list that holds everybody the places of its page name as an author; see the
    module docstring."""
    stated = citation.authors
    mine = printed.people_in(stated.value or ())
    if not stated.verified or not mine or citation.authors_are_organizations:
        return citation
    places = [
        (stated, mine),
        *((one, people) for one in printed.stated if (people := printed.people_in(one.value))),
    ]
    if printed.marked:
        places.append((Harvested(printed.marked, _HEURISTIC, ", ".join(printed.marked)), printed.marked))
    whole = next((one for one in places if all(_all_among(people, one[1]) for _, people in places)), None)
    if whole is None:
        return citation.evolve(authors=_unverified(stated.value or (), stated))
    credited, everyone = whole
    if all(_all_among(everyone, people) for _, people in places):
        return citation
    verified = (
        credited.source is not _HEURISTIC
        and not printed.may_hold_an_outlet(everyone)
        and all(
            reads_as_a_person(natural_order(name))
            and not any(same_person(name, one) for one in printed.otherwise)
            for name in everyone
        )
    )
    return citation.evolve(
        authors=CitationField[tuple[str, ...]](
            value=everyone, source=credited.source, verified=verified, raw=credited.raw
        )
    )


def _beside_an_unclear_line(citation: Citation, printed: PrintedAuthors) -> Citation:
    """`citation`, whose authors are not verified beside a line or a mark that may name somebody else."""
    stated, line = citation.authors, printed.line
    readings = line.may_name if line is not None else ()
    if not (readings or printed.may_be_marked) or not stated.verified or stated.value is None:
        return citation
    names = stated.value
    apart_from_it = (
        stated.source is not CitationFieldSource.BYLINE
        or (line is not None and names == line.names)
        or any(_are_among(names, people) and _are_among(people, names) for people in readings)
    )
    on_the_line = not readings or any(_are_among(names, people) for people in readings)
    if (
        apart_from_it
        and on_the_line
        and all(
            any(people and _are_among(people, names) for people in mark) for mark in printed.may_be_marked
        )
    ):
        return citation
    return citation.evolve(authors=_unverified(stated.value, stated))


def _credited_to(
    citation: Citation, line: AuthorLine, verified: bool, *, keep_credentials: bool = False
) -> Citation:
    """`citation` by the people `line` names; another person's credentials go with them."""
    return citation.evolve(
        authors=CitationField[tuple[str, ...]](
            value=line.names, source=CitationFieldSource.BYLINE, verified=verified, raw=line.text
        ),
        authors_are_organizations=False,
        author_credentials=citation.author_credentials if keep_credentials else CitationField[str](),
    )


def _unverified(
    names: tuple[str, ...], stated: CitationField[tuple[str, ...]]
) -> CitationField[tuple[str, ...]]:
    return CitationField[tuple[str, ...]](value=names, source=stated.source, raw=stated.raw)


def _holds_everyone(line: AuthorLine, citation: Citation) -> bool:
    """Whether `line` names everybody the cite does, each the same person, and somebody more."""
    named = citation.authors.value or ()
    return len(line.names) > len(named) and _are_among(named, line.names)


def _all_among(names: Sequence[str], people: Sequence[str]) -> bool:
    """Whether each of `names` is one of `people`. In a crowd, only by the same spelling."""
    if max(len(names), len(people)) > _A_CROWD:
        return {_as_spelled(name) for name in names} <= {_as_spelled(name) for name in people}
    return all(any(_is_the_same_writer(name, other) for other in people) for name in names)


def _as_spelled(name: str) -> str:
    return letters(natural_order(name))


def _is_the_same_writer(first: str, second: str) -> bool:
    """:func:`same_person`, or one is the other's handle: "LenaQuell" or "lquell" beside "Lena Quell"."""
    return same_person(first, second) or _is_a_handle_of(first, second) or _is_a_handle_of(second, first)


def _is_a_handle_of(handle: str, name: str) -> bool:
    words = name_words(name)
    if len(handle.split()) != 1 or len(words) < 2:
        return False
    said, first, last = letters(handle), letters(words[0]), letters(words[-1])
    return len(said) > len(last) >= _SURNAME_CHARS and said.endswith(last) and said[0] == first[:1]


def _are_among(names: Sequence[str], people: Sequence[str]) -> bool:
    return all(any(same_person(name, other) for other in people) for name in names)


def leave_out_the_accounts(
    citation: Citation, page: WithoutAccounts, printed: PrintedAuthors | None = None
) -> Citation:
    """`citation` without the accounts `page` was found to name; see the module docstring."""
    stated, credentials = citation.authors, citation.author_credentials
    theirs = CitationField[str]()
    if (found := page.author_credentials) is not None:
        theirs = CitationField[str](value=found.value, source=found.source, verified=True, raw=found.raw)
    if credentials.value is not None and credentials.source is not CitationFieldSource.CROSSREF:
        citation = citation.evolve(author_credentials=theirs)
    accounts = dict(page.accounts)
    named = stated.value or ()
    dropped = [accounts[name] for name in named if name in accounts]
    if not dropped or citation.authors_are_organizations or stated.source is CitationFieldSource.CROSSREF:
        return citation
    line = printed.line if printed is not None else None
    if (
        printed is not None
        and line is not None
        and any(_is_one_of(account, line.names) for account in dropped)
    ):
        return _credited_to(citation, line, printed.verifies(line))
    if beside := tuple(name for name in named if name not in accounts):
        return citation.evolve(
            authors=CitationField[tuple[str, ...]](
                value=beside, source=stated.source, verified=stated.verified, raw=stated.raw
            )
        )
    following = next(iter((*page.next_authors, *page.organization_authors)), None)
    authors = CitationField[tuple[str, ...]]()
    if following is not None:
        authors = CitationField[tuple[str, ...]](
            value=following.value,
            source=following.source,
            verified=following.source is not CitationFieldSource.HEURISTIC,
            raw=following.raw,
        )
    citation = citation.evolve(
        authors=authors,
        authors_are_organizations=following is not None and not page.next_authors,
        author_credentials=theirs,
    )
    return citation if printed is None else _beside_an_unclear_line(citation, printed)


def account_note(page: WithoutAccounts) -> str:
    """Why the card of a page that names only an account is UNVERIFIED (the PM's ruling of 2026-12-27)."""
    return (
        f'The page names no writer, only the account "{page.accounts[0][1]}" that posted it. '
        "Find out who wrote it before you use this card."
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

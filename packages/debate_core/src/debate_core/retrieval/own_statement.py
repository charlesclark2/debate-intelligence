"""Whether a page is an organization's own statement that names no writer, and whose (v1-e09-t59).

An open letter or a press release often names nobody: the organization that publishes it says it. An article
whose byline we missed names nobody we can see either, and crediting its site would be wrong. So an
organization is read as the author only when the page itself shows all of this (the PM's ruling of
2026-12-26, on top of `cite.choose` having named nobody, which
:class:`~debate_core.application.citation_service.CitationService` checks):

1. **Nobody is shown as its writer**: no author line, byline or author bio, no "about the author", nobody who
   signs its end alone (:func:`shows_a_writer`).
2. **The title says it is a statement** (:func:`statement_owner`): an open or joint letter, a press release, a
   statement, a communiqué, or a position as a kind of document. The words must be what the title is, not what
   it is about: "The Bank's Statement Was a Mistake" is an article.
3. **The page ties the organization to it**: typed data names one organization as the publisher, or the title
   holds the organization's name or its initials. The title is read without the site's name at its end.
4. **It is not a news page**, by its typed data.

When the title says whose statement it is ("by", "from", "of", a possessive, or a name before the word), that
has to be this organization: a mayor's statement on a site is the mayor's. "By" and "from" are read anywhere
in the title. A statement "signed by" anybody, and a letter to the organization, are not its own.

**A signer is not an author.** :func:`signers` reads the names in a page's list of signers.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Final, cast

from debate_core.retrieval.author_notes import has_an_author_heading, is_a_bio
from debate_core.retrieval.citation_harvest import ORGANIZATION_TYPES, PageFacts, PageText, organization_name
from debate_core.retrieval.json_ld import json_ld_nodes, json_ld_types
from debate_core.retrieval.person_names import looks_like_a_persons_name, names_a_body, states_an_office

__all__ = ["Issuer", "is_a_statement", "issuer_of", "shows_a_writer", "signers"]

_NEWS_BODY: Final = frozenset({"NewsMediaOrganization", "Newspaper"})
_LETTER: Final = r"(?:open|joint) letter"
_RELEASE: Final = r"(?:press|news|media) release|communiqu[eé]"
_STATEMENT: Final = r"statement"
_POSITION: Final = r"position (?:paper|statement)"
_KIND: Final = re.compile(
    rf"(?P<before>.*?)\b(?:(?P<letter>{_LETTER})|(?P<said>{_RELEASE}|{_POSITION}|{_STATEMENT})"
    r"|(?P<position>position))\b(?P<after>.*)",
    re.IGNORECASE,
)
_PARTS: Final = re.compile(r"\s*[:|·()]\s*|\s+[-–—]\s+")
_GOES_ON: Final = re.compile(
    r"\s*(?:$|,|\d|(?:on|to|for|in|about|against|regarding|concerning|following|calling|urging|opposing|"
    r"supporting|condemning|welcoming|by|from|of|at|before|ahead|marking)\b)",
    re.IGNORECASE,
)
"""What may follow the words when they are what the title is: "Statement on Tides", never "Statement Was"."""
_VERB: Final = re.compile(
    r"\b(?:is|was|are|were|draws?|drew|gets?|got|shows?|showed|misses|missed|fails?|failed|won't|isn't|wasn't)\b",
    re.IGNORECASE,
)
_WHOSE: Final = re.compile(r"\s*(?:by|from|of)\s+(?:the\s+)?(?P<owner>.+)", re.IGNORECASE)
_BY_WHOM: Final = re.compile(
    r"\b(?:by|from)\s+(?:the\s+)?(?P<owner>.+?)(?=\s+(?:by|from)\s|$)", re.IGNORECASE
)
_SIGNED_BY: Final = re.compile(r"\bsigned\s+by\b", re.IGNORECASE)
_TO_WHOM: Final = re.compile(r"\bto\s+(?P<whom>.+?)(?=\s+(?:by|from)\s|$)", re.IGNORECASE)
_WHAT_A_POSITION_IS_ON: Final = re.compile(r"\s*(?:$|(?:on|regarding|concerning)\b)", re.IGNORECASE)
_PEOPLE: Final = re.compile(
    r"\b(?:\w+(?:ists|ians|ers|ors|ents|ants|ees)|academics|alumni|citizens|experts|faculty|families|nurses|"
    r"parents|people|women|youth)\b",
    re.IGNORECASE,
)
"""Words for people who write a letter together: "Scientists", "Coastal Mayors"."""
_AND_ANOTHER: Final = re.compile(r"\s*(?:,|and\b|&)", re.IGNORECASE)
_POSSESSIVE: Final = re.compile(r"(?:['’]s|s['’])$")
_ANYBODYS: Final = frozenset(
    ("a", "an", "the", "our", "joint", "public", "press", "media", "news", "official", "policy", "full")
    + ("text", "opening", "written", "short", "new", "final", "interim", "updated", "general", "annual")
    + ("formal",)
)
"""Words before "statement" that say nothing of whose it is."""
_ABOUT_A_LETTER: Final = re.compile(
    r"(?:why|what|how|who|when|where|behind|inside|after|against|on|in|about|over|as|that|this|we|they|i|you|it|"
    r"my|their|his|her|the|an?|signs?|signed|signing|publish(?:es|ed)?|releases?|released|issues?|issued|sends?|"
    r"sent|writes?|wrote|pens?|penned|joins?|joined|backs?|backed|rejects?|rejected|answers?|answered)",
    re.IGNORECASE,
)
"""Words before "open letter" that make a title one about a letter: "Why We Signed the", "Scientists Sign"."""
_SMALL: Final = frozenset(("of", "the", "for", "and", "in", "on", "to", "at", "a", "an"))
_LATIN: Final = r"[^\W\d_]"
_SIGNED: Final = re.compile(
    r"\W*(?:signed(?: by)?|(?:the )?(?:co-?)?signator(?:y|ies)|(?:the )?(?:co-?)?signers?|"
    r"(?:the )?undersigned|endorsed by|(?:other )?endorsers|sincerely|respectfully)\b[^.]{0,60}",
    re.IGNORECASE,
)
_SIGNERS_READ: Final = 500
_A_LIST: Final = 3
"""As many names one under another are a list of signers without a heading."""
_NO_NAMES_IN_A_ROW: Final = 3
_SIGNATURE_CHARS: Final = 200


@dataclass(frozen=True, slots=True)
class Issuer:
    """The organization whose own statement a page is, and what ties it to the page."""

    name: str
    typed: bool
    """Whether typed data names it as the publisher; else the title holds its name or initials."""


# --------------------------------------------------------------------------------------------
# The title
# --------------------------------------------------------------------------------------------


def is_a_statement(title: str | None) -> bool:
    """Whether `title` says that the page is a statement of some kind, whoever's it is."""
    return title is not None and any(_kind_in(part, ()) is not None for part in _PARTS.split(title))


def _kind_in(part: str, names: Sequence[str]) -> re.Match[str] | None:
    """The words in one part of a title that say it is a statement; None when it only mentions one.
    `names` are the names and initials of the organization a bare "position" may be the position of."""
    found = _KIND.fullmatch(part)
    if found is None or _GOES_ON.match(found["after"]) is None or _VERB.search(found["after"]) is not None:
        return None
    if found["position"] is not None:
        before = found["before"].strip()
        ours = before.casefold() == "our" or any(_is_the_name(before, name) for name in names)
        return found if ours and _WHAT_A_POSITION_IS_ON.match(found["after"]) is not None else None
    before = re.sub(r"^(?:the|an?)\s+", "", found["before"], flags=re.IGNORECASE).split()
    about_one = found["letter"] is not None and any(map(_ABOUT_A_LETTER.fullmatch, before))
    return None if about_one else found


def _is_theirs(title: str, found: re.Match[str], part: str, names: Sequence[str]) -> bool:
    """Whether the title leaves the statement to the organization called `names`: it names no other."""
    before = found["before"].strip()
    if _SIGNED_BY.search(title) is not None:
        return False
    since = title.partition(part)
    if any(_holds(to["whom"], names) for to in _TO_WHOM.finditer(found["after"] + since[2])):
        return False
    for other in _PARTS.split(since[0]):
        possessive = any(map(_POSSESSIVE.search, other.split()))
        somebody = possessive or looks_like_a_persons_name(other) or states_an_office(other)
        if somebody and not _holds(other, names):
            return False
    words = [word for word in before.split() if word.casefold() not in _ANYBODYS]
    if words and not any(_is_the_name(before, name) for name in names) and not _is_a_topic(before, found):
        return False
    of_whom = _WHOSE.fullmatch(found["after"])
    owners = [whose["owner"] for whose in (*([of_whom] if of_whom else []), *_BY_WHOM.finditer(title))]
    return all(_is_only(owner, names) for owner in owners)


def _is_a_topic(before: str, found: re.Match[str]) -> bool:
    """Whether the words before "open letter" say what it is about, and not whose it is: "Tidal Power Open
    Letter", where nothing after the words says what it is on, and they name no people and no body."""
    if found["letter"] is None or found["after"].strip():
        return False
    possessive = any(map(_POSSESSIVE.search, before.split()))
    return not (
        possessive or _PEOPLE.search(before) is not None or names_a_body(before) or states_an_office(before)
    )


def _is_only(owner: str, names: Sequence[str]) -> bool:
    """Whether the words after "by", "from" or "of" name this organization, and nobody beside it."""
    mine = next((name for name in names if _starts_with(owner, name)), None)
    return mine is not None and _AND_ANOTHER.match(owner[len(mine) :]) is None


def _bare(name: str) -> str:
    return re.sub(r"^the\s+", "", " ".join(name.split()), flags=re.IGNORECASE)


def _is_the_name(before: str, name: str) -> bool:
    """Whether the words before the kind are `name`, "our" and the like aside: "Harbor Institute's Joint"."""
    words = [_POSSESSIVE.sub("", word) for word in before.split()]
    while words and words[0].casefold() in _ANYBODYS:
        words.pop(0)
    while words and words[-1].casefold() in _ANYBODYS:
        words.pop()
    return " ".join(words).casefold() == name.casefold()


def _starts_with(text: str, name: str) -> bool:
    return re.match(rf"{re.escape(name)}(?!\w)", text, re.IGNORECASE) is not None


def _holds(text: str, names: Sequence[str]) -> bool:
    """Whether `text` holds the organization's name, or its initials as a word of their own in capitals."""
    return any(
        re.search(rf"(?<!\w){re.escape(name)}(?!\w)", text, 0 if name.isupper() else re.IGNORECASE)
        for name in names
    )


def _names_of(organization: str) -> tuple[str, ...]:
    """The organization's name, and its initials when they are three letters or more."""
    name = _bare(organization)
    words = re.findall(rf"{_LATIN}+", name)
    initials = {
        "".join(word[0] for word in words if word.casefold() not in _SMALL).upper(),
        "".join(word[0] for word in words).upper(),
    }
    return (name, *sorted(letters for letters in initials if len(letters) >= 3))


def _without_the_site(title: str, names: Sequence[str]) -> str:
    """`title` without a last part that only names the site: "Statement on Tides | HIC"."""
    parts = list(re.finditer(r"\s*[|·]\s*|\s+[-–—]\s+", title))
    if parts and any(_bare(title[parts[-1].end() :]).casefold() == name.casefold() for name in names):
        return title[: parts[-1].start()]
    return title


# --------------------------------------------------------------------------------------------
# The page
# --------------------------------------------------------------------------------------------


def issuer_of(facts: PageFacts, title: str | None, publication: str | None) -> Issuer | None:
    """The organization whose own statement the page is; None unless it shows conditions 2 to 4."""
    nodes = list(json_ld_nodes(facts.json_ld))
    publishers = _publishers(nodes)
    if title is None or _is_news(nodes, publishers):
        return None
    typed = {organization_name(node) for node in publishers if ORGANIZATION_TYPES & json_ld_types(node)}
    typed.discard(None)
    published_by = next(iter(typed)) if len(typed) == 1 else None
    for name in dict.fromkeys(filter(None, (published_by, publication))):
        names = _names_of(name)
        stated = _without_the_site(title, names)
        for part in _PARTS.split(stated):
            found = _kind_in(part, names)
            if found is None or not _is_theirs(stated, found, part, names):
                continue
            if name == published_by or _holds(stated, names):
                return Issuer(name, typed=name == published_by)
    return None


def _publishers(nodes: Sequence[dict[str, Any]]) -> list[dict[str, Any]]:
    """Every node's publisher, an `@id` followed to the node it names."""
    by_id = {node["@id"]: node for node in nodes if isinstance(node.get("@id"), str) and len(node) > 1}
    found: list[dict[str, Any]] = []
    for node in nodes:
        stated = node.get("publisher")
        for entry in cast(list[object], stated) if isinstance(stated, list) else [stated]:
            if isinstance(entry, dict):
                publisher = cast(dict[str, Any], entry)
                named = publisher.get("@id")
                found.append(by_id.get(named, publisher) if isinstance(named, str) else publisher)
    return found


def _is_news(nodes: Sequence[dict[str, Any]], publishers: Sequence[dict[str, Any]]) -> bool:
    types = {kind for node in (*nodes, *publishers) for kind in json_ld_types(node)}
    return bool(types & _NEWS_BODY) or any(kind.endswith("NewsArticle") for kind in types)


def shows_a_writer(
    facts: PageFacts, text: PageText | None, closing: Sequence[str], signed_by: Sequence[str]
) -> bool:
    """Whether anything on the page shows that a person wrote it: an element for a byline or a bio, an "about
    the author", a bio at its end, or a signature there that is not one of a list (`signed_by`). It need not
    say who: it is enough that we may have missed them."""
    if text is not None and (text.holds_a_byline or text.bios):
        return True
    if any(has_an_author_heading(line.text) for line in facts.own_lines):
        return True
    signed = [_signer(paragraph) for paragraph in closing]
    return any(map(is_a_bio, closing)) or any(name is not None and name not in signed_by for name in signed)


def _signer(line: str) -> str | None:
    """The person a line of a list of signers opens with: "Mara Quell, Professor of Hydrology"."""
    if len(line) > _SIGNATURE_CHARS or line.rstrip().endswith(("!", "?", "”")):
        return None
    name = re.split(r"\s*[,(|;]\s*|\s+[-–—]\s+", line.strip(" \t•*–—-"), maxsplit=1)[0].strip()
    return name if looks_like_a_persons_name(name) else None


def signers(lines: Sequence[str]) -> tuple[str, ...]:
    """The people in a page's lists of signers: under "Signed", "Signatories" or the like, or three names or
    more one under another."""
    found: list[str] = []
    row: list[str] = []
    others = _NO_NAMES_IN_A_ROW
    for line in lines:
        name = _signer(line)
        if _SIGNED.fullmatch(line) is not None:
            others = 0
        elif name is None:
            others += 1
        elif others < _NO_NAMES_IN_A_ROW:
            found.append(name)
            others = 0
        row = [*row, name] if name is not None else []
        if len(row) >= _A_LIST:
            found += row
        if len(found) > _SIGNERS_READ:
            break
    return tuple(dict.fromkeys(found))[:_SIGNERS_READ]

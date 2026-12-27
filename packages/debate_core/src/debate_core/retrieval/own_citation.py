"""The authors a page's own "how to cite" line names (v1-e09-t71).

Some pages print no byline, and say how to cite them at the end: a heading, "How to Cite This Page", and
under it one citation. :func:`read_own_citation` reads the people it names, or nobody. It is the page's own
statement about itself, so the cite may verify it, but only on a page that names no author in any other way:
the harvester asks for it last. Nothing in it is guessed at, and one doubt refuses the whole line:

* The heading stands alone on a line of the article's own column, and is one of :data:`_HEADING`'s.
* **The citation is this page's.** The first of the next three lines that states the page's title, as a whole
  title: set off on both sides, and not words inside a longer one. A title of fewer than four words has to be
  set off by quotation marks, a full stop, a comma or a bracket. A reference list has neither the heading nor
  the title.
* **The authors are all that stands before the title**, the year aside. A book's editors stand after it. "In",
  "ed.", "edited by" or "et al." before it refuse the line.
* **Each of them reads as one person**: a full name, or "Quell, M." with initials. An organization, a name
  that is part of the site's own name or address, or "Staff" refuses the line. "Quell, Mara" does too, since
  it may be two surnames. A verified author is at stake, so words that only often belong to a body
  (:data:`_OFTEN_A_BODY`) count against a name here, as they do not in an author line.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from typing import Final

from debate_core.retrieval.own_column import PageLine
from debate_core.retrieval.page_title import letters, title_forms
from debate_core.retrieval.person_names import reads_as_a_person

__all__ = ["OwnCitation", "read_own_citation"]

_KINDS: Final = r"(?:page|article|entry|paper|report|chapter)"
_HEADING: Final = re.compile(
    rf"\W*(?:how to cite(?: this {_KINDS})?|cite this {_KINDS}|"
    r"(?:suggested|recommended|preferred) citation)\W*",
    re.IGNORECASE,
)
_LINES_READ: Final = 3
_LINE_CHARS: Final = 1000
_SHORT_TITLE_WORDS: Final = 4
_QUOTES: Final = "\"“”‘’'«»"
_SETS_OFF: Final = rf"[{_QUOTES}.,()\[\]]"
_BEFORE: Final = rf"(?:^|{_SETS_OFF}\s*)"
_AFTER: Final = rf"[?!…]?\s*(?:$|[{_QUOTES}.()\[\]]|,(?!\s+(?!in\b)[a-z]))"
"""What ends a title. A comma does not when the sentence goes on after it: "Silt Rises, and Boats Wait"."""
_AFTER_A_LONG_ONE: Final = rf"(?:{_AFTER}|[?!…])"
_NOT_ITS_AUTHORS: Final = re.compile(r"\bin\b|\beds?\.|\(eds?\b|\bedited by\b|\bet al\b", re.IGNORECASE)
_THE_YEAR: Final = re.compile(
    r"[\s,]*(?:\((?:n\.d\.|(?:19|20)\d\d)[^()]{0,20}\)|\b(?:19|20)\d\d[a-z]?)[\s.,:]*$", re.IGNORECASE
)
_A_NAME: Final = re.compile(
    r"\s*(?:(?P<surname>[^,;&]+?),\s*(?P<initials>(?:[^\W\d_]\.[\s-]*)+)|(?P<full>[^,;&]+?))"
    r"\s*(?:$|[,;]\s*(?:and\b|&)?|&|\band\b)",
)
_MOST_NAMES: Final = 50
_OFTEN_A_BODY: Final = re.compile(
    r"\b(?:authority|services?|research|studies|survey|trust|part(?:y|ners)|police|court|library|museum|"
    r"hospital|forum|labs?|national|global|world|american|european|african|asian|federal|royal|public|policy|"
    r"security|economics|solutions|sciences?|technolog(?:y|ies)|systems|data|city|county|state|"
    # Publications (the PM's review of 2026-12-27).
    r"weekly|daily|monthly|quarterly|annual|gazette|herald|tribune|chronicle|courier|bulletin|digest|observer|"
    r"monitor|dispatch|telegraph|telegram|examiner|enquirer|inquirer|sentinel|register|record|mirror|mail|post|"
    r"globe|standard|independent|guardian|advocate|insider|outlook|today|tonight|newspapers?|newsletter|"
    r"almanac|blog|podcast|radio|television|tv|broadcasting|channel|wiki(?:pedia)?|encyclop(?:a)?edia|handbook|"
    r"archives?|reports?|briefs?|briefings?|publications?|publish(?:ing|ers)|books|papers|proceedings|"
    # Bodies.
    r"aid|relief|rights|legal|health|action|advocates|campaign|movement|charit(?:y|ies)|humanitarian|mission|"
    r"nations|administration|parliament|senate|congress|assembly|army|navy|force|corps|cooperative|consortium|"
    r"consulting|consultants|holdings|industries|enterprises|ventures|capital|associates|exchange|observatory|"
    r"clinic|conference|summit|seminar|division|secretariat|delegation|communit(?:y|ies)|citizens|friends)\b",
    re.IGNORECASE,
)
"""A person can be called some of these. The line is refused all the same, since it would verify an author."""


@dataclass(frozen=True, slots=True)
class OwnCitation:
    """A page's own citation as it stands, and the people it names as the page's authors."""

    text: str
    names: tuple[str, ...]


def read_own_citation(
    lines: Sequence[PageLine], titles: Sequence[str], *, bodies: Iterable[str] = ()
) -> OwnCitation | None:
    """The citation a page of these own `lines` and `titles` gives itself; None when it gives none that can be
    trusted. `bodies` are the site's names and its address, which are nobody's."""
    stated = [pattern for title in titles for pattern in _patterns(title)]
    if not stated:
        return None
    for index, heading in enumerate(lines):
        if _HEADING.fullmatch(heading.text) is None:
            continue
        for line in lines[index + 1 : index + 1 + _LINES_READ]:
            found = next(filter(None, (pattern.search(line.text[:_LINE_CHARS]) for pattern in stated)), None)
            if found is not None:
                names = _people(line.text[: found.start("title")], [letters(body) for body in bodies])
                return OwnCitation(line.text, names) if names else None
    return None


def _patterns(title: str) -> list[re.Pattern[str]]:
    """What finds `title` in a citation as a whole title, with and without the site's name at its end."""
    patterns: list[re.Pattern[str]] = []
    for form in title_forms(title):
        words = re.findall(r"\w+", form)
        if not words:
            continue
        after = _AFTER if len(words) < _SHORT_TITLE_WORDS else _AFTER_A_LONG_ONE
        body = r"\W+".join(map(re.escape, words))
        patterns.append(re.compile(rf"{_BEFORE}(?P<title>{body}){after}", re.IGNORECASE))
    return patterns


def _people(stated: str, bodies: Sequence[str]) -> tuple[str, ...]:
    """The people `stated` names, all of it; nobody when a part of it is no person's name."""
    listed = _THE_YEAR.sub("", stated.rstrip(f" {_QUOTES}([")).strip(f" ,;:{_QUOTES}")
    if not listed or _NOT_ITS_AUTHORS.search(stated) is not None:
        return ()
    people: list[str] = []
    place = 0
    while place < len(listed):
        match = _A_NAME.match(listed, place)
        if match is None or len(people) == _MOST_NAMES:
            return ()
        name = _printed(match)
        if not reads_as_a_person(name) or _OFTEN_A_BODY.search(name) is not None:
            return ()
        if any(letters(name) in body for body in bodies):
            return ()
        people.append(name)
        place = match.end()
    return tuple(dict.fromkeys(people))


def _printed(match: re.Match[str]) -> str:
    """A name in natural order: "M.I. Quell" for "Quell, M.I."."""
    if match["surname"] is not None:
        return f"{match['initials'].strip()} {match['surname'].strip()}"
    name = match["full"].strip()
    return name if re.search(r"(?:\b\w|\b[JS]r)\.$", name) else name.rstrip(".")

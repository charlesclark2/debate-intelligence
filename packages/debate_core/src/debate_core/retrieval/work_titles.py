"""The titles of works a text names, where a role's word says nothing about the author (v1-e09-t103).

"Mara Quell is the author of The Silt Director" makes nobody a director. :func:`titles_with_a_role` finds the
titles that hold such a word, by what stands around them and never by a list of works:

* a phrase in quotation marks, its words in capitals;
* what is named after "author of", "wrote", "her latest book" and the like, and the next items of that list;
* a book with its subtitle, after what somebody showed or argued "in" it: "described the port in Silt
  Advisers: How Harbors Fail";
* what stands before a publisher and a year: "The Silt Director (Tide Press, 2019)".

A title ends where a post begins that names its institution: "the author of The Silt Director and Professor of
Law at Harbor University" still says who the author is.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from typing import Final

from debate_core.retrieval.person_names import ROLE
from debate_core.retrieval.printed_credentials import gives_a_post

__all__ = ["titles_with_a_role", "without_titles"]

_A_ROLE: Final = re.compile(rf"\b{ROLE}\b", re.IGNORECASE)
_SMALL: Final = r"(?:of|the|and|for|in|an?|to|on|at|with|from|or|by|&)"
_WORD: Final = r"[A-Z0-9À-ÖØ-Þ][\w’'-]*[?!]?"
_RUN: Final = rf"{_WORD}(?::?\s+(?:{_SMALL}\s+){{0,3}}{_WORD})*+"
"""Words as a title prints them: capitals, with small words between them, and a colon before its subtitle."""
_ALL_A_TITLE: Final = re.compile(rf"(?:(?:{_SMALL}|{_WORD})[\s,:.;–—-]*)++")
_QUOTED: Final = re.compile(r"“([^“”]{3,200})”|\"([^\"]{3,200})\"|(?<!\w)[‘']([^‘’'\"]{3,200})[’'](?!\w)")
_KIND: Final = r"(?:book|novel|memoir|biography|monograph|essay|article|report|film|dissertation)s?"
_BEFORE_IT: Final = (
    rf"(?:\s+(?:an?|the|his|her|their|its|many|several|two|three|four|five|new|recent|latest|first|second|"
    rf"forthcoming|acclaimed|award-winning|best-?selling|{_KIND}))"
)
_NAMES_IT: Final = r"(?:,?\s+(?:is|are|was|were|called|titled|entitled|named|includ(?:es?|ing)))"
_LEADS_TO_IT: Final = re.compile(
    rf"\b(?:(?:co-?)?(?:authors?|editors?)\s+of|(?:co-?)?(?:wrote|written|authored|edited|published)"
    rf"|{_KIND})\b{_BEFORE_IT}{{0,5}}{_NAMES_IT}{{0,2}}[,:]?\s+(?={_WORD})",
)
_IN_IT: Final = re.compile(
    rf"\b(?:report|describ|argu|writ|wrot|explain|show|discuss|document|examin|explor|analy[sz]|present|"
    rf"introduc|detail)\w*\s[^.;:]{{0,200}}?\bin\s+(?={_WORD})"
)
_THE_NEXT_ONE: Final = re.compile(rf"\s*(?:,\s*(?:and\s+)?|\s+and\s+)(?={_WORD})")
_PUBLISHED: Final = re.compile(
    rf"(?P<title>{_RUN})\s+\([^()]*\b(?:Press|Books|Publish\w+)\b[^()]*\b(?:19|20)\d\d\)"
)
_AND: Final = re.compile(r"\s+and\s+(?:the\s+)?")
_TITLE_READ: Final = re.compile(_RUN)
_READ: Final = 3000
"""No text about one author is longer."""


def titles_with_a_role(text: str) -> tuple[str, ...]:
    """Each title `text` names that holds a role's word, as it prints it."""
    lines = [line for line in text[:_READ].splitlines() if _A_ROLE.search(line) is not None]
    titles = (title for line in lines for title in _titles(line))
    return tuple(dict.fromkeys(title for title in titles if _A_ROLE.search(title) is not None))


def without_titles(text: str) -> str:
    """`text` without the titles in it that hold a role's word."""
    for title in titles_with_a_role(text):
        text = text.replace(title, " ")
    return text


def _titles(text: str) -> Iterator[str]:
    for quoted in _QUOTED.finditer(text):
        words = next(filter(None, quoted.groups()))
        if _ALL_A_TITLE.fullmatch(words) is not None:
            yield words
    for published in _PUBLISHED.finditer(text):
        yield published["title"]
    for lead in _LEADS_TO_IT.finditer(text):
        at = lead.end()
        while (title := _title_at(text, at)) is not None:
            yield title
            following = _THE_NEXT_ONE.match(text, at + len(title))
            if following is None or gives_a_post(re.split(r"[.;]", text[following.end() :])[0]):
                break
            at = following.end()
    for lead in _IN_IT.finditer(text):
        title = _title_at(text, lead.end())
        if title is not None and ":" in title:
            yield title


def _title_at(text: str, start: int) -> str | None:
    """The title that begins at `start`, up to a post that follows it."""
    run = _TITLE_READ.match(text, start)
    if run is None:
        return None
    rest = re.split(r"[.;]", text[run.start() :])[0]
    for joined in _AND.finditer(run[0]):
        if gives_a_post(rest[joined.end() :]):
            return run[0][: joined.start()]
    return run[0]

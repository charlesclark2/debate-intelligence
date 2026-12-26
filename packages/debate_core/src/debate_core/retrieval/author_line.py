"""The line under an article's title that names its authors (v1-e09-t59).

A page's metadata may name whoever runs the site: a journal's editor, an account, the site itself. The line a
reader sees under the title ("By Mara Quell", or "Authors:" with the names on the next line) names who wrote
the article. :func:`read_author_line` reads that line, and :mod:`debate_core.application.credited_authors`
lets it win over metadata that shares nobody with it. So a line is read only where nothing else can be meant
(the PM's ruling of 2026-12-26):

* **With the article's own title, before its text.** It is looked for in the page's own column, outside
  menus, sidebars and boxes about other articles, from the title to the first paragraph of text or the next
  article's title. An element classed "author" anywhere else is not read.
* **Every name on it is a person's full name.** One that is not ("Staff", a date, a link's text, the site)
  makes the whole line unreadable, and so does a body whose name looks like a person's ("Associated Press",
  "Human Rights Watch": :func:`names_a_body`). A role or an institution after the names is no name ("By Mara
  Quell, Staff Writer"), and ends them.
* **Only the first such line counts.** A later "By ..." may be whoever introduces the article.

:func:`labelled_editors` reads whom the page itself calls its editor: "Edited by ...", "Editor: ...". A bio
that says somebody edits something is not such a label.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from typing import Final

from debate_core.retrieval.author_names import is_link_text, is_one_full_name, natural_order
from debate_core.retrieval.author_notes import name_words, same_person, states_an_office, the_title_line
from debate_core.retrieval.citation_harvest import PageLine

__all__ = [
    "AuthorLine",
    "labelled_editors",
    "looks_like_a_persons_name",
    "names_a_body",
    "read_author_line",
    "reads_as_a_person",
    "shares_a_person",
]

_LINES_READ: Final = 14
"""How far under the title the line is looked for."""
_TEXT_CHARS: Final = 300
_STANDFIRST_CHARS: Final = 150
"""The article's text begins at a line longer than the first, or at the second longer than the other: one
such line may be the standfirst, or a picture's caption, that a page sets between a title and its byline."""
_NAMES_READ: Final = 50
_BY: Final = re.compile(
    r"\W*(?:(?:words|story|written|report|reporting|text|analysis|opinion)\s+)?by\b\s*[:—–-]?\s*(?P<rest>.*)",
    re.IGNORECASE,
)
_AUTHORS: Final = re.compile(r"\W*author(?P<many>s|\(s\))?\s*:\s*(?P<rest>.*)", re.IGNORECASE)
_EDITED: Final = re.compile(
    r"\W*(?:edited\s+by\b\s*:?|(?:[a-z]+\s+)?editors?(?:[\s-]in[\s-]chief)?\s*:)\s*(?P<rest>.*)",
    re.IGNORECASE,
)
_AFTER_THE_NAMES: Final = re.compile(r"\s*[|·•/]\s*|\s+[-–—]\s+")
"""What sets the names off from the rest of their line: "By Mara Quell | September 14, 2026"."""
_BETWEEN_NAMES: Final = re.compile(r"\s*(?:,\s*and\b|,|\band\b|&)\s*", re.IGNORECASE)
_GOES_ON: Final = re.compile(r"(?:,|\band|&)\s*$", re.IGNORECASE)
_GOES_ON_WITH: Final = re.compile(r"(?:,|&|and\b)", re.IGNORECASE)
_LETTERS_AFTER_A_NAME: Final = re.compile(
    r"(?:jr|sr|ii|iii|iv|ph\.?d|m\.?d|j\.?d|esq|m\.?a|m\.?s|m\.?sc|m\.?p\.?h|r\.?n)\.?", re.IGNORECASE
)
_PARTICLES: Final = frozenset(
    ("de", "da", "di", "del", "der", "den", "van", "von", "bin", "ibn", "al", "el", "la", "le", "dos", "du")
    + ("ter", "ten", "zu", "af", "y", "e", "della", "das", "do")
)
_NOBODY: Final = frozenset(
    ("staff", "team", "desk", "board", "bureau", "newsroom", "news", "wire", "editorial", "editors", "admin")
    + ("administrator", "guest", "contributors", "collective", "group", "network", "agency", "times")
    + ("journal", "magazine", "review", "media", "office", "committee", "commission", "coalition", "alliance")
    + ("league", "initiative", "embassy", "company", "corporation", "inc", "llc", "ltd", "reuters", "online")
    + ("webmaster", "anonymous", "minutes", "comments", "updated", "published", "posted", "reading")
    + ("january", "february", "march", "september", "october", "november", "december", "monday", "tuesday")
    + ("wednesday", "thursday", "friday", "saturday", "sunday")
)
"""Words no person's name holds, and the names on a page that are not people hold."""
_A_BODY: Final = re.compile(
    r"\b(?:agence france[- ]presse|al (?:jazeera|arabiya|monitor|hurra)|deutsche welle|agencia efe|dow jones|"
    r"radio free|human rights|doctors without|m[eé]decins sans|red (?:cross|crescent)|world vision|"
    r"washington post|freedom house|consumer reports|business insider|defense one|global voices|pew research|"
    r"press|watch|international|union|bank|borders|demand|content|federation|organi[sz]ation|government|"
    r"club|fund)\b",
    re.IGNORECASE,
)
"""News agencies and bodies whose names are shaped like a person's (the PM's review of 2026-12-26). A whole
name wherever one of its words is also a surname, as in "Jared Cross" and "Tobin Jones"; no word alone here is
a first name or surname of an author of the 43 cards or of the dev sources."""
_MONTHS_LAST: Final = frozenset(("april", "may", "june", "july", "august"))
"""Months that are also first names: a date only at the end of what is read as a name."""
_NO_FIRST_NAME: Final = frozenset(
    ("the", "new", "los", "las", "united", "north", "south", "east", "west")
    + ("view", "read", "see", "show", "more", "print", "email", "follow", "subscribe", "download", "save")
    + ("copy", "click", "listen", "watch", "sign", "share", "add", "all")
)
"""The first words of places and of links."""


@dataclass(frozen=True, slots=True)
class AuthorLine:
    """A page's author line as it stands, and the people it names; nobody when it cannot be trusted."""

    text: str
    names: tuple[str, ...]


def read_author_line(
    lines: Sequence[PageLine], title: str | None, *, bodies: Iterable[str] = ()
) -> AuthorLine | None:
    """The first author line under `title` in a page's own `lines`; None when there is none. `bodies` are
    the site's and any organization's names, which are nobody's."""
    start = the_title_line([line.text for line in lines], title)
    if start is None:
        return None
    not_people = {_without_the(body) for body in bodies}
    under = lines[start + 1 : start + 1 + _LINES_READ]
    long_lines = 0
    for index, line in enumerate(under):
        long_lines += len(line.text) > _STANDFIRST_CHARS
        if line.leads_elsewhere or len(line.text) > _TEXT_CHARS or long_lines > 1:
            return None
        rest = [other.text for other in under[index + 1 :]]
        if (byline := _BY.fullmatch(line.text)) is not None:
            return _line(byline, _listed(byline["rest"], rest, many=False), not_people)
        if (label := _AUTHORS.fullmatch(line.text)) is not None:
            many = label["many"] is not None
            return _line(label, _listed(label["rest"], rest, many=many), not_people)
    return None


def _line(opening: re.Match[str], listed: str, not_people: set[str]) -> AuthorLine:
    names = _people_on(listed)
    if any(_without_the(name) in not_people for name in names):
        names = ()
    return AuthorLine(f"{opening.string[: opening.start('rest')].strip()} {listed}".strip(), names)


def _listed(stated: str, below: Sequence[str], *, many: bool) -> str:
    """What follows the label on its own line (`stated`), or on the lines `below` it: one, or as many as it
    says there are ("Authors:"), or as the names go on ("Mara Quell and")."""
    listed = [stated] if stated.strip() else []
    waiting = list(below)
    while waiting and (
        not listed
        or _GOES_ON.search(listed[-1]) is not None
        or _GOES_ON_WITH.match(waiting[0]) is not None
        or (many and not stated.strip() and bool(_people_on(waiting[0])))
    ):
        listed.append(waiting.pop(0))
    return re.sub(r"(?:\s*,)+\s*", ", ", ", ".join(listed)).strip()


def _people_on(listed: str) -> tuple[str, ...]:
    """The people a list names; nobody when one of its names is no person's, or when a name stands after a
    role, where it may be a place. Letters after a name are no name: "Mara Quell, PhD, and Tobin Asher"."""
    names = _AFTER_THE_NAMES.split(listed, maxsplit=1)[0].strip()
    items = (
        [natural_order(name.strip()) for name in names.split(";")]
        if ";" in names
        else _BETWEEN_NAMES.split(names)
    )
    people: list[str] = []
    described = False
    for item in filter(None, items):
        if people and _LETTERS_AFTER_A_NAME.fullmatch(item):
            continue
        if reads_as_a_person(item):
            if described:
                return ()
            people.append(item)
        elif people and (described or states_an_office(item)):
            described = True
        else:
            return ()
    return tuple(dict.fromkeys(people))[:_NAMES_READ]


def _holds_nobody(text: str) -> bool:
    return any(word.strip(".,'’()").casefold() in _NOBODY for word in text.split())


def _without_the(body: str) -> str:
    return body.casefold().removeprefix("the ")


def names_a_body(text: str) -> bool:
    """Whether `text` holds the name, or a telling word, of a body whose name looks like a person's."""
    return _A_BODY.search(text) is not None


def reads_as_a_person(name: str) -> bool:
    """Whether `name` reads as one person's full name, and not as a body, a desk, a date, a role or a link."""
    return looks_like_a_persons_name(name) and not names_a_body(name)


def looks_like_a_persons_name(name: str) -> bool:
    """:func:`reads_as_a_person`, but true too of a body whose name is shaped like a person's."""
    words = name.split()
    bare = [word.strip(".,'’()").casefold() for word in words]
    if not is_one_full_name(name) or len(words) > 6 or len(name_words(name)) < 2:
        return False
    if any(
        not word[0].isupper() and lower not in _PARTICLES for word, lower in zip(words, bare, strict=True)
    ):
        return False
    ends_in_letters = words[-1].isupper() and len(bare[-1]) <= 3 and not name.isupper()
    return not (
        ends_in_letters
        or any(character.isdigit() or character in ":!?" for character in name)
        or _holds_nobody(name)
        or bare[-1] in _MONTHS_LAST
        or bare[0] in _NO_FIRST_NAME
        or any(is_link_text(" ".join(words[start:])) for start in range(1, len(words)))
        or states_an_office(name)
    )


def shares_a_person(first: str, second: str) -> bool:
    """Whether two names may be one person's: the same person as written, or only the same surname, since a
    nickname or an initial is no other person."""
    if same_person(first, second):
        return True
    mine, theirs = (set(_surname(name)) for name in (first, second))
    return bool(mine & theirs)


def _surname(name: str) -> list[str]:
    words = name_words(name)
    return re.split(r"[-‐‑]", words[-1].casefold()) if words else []


def labelled_editors(lines: Sequence[PageLine]) -> tuple[str, ...]:
    """The people the page itself labels its editor, wherever in its own column."""
    named: list[str] = []
    for index, line in enumerate(lines):
        if (label := _EDITED.fullmatch(line.text)) is not None and len(line.text) < _TEXT_CHARS:
            named += _people_on(
                _listed(label["rest"], [below.text for below in lines[index + 1 : index + 3]], many=False)
            )
    return tuple(dict.fromkeys(named))[:_NAMES_READ]

"""Whether a text reads as one person's name (v1-e09-t42, v1-e09-t59; its own module since v1-e09-t71).

:func:`reads_as_a_person` refuses a body, a desk, a date, a role, a place and a link's text. The words it goes
by are lists, so a name it does not know the shape of is refused and never guessed at.
"""

from __future__ import annotations

import re
from typing import Final

from debate_core.retrieval.author_names import is_link_text, is_one_full_name, natural_order

__all__ = [
    "CREDENTIAL",
    "ROLE",
    "TITLES",
    "looks_like_a_persons_name",
    "name_words",
    "names_a_body",
    "reads_as_a_person",
    "states_an_office",
]

TITLES: Final = frozenset(
    ("dr", "prof", "professor", "mr", "mrs", "ms", "mx", "sir", "hon", "honorable", "the", "ambassador")
    + ("amb", "senator", "sen", "rep", "representative", "governor", "gov", "judge", "justice", "gen")
    + (
        "general",
        "col",
        "colonel",
        "lt",
        "lieutenant",
        "maj",
        "major",
        "capt",
        "captain",
        "sgt",
        "adm",
        "rev",
    )
)
_SUFFIXES: Final = frozenset(("jr", "sr", "ii", "iii", "iv", "phd", "md", "jd", "esq"))
ROLE: Final = (
    r"(?:professor|lecturer|fellow|researcher|scholar|scientist|economist|analyst|editor|writer|reporter|"
    r"journalist|correspondent|columnist|contributor|director|president|chair|chairman|chairwoman|"
    r"chairperson|chief|officer|counsel|attorney|lawyer|advis[eo]r|associate|student|candidate|intern|"
    r"(?:co-?)?founder|manager|head|lead|leader|dean|engineer|physician|ambassador|secretary|producer|"
    r"historian|consultant|strategist|specialist|expert|member|coordinator|teacher|instructor|librarian|"
    r"investigator|executive|partner|minister|judge|veteran|publisher|philosopher|physicist|"
    r"statistician|activist|organizer|geographer|surgeon|nurse|diplomat|planner|blogger|novelist|"
    r"commissioner|mayor|trustee|spokes(?:man|woman|person)|[a-z]+ologist)s?"
)
_INSTITUTION: Final = (
    r"(?:university|université|universität|college|institute|institution|cent(?:er|re)|school|foundation|"
    r"department|laboratory|lab|council|academy|association|society|ministry|project|program(?:me)?)"
)
CREDENTIAL: Final = re.compile(rf"\b(?:{ROLE}|{_INSTITUTION})\b", re.IGNORECASE)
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


def name_words(name: str) -> list[str]:
    """The words of a person's name in natural order, without titles, suffixes and points, and without the
    outlet some sites write into the name ("Mara Quell, Harbor News")."""
    before, _, after = name.partition(",")
    outlet = len(before.split()) > 1 and len(after.split()) > 1
    stated = before if outlet else natural_order(name)
    if " " not in stated.strip():
        stated = stated.replace("-", " ")
    words = [word.strip(".,()") for word in stated.replace("’", "'").split()]
    return [word for word in words if word and word.lower().replace(".", "") not in TITLES | _SUFFIXES]


def states_an_office(text: str) -> bool:
    """Whether `text` holds a role's word or an institution's: "Staff Writer", "Harbor Institute"."""
    return CREDENTIAL.search(text) is not None


def _holds_nobody(text: str) -> bool:
    return any(word.strip(".,'’()").casefold() in _NOBODY for word in text.split())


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

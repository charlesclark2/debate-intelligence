"""Whether a text reads as one person's name (v1-e09-t42, v1-e09-t59; its own module since v1-e09-t71).

:func:`reads_as_a_person` refuses a body, a desk, a date, a role, a place and a link's text. The words it goes
by are lists, so a name it does not know the shape of is refused and never guessed at.

**A body whose name looks like a person's passes unless it is listed** (:func:`names_a_body`): "Goldman
Sachs", "Johns Hopkins" and "Xinhua" are. A firm, university or agency nobody thought of is read as a person,
and since `v1-e09-t72` a page's author line may verify it. Add such a name whole when one turns up. A name
that is as likely a real person's, such as "Edward Jones" or "George Mason", is left out on purpose.
"""

from __future__ import annotations

import re
from typing import Final

from debate_core.retrieval.author_names import is_link_text, is_one_full_name, natural_order
from debate_core.retrieval.page_title import folded

__all__ = [
    "CREDENTIAL",
    "ROLE",
    "TITLES",
    "looks_like_a_persons_name",
    "name_words",
    "names_a_body",
    "names_a_desk",
    "names_an_institution",
    "names_nobody",
    "people_in_one_string",
    "reads_as_a_person",
    "reads_as_a_writer",
    "same_person",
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
_AN_INSTITUTION: Final = re.compile(rf"\b{_INSTITUTION}\b", re.IGNORECASE)
CREDENTIAL: Final = re.compile(rf"\b(?:{ROLE}|{_INSTITUTION})\b", re.IGNORECASE)
_PARTICLES: Final = frozenset(
    ("de", "da", "di", "del", "der", "den", "van", "von", "bin", "ibn", "al", "el", "la", "le", "dos", "du")
    + ("ter", "ten", "zu", "af", "y", "e", "della", "das", "do")
)
_A_DESK: Final = (
    "staff",
    "team",
    "desk",
    "board",
    "bureau",
    "newsroom",
    "news",
    "wire",
    "editorial",
    "editors",
)
_NOBODY: Final = frozenset(
    (*_A_DESK, "admin")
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
    r"club|fund|"
    # Banks, advisers, law firms and makers of things.
    r"goldman sachs|morgan stanley|merrill lynch|lehman brothers|bear stearns|j\.? ?p\.? morgan|wells fargo|"
    r"charles schwab|standard chartered|credit suisse|standard (?:(?:&|and) )?poor['’]?s|booz allen|"
    r"ernst (?:(?:&|and) )?young|arthur andersen|price waterhouse|oliver wyman|roland berger|baker mckenzie|"
    r"baker botts|jones day|latham (?:(?:&|and) )?watkins|skadden arps|sullivan (?:(?:&|and) )?cromwell|"
    r"covington (?:(?:&|and) )?burling|davis polk|kirkland (?:(?:&|and) )?ellis|ropes (?:(?:&|and) )?gray|"
    r"sidley austin|morrison (?:(?:&|and) )?foerster|gibson dunn|cleary gottlieb|clifford chance|"
    r"norton rose|hogan lovells|arnold (?:(?:&|and) )?porter|lockheed martin|northrop grumman|eli lilly|"
    r"johnson (?:&|and) johnson|procter (?:(?:&|and) )?gamble|hewlett packard|rolls[- ]royce|thomson reuters|"
    # Universities and institutes.
    r"johns hopkins|carnegie (?:mellon|endowment|europe|china)|william (?:(?:&|and) )mary|wake forest|"
    r"chatham house|sciences po|(?:georgia|texas|virginia) tech|(?:ohio|penn|michigan) state|"
    # News agencies, and services that carry others' stories.
    r"xinhua|anadolu|kyodo|yonhap|interfax|novosti|news{1,2}ource|getty images|"
    r"lake (?:superior|michigan|huron|erie|ontario))\b",
    re.IGNORECASE,
)
"""News agencies and bodies whose names are shaped like a person's (the PM's reviews of 2026-12-26 and
2026-12-28). A whole name wherever one of its words is also a surname, as in "Jared Cross" and "Tobin Jones";
no word alone here is a first name or surname of an author of the 43 cards or of the dev sources."""
_A_BEAT: Final = re.compile(
    r"\b(?:middle east|white house|supreme court|foreign affairs|foreign policy|national security|"
    r"real estate|higher education|public health|public policy|wall street|"
    r"capitol hill|latin america|southeast asia|climate change|criminal justice|"
    r"(?:global|world|home|legal|public|military|consumer) affairs)\b",
    re.IGNORECASE,
)
"""What a reporter covers, which stands before a role as a name does: "Middle East Correspondent"
(`v1-e09-t92`). Add another whole when one turns up."""
_A_SURNAME_TOO: Final = frozenset(("dean", "judge"))
"""Roles that are surnames as well."""
_BEFORE_SUCH_A_ROLE: Final = frozenset(
    ("district", "circuit", "federal", "county", "state", "family", "trial", "supreme", "magistrate", "court")
    + ("administrative", "immigration", "appellate", "appeals", "presiding", "municipal", "senior", "vice")
    + (
        "deputy",
        "assistant",
        "acting",
        "interim",
        "former",
        "retired",
        "academic",
        "law",
        "medical",
        "faculty",
    )
)
_MONTHS_LAST: Final = frozenset(("april", "may", "june", "july", "august"))
"""Months that are also first names: a date only at the end of what is read as a name."""
_NO_FIRST_NAME: Final = frozenset(
    ("the", "another", "new", "los", "las", "united", "north", "south", "east", "west")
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


def names_an_institution(text: str) -> bool:
    """Whether `text` holds an institution's word, and reads as no person: "Harbor Institute"."""
    return _AN_INSTITUTION.search(text) is not None and not reads_as_a_person(text)


def _holds_nobody(text: str) -> bool:
    return any(word.strip(".,'’()").casefold() in _NOBODY for word in text.split())


def names_a_desk(text: str) -> bool:
    """Whether `text` ends as a desk's name does: "Port Marsh Newsroom"."""
    return text.rpartition(" ")[2].casefold() in _A_DESK


def names_a_body(text: str) -> bool:
    """Whether `text` holds the name, or a telling word, of a body whose name looks like a person's."""
    return _A_BODY.search(text) is not None


def names_nobody(text: str) -> bool:
    """Whether `text` is a desk's, a role's or a body's name, and reads as no person: "Harbor News Desk"."""
    return (_holds_nobody(text) or states_an_office(text) or names_a_body(text)) and not reads_as_a_person(
        text
    )


def reads_as_a_person(name: str) -> bool:
    """Whether `name` reads as one person's full name, and not as a body, a desk, a date, a role or a link."""
    return looks_like_a_persons_name(name) and not names_a_body(name) and _A_BEAT.search(name) is None


def reads_as_a_writer(name: str) -> bool:
    """:func:`reads_as_a_person`, and also of a surname that is a role: "Mara Dean", "Mara Judge". For a name
    that a byline gives, and for no other: "District Judge" and "Harbor Dean" are shaped alike."""
    *first, last = name.split() or [""]
    if last.strip(".,").casefold() not in _A_SURNAME_TOO:
        return reads_as_a_person(name)
    offices = {word.strip(".,").casefold() for word in first} & _BEFORE_SUCH_A_ROLE
    return not offices and last[0].isupper() and reads_as_a_person(" ".join((*first, "Surname")))


_JOINED: Final = re.compile(r"\s+(?:and|&)\s+", re.IGNORECASE)
_JOINED_OR_LISTED: Final = re.compile(r"\s*,\s*(?:and\s+)?|\s+(?:and|&)\s+", re.IGNORECASE)


def people_in_one_string(name: str, *, at_commas: bool = False) -> tuple[str, ...]:
    """The people a source wrote as one name, "Mara Quell and Tobin Asher"; `name` alone when a part of it
    reads as no person's full name ("Silt and Tides"). A comma sets off an outlet as often as a second person
    ("Mara Quell, Harbor Point"), so it parts names only where `at_commas` says so."""
    people = tuple(filter(None, (_JOINED_OR_LISTED if at_commas else _JOINED).split(name.strip())))
    return people if len(people) > 1 and all(map(reads_as_a_person, people)) else (name,)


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
        or any(character.isdigit() or character in ":!?/" for character in name)
        or _holds_nobody(name)
        or bare[-1] in _MONTHS_LAST
        or bare[0] in _NO_FIRST_NAME
        or any(is_link_text(" ".join(words[start:])) for start in range(1, len(words)))
        or states_an_office(name)
    )


def same_person(first: str, second: str) -> bool:
    """Whether two names read as one person: the same surname, and first names that agree or one name
    wholly within the other ("Mara Quell" and "Mara Quell, Harbor News")."""
    mine, theirs = ([folded(word) for word in name_words(name)] for name in (first, second))
    if not mine or not theirs:
        return False
    if len(mine) == 1 or len(theirs) == 1:
        return mine == theirs
    if set(mine) <= set(theirs) or set(theirs) <= set(mine):
        return True
    a, b = mine[0], theirs[0]
    return mine[-1] == theirs[-1] and (a == b or (min(len(a), len(b)) == 1 and a[0] == b[0]))

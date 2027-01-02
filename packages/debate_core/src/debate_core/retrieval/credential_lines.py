"""Whether a line of a web page is a credential and nothing more (v1-e09-t103).

A PDF's line under a name is known by where it stands. On a web page the line after a name may as well be the
next headline or a picture's label, and both hold the words of a credential: "Tide College President Dana
Pike Resigns", "Photo: Harbor University".

So a line is read only when **every word of it has a place** in a post or in an institution's name. No list
of verbs is needed: a word without a place refuses the whole line, whatever it says.

* A **post** or an **institution** must be there: "fellow", "college".
* A word the rule doesn't know may be a name, and a name stands **first**: "Harbor University", "Port
  Industry Reporter", "University of Harbor". A second one refuses the line, and so does one right after a
  post or an institution: "Harbor University Cuts Budget", "President Dana Pike".
* The other words are known ones: fields, ranks, kinds of bodies, and places of two words.
* What goes on after an institution without an "of" has to end as another or as a post does: "Harbor
  University Law School", and not "Harbor University Law Plan".
* A **label** before a colon is allowed only when it says the line is about the author: "Affiliation:".

A true credential with two unknown names in one place ("Quell Asher Institute") is refused too. That is the
price: none is better than somebody else's.
"""

from __future__ import annotations

import re
from enum import Enum, auto
from typing import Final

from debate_core.retrieval.person_names import ROLE, names_a_beat, names_a_body, reads_as_a_writer
from debate_core.retrieval.printed_credentials import credential_in

__all__ = ["credential_alone"]


class _Kind(Enum):
    """What a word of a line can be."""

    POST = auto()
    RANK = auto()
    """A post's word that also stands before another: "Chief", "Associate", "Student"."""
    INSTITUTION = auto()
    DEGREE = auto()
    FIELD = auto()
    OTHER = auto()
    """A word of a post or of a body's name that is no field: "senior", "office"."""
    NAME = auto()
    """Any other word, or a place of several."""
    LINK = auto()
    """An "of", an "at" or an "and", and where a line begins."""


_OF_THE_AUTHOR: Final = re.compile(
    r"\s*(?:author['’]?s?\s+)?(?:(?:current|primary|academic|professional|job)\s+)?"
    r"(?:affiliations?|institutions?|employer|position|title|job|role|occupation|profession|department)"
    r"\s*:\s*",
    re.IGNORECASE,
)
_A_POST: Final = re.compile(rf"(?:co-?)?{ROLE}|emerit(?:us|a)|provost|ceo|reader", re.IGNORECASE)
_A_RANK: Final = frozenset(("associate", "chief", "executive", "head", "lead", "student"))
_AN_INSTITUTION: Final = re.compile(
    r"universit(?:y|é|ät)|college|institut(?:e|ion)|cent(?:er|re)|school|foundation|department|laboratory|lab"
    r"|council|academy|association|society|ministry|project|program(?:me)?"
)
_A_DEGREE: Final = re.compile(
    r"[bm](?:a|s|sc|phil|ed|eng|arch|fa|ba|pa|ph|st)|[as][bm]|jd|sjd|md|edd|dma|dphil|psyd|phd|ll[bmd]|mald"
)
_A_FIELD: Final = re.compile(
    r"accounting|administration|administrative|adolescent|advanced|affairs|aging|agricultural|"
    r"agriculture|ai|air|ancient|applied|architecture|area|arms|art|arts|biological|biomedical|"
    r"breaking|budget|business|care|chemical|chemistry|child|children|city|civil|climate|clinical|"
    r"cognitive|commerce|commercial|communication|communications|community|comparative|computational|"
    r"computer|computing|congressional|conservation|constitutional|consumer|control|cooperation|"
    r"counseling|creative|crime|criminal|critical|cultural|culture|curriculum|customs|cyber|data|"
    r"defence|defense|democracy|democratic|design|development|developmental|digital|diplomacy|"
    r"diplomatic|disability|disease|domestic|earth|economic|economy|education|educational|elections|"
    r"electoral|electrical|elementary|energy|engineering|english|environment|environmental|equality|"
    r"equity|ethics|ethnic|evidence|experimental|families|features|federal|film|finance|financial|"
    r"fine|fiscal|food|foreign|forest|forestry|freedom|future|gender|genetics|global|governance|"
    r"government|health|higher|historical|history|home|homeland|housing|human|humanities|humanity|"
    r"immigration|indigenous|industrial|industry|inequality|infectious|influence|information|"
    r"infrastructure|innovation|inquiry|integrated|intellectual|intelligence|interdisciplinary|"
    r"interior|international|internet|investigation|investigations|investigative|islamic|journalism|"
    r"judicial|justice|juvenile|kinesiology|labor|labour|language|languages|law|leadership|learning|"
    r"legal|legislative|liberal|liberty|life|literature|local|logistics|management|marine|maritime|"
    r"market|marketing|mathematical|mathematics|mechanical|medical|medicine|mental|metropolitan|"
    r"migration|military|modern|molecular|monetary|movement|music|national|natural|naval|"
    r"neuroscience|nuclear|nursing|nutrition|ocean|oceans|operations|opportunity|organizational|"
    r"outreach|peace|performing|personnel|pharmacy|philosophy|physical|planning|police|policy|"
    r"political|politics|population|poverty|practice|preparedness|press|prevention|priorities|"
    r"progress|property|prosperity|protection|psychiatry|psychological|public|race|racial|regional|"
    r"regulation|regulatory|relations|religion|religious|renewable|research|resilience|resource|"
    r"resources|rights|risk|rural|safety|science|sciences|scientific|secondary|security|social|"
    r"software|space|special|sport|sports|stability|statistical|statistics|strategic|strategy|"
    r"studies|supply|surgery|sustainability|sustainable|systems|tax|technical|technological|"
    r"technologies|technology|territorial|theater|theatre|theology|theoretical|threats|trade|"
    r"transportation|treasury|urban|veterans|veterinary|violence|visual|warfare|water|welfare|white|"
    r"wildlife|women|work|workforce|world|youth"
)
"""What a post or a department is about. A word that is also what a headline says somebody does, such as
"names", "plans", "fires", "reports" and "cuts", is left out on purpose."""
_AN_AREA: Final = re.compile(
    r"africa|african|america|american|americas|arctic|asia|asian|canadian|china|chinese|eastern|"
    r"eurasia|eurasian|europe|european|france|french|german|germany|india|indian|iran|israel|japan|"
    r"japanese|korea|korean|latin|pacific|russia|russian|spanish|transatlantic|u[.]s|uk|ukraine|"
    r"ukrainian|us|usa|western"
)
_ANOTHER_WORD: Final = re.compile(
    r"academic|acting|adjunct|affiliate|affiliated|agency|alliance|assistant|bachelor|board|branch|"
    r"bureau|campus|church|clinical|coalition|commission|committee|company|congress|contributing|"
    r"corporation|court|deputy|desk|distinguished|division|doctor|doctoral|embassy|emerging|endowed|"
    r"endowment|enterprise|faculty|family|force|former|founding|freelance|full-time|fund|general|"
    r"graduate|group|hospital|inc|independent|initiative|interim|joint|journal|junior|library|llc|"
    r"llp|magazine|managing|master|media|museum|network|news|night|non|nonresident|office|parliament|"
    r"part-time|post|postdoctoral|pre|predoctoral|press|principal|professional|regents|resident|"
    r"retired|review|section|senate|senior|service|special|staff|state|system|task|teaching|team|"
    r"times|trust|undergraduate|unit|vice|visiting|weekend|weekly|young"
)
_A_FIELDS_ENDING: Final = re.compile(r"[a-z]{2,}(?:ology|onomy|graphy|ics|istry|eering)")
_OPENS_A_PLACE: Final = re.compile(
    r"north|south|east|west|northern|southern|eastern|western|central|new|san|santa|são|saint|st|fort|port"
    r"|los|las|el|la|le|mount|lake|cape|upper|lower|great"
)
_WELL_KNOWN: Final = re.compile(
    r"george (?:mason|washington)|brigham young|sam houston|case western|wake forest|notre dame|"
    r"harvard kennedy|johns hopkins|carnegie mellon|james madison|booz allen"
)
"""Places whose names would read as two unknown words."""
_NOT_FIRST: Final = re.compile(
    r"a|about|all|an|another|apply|at|by|courtesy|credit|donate|for|from|graphic|illustration|image|"
    r"in|inside|join|meet|more|my|next|our|photo|photograph|picture|publisher|see|source|sponsor|"
    r"support|the|these|this|top|two|via|video|view|visit|what|when|where|why|your"
)
"""Words that point at the page, a picture or the reader, and open no name."""
_NO_PLACE: Final = re.compile(
    r"bay|conflict|court|crisis|debt|fault|home|impasse|issue|last|loggerheads|odds|office|peace|"
    r"progress|rest|risk|sea|stake|standstill|transition|war|work"
)
"""What follows an "at" or an "in" and is no place and no field: "Tide College at Risk"."""
_NO_PURPOSE: Final = frozenset(("free", "good", "hire", "now", "rent", "sale"))
_A_TIME: Final = frozenset(("century", "day", "decade", "moment", "month", "season", "week", "year"))
"""What a prize is for: "Professor of the Year"."""
_OF: Final = frozenset(("de", "der", "des", "du", "für", "of"))
_AND: Final = frozenset(("and", "&", "und"))
_LINKS: Final = _OF | _AND | {"for", "at", "in", "on", "to"}
_GOES_ON_WITH_OF: Final = frozenset(
    ["bachelor", "branch", "bureau", "division", "doctor", "faculty", "master", "office"]
)
_A_BREAK: Final = re.compile(r"\s*[,;|/]\s*|\s+-\s+|\s*[–—]\s*")
_AN_ACRONYM: Final = re.compile(r"\s*\((?!(?:AP|AFP|UPI)\))[A-Z]{2,8}\)")
_NO_LINE_OF_A_CREDENTIAL: Final = re.compile(r"[?!:“”\"]")
_IN_AN_ADDRESS: Final = re.compile(r"[A-Z]{2,3}|U\.S\.(?:A\.)?|(?:[A-Z][\w.]*\s+){0,2}\d{4,}[\d-]*|\S*@\S*")
"""A state or a country in capitals, a year or a place's number, and an e-mail address."""
_A_NAMED_CHAIR: Final = re.compile(rf"(.*\S) (?:and|&) [A-Z][\w’'-]+ [A-Z]\. [A-Z][\w’'-]+ (?i:{ROLE})")
"""A second post, named after somebody: "Research Fellow and Dana W. Pike Fellow". The initial tells it from
another person's own post."""


def credential_alone(line: str, *, of_one: bool = True, after_a_name: bool = False) -> str:
    """The credential `line` is; "" when it is none, or may be a headline or about something else.
    `after_a_name`: it goes on right after a name, so its first word may be the rest of that name, and an
    institution may be one that is named after the person: only a post is read there."""
    if (label := _OF_THE_AUTHOR.match(line)) is not None:
        line = line[label.end() :]
    line = " ".join(line.split())
    if _NO_LINE_OF_A_CREDENTIAL.search(line) is not None:
        return ""
    said = credential_in(line, of_one=of_one)
    if not said or not _is_only_an_address(line.partition(said)[2], after=said):
        return ""
    first, *more = (piece for piece in _A_BREAK.split(_AN_ACRONYM.sub("", said)) if piece.strip())
    if after_a_name and not (_holds_a_post(first) and _kind(_words(first)[0]) is not _Kind.NAME):
        return ""
    return said if _has_a_place_for_each_word(first) and all(map(_may_follow, more)) else ""


def _holds_a_post(piece: str) -> bool:
    return any(_kind(word) in (_Kind.POST, _Kind.RANK) for word in _words(piece))


def _is_only_an_address(rest: str, *, after: str) -> bool:
    """Whether the `rest` of a line, which reading the credential `after` left out, is where the institution
    is: "Harbor University, Port Marsh, CA 92521". An age or somebody's name is a headline's."""
    pieces = [piece for piece in _A_BREAK.split(rest) if piece.strip(" .")]
    if not pieces:
        return True
    place, *others = (piece.strip(" .()") if "@" in piece else piece.strip() for piece in pieces)
    if not reads_as_a_writer(place):
        return _IN_AN_ADDRESS.fullmatch(place) is not None
    if _holds_a_post(_A_BREAK.split(after)[-1]):
        return False
    return len(_words(place)) == 1 or any(map(_IN_AN_ADDRESS.fullmatch, others[:1]))


def _may_follow(piece: str) -> bool:
    """Whether `piece` may stand after a comma: a body, a part of one, a field or a place. One unknown word
    that says what somebody does is none: "Tide College President, Quitting, ..."."""
    piece = re.sub(r"^(?:and|&)\s+", "", piece)
    if re.fullmatch(r"\w+(?:ing|ed)", piece) is not None and _kind(piece.casefold()) is _Kind.NAME:
        return False
    return names_a_body(piece) or _has_a_place_for_each_word(piece, needs_an_anchor=False)


def _words(piece: str) -> list[str]:
    """The words of `piece` in small letters, with a place of several words as one."""
    words = [word.strip(".()'‘’") for word in piece.casefold().split()]
    words = [re.sub(r"['’]s$", "", word) for word in words if word]
    kept: list[str] = []
    while words:
        size = next((size for size in (3, 2) if _is_one_place(words[:size], size)), 1)
        kept.append(" ".join(words[:size]))
        words = words[size:]
    return kept


def _is_one_place(words: list[str], size: int) -> bool:
    whole = " ".join(words)
    if len(words) < size or _WELL_KNOWN.fullmatch(whole) is not None:
        return len(words) == size
    if any(_kind(word) is not _Kind.NAME for word in words[1:]):
        return False
    return names_a_beat(whole) or (size == 2 and _OPENS_A_PLACE.fullmatch(words[0]) is not None)


def _kind(word: str) -> _Kind:
    if word in _LINKS:
        return _Kind.LINK
    whole, last = word.replace(".", ""), word.rpartition("-")[2]
    if word in _A_RANK:
        return _Kind.RANK
    if _A_POST.fullmatch(last) is not None:
        return _Kind.POST
    if _AN_INSTITUTION.fullmatch(last) is not None:
        return _Kind.INSTITUTION
    if _A_DEGREE.fullmatch(whole) is not None:
        return _Kind.DEGREE
    parts = [part for part in word.split("-") if part]
    if parts and all(map(_is_a_field, parts)):
        return _Kind.FIELD
    known = all(_ANOTHER_WORD.fullmatch(part) is not None or _is_a_field(part) for part in parts)
    return _Kind.OTHER if known else _Kind.NAME


def _is_a_field(word: str) -> bool:
    return any(one.fullmatch(word) is not None for one in (_A_FIELD, _AN_AREA, _A_FIELDS_ENDING))


def _has_a_place_for_each_word(piece: str, *, needs_an_anchor: bool = True) -> bool:
    """Whether every word of `piece` has a place. An anchor is a post, an institution or a degree, and
    `unfinished` tells that one has yet to come."""
    if (chair := _A_NAMED_CHAIR.fullmatch(piece)) is not None and _holds_a_post(chair[1]):
        piece = chair[1]
    words = [word for at, word in enumerate(_words(piece)) if word != "the" or not at]
    words = words[1:] if words[:1] == ["the"] else words
    if not words or _NOT_FIRST.fullmatch(words[0]) or words[-1] in _LINKS:
        return False
    last, before = _Kind.LINK, ""
    unfinished, a_name_stands, of_a = needs_an_anchor, False, ""
    if re.match(r"[\w’'-]+ (?:university|department|ministry) of ", " ".join(words)) is not None:
        return False  # "Visit University of Harbor"
    for word, following in zip(words, (*words[1:], ""), strict=True):
        kind = _kind(word)
        if kind is _Kind.LINK:
            if last is _Kind.LINK or (unfinished and a_name_stands):
                return False
            if word in _AND:
                unfinished = unfinished or last in (_Kind.POST, _Kind.RANK, _Kind.INSTITUTION)
                a_name_stands = a_name_stands or (unfinished and last in (_Kind.FIELD, _Kind.OTHER))
            elif unfinished and before not in _GOES_ON_WITH_OF or not _may_lead_to(word, following, before):
                return False
            else:
                unfinished, a_name_stands = False, False
                of_a = before if last is _Kind.INSTITUTION else ""
        elif kind is _Kind.NAME:
            if last is not _Kind.LINK or a_name_stands or word in _A_TIME:
                return False
            a_name_stands = True
        elif kind in (_Kind.FIELD, _Kind.OTHER):
            if last is _Kind.POST or word == "studies" and _kind(following or "and") is not _Kind.LINK:
                return False
            if (
                last is _Kind.INSTITUTION
                or (last is _Kind.NAME and of_a == "university")
                or (kind is _Kind.OTHER and of_a)
            ):
                unfinished = True
        elif (kind is _Kind.INSTITUTION and last in (_Kind.POST, _Kind.RANK)) or before == "new":
            return False
        else:
            unfinished = False
        last, before = kind, word
    return not unfinished


def _may_lead_to(link: str, following: str, before: str) -> bool:
    """Whether `link`, after the word `before`, goes on to a field or a place that `following` opens."""
    if link in ("at", "in", "on"):
        if _NO_PLACE.fullmatch(following):
            return False
        return (
            link == "at"
            or following in ("chief", "residence")
            or (_kind(following) is _Kind.FIELD or names_a_beat(following))
        )
    if link == "for":
        return before not in ("university", "college") and following not in _NO_PURPOSE
    return link in _OF or before == "ambassador"

"""What a PDF's first pages print about the people whose names stand on them (v1-e09-t102).

A paper says who its author is where the article's own sentences do not. :func:`read_printed_names` reads
four such places, by where the text stands on the page:

* **the note with the same mark**: "Mara Quell*", and at the page's foot "* Professor of Hydrology, Harbor
  University". The mark is a star or another sign, a raised number or a raised letter;
* **the lines under the name**: a post, a department, an institution;
* **the heading of a thesis or a memo**: "Submitted to the Department of Hydrology of Harbor University ...",
  and "From: Mara Quell, Deputy Director";
* **the name's own line**, where no comma parts the two: "Mara Quell Research Fellow, Harbor Institute". With
  a comma, :mod:`~debate_core.retrieval.author_notes` reads it.

## Whose it is

A missing credential is better than another person's, so a text is given to nobody when that is not clear:

* a mark counts only when it stands beside names alone, and one note opens with it. A mark in the title or in
  the text may be a footnote's or a reference's, and a note that opens with two marks may be either's;
* the lines under a name end at the next name. Under several names, only one institution is everybody's, and
  a line that names two gives nobody either (:func:`_is_one_place`);
* where the posts stand above the names, or a mark's note opens with somebody else's name, nobody gets them.

## What counts

Only a text that **opens** as a post, an institution or a degree, and is no sentence (:func:`_credential`). So
a reference, an ordinary footnote, news about the author, thanks, a label of the page, a publisher and a post
with its last year are none. Nor is whom the paper is for, or where it was given: there a "for" or an "at"
stands before the institution or the post ("Prepared for the Harbor Institute"), and not after it. An e-mail
address is never read, nor is anything after it on its line.

What is found here is never put into the article's text; :mod:`~debate_core.application.author_sources` shows
it to the model as what the source says about that author.
"""

from __future__ import annotations

import re
from collections import defaultdict
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from itertools import pairwise
from typing import Final

from debate_core.retrieval.bio_sentences import sentences
from debate_core.retrieval.page_title import folded
from debate_core.retrieval.pdf_layout import PdfPageText, PositionedLine
from debate_core.retrieval.person_names import (
    CREDENTIAL,
    ROLE,
    TITLES,
    name_words,
    names_an_institution,
    reads_as_a_writer,
    same_person,
)

__all__ = [
    "PrintedCredential",
    "PrintedNames",
    "PrintedPerson",
    "PrintedRow",
    "credential_in",
    "credentials_on",
    "gives_a_credential",
    "gives_a_degree",
    "gives_a_post",
    "is_a_legend_of_authors",
    "only_their_own",
    "opens_a_thesis_statement",
    "opens_with_somebody",
    "page_rows",
    "read_printed_names",
]


@dataclass(frozen=True, slots=True)
class PrintedCredential:
    """What stands with one printed name."""

    name: str
    """The name as printed, its title with it."""
    text: str


@dataclass(frozen=True, slots=True)
class PrintedNames:
    """What a PDF's first pages print with the names on them."""

    credentials: tuple[PrintedCredential, ...] = ()
    unmarked: tuple[str, ...] = ()
    """Lines that may open with a name and go on with a post, with nothing between them."""

    def about(self, name: str, others: Sequence[str] = ()) -> tuple[str, ...]:
        """The texts that are `name`'s, in the order they stand, and none that may be one of `others`'. A
        line that names one of them is theirs: "Tobin Asher Professor of Law", under "Mara Quell"."""
        rest = [other for other in others if not same_person(other, name)]
        found = [
            one.text
            for one in self.credentials
            if same_person(one.name, name)
            and not any(same_person(one.name, other) or _is_named_in(one.text, other) for other in rest)
        ]
        found += filter(None, (_after_the_name(line, name) for line in self.unmarked))
        return tuple(dict.fromkeys(found))


def _is_named_in(text: str, name: str) -> bool:
    words, named = {folded(word).strip(".,;") for word in text.split()}, name_words(name)
    return len(named) > 1 and folded(named[0]) in words and folded(named[-1]) in words


def only_their_own(note: str) -> str:
    """What of a `note` that opens with a name and a comma, from a PDF's text, is about that person.

    The text runs the lines of a list of people together: "Mara Quell, Harbor Institute Tobin Asher, Tide
    College" ends at the next name. "" for an entry of a reference list, which names a work of theirs."""
    name, *parts = note.split(", ")
    if not parts or _A_VERB.search(note) is not None:
        return note
    if _NO_CREDENTIAL.search(note) is not None and _A_ROLE.match(parts[0]) is None:
        return ""
    kept = [name]
    for part in parts[:-1]:
        words = part.split()
        for start in range(len(words) - 2, 0, -1):
            if len(words[start].strip(".")) > 1 and reads_as_a_writer(" ".join(words[start:])):
                return ", ".join((*kept, " ".join(words[:start])))
        kept.append(part)
    return note


# --------------------------------------------------------------------------------------------
# A text that is a credential
# --------------------------------------------------------------------------------------------

_SMALL: Final = r"(?:of|the|and|for|in|at|on|de|du|la|des|und|für|&)"
_NOT_BEFORE_A_ROLE: Final = (
    r"(?!(?:by|from|to|with|about|this|these|that|those|our|your|my|more|meet|follow|contact|ask|see|per|"
    r"prepared|presented|submitted|edited|reviewed)\b)"
)
_A_ROLE: Final = re.compile(
    rf"(?:{_NOT_BEFORE_A_ROLE}[\w&’'.-]+\s+){{0,9}}?(?P<role>{ROLE})(?:\s+emerit(?:us|a))?"
    r"(?=$|\s*[,;/|(–—-]|\s+(?:at|of|for|and|in|on|to)\b)",
    re.IGNORECASE,
)
_A_DEGREE: Final = re.compile(
    r"(?:(?:B|M)\.?\s?(?:A|S|Sc|Phil|Ed|Eng|Arch|F\.?A|B\.?A|P\.?[AHP]|St|Litt)\.?|(?:A|S)\.?(?:B|M)\.?|"
    r"(?:J|S\.?J|M|Ed|D\.?M|Psy)\.?\s?D\.?|LL\.?\s?[BMD]\.?|(?:Ph|D)\.?\s?(?:D|Phil)\.?|M\.?A\.?L\.?D\.?)"
    r"(?=[\s,;(]|$)"
)
_NO_PERSON: Final = re.compile(r"(?:(?:bachelor|master|doctor)s?\s+(?:of|in)|law clerk)\b", re.IGNORECASE)
_A_SERVICE: Final = re.compile(
    r"(?:(?:U\.\s?S\.|US|United States|Royal|British|Canadian|Australian|Indian)\s+)"
    r"(?:Army|Navy|Air Force|Marine Corps|Marines|Coast Guard|Space Force|National Guard)\b",
    re.IGNORECASE,
)
_PROPER_WORD: Final = re.compile(rf"[^\w]*(?:{_SMALL}|[A-ZÀ-ÖØ-Þ][\w.’'&-]*|[A-Z]\.?)[^\w]*")
_NOT_IN_A_PLACES_NAME: Final = frozenset(("to", "by", "with", "from", "into", "under", "as", "or", "over"))
"""What tells a title from an institution where every letter is a capital."""
_A_VERB: Final = re.compile(
    r"\b(?:is|was|are|were|has|have|had|be|been|will|would|may|can|should|serves|served|works|worked|writes|"
    r"wrote|says|said|told|argues|argued|finds|found|shows|showed|holds|held|resigned|joined|received|earned|"
    r"reports|reported|provides|provided|supported|funded|presented|prepared|published|thanks?|acknowledges?|grateful|"
    r"indebted)\b"
)
"""What makes a text a sentence, or somebody's thanks."""
_ITS_OPENING: Final = re.compile(
    r"^(?:(?:the\s+|this\s+)?authors?|he|she|they)\s+(?:is|are)\s+(?:currently\s+|now\s+)?(?:an?\s+|the\s+|at\s+)?"
    r"|^(?:is|are)\s+(?:currently\s+|now\s+)?(?:an?\s+|the\s+|at\s+)?",
    re.IGNORECASE,
)
_NO_CREDENTIAL: Final = re.compile(
    r"[“”\"]|\([^)]*(?:19|20)\d\d\)|©|\b(?:copyright|supra|infra|ibid|id\.|cf\.|et al|available at|vol\.|"
    r"pp?\.\s?\d|eds?\.|trans\.|forthcoming|all rights reserved|no\.\s?\d)",
    re.IGNORECASE,
)
"""A quotation, and the words of a citation."""
_IT_ENDED: Final = re.compile(r"\buntil\b|\b(?:19|20)\d\d\s?[-–—]\s?(?:19|20)?\d\d\b", re.IGNORECASE)
_A_PUBLICATION: Final = re.compile(
    r"\b(?:press|journal|review|proceedings|papers?|reports?|series|quarterly|bulletin|repository|briefs?|"
    r"thes[ei]s|dissertations?|memorandum|lectures?|remarks|statement|testimony)\b",
    re.IGNORECASE,
)
_OF_AN_INSTITUTION: Final = re.compile(r"\b(?:commons|scholarship|grants?)\b", re.IGNORECASE)
"""What an institution gives or keeps, after its name: "Harbor Foundation Grant", not "Grant Foundation"."""
_LEADS_TO_ANOTHER: Final = re.compile(r"\b(?:for|at|before|behalf|on|in|of(?=\s+the\b))\b", re.IGNORECASE)
"""What stands before the institution or the office that a paper was written for or given at. An "of" alone
may be in the institution's own name: "The Future of Tides Institute"."""
_BEFORE_A_POST: Final = re.compile(r"\b(?:for|at|before|behalf|of)\b", re.IGNORECASE)
_ADDRESS: Final = re.compile(
    r"[\s,;(]*(?:\b(?:e-?mails?|correspondence|contact|tel|phone|orcid)\b\s*[:.].*|(?:https?://|www\.)\S.*|\S*@.*)$",
    re.IGNORECASE,
)
_WITH_A_TITLE: Final = (
    rf"(?P<title>(?:[\w.'’-]+\s+){{0,3}}?(?:[A-Z][a-z]+\.|(?i:{ROLE}|{'|'.join(sorted(TITLES))}))"
    r"(?:\s+of\s+[A-Z][\w'’-]+)?\s+)?(?P<name>[A-Z][\w.'’-]+(?:\s+[A-Z][\w.'’-]+){1,2})"
)
"""A name, and the title before it: "Dana Pike", "Dr. Dana Pike", "Secretary of State Dana Pike"."""
_BESIDE_SOMEBODY: Final = re.compile(
    rf"\b(?:to|with|under|by|(?:assistant|advis[eo]r|aide|deputy) of)\s+{_WITH_A_TITLE}$"
)
"""Somebody the post is held beside, whose own post comes next: "Adviser to Dana Pike, Mayor of ..."."""
_A_STUDENT_OF: Final = re.compile(rf"\b(?i:student\s+of)\s+{_WITH_A_TITLE}")
_A_SUBJECT: Final = re.compile(
    r"\b(?:\w+(?:ology|ics|istry|onomy|graphy|eering)|history|law|literature|politic\w*|sciences?|studies)\b",
    re.IGNORECASE,
)
"""What tells "Marine Biology" from a name of two words."""
_PARTS: Final = re.compile(r"(\s*[,;]\s*)")
_LONGEST: Final = 300


def _credential(text: str, *, of_one: bool = True) -> str:
    """`text` when it is a credential, without an address, a place's number or a date after it; "" when it is
    none. `of_one`: it stands with one person, whom no "Fellows" names."""
    if len(text) > 2 * _LONGEST:
        return ""
    said = _ADDRESS.sub("", " ".join(text.split())).strip(" ,;:–—-")
    said = _ITS_OPENING.sub("", said)
    if (
        not said
        or len(said) > _LONGEST
        or _NO_CREDENTIAL.search(said)
        or _A_VERB.search(said)
        or _IT_ENDED.search(said)
    ):
        return ""
    if _is_somebodys_student(said):
        return ""
    a_degree = _A_DEGREE.match(said) is not None
    kept = ""
    pieces = _PARTS.split(said)
    for mark, part in zip(("", *pieces[1::2]), pieces[::2], strict=True):
        numbered = re.search(r"\d", part) is not None
        if (numbered and not a_degree) or (kept and reads_as_a_writer(part)):
            break
        kept += f"{mark}{part}"
        if (somebody := _BESIDE_SOMEBODY.search(part)) is not None and reads_as_a_writer(somebody["name"]):
            break
    kept = kept.rstrip(" ,;:–—-")
    if re.search(r"\b[A-Z]\.$", kept) is None:
        kept = kept.removesuffix(".")
    role = _A_ROLE.match(kept)
    if role is not None:
        if of_one and role["role"].lower().endswith("s"):
            return ""
        if _BEFORE_A_POST.search(kept[: role.start("role")]) is None:
            return kept
    if a_degree and len(kept) > 12:
        return kept
    first = _PARTS.split(kept)[0]
    # "University of Harbor professor of law" opens with a place, and only that is asked for its capitals.
    opening = first[: role.start("role")] if role is not None else first
    proper = all(
        _PROPER_WORD.fullmatch(word) and word.lower() not in _NOT_IN_A_PLACES_NAME for word in opening.split()
    )
    return kept if proper and _opens_with_a_place(opening) and _A_PUBLICATION.search(kept) is None else ""


def _is_somebodys_student(text: str) -> bool:
    """Whether `text` says whose student one is, and not of what: the place after it is the teacher's."""
    of = _A_STUDENT_OF.search(text)
    if of is None or not reads_as_a_writer(of["name"]):
        return False
    return of["title"] is not None or _A_SUBJECT.search(of["name"]) is None


def _opens_with_a_place(text: str) -> bool:
    """Whether `text` names an institution or a service, and nothing before it makes it somebody else's."""
    if _A_SERVICE.match(text) is not None:
        return True
    words = text.split()
    at = next((at for at, word in enumerate(words) if names_an_institution(word)), None)
    return (
        at is not None
        and names_an_institution(text)
        and _LEADS_TO_ANOTHER.search(" ".join(words[: at + 1])) is None
        and _OF_AN_INSTITUTION.search(" ".join(words[at + 1 :])) is None
    )


# What may be a part of the institution beside it. Of the second kind, only what says its field: "School of
# Law", and not "Harbor School".
_A_PART: Final = re.compile(
    r"(?:the\s+)?(?:(?:[\w’'&-]+\s+){0,5}(?:department|laboratory|lab|program(?:me)?|project)\b"
    r"|(?:school|college|cent(?:er|re)|institute)\s+(?:of|for|on|in)\b)",
    re.IGNORECASE,
)
_A_LATER_PART: Final = re.compile(r"(?:school|cent(?:er|re))\b", re.IGNORECASE)
_HAS_PARTS: Final = re.compile(
    r"\b(?:university|université|universität|college|school|institute\s+of)\b", re.IGNORECASE
)
"""A place whose departments, schools and centers are named beside it. Beside another, "Center for Tides" may
be a place of its own."""


def _is_one_place(line: str) -> bool:
    """Whether `line` names one institution: alone, or a part of it and the whole ("School of Law, Harbor
    University"). "Harbor Institute and Tide College" are two, and the page does not say whose each is."""
    parts: list[str] = []
    wholes: list[str] = []
    for piece in re.split(r"\s*[,;/|]\s*", line):
        sides = re.split(r"\s+(?:and|&)\s+", piece)
        if any(names_an_institution(side.split()[-1]) for side in sides[:-1] if side.strip()):
            return False
        named = [side for side in sides if names_an_institution(side) or _A_SERVICE.match(side)]
        if len(named) > 1:
            return False
        for side in named:
            words = side.split()
            at = [at for at, word in enumerate(words) if names_an_institution(word)]
            for one, other in pairwise(at):
                beside = " ".join(words[other:])
                if not (
                    other == one + 1
                    or "at" in words[one:other]
                    or _A_PART.match(" ".join(words[:other]))
                    or _A_PART.match(beside)
                    or _A_LATER_PART.match(beside)
                ):
                    return False
            (parts if len(at) == 1 and _A_PART.match(side) else wholes).append(side)
    kinds = [next(filter(names_an_institution, part.split())).lower() for part in parts]
    if len(set(kinds)) < len(kinds) or (parts and wholes and not _HAS_PARTS.search(wholes[-1])):
        return False
    # "Harbor Law School, Harbor University": the one name says that they belong together.
    *others, whole = wholes or [""]
    return all(_A_LATER_PART.search(one) and one.split()[0] == whole.split()[0] for one in others)


def _in_a_note(text: str, name: str, *, of_one: bool) -> str:
    """The credential a note opens with, for the person `name` beside its mark; "" when the note opens with
    somebody else, or with anything that is none."""
    kept: list[str] = []
    for sentence in sentences(" ".join(text.split())):
        own, comma, rest = sentence.partition(",")
        if comma and _is_a_person(own):
            if not same_person(own, name):
                break
            sentence = rest
        items = sentence.split(";")
        while len(items) > 1 and _IT_ENDED.search(items[0]):
            items = items[1:]
        if (said := _credential(";".join(items), of_one=of_one)) == "":
            if kept or not _COPYRIGHT.match(sentence):
                break
            continue
        kept.append(said)
    return ". ".join(kept)


_COPYRIGHT: Final = re.compile(r"\W*(?:copyright|©)", re.IGNORECASE)


# --------------------------------------------------------------------------------------------
# The lines of a page, and the names on them
# --------------------------------------------------------------------------------------------

_SIGNS: Final = "*†‡§¶#"
_ONE_MARK: Final = re.compile(rf"([{re.escape(_SIGNS)}])\1*|\d{{1,2}}|[ivx]{{1,4}}|[a-z]")
_SIGN_AFTER_A_WORD: Final = re.compile(rf"(?<=[\w.,)”])[{re.escape(_SIGNS)}]+(?!\w)")
_SIGN_BEFORE_A_NOTE: Final = re.compile(rf"(?:^|(?<=\s))[{re.escape(_SIGNS)}]+(?=\s*[A-Z“])")
_NUMBER_BEFORE_A_NOTE: Final = re.compile(r"^\s*(\d{1,2})[.)]?\s+(?=[A-Z“])")
_FIRST_PLACE: Final = 0xE000
_PLACE: Final = re.compile(r"[\ue000-\uf8ff]")
"""A mark is held in a line's text by one character that no text uses, so that no comma in it parts names."""
_LEAD: Final = re.compile(r"^\W*(?:(?:written\s+)?by|from|authors?(?:\(s\))?)\b\s*:?\s*", re.IGNORECASE)
_BETWEEN_NAMES: Final = re.compile(r"\s*[,;|&]\s*(?:and\s+)?|\s+and\s+|^and\s+|\s{3,}", re.IGNORECASE)
_A_SUFFIX: Final = re.compile(r"(?:Jr|Sr|II|III|IV|Esq)\.?", re.IGNORECASE)
_GOES_ON: Final = re.compile(r"(?:,|;|&|\band)\s*$", re.IGNORECASE)
_WIDEST_GAP: Final = 3.2
"""How far under a name, in its type sizes, a line may stand and still be the name's."""
_NEXT_LINE: Final = 1.9
_LONGEST_NOTE: Final = 8
_READ_OF_A_NOTE: Final = 1500
_LINES_UNDER_A_NAME: Final = 4
_LONGEST_NAME_LINE: Final = 200


@dataclass(frozen=True, slots=True)
class PrintedPerson:
    """A name on a line, and the marks beside it."""

    name: str
    marks: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class PrintedRow:
    """One line, with the names it opens with."""

    text: str
    """As printed, its marks with it."""
    x: float
    y: float
    size: float
    people: tuple[PrintedPerson, ...]
    rest: str
    """What follows the last of the names."""
    opens: tuple[tuple[tuple[str, ...], bool, str], ...]
    """The notes that open on it: the marks of each, whether they are raised or signs, and its first words."""
    strays: frozenset[str]
    """The marks on it that are neither beside a name nor open a note."""

    @property
    def is_names(self) -> bool:
        return bool(self.people) and not self.rest

    @property
    def goes_on(self) -> bool:
        """Whether a list of names on it goes on below: "Mara Quell, Tobin Asher,"."""
        return _GOES_ON.search(self.text) is not None

    def is_right_under(self, above: PrintedRow, widest: float) -> bool:
        return 0 < above.y - self.y <= widest * max(above.size, self.size)


def _marks(text: str) -> tuple[str, ...]:
    """The marks in a raised piece or a run of signs: "1,2" and "*†" are two each, "**" is one."""
    pieces = [piece for piece in re.split(r"[\s,;]+", text) if piece]
    found = [match[0] for piece in pieces for match in _ONE_MARK.finditer(piece)]
    return tuple(found) if "".join(found) == "".join(pieces) else ()


def _row(line: PositionedLine) -> PrintedRow:
    """`line` with its marks held by single characters, and read for names and for notes."""
    held: list[tuple[str, ...]] = []

    def hold(marks: tuple[str, ...]) -> str:
        held.append(marks)
        return chr(_FIRST_PLACE + len(held) - 1)

    drawn = _PLACE.sub(" ", line.text)
    text, at = "", 0
    for piece in line.raised:
        marks = _marks(piece.text)
        if marks and piece.start >= at:
            text += drawn[at : piece.start] + hold(marks)
            at = piece.stop
    text += drawn[at:]
    for sign in (_SIGN_BEFORE_A_NOTE, _SIGN_AFTER_A_WORD):
        text = sign.sub(lambda match: hold(_marks(match[0])) if _marks(match[0]) else match[0], text)
    opens: list[tuple[tuple[str, ...], bool, str]] = []
    plain = text.strip()
    if (number := _NUMBER_BEFORE_A_NOTE.match(text)) is not None:
        opens.append(((number[1],), False, _PLACE.sub("", text[number.end() :])))
    elif _PLACE.match(plain):
        # A mark opens another note on the same line when it stands before its words, and not after one.
        places = [0, *(match.start() for match in re.finditer(r"(?<=\s)[\ue000-\uf8ff](?=\s*[A-Z“])", plain))]
        for start, stop in pairwise((*places, len(plain))):
            marks = held[ord(plain[start]) - _FIRST_PLACE]
            opens.append((marks, True, _PLACE.sub("", plain[start:stop])))
    people, rest = ((), "") if opens or len(plain) > _LONGEST_NAME_LINE else _people(plain, held)
    beside_names = {mark for person in people for mark in person.marks}
    written = {mark for marks in held for mark in marks}
    opening = {mark for marks, _, _ in opens for mark in marks}
    return PrintedRow(
        line.text.strip(),
        line.x,
        line.y,
        line.main_size or line.font_size,
        tuple(people),
        rest,
        tuple(opens),
        frozenset(written - beside_names - opening),
    )


def _people(text: str, held: Sequence[tuple[str, ...]]) -> tuple[list[PrintedPerson], str]:
    """The people `text` opens with, their marks, and the rest of it. A mark may stand behind the comma."""
    text = re.sub(r"\s*([,;])\s*([\ue000-\uf8ff]+)", r"\2\1", _LEAD.sub("", text))
    people: list[PrintedPerson] = []
    at = 0
    while at < len(text):
        between = _BETWEEN_NAMES.search(text, at)
        stop = between.start() if between is not None else len(text)
        part = text[at:stop]
        name = " ".join(_PLACE.sub("", part).split())
        if name and not _A_SUFFIX.fullmatch(name):
            if not _is_a_person(name):
                break
            marks = tuple(mark for place in _PLACE.findall(part) for mark in held[ord(place) - _FIRST_PLACE])
            people.append(PrintedPerson(name, marks))
        at = between.end() if between is not None else len(text)
    return (people, _PLACE.sub("", text[at:]).strip()) if people else ([], "")


def _is_a_person(name: str) -> bool:
    if _A_DEGREE.match(name) is not None or _NO_PERSON.match(name) is not None:
        return False
    words = name.split()
    while len(words) > 2 and folded(words[0]).strip(".") in TITLES:
        words = words[1:]
    return reads_as_a_writer(" ".join(words))


# --------------------------------------------------------------------------------------------
# The places a credential stands in
# --------------------------------------------------------------------------------------------

_FROM: Final = re.compile(r"\W*from\s*:", re.IGNORECASE)
_TO: Final = re.compile(r"\W*to\s*:", re.IGNORECASE)
_LEGEND: Final = re.compile(r"^\W*(?:authors?['’]?\s+)?affiliations?\s*[:.]\s*(?=\d)", re.IGNORECASE)
_IN_THE_LEGEND: Final = re.compile(r"(?:^|(?<=[;,.]\s))(\d{1,2})\s*[:.)]\s+")
"""Notes in a row, under one heading: "Author affiliations. 1: Harbor Institute; 2: Tide College"."""
_A_SENTENCES_END: Final = re.compile(r"[.!?:][”\"')\]]*\s*$")
_A_LINE_OF_TEXT: Final = 60
_THESIS: Final = re.compile(
    r"^\W*(?:(?:an?|this|the)\s+)?(?:(?:[\w’'-]+\s+){0,2}(?:thesis|dissertation)\s+)?"
    r"(?:submitted|presented)\s+(?:to|for|in)\b",
    re.IGNORECASE,
)
_FOR_A_DEGREE: Final = re.compile(r"\b(?:degree|requirements?|diploma)\b", re.IGNORECASE)
_WHO_JUDGED_IT: Final = re.compile(
    r"^\W*(?:supervis|advis|committee|chair|certified|accepted|approved|examin|signature|date|by\b)",
    re.IGNORECASE,
)
_A_MONTH_LAST: Final = re.compile(r"[\s,]*(?:[A-Z][a-z]+\s+)?(?:\d{1,2},\s*)?(?:19|20)\d\d\W*$")
_THESIS_LINES: Final = 9
_THESIS_GAP: Final = 3.6
_OF_A_POST: Final = re.compile(
    r"(?:adjunct|assistant|associate|chief|clinical|deputy|distinguished|executive|former|founding|general|"
    r"global|graduate|junior|legal|managing|national|nonresident|policy|political|postdoctoral|principal|"
    r"program|public|research|science|security|senior|service|staff|studies|teaching|university|vice|visiting)",
    re.IGNORECASE,
)
"""Words of a post that are shaped like a first name or a surname before it: "Senior Policy Fellow"."""
_LABEL_OF_AN_ADDRESS: Final = re.compile(
    r"^\W*(?:[\w.]+\s+)?(?:e-?mails?|orcid|tel|phone)\b\s*[:.]", re.IGNORECASE
)


def read_printed_names(pages: Sequence[PdfPageText]) -> PrintedNames:
    """What `pages`, the first of a PDF, print with each name on them."""
    credentials: list[PrintedCredential] = []
    unmarked: list[str] = []
    for page in pages:
        rows = page_rows(page)
        for person, text in credentials_on(rows):
            credentials.append(PrintedCredential(person.name, text))
        for at, row in enumerate(rows):
            if row.opens or len(row.text) > _LONGEST_NAME_LINE:
                continue
            if CREDENTIAL.search(row.text) and not _goes_on_from_above(rows, at):
                unmarked.append(" ".join(row.text.split()))
    return PrintedNames(tuple(dict.fromkeys(credentials)), tuple(unmarked))


def page_rows(page: PdfPageText) -> list[PrintedRow]:
    """The lines of `page` that hold text, each read for names and for notes."""
    return [_row(line) for line in page.lines if line.text.strip()]


def credentials_on(rows: Sequence[PrintedRow]) -> tuple[tuple[PrintedPerson, str], ...]:
    """Each credential that one page's `rows` print with a name."""
    return (*_sender(rows), *_by_mark(rows), *_under(rows), *_thesis(rows))


def credential_in(text: str, *, of_one: bool = True) -> str:
    """The credential `text` is, without an address or a place's number after it; "" when it is none. Only
    with more than one person may it speak of several: "J.D. Candidates"."""
    return _credential(text, of_one=of_one)


def gives_a_credential(text: str) -> bool:
    """Whether `text` opens as a post, an institution or a degree: "Harbor Institute for Tides"."""
    return _credential(text) != ""


def gives_a_post(text: str) -> bool:
    """Whether a credential read here is a post at an institution, which a person has and a place has not. A
    subtitle may open as a post does, and names no institution: "Director's Choices and Their Limits"."""
    return names_an_institution(text) and any(_A_ROLE.match(part) for part in _PARTS.split(text))


def gives_a_degree(text: str) -> bool:
    """Whether a credential read here is a degree at an institution: "Tide College, MPhil Hydrology"."""
    return names_an_institution(text) and any(_A_DEGREE.match(part) for part in _PARTS.split(text))


def is_a_legend_of_authors(row: PrintedRow) -> bool:
    """Whether `row` lists the authors' institutions by their marks: "Author affiliations. 1: ..."."""
    return _LEGEND.match(row.text) is not None and "author" in row.text.lower()


def opens_a_thesis_statement(row: PrintedRow) -> bool:
    """Whether `row` begins to say where a thesis was submitted."""
    return _THESIS.match(row.text) is not None


def _goes_on_from_above(rows: Sequence[PrintedRow], at: int) -> bool:
    """Whether the line above runs on into the row at `at`: a list of names, a name whose post this is ("Ines
    Reed, / Mara Quell Professor of Law"), or a line of text that ends no sentence."""
    row, above = rows[at], rows[at - 1] if at else None
    if above is None or not row.is_right_under(above, _NEXT_LINE):
        return False
    ends = _A_SENTENCES_END.search(above.text) is not None
    return (
        above.is_names
        or _GOES_ON.search(above.text) is not None
        or (not ends and len(above.text) > _A_LINE_OF_TEXT)
    )


def _after_the_name(line: str, name: str) -> str:
    """The post a `line` gives right after `name`, with no mark between them. What begins with an
    institution's own word is named after the person: "Mara Quell School of Music"."""
    words = [re.escape(word) for word in name_words(name)]
    if len(words) < 2:
        return ""
    initial = r"\.?" if len(words[0]) == 1 else ""
    named = re.match(
        rf"\W*(?:B[Yy]\s+)?(?:[A-Z]\w+\.?\s+)?{words[0]}{initial}\s+(?:[\w.'’-]+\s+)?{words[-1]}\s+(?=[A-Z])",
        line,
    )
    if named is None or names_an_institution(line[named.end() :].split()[0]):
        return ""
    return _credential(line[named.end() :])


def _sender(rows: Sequence[PrintedRow]) -> Iterator[tuple[PrintedPerson, str]]:
    """What a memo's "From" line says after its sender's name. The line for who gets it stands near."""
    for at, row in enumerate(rows):
        if len(row.people) != 1 or not row.rest or _FROM.match(row.text) is None:
            continue
        near = rows[max(0, at - 3) : at + 4]
        if any(_TO.match(one.text) for one in near) and (said := _credential(row.rest)):
            yield row.people[0], said


def _by_mark(rows: Sequence[PrintedRow]) -> Iterator[tuple[PrintedPerson, str]]:
    """Each note whose mark stands beside names and nowhere else, for each of those names."""
    bearers: dict[str, list[PrintedPerson]] = defaultdict(list)
    strays = {mark for row in rows for mark in row.strays}
    for row in rows:
        stands_alone = row.is_names or _credential(row.rest) != ""
        for person in row.people:
            for mark in person.marks:
                bearers[mark].append(person)
                if not stands_alone:
                    strays.add(mark)
    notes: dict[str, list[tuple[bool, str]]] = defaultdict(list)
    for at, row in enumerate(rows):
        if (legend := _LEGEND.match(row.text)) is not None:
            _, *listed = _IN_THE_LEGEND.split(_run_on(rows, at, row.text[legend.end() :]))
            for mark, words in zip(listed[::2], listed[1::2], strict=True):
                notes[mark].append((True, words.strip(" ;,")))
        for number, (marks, is_sure, words) in enumerate(row.opens):
            whole = _run_on(rows, at, words) if number == len(row.opens) - 1 else words
            for mark in marks:
                notes[mark].append((is_sure, whole if len(marks) == 1 else ""))
    for mark, people in bearers.items():
        sure = [text for is_sure, text in notes[mark] if is_sure] or [text for _, text in notes[mark]]
        if mark in strays or len(sure) != 1:
            continue
        for person in people:
            if said := _in_a_note(sure[0], person.name, of_one=len(people) == 1):
                yield person, said


def _run_on(rows: Sequence[PrintedRow], at: int, words: str) -> str:
    """The note whose first `words` open on the row `at`, with the lines it goes on over."""
    text, above = words.strip(), rows[at]
    for row in rows[at + 1 : at + _LONGEST_NOTE]:
        if row.opens or not row.is_right_under(above, _NEXT_LINE):
            break
        text, above = _joined(text, row.text), row
    return text[:_READ_OF_A_NOTE]


def _joined(text: str, line: str) -> str:
    """`text` with the `line` under it, and a word that the line's end parts in one piece."""
    parted = re.search(r"[a-z]-$", text) is not None and line[:1].islower()
    return f"{text[:-1]}{line}" if parted else f"{text} {line}"


def _under(rows: Sequence[PrintedRow]) -> Iterator[tuple[PrintedPerson, str]]:
    """The lines under a name, or under one list of names, that say what those people are."""
    for at, row in enumerate(rows):
        if not row.is_names or _GOES_ON.search(row.text):
            continue
        first = at
        while first and rows[first - 1].is_names and _GOES_ON.search(rows[first - 1].text):
            first -= 1
        people = [person for one in rows[first : at + 1] for person in one.people]
        of_one = len(people) == 1
        if _is_under_a_post(rows, first) or _shares_its_line(rows, at):
            continue
        kept: list[str] = []
        read: list[str] = []
        above = row
        for under in rows[at + 1 : at + 1 + 2 * _LINES_UNDER_A_NAME]:
            if not under.is_right_under(above, _WIDEST_GAP) or under.opens:
                break
            above = under
            if not _ADDRESS.sub("", under.text).strip() or _LABEL_OF_AN_ADDRESS.match(under.text):
                continue
            if (
                opens_with_somebody(under.text)
                or under.size > 1.15 * row.size
                or len(kept) == _LINES_UNDER_A_NAME
            ):
                break
            goes_on = f"{kept[-1]} {under.text}" if kept and under.text[0].islower() else ""
            if goes_on and (said := _credential(goes_on, of_one=of_one)):
                kept[-1] = said
            elif said := _credential(under.text, of_one=of_one):
                kept.append(said)
            else:
                break
            read.append(_ADDRESS.sub("", under.text))
        for_all = len(kept) == 1 and _A_ROLE.match(kept[0]) is None and _is_one_place(" ".join(read))
        if of_one or for_all:
            for person in people if kept else ():
                yield person, ", ".join(kept)


def opens_with_somebody(line: str) -> bool:
    """Whether a full name may stand before the role that `line` gives: "Dana Pike Professor of Law". It is
    the next person's line or the name of a chair, and the page does not say which."""
    role = _A_ROLE.match(line)
    before = line[: role.start("role")].split() if role is not None else []
    if any(_OF_A_POST.fullmatch(word) for word in before[:2]):
        return False
    return any(reads_as_a_writer(" ".join(before[:stop])) for stop in range(2, len(before) + 1))


def _is_under_a_post(rows: Sequence[PrintedRow], at: int) -> bool:
    """Whether the lines that the name at `at` stands among open with a post: then each name's own may be the
    one above it."""
    first = at
    while first and rows[first].is_right_under(rows[first - 1], _WIDEST_GAP):
        above = rows[first - 1]
        if above.size > 1.15 * rows[at].size or not (above.is_names or _credential(above.text, of_one=False)):
            break
        first -= 1
    return first < at and not rows[first].is_names


def _shares_its_line(rows: Sequence[PrintedRow], at: int) -> bool:
    """Whether another text stands beside the row at `at`: what is under it may be that one's."""
    return any(
        other is not rows[at] and abs(other.y - rows[at].y) < 2 and other.size > 0.8 * rows[at].size
        for other in rows
    )


def _thesis(rows: Sequence[PrintedRow]) -> Iterator[tuple[PrintedPerson, str]]:
    """What the front of a thesis says of where it was submitted, for the one name that stands over it."""
    for at, row in enumerate(rows):
        if _THESIS.match(row.text) is None:
            continue
        text, above = row.text, row
        for under in rows[at + 1 : at + _THESIS_LINES]:
            if (
                not under.is_right_under(above, _THESIS_GAP)
                or under.people
                or _WHO_JUDGED_IT.match(under.text)
            ):
                break
            text, above = _joined(text, under.text), under
        said = _A_MONTH_LAST.sub("", " ".join(text.split())).strip(" ,;:.")
        over = [place for place, one in enumerate(rows[:at]) if one.is_names and one.y > row.y]
        if not over or _FOR_A_DEGREE.search(said) is None or not names_an_institution(said):
            continue
        name = over[-1]
        judged = (
            name and _WHO_JUDGED_IT.match(rows[name - 1].text) and not _LEAD.fullmatch(rows[name - 1].text)
        )
        if len(rows[name].people) == 1 and not judged and name - 1 not in over:
            yield rows[name].people[0], said[:_LONGEST]

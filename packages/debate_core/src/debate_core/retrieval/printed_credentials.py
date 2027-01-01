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
* the lines under a name end at the next name. Under several names, only one institution is everybody's;
* where the posts stand above the names, or a mark's note opens with somebody else's name, nobody gets them.

## What counts

Only a text that **opens** as a post, an institution or a degree, and is no sentence (:func:`_credential`). So
a reference, an ordinary footnote, news about the author, thanks, a label of the page, a publisher and a post
with its last year are none. An e-mail address is never read, nor is anything after it on its line.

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

__all__ = ["PrintedCredential", "PrintedNames", "only_their_own", "read_printed_names"]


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
    r"^(?:(?:the\s+|this\s+)?authors?|he|she|they)\s+(?:is|are)\s+(?:currently\s+|now\s+)?(?:an?\s+|the\s+)?"
    r"|^(?:is|are)\s+(?:currently\s+|now\s+)?(?:an?\s+|the\s+)?",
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
    r"\b(?:press|journal|review|proceedings|papers?|reports?|series|quarterly|bulletin|repository)\b",
    re.IGNORECASE,
)
_ADDRESS: Final = re.compile(
    r"[\s,;(]*(?:\b(?:e-?mails?|correspondence|contact|tel|phone|orcid)\b\s*[:.].*|(?:https?://|www\.)\S.*|\S*@.*)$",
    re.IGNORECASE,
)
_BESIDE_SOMEBODY: Final = re.compile(
    r"\b(?:to|with|under|by|(?:student|assistant|advis[eo]r|aide|deputy) of)\s+(?:(?:the|[A-Z][a-z]+\.)\s+)*"
    r"(?P<name>[A-Z][\w.'’-]+(?:\s+[A-Z][\w.'’-]+){1,2})$"
)
"""Somebody the post is held beside, whose own post comes next: "Adviser to Dana Pike, Mayor of ..."."""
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
        return "" if of_one and role["role"].lower().endswith("s") else kept
    if a_degree and len(kept) > 12:
        return kept
    first = _PARTS.split(kept)[0]
    an_institution = names_an_institution(first) or _A_SERVICE.match(first) is not None
    proper = all(
        _PROPER_WORD.fullmatch(word) and word.lower() not in _NOT_IN_A_PLACES_NAME for word in first.split()
    )
    return kept if an_institution and proper and _A_PUBLICATION.search(kept) is None else ""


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
class _Person:
    name: str
    marks: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class _Row:
    """One line, with the names it opens with."""

    text: str
    """As printed, its marks with it."""
    y: float
    size: float
    people: tuple[_Person, ...]
    rest: str
    """What follows the last of the names."""
    opens: tuple[tuple[tuple[str, ...], bool, str], ...]
    """The notes that open on it: the marks of each, whether they are raised or signs, and its first words."""
    strays: frozenset[str]
    """The marks on it that are neither beside a name nor open a note."""

    @property
    def is_names(self) -> bool:
        return bool(self.people) and not self.rest

    def is_right_under(self, above: _Row, widest: float) -> bool:
        return 0 < above.y - self.y <= widest * max(above.size, self.size)


def _marks(text: str) -> tuple[str, ...]:
    """The marks in a raised piece or a run of signs: "1,2" and "*†" are two each, "**" is one."""
    pieces = [piece for piece in re.split(r"[\s,;]+", text) if piece]
    found = [match[0] for piece in pieces for match in _ONE_MARK.finditer(piece)]
    return tuple(found) if "".join(found) == "".join(pieces) else ()


def _row(line: PositionedLine) -> _Row:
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
    return _Row(
        line.text.strip(),
        line.y,
        line.main_size or line.font_size,
        tuple(people),
        rest,
        tuple(opens),
        frozenset(written - beside_names - opening),
    )


def _people(text: str, held: Sequence[tuple[str, ...]]) -> tuple[list[_Person], str]:
    """The people `text` opens with, their marks, and the rest of it. A mark may stand behind the comma."""
    text = re.sub(r"\s*([,;])\s*([\ue000-\uf8ff]+)", r"\2\1", _LEAD.sub("", text))
    people: list[_Person] = []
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
            people.append(_Person(name, marks))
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
        rows = [_row(line) for line in page.lines if line.text.strip()]
        for person, text in (*_sender(rows), *_by_mark(rows), *_under(rows), *_thesis(rows)):
            credentials.append(PrintedCredential(person.name, text))
        for at, row in enumerate(rows):
            if row.opens or len(row.text) > _LONGEST_NAME_LINE:
                continue
            if CREDENTIAL.search(row.text) and not _goes_on_from_above(rows, at):
                unmarked.append(" ".join(row.text.split()))
    return PrintedNames(tuple(dict.fromkeys(credentials)), tuple(unmarked))


def _goes_on_from_above(rows: Sequence[_Row], at: int) -> bool:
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


def _sender(rows: Sequence[_Row]) -> Iterator[tuple[_Person, str]]:
    """What a memo's "From" line says after its sender's name. The line for who gets it stands near."""
    for at, row in enumerate(rows):
        if len(row.people) != 1 or not row.rest or _FROM.match(row.text) is None:
            continue
        near = rows[max(0, at - 3) : at + 4]
        if any(_TO.match(one.text) for one in near) and (said := _credential(row.rest)):
            yield row.people[0], said


def _by_mark(rows: Sequence[_Row]) -> Iterator[tuple[_Person, str]]:
    """Each note whose mark stands beside names and nowhere else, for each of those names."""
    bearers: dict[str, list[_Person]] = defaultdict(list)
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


def _run_on(rows: Sequence[_Row], at: int, words: str) -> str:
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


def _under(rows: Sequence[_Row]) -> Iterator[tuple[_Person, str]]:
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
        above = row
        for under in rows[at + 1 : at + 1 + 2 * _LINES_UNDER_A_NAME]:
            if not under.is_right_under(above, _WIDEST_GAP) or under.opens:
                break
            above = under
            if not _ADDRESS.sub("", under.text).strip() or _LABEL_OF_AN_ADDRESS.match(under.text):
                continue
            if (
                _opens_with_somebody(under.text)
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
        if of_one or len(kept) == 1 and _A_ROLE.match(kept[0]) is None:
            for person in people if kept else ():
                yield person, ", ".join(kept)


def _opens_with_somebody(line: str) -> bool:
    """Whether a full name may stand before the role that `line` gives: "Dana Pike Professor of Law". It is
    the next person's line or the name of a chair, and the page does not say which."""
    role = _A_ROLE.match(line)
    before = line[: role.start("role")].split() if role is not None else []
    if any(_OF_A_POST.fullmatch(word) for word in before[:2]):
        return False
    return any(reads_as_a_writer(" ".join(before[:stop])) for stop in range(2, len(before) + 1))


def _is_under_a_post(rows: Sequence[_Row], at: int) -> bool:
    """Whether the lines that the name at `at` stands among open with a post: then each name's own may be the
    one above it."""
    first = at
    while first and rows[first].is_right_under(rows[first - 1], _WIDEST_GAP):
        above = rows[first - 1]
        if above.size > 1.15 * rows[at].size or not (above.is_names or _credential(above.text, of_one=False)):
            break
        first -= 1
    return first < at and not rows[first].is_names


def _shares_its_line(rows: Sequence[_Row], at: int) -> bool:
    """Whether another text stands beside the row at `at`: what is under it may be that one's."""
    return any(
        other is not rows[at] and abs(other.y - rows[at].y) < 2 and other.size > 0.8 * rows[at].size
        for other in rows
    )


def _thesis(rows: Sequence[_Row]) -> Iterator[tuple[_Person, str]]:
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

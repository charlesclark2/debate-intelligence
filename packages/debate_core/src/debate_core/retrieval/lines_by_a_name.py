"""What a web page prints on the lines by an author's name (v1-e09-t103).

A PDF's lines are read by where they stand (:mod:`~debate_core.retrieval.printed_credentials`). A web page
gives only their order, so three places are read here, each only when it can be nobody else's:

* **the lines under the name** (:func:`lines_under`): "Mara Quell / Department of Hydrology / Harbor
  University". They end at the next name and at the first line that is no credential; an e-mail line is
  passed over;
* **the name's own line**, with nothing between the name and the post (:func:`after_the_name`): "Mara Quell
  Research Fellow, Harbor Institute";
* **the note with the byline's star** (:func:`starred`): "By Mara Quell*", and below it "*Professor of Law,
  Harbor University".

Where a list of people prints the post **above** each name, the line under a name is the next person's
(:func:`posts_stand_above`).
"""

from __future__ import annotations

import re
from collections.abc import Collection, Sequence
from functools import lru_cache
from itertools import islice
from typing import Final

from debate_core.retrieval.author_names import natural_order
from debate_core.retrieval.credential_lines import credential_alone
from debate_core.retrieval.person_names import (
    ROLE,
    name_words,
    names_an_institution,
    people_in_one_string,
    reads_as_a_writer,
    same_person,
)
from debate_core.retrieval.printed_credentials import PrintedNames, credential_in, opens_with_somebody

__all__ = [
    "after_the_name",
    "is_a_name_line",
    "lines_under",
    "opens_with_another",
    "posts_stand_above",
    "starred",
]

_BY: Final = re.compile(r"^(?:[\W\d_]*(?:written\s+)?by\b)?[\W\d_]*", re.IGNORECASE)
_AFTER_A_NAME: Final = re.compile(
    r"(?:\s*\[opens in a new window\]|,?\s+(?:Ph\.?\s?D|M\.?D|J\.?D|M\.?A|M\.?Sc|Esq)\.?|[\s*†‡§,]+"
    r"|\s*\d{1,2}(?:,\d{1,2})*)+$",
    re.IGNORECASE,
)
_A_NUMBER: Final = re.compile(r"^\d{1,2}\s*(?=[A-Z])")
_AN_ADDRESS: Final = re.compile(
    r"^\W*(?:e-?mail|orcid|tel|phone)\b\s*[:.]|^\S+@\S+$|^https?://", re.IGNORECASE
)
_A_FIELD: Final = re.compile(
    r"(?:arts?|budget|business|climate|congress(?:ional)?|crime|culture|data|defen[cs]e|digital|diplomatic|"
    r"economics?|education|energy|environment(?:al)?|features?|finance|financial|foreign|health|immigration|"
    r"industry|investigative|investigations?|justice|labor|military|national|news|politics|regional|sports?|"
    r"student|tech(?:nology)?|trade|white|young)",
    re.IGNORECASE,
)
"""Words of a post that stand where a name would: what somebody covers, or what rank they have."""
_LINES: Final = 4
_NEAR: Final = 24
"""How far a list of people is read each way, in lines."""
_LONGEST_LINE: Final = 200
_NOT_ONE_PERSON: Final = re.compile(r"\s(?:and|&|with)\s|;|,\s*[A-Z]{2}\b|\d")
"""Two people, or an address: "Port Marsh, CA"."""
_UNIVERSITY_OF: Final = re.compile(r"\s+(University of [A-Z].*)$")
"""The one institution that is never named after the person before it, as "Mara Quell School of Music" is."""
_CAPITAL: Final = re.compile(r"\s*[A-Z]")
_STAR: Final = re.compile(r"[*†]+")
_BETWEEN_NAMES: Final = re.compile(r"\s*[,;&/|]\s*(?:and\s+)?|\s*\b(?:and|with)\s+", re.IGNORECASE)
_A_LETTER: Final = re.compile(r"[^\W\d_]")
_A_YEAR_TO_COME: Final = re.compile(r"\s*\((?:expected|anticipated|class of)\b[^()]*\)", re.IGNORECASE)
_MANY: Final = re.compile(rf"^(?:[\w&’'.-]+ ){{0,3}}?{ROLE}(?<=s)\b", re.IGNORECASE)


def is_a_name_line(line: str, names: Collection[str] = ()) -> bool:
    """Whether `line` holds one person's full name and nothing else but a mark, a degree or "By"."""
    if len(line) > _LONGEST_LINE:
        return False
    name = _AFTER_A_NAME.sub("", _BY.sub("", line)).strip(" ,.;:")
    if len(name_words(name)) < 2 or _NOT_ONE_PERSON.search(name) is not None:
        return False
    known = (other for other in names if len(name_words(name)) <= len(name_words(other)) + 1)
    return any(same_person(name, other) for other in known) or reads_as_a_writer(natural_order(name))


def lines_under(blocks: Sequence[str], index: int, names: Collection[str], headings: Collection[str]) -> str:
    """The credential on the lines under the name at `index`; "" when there is none, or it may be another
    person's. `names` are the work's authors, and a line of `headings` opens the next part of the page."""
    if not is_a_name_line(blocks[index], names) or posts_stand_above(blocks, index, names):
        return ""
    kept: list[str] = []
    for line in blocks[index + 1 : index + 1 + 2 * _LINES]:
        if _AN_ADDRESS.match(line) is not None:
            continue
        said = credential_alone(_without_marks(line)) if _credential_on(line) else ""
        somebody_else = is_a_name_line(line, names) or opens_with_another(line)
        if not said or somebody_else or line in headings or len(kept) == _LINES:
            break
        if not any(one in said for one in kept):
            kept.append(said)
    return ", ".join(kept)


def opens_with_another(line: str) -> bool:
    """Whether a role's `line` may open with a person's name: "Ines Reed Professor of Law". A beat or a rank
    before the role is none: "Defense Industry Reporter"."""
    return opens_with_somebody(line) and not any(_A_FIELD.fullmatch(word) for word in line.split()[:2])


def posts_stand_above(
    blocks: Sequence[str], index: int, names: Collection[str], *, surely: bool = False
) -> bool:
    """Whether the name at `index` may stand in a list that prints each person's post over the name, so that
    the line under it is the next person's: the list opens with a post, or ends with a name.
    `surely`: both."""

    known = tuple(names)

    def kind(line: str) -> str:
        return _kind(line, known)

    if index + 1 == len(blocks) or kind(blocks[index + 1]) != "post":
        return False
    first = last = index
    while first and index - first < _NEAR and kind(blocks[first - 1]):
        first -= 1
    while last + 1 < len(blocks) and last - index < _NEAR and kind(blocks[last + 1]):
        last += 1
    several = any(
        kind(line) == "name" and not same_person(line, blocks[index]) for line in blocks[first : last + 1]
    )
    signs = (several and kind(blocks[first]) == "post", kind(blocks[last]) == "name")
    return all(signs) if surely else any(signs)


@lru_cache(maxsize=1024)
def _kind(line: str, names: tuple[str, ...]) -> str:
    """Whether `line` is a "name", or several, or a "post". Remembered, as each name on a page asks it of the
    lines around it."""
    if is_a_name_line(line, names) or len(people_in_one_string(line, at_commas=True)) > 1:
        return "name"
    return "post" if _credential_on(line) else ""


def after_the_name(line: str, name: str, others: Sequence[str]) -> str:
    """The post that `line` gives right after `name`, with no mark between the two; "" for one word, which may
    be the rest of a name."""
    if len(line) > 2 * _LONGEST_LINE:
        return ""
    found = PrintedNames(unmarked=(line,)).about(name, others)
    if said := next((said for said in found if len(said.split()) > 1), ""):
        return credential_alone(line[line.find(said) :], after_a_name=True)
    if not line.startswith(name):
        return ""
    place = _UNIVERSITY_OF.match(line, len(name))
    return credential_alone(place[1]) if place is not None else ""


def starred(blocks: Sequence[str], index: int, name: str, others: Sequence[str]) -> str:
    """The note whose star ends the byline at `index`, when one line of the page opens with that star.

    Who shares the star is read from the page, and not from the cite, which may leave a co-author out. Nobody
    may stand between the author and the star but the work's `others`. Where anybody else may share it, the
    note must speak of several people."""
    byline = blocks[index]
    star = _STAR.search(byline)
    if star is None or star.end() != len(byline.rstrip()) or len(byline) > _LONGEST_LINE:
        return ""
    mark = star[0]
    marked = (line for line in blocks if line.startswith(mark))
    notes = list(islice((line for line in marked if _CAPITAL.match(line, len(mark)) is not None), 2))
    at = byline.find(name)
    if len(notes) != 1 or at < 0:
        return ""
    before, after = _BY.sub("", byline[:at]), _AFTER_A_NAME.sub("", byline[at + len(name) : star.start()])
    between = [one for one in _BETWEEN_NAMES.split(after) if one.strip(" .")]
    if not all(any(same_person(one, other) for other in others) for one in between):
        return ""
    several = bool(between or _A_LETTER.search(before)) or any(
        line.rstrip().endswith(mark) and name not in line for line in blocks if line != notes[0]
    )
    words = _A_YEAR_TO_COME.sub("", re.split(r"(?<=[a-z)])\.\s", notes[0][len(mark) :].strip())[0])
    if several and _MANY.match(words) is None:
        return ""
    return credential_alone(words, of_one=not several)


def _credential_on(line: str) -> str:
    """The credential on `line`, whose own number and an address in parentheses are no part of it."""
    if len(line) > _LONGEST_LINE:
        return ""
    words = _without_marks(line)
    return (
        credential_in(words) if names_an_institution(words) or re.search(rf"\b{ROLE}\b", words, re.I) else ""
    )


def _without_marks(line: str) -> str:
    return re.sub(r"\s*\([^()\s]*@[^()\s]*\)", "", _A_NUMBER.sub("", line.strip()))

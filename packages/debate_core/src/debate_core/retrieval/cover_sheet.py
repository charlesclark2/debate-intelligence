"""A repository's cover sheet: what its recommended reference and its other lines both state (v1-e09-t88).

A repository puts a page of its own before a paper. It names the paper, and it gives a reference to it, under
"Recommended Citation" or in the form "Quell, M. (2018) Silt Rises. Harbor Review, 4 (2)".
:func:`read_cover_sheet` reads both. **A field is agreed only when the reference and another line of the
cover state the same thing** (the PM's ruling of 2026-12-28), and an agreed field is all that may be verified.
A value that one of them states alone is kept as a guess. A page with no such reference has no cover sheet.

* **Title:** the cover's title lines, whole, are the reference's title, whole. A subtitle that one of them
  lacks is a difference.
* **Authors:** the people on the lines under the title are the people before the title in the reference, all
  of them and in that order ("Quell, M." is "Mara Quell"). Who is a person is the web page's own rule
  (:func:`~debate_core.retrieval.author_line.people_on`), and who is the same person is
  :func:`~debate_core.retrieval.person_names.same_person`. An organization counts when the line right under
  the title is exactly the reference's author, and names an institution.
* **Year:** the one year the reference gives in brackets, or right after its authors, is the year of the
  cover's date line or copyright line, and no such line gives another.
* **Publication:** a journal the cover names is the one the reference gives a volume of, in full or in a law
  review's short form ("52 Harbor J. Int'l L. 73"), or a numbered series of papers. A shelf of the
  repository, "Faculty Publications. 45", has no volume or number and is never a publication.
"""

from __future__ import annotations

import re
from collections.abc import Iterator, Sequence
from dataclasses import dataclass, field
from itertools import pairwise
from typing import Final

from debate_core.retrieval.author_line import people_after_by, people_on
from debate_core.retrieval.author_names import natural_order
from debate_core.retrieval.page_title import folded, letters
from debate_core.retrieval.pdf_layout import PositionedLine
from debate_core.retrieval.person_names import (
    names_a_body,
    names_an_institution,
    names_nobody,
    reads_as_a_person,
    same_person,
)

__all__ = ["CoverSheet", "read_cover_sheet", "same_publication"]

_LABEL: Final = re.compile(
    r"\W*(?:(?:recommended|suggested|preferred)\s+(?:citation|reference)|(?:please\s+)?cite\s+(?:this\s+\w+\s+)?as|"
    r"how\s+to\s+cite(?:\s+this\s+\w+)?)\s*(?::\s*(?P<rest>.*)|$)",
    re.IGNORECASE,
)
_A_REPOSITORY: Final = re.compile(
    r"\brepository\b|\beprints?\b|\bURL for this (?:paper|item|article|thesis|work|version)\b", re.IGNORECASE
)
_YEAR: Final = r"(?:19|20)\d\d"
_BY_ITS_YEAR: Final = re.compile(rf"(?P<who>[^\W\d_][^()\d]*,[^()\d]+?)\s*\({_YEAR}\)\s+(?=\S)")
"""How a repository's own reference opens: "Quell, M. (2018) Silt Rises"."""
_ENDS_THE_REFERENCE: Final = re.compile(
    r"\W*(?:available\s+(?:at|from|online)\b|https?:|doi\b|this\s+\w+(?:\s+\w+)?\s+is\s+brought\b|follow\s+this\b)",
    re.IGNORECASE,
)
_ENDS_THE_NAMES: Final = re.compile(
    r"\W*(?:follow\s+this\s+and|part\s+of\s+the\b|abstract\b|summary\b|keywords\b|see\s+next\s+page\b)",
    re.IGNORECASE,
)
_NOT_EVERYONE: Final = re.compile(
    r"\bsee\s+next\s+page\s+for\s+additional\s+authors\b|\bet\s+al\b", re.IGNORECASE
)
_LINES_OF_A_TITLE: Final = 6
_LINES_OF_A_REFERENCE: Final = 8
_LINES_OF_NAMES: Final = 24
_FEWEST_LETTERS: Final = 6
_A_GAP: Final = 2.2
"""How far under a line, in its type sizes, the next one is no part of the same reference."""
_ONE_SIZE: Final = 0.05

_IN_BRACKETS: Final = re.compile(rf"\((?:[^()]*\D)?({_YEAR})\)")
_YEAR_AFTER_THE_NAMES: Final = re.compile(rf"\W({_YEAR})\W*$")
_MONTH: Final = (
    r"(?:january|february|march|april|may|june|july|august|september|october|november|december|"
    r"spring|summer|fall|autumn|winter)"
)
_DATE_LINE: Final = re.compile(
    rf"\W*(?:{_MONTH}\s+)?(?:\d{{1,2}},\s+)?(?:\d{{1,2}}[-/])?(?:\d{{1,2}}[-/])?({_YEAR})\W*", re.IGNORECASE
)
_COPYRIGHT_LINE: Final = re.compile(
    rf"(?:©|\(c\)|\bcopyright\b)[^\d]*({_YEAR})\b|©.*?\b({_YEAR})\W*$", re.IGNORECASE
)

_NAME: Final = r"(?P<name>[^\W\d_][^\d()\[\]\"“”]*?)"
_VOLUME_BEFORE: Final = re.compile(rf"\W*\d+\s+{_NAME}\s+\d+\b")
"""A law review's form: "52 Harbor J. Int'l L. 73"."""
_VOLUME_AFTER: Final = re.compile(
    rf"\W*{_NAME}\s*[:,]?\s*(?:\bvol(?:ume|\.)?\s*\d+|\d+\s*\(\s*\d+)", re.IGNORECASE
)
_A_SERIES: Final = re.compile(rf"\W*{_NAME},?\s+no\.?\s*\d", re.IGNORECASE)
_OF_PAPERS: Final = re.compile(r"\b(?:papers?|series|reports?)\W*$", re.IGNORECASE)
_NAMED_AS_ITS_JOURNAL: Final = (
    re.compile(r"\baccepted for inclusion in (?P<name>.+?) by an authorized\b", re.IGNORECASE),
    re.compile(
        r"\bpublished\s+(?:in\s+(?:a|its)\s+(?:\w+\s+){1,2}form\s+)?in\s+(?:the\s+)?(?-i:(?P<name>[A-Z][^.;:\[\](]{2,120}?))"
        r"\s*(?:[.;:\[(]|$|,?\s+(?:by|on|and\s+is)\s)",
        re.IGNORECASE,
    ),
)
_SMALL_WORDS: Final = frozenset(("a", "an", "and", "at", "for", "in", "of", "on", "the"))
_OPENS_A_QUOTE: Final = re.compile(r"[\"“‘']\W*$")
_CLOSES_A_QUOTE: Final = re.compile(r"[,.;:?!]?[\"”’']")
_AFTER_A_TITLE: Final = re.compile(
    rf"[.,;?!]?\s*(?:$|[(\[]|\d+\s+[^\W\d_]|{_YEAR}\b|vol(?:ume|\.)|in\s+[^\W\d_a-z]|available\b|https?:|doi\b)",
    re.IGNORECASE,
)
"""What may follow a title that stands in no quotation marks: its volume, its year or nothing. Other words may
be a subtitle that the cover leaves out."""
_BETWEEN_NAMES: Final = re.compile(r"\s*(?:[,;]\s*(?:and\b|&)?|\band\b|&)\s*", re.IGNORECASE)
_BETWEEN_PEOPLE: Final = re.compile(r"\s*(?:;|,?\s+and\s+|,?\s*&)\s*", re.IGNORECASE)
_SUFFIX: Final = re.compile(r"(?:jr|sr|ii|iii|iv)\.?", re.IGNORECASE)


@dataclass(frozen=True, slots=True)
class CoverSheet:
    """What a cover sheet states of its paper. `agreed` names the fields that two of its lines state."""

    reference: str
    title: str | None = None
    people: tuple[str, ...] = ()
    organization: str | None = None
    year: int | None = None
    publication: str | None = None
    agreed: frozenset[str] = field(default_factory=frozenset[str])
    names_everyone: bool = True
    """False when the cover says that it names only some of the authors."""


@dataclass(frozen=True, slots=True)
class _Line:
    text: str
    y: float
    size: float


def read_cover_sheet(lines: Sequence[PositionedLine]) -> CoverSheet | None:
    """The cover sheet that a first page's `lines` are, in the order it draws them; None for no cover."""
    page = _once_each(
        [_Line(" ".join(line.text.split()), line.y, line.font_size) for line in lines if line.text.strip()]
    )
    found = _reference_on(page)
    if found is None:
        return None
    reference, others = found
    return _Reading(reference, others).sheet()


def _once_each(page: list[_Line]) -> list[_Line]:
    """`page` with each line once. One repository draws its lines twice, its reference's label with them."""
    if not any(_LABEL.fullmatch(half) for line in page if (half := _half(line.text)) is not None):
        return page
    return [_Line(_half(line.text) or line.text, line.y, line.size) for line in page]


def _half(text: str) -> str | None:
    words = text.split()
    middle = len(words) // 2
    return " ".join(words[:middle]) if words and words[:middle] == words[middle:] else None


def _reference_on(page: Sequence[_Line]) -> tuple[str, list[_Line]] | None:
    """The page's reference to its own paper, and the page's other lines."""
    for at, line in enumerate(page):
        if (label := _LABEL.fullmatch(line.text)) is None:
            continue
        begins = at if label["rest"] else at + 1
        stop = _end_of_the_reference(page, begins)
        said = [label["rest"] or "", *(one.text for one in page[at + 1 : stop])]
        text = " ".join(filter(None, said))
        return (text, [*page[:at], *page[stop:]]) if text else None
    if not any(_A_REPOSITORY.search(line.text) for line in page):
        return None
    for at in range(len(page)):
        stop = _end_of_the_reference(page, at)
        text = " ".join(line.text for line in page[at:stop])
        opening = _BY_ITS_YEAR.match(text)
        if opening is not None and _listed_people(opening["who"]):
            return text, [*page[:at], *page[stop:]]
    return None


def _end_of_the_reference(page: Sequence[_Line], start: int) -> int:
    for at in range(start + 1, min(len(page), start + _LINES_OF_A_REFERENCE)):
        far = abs(page[at - 1].y - page[at].y) > _A_GAP * page[at - 1].size
        if far or _ENDS_THE_REFERENCE.match(page[at].text):
            return at
    return min(len(page), start + _LINES_OF_A_REFERENCE)


class _Reading:
    """One cover's reference, set against its other lines."""

    def __init__(self, reference: str, others: Sequence[_Line]) -> None:
        self._reference = reference
        self._others = others
        self._spelled = [(letter, place) for place, one in enumerate(reference) for letter in letters(one)]
        """The reference's letters, each with its place there."""
        self._agreed: set[str] = set()
        self._names_everyone = True

    def sheet(self) -> CoverSheet:
        title: str | None = None
        people: tuple[str, ...] = ()
        organization: str | None = None
        who, after = "", self._reference
        found = self._title_lines()
        if found is not None:
            at, stop, place = found
            title = _joined([line.text for line in self._others[at:stop]])
            who, after = self._reference[: place.start], self._reference[place.stop :]
            if self._is_the_whole_title(at, stop, who, after):
                self._agreed.add("title")
            people, organization = self._authors(stop, who)
        elif (opening := _BY_ITS_YEAR.match(self._reference)) is not None:
            who, after = self._reference[: opening.end()], self._reference[opening.end() :]
            people = _listed_people(opening["who"])
        year = self._year(who, after)
        publication, named_at = self._publication(after)
        if title is None and who:
            title = _title_before(after, named_at)
        return CoverSheet(
            self._reference,
            title,
            people,
            organization,
            year,
            publication,
            frozenset(self._agreed),
            self._names_everyone,
        )

    # Title ----------------------------------------------------------------------------------------

    def _title_lines(self) -> tuple[int, int, range] | None:
        """The lines that hold the title, and where it stands in the reference.

        Of the cover's lines that the reference repeats, the title is the first in the reference, unless that
        one is the author, which stands right under the title.
        """
        runs: list[tuple[int, int, range]] = []
        at = 0
        while at < len(self._others):
            stop, place = min(len(self._others), at + _LINES_OF_A_TITLE), None
            while stop > at and (place := self._place_of(at, stop)) is None:
                stop -= 1
            if place is not None:
                runs.append((at, stop, place))
            at = max(stop, at + 1)
        runs = [run for run in runs if not self._is_people(*run[:2]) and not self._is_a_volumes(run[2])]
        if not runs:
            return None
        first = min(runs, key=lambda run: run[2].start)
        above = next((run for run in runs if run[1] == first[0] and first[2].start == 0), None)
        return above or first

    def _place_of(self, at: int, stop: int) -> range | None:
        """Where the reference says the same as the lines from `at` up to `stop`, as whole words."""
        wanted = letters(" ".join(line.text for line in self._others[at:stop]))
        if len(wanted) < _FEWEST_LETTERS:
            return None
        spelled = self._spelled
        text = "".join(letter for letter, _ in spelled)
        start = text.find(wanted)
        while start >= 0:
            place = range(spelled[start][1], spelled[start + len(wanted) - 1][1] + 1)
            before, after = self._reference[: place.start][-1:], self._reference[place.stop :][:1]
            if not before.isalnum() and not after.isalnum():
                return place
            start = text.find(wanted, start + 1)
        return None

    def _is_people(self, at: int, stop: int) -> bool:
        return all(_people_on(line.text) for line in self._others[at:stop])

    def _is_a_volumes(self, place: range) -> bool:
        """Whether a journal's volume stands beside that place of the reference."""
        before, after = self._reference[: place.start], self._reference[place.start :]
        return re.search(r"\b\d+\s+$", before) is not None or (
            (volume := _VOLUME_AFTER.match(after)) is not None and volume.end("name") <= len(place)
        )

    def _is_the_whole_title(self, at: int, stop: int, before: str, after: str) -> bool:
        """Whether neither the cover nor the reference says more of the title than the other."""
        size, lines = self._others[at].size, self._others
        above, below = lines[at - 1] if at else None, lines[stop] if stop < len(lines) else None
        goes_on = [
            line
            for line, beside in ((above, lines[at]), (below, lines[stop - 1]))
            if line is not None
            and abs(line.size - size) <= _ONE_SIZE * size
            and abs(line.y - beside.y) <= _A_GAP * size
            and not _people_on(line.text)
            and letters(line.text) != letters(before)
        ]
        if goes_on:
            return False
        if _OPENS_A_QUOTE.search(before):
            return _CLOSES_A_QUOTE.match(after) is not None
        if _AFTER_A_TITLE.match(after):
            return True
        rest = after.lstrip(" .,;").split("(")[0]
        in_capitals = rest.isupper() and not any(line.text.isupper() for line in lines[at:stop])
        _, named_at = self._publication(after, note=False)
        return in_capitals or (named_at is not None and not letters(after[:named_at]))

    # Authors --------------------------------------------------------------------------------------

    def _authors(self, start: int, stated: str) -> tuple[tuple[str, ...], str | None]:
        """The people on the lines under the title, or the organization there; agreed when `stated`, what the
        reference has before the title, says the same."""
        who = _without_its_year(stated)
        people: list[str] = []
        under = self._others[start : start + _LINES_OF_NAMES]
        self._names_everyone = not any(map(_NOT_EVERYONE.search, (who, *(line.text for line in under))))
        for line in under:
            if _ENDS_THE_NAMES.match(line.text):
                break
            people += [name for name in _people_on(line.text) if name not in people]
        if people:
            if self._names_everyone and _names_exactly(who, people):
                self._agreed.add("authors")
            return tuple(people), None
        first = under[0].text if under else ""
        if first and letters(first) == letters(who) and _names_an_organization(first):
            self._agreed.add("authors")
            return (), first
        return (), None

    # Year -----------------------------------------------------------------------------------------

    def _year(self, who: str, after: str) -> int | None:
        years = {match[1] for part in (who, after) for match in _IN_BRACKETS.finditer(part)}
        if not years and (match := _YEAR_AFTER_THE_NAMES.search(who)) is not None:
            years = {match[1]}
        if len(years) != 1:
            return None
        year = years.pop()
        shown = {
            next(filter(None, match.groups()))
            for line in self._others
            if (match := _DATE_LINE.fullmatch(line.text) or _COPYRIGHT_LINE.search(line.text)) is not None
        }
        if shown == {year}:
            self._agreed.add("year")
        return int(year)

    # Publication ----------------------------------------------------------------------------------

    def _publication(self, after: str, *, note: bool = True) -> tuple[str | None, int | None]:
        """The paper's publication, and where the reference, from its title's end on, names it."""
        named = _VOLUME_BEFORE.match(after) or _A_SERIES.match(after)
        of_a_series = named is not None and named.re is _A_SERIES
        if of_a_series and named is not None and _OF_PAPERS.search(named["name"]) is None:
            named = None
        said = after[named.start("name") : named.end("name")] if named is not None else None
        for name in self._names_of_journals():
            if said is not None and named is not None and self._is_named(name, said, of_a_series=of_a_series):
                if note:
                    self._agreed.add("publication")
                return name, named.start("name")
            if (place := _volume_of(name, after)) is not None:
                if note:
                    self._agreed.add("publication")
                return name, place
        if said is None or named is None or "." in said or not note:
            return None, None
        return said.strip(" ,"), named.start("name")

    def _names_of_journals(self) -> Iterator[str]:
        """What the cover's lines may name as the publication: in a sentence of the repository's, or on a
        line, or two, of its own."""
        text = " ".join(line.text for line in self._others)
        for form in _NAMED_AS_ITS_JOURNAL:
            yield from (match["name"].strip(" ,") for match in form.finditer(text))
        for line in self._others:
            yield line.text
        for line, below in pairwise(self._others):
            yield f"{line.text} {below.text}"

    def _is_named(self, name: str, said: str, *, of_a_series: bool) -> bool:
        if same_publication(name, said):
            return True
        # A series may stand after its university, which the cover names as well.
        words = said.split()
        cover = {folded(word).strip(".,") for line in self._others for word in line.text.split()}
        return of_a_series and any(
            same_publication(name, " ".join(words[at:]))
            and all(folded(word).strip(".,") in cover for word in words[:at])
            for at in range(1, len(words))
        )


# --------------------------------------------------------------------------------------------
# Names
# --------------------------------------------------------------------------------------------


def _people_on(line: str) -> tuple[str, ...]:
    return people_after_by(line) or people_on(line, a_byline=True)


def _names_an_organization(text: str) -> bool:
    return names_an_institution(text) or names_a_body(text) or names_nobody(text)


def _without_its_year(who: str) -> str:
    return re.sub(rf"\W*\(?{_YEAR}\)?\W*$", "", who).strip(" ,.;:\"“‘'")


def _names_exactly(who: str, people: Sequence[str]) -> bool:
    """Whether `who` names `people`, each once, in their order and nobody else: "Quell, Mara, and Tobin
    Asher"."""
    parts = [part for part in _BETWEEN_NAMES.split(who) if part and not _SUFFIX.fullmatch(part)]
    at = 0
    for person in people:
        if at < len(parts) and " " in parts[at] and same_person(parts[at], person):
            at += 1
        elif at + 1 < len(parts) and same_person(f"{parts[at + 1]} {parts[at]}", person):
            at += 2
        else:
            return False
    return at == len(parts)


def _listed_people(who: str) -> tuple[str, ...]:
    """The people a repository's reference lists, surnames first; nobody when one of them can't be read."""
    people = tuple(part.strip(" ,") for part in _BETWEEN_PEOPLE.split(who) if part.strip(" ,"))
    return people if all(reads_as_a_person(natural_order(name)) for name in people) else ()


# --------------------------------------------------------------------------------------------
# Titles and journals
# --------------------------------------------------------------------------------------------


def _joined(lines: Sequence[str]) -> str:
    text = ""
    for line in lines:
        text += line if not text or text.endswith("-") else f" {line}"
    return text


def _title_before(after: str, named_at: int | None) -> str | None:
    """The title that opens `after`: up to its journal, or to the end of its first sentence."""
    if named_at:
        title = after[:named_at]
    else:
        end = re.search(r"[.?!](?=\s+[\[A-Z]|\s*$)", after)
        title = after[: end.start()] if end is not None else ""
    return title.strip(" ,.;") or None


def _volume_of(name: str, after: str) -> int | None:
    """Where `after` names the journal `name` in full with a volume after it."""
    for start in re.finditer(re.escape(name.split()[0]), after, re.IGNORECASE) if name.split() else ():
        match = _VOLUME_AFTER.match(after, start.start())
        if (
            match is not None
            and match.start("name") == start.start()
            and same_publication(name, match["name"])
        ):
            return start.start()
    return None


def same_publication(name: str, said: str) -> bool:
    """Whether `said` is the publication `name`, in full or shortened: "Harbor J. Int'l L." is the Harbor
    Journal of International Law."""
    words = [word for word in re.findall(r"[^\W_]+", folded(name)) if word not in _SMALL_WORDS]
    short = [
        part for part in re.findall(r"[^\W_]+(?:'[^\W_]+)?\.?", folded(said)) if part not in _SMALL_WORDS
    ]
    return bool(words) and len(words) == len(short) and all(map(_is_short_for, short, words))


def _is_short_for(short: str, word: str) -> bool:
    bare = short.rstrip(".")
    if bare == word or f"{bare}s" == word:
        return True
    if short == bare and "'" not in short:
        return False
    rest = iter(word)
    return bare[0] == word[0] and all(letter in rest for letter in bare if letter != "'")

"""The line under an article's title that names its authors (v1-e09-t59, v1-e09-t72, v1-e09-t92,
v1-e09-t94).

A page's metadata may name whoever runs the site, or nobody. The line a reader sees under the title ("By Mara
Quell", or "Authors:" with the names on the next line) names who wrote the article. :func:`read_author_line`
reads that line, and :mod:`debate_core.application.credited_authors` says when it is the cite's author. It is
read only where nothing else can be meant (the PM's rulings of 2026-12-26 and 2026-12-28):

* **With the article's own title, before its text.** It is looked for in the page's own column, outside
  menus, sidebars and boxes about other articles, from the title to the first paragraph of text or the next
  article's title. An element classed "author" anywhere else is not read.
* **Not when it is another article's.** The next line opens that article, or the line shares a box with a link
  to it (:meth:`~debate_core.retrieval.author_place.AuthorPlaces.opens_anothers_entry`): it is not used at
  all.
* **Every name on it is a person's full name.** One that is not ("Staff", a date, a link's text, the site)
  makes the whole line unreadable, and so does a body whose name looks like a person's ("Associated Press",
  "Human Rights Watch": :func:`names_a_body`). A role or an institution after the names is no name ("By Mara
  Quell, Staff Writer"), and ends them; so does a whole day ("By Mara Quell May 4, 2026", `v1-e09-t87`). A
  footnote's mark after a name comes off. "By Mara Quell Staff Writer", with that space or without it, ends
  its names in the same way (:mod:`~debate_core.retrieval.joined_by`). After "By", "Mara Dean" and "Mara
  Judge" are people, though a dean is a role. The staff beside a person is nobody ("By Mara Quell and Staff"),
  and so is an agency or a listed place behind a comma ("By Mara Quell, Associated Press").
* **A place or a subject before a role is nobody**, "By Hong Kong Correspondent" (`v1-e09-t94`). Any two words
  and a role are :attr:`AuthorLine.before_a_role`, since no list holds every place.
* **A line may begin with its day**: "May 3, 2026 | By Mara Quell". It may only say who posted the article, so
  any other line that names people comes before it, and one that names somebody else puts that line in doubt.
  "Updated May 9, 2026 by Mara Quell", with no bar, is not read.
* **Only the first such line counts.** A later "By ..." may be whoever introduces the article. A line that
  names only the body the metadata names is passed over ("By Harbor Newssource"), and "A guest post by" counts
  only when it names people.

:attr:`AuthorLine.doubt` says why a readable line may not be the whole answer, and such a line never verifies
an author: a further name stands with it, or something says somebody else wrote the article. "Reviewed by"
does, because the author of the book under review is named the same way. "Medically reviewed by", "Edited by"
and "Photos by" do not.

:func:`labelled_editors` reads whom the page itself calls its editor: "Edited by ...", "Editor: ...". A bio
that says somebody edits something is not such a label. :func:`labelled_otherwise` reads its reviewers,
translators and photographers too.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Iterator, Sequence
from dataclasses import dataclass, replace
from typing import Final

from debate_core.retrieval.author_names import natural_order
from debate_core.retrieval.author_place import AuthorPlaces
from debate_core.retrieval.joined_by import (
    A_DAY_AFTER_A_NAME,
    A_DAY_BEFORE_BY,
    names_it_may_give,
    words_before_a_role,
)
from debate_core.retrieval.json_ld import reviewed_authors
from debate_core.retrieval.own_column import PageLine
from debate_core.retrieval.page_title import the_title_line
from debate_core.retrieval.person_names import (
    is_the_staff,
    name_words,
    names_a_beat,
    names_a_body,
    reads_as_a_person,
    reads_as_a_writer,
    same_person,
    states_an_office,
)

__all__ = [
    "AuthorLine",
    "Bodies",
    "before_the_text",
    "is_a_book_review",
    "labelled_editors",
    "labelled_otherwise",
    "labels_another",
    "only_behind_a_comma",
    "people_after_by",
    "people_marked",
    "people_on",
    "read_author_line",
    "says_another_wrote_it",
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
_BY_AFTER_A_DAY: Final = re.compile(rf"\W*{A_DAY_BEFORE_BY}by\b\s*:?\s*(?P<rest>.*)", re.IGNORECASE)
"""A byline that begins with its day: "May 3, 2026 | By Mara Quell" (`v1-e09-t92`)."""
_GUEST_POST_BY: Final = re.compile(
    r"\W*(?:an?\s+)?guest\s+(?:post|essay|column|article|contribution)\s+by\b\s*:?\s*(?P<rest>.*)",
    re.IGNORECASE,
)
_AUTHORS: Final = re.compile(r"\W*author(?P<many>s|\(s\))?\s*:\s*(?P<rest>.*)", re.IGNORECASE)
_EDITED: Final = re.compile(
    r"\W*(?:edited\s+by\b\s*:?|(?:[a-z]+\s+)?editors?(?:[\s-]in[\s-]chief)?\s*:)\s*(?P<rest>.*)",
    re.IGNORECASE,
)
_OTHERWISE: Final = re.compile(
    r"\W*(?:(?:[a-z]+(?:ly)?[\s-]+)?(?:reviewed|checked|translated|translation|photographed|illustrated)|"
    r"(?:photos?|photographs?|photography|images?|illustrations?|graphics?))\s+by\b\s*:?\s*(?P<rest>.*)",
    re.IGNORECASE,
)
_OTHERS: Final = (_EDITED, _OTHERWISE)
_ANOTHER_WROTE_IT: Final = re.compile(
    r"(?<!medically )\breview(?:ed)?\s+by\b|\binterview(?:ed)?\s+by\b|\bas\s+told\s+to\b|"
    r"\badapted\s+from\b|\bexcerpted\s+from\b",
    re.IGNORECASE,
)
_BOOK_REVIEW: Final = re.compile(r"\bbook[\s-]+reviews?\b", re.IGNORECASE)
_AFTER_THE_NAMES: Final = re.compile(rf"\s*[|·•/]\s*|\s+[-–—]\s+|{A_DAY_AFTER_A_NAME}", re.IGNORECASE)
"""What sets the names off from the rest of their line: "By Mara Quell | Harbor News", or a whole day."""
_BETWEEN_NAMES: Final = re.compile(r"\s*(?:,\s*and\b|,|\band\b|&)\s*", re.IGNORECASE)
_AND: Final = re.compile(r"\band\b|&", re.IGNORECASE)
_GOES_ON: Final = re.compile(r"(?:,|\band|&)\s*$", re.IGNORECASE)
_GOES_ON_WITH: Final = re.compile(r"(?:,|&|and\b)", re.IGNORECASE)
_LETTERS_AFTER_A_NAME: Final = re.compile(
    r"(?:jr|sr|ii|iii|iv|ph\.?d|m\.?d|j\.?d|esq|m\.?a|m\.?s|m\.?sc|m\.?p\.?h|r\.?n)\.?", re.IGNORECASE
)
_PART_OF_A_NAME: Final = ("jr", "sr", "ii", "iii", "iv")
_CAPITALIZED: Final = re.compile(r"[^\W\d_a-z][\w.'’-]*(?:\s+[^\W\d_a-z][\w.'’-]*)+")
"""Words in a row that begin with capitals, as a second name does among other words: "with Tobin Asher"."""
_WITH: Final = re.compile(r"^\W*(?:with|and)\s+", re.IGNORECASE)
_FOOTNOTE_MARKS: Final = "*†‡§¶\u00b9\u00b2\u00b3\u2074\u2075\u2076\u2077\u2078\u2079"
"""Marks a journal sets after a name: "Mara Quell*". A plain digit may be part of something else."""


@dataclass(frozen=True, slots=True)
class AuthorLine:
    """A page's author line as it stands, and the people it names; nobody when it cannot be trusted."""

    text: str
    names: tuple[str, ...]
    doubt: str | None = None
    """Why the names may not be all of the article's authors, or not its authors at all; such a line never
    verifies them (`v1-e09-t72`). None when nothing speaks against them."""
    may_name: tuple[tuple[str, ...], ...] = ()
    """The people of each way to read a line, when nothing shows which is meant: "BYRON QUELL"
    (`v1-e09-t87`), "By Mara QuellHarbor" (`v1-e09-t91`), "By Mara Quell in Port City" (`v1-e09-t92`). They
    are credited by none of them. One way with nobody in it says that the line is a place's or a subject's,
    "By Hong Kong Correspondent" (`v1-e09-t94`)."""
    before_a_role: bool = False
    """Whether the line is two words and a role, "By Harbor Silt Correspondent". The words may be what the
    role is about, so they take the place of no other name (the PM's ruling, `v1-e09-t94`)."""
    behind_a_comma: tuple[str, ...] = ()
    """Those of the line that only a comma adds, who may be an outlet (:func:`only_behind_a_comma`)."""


def read_author_line(
    lines: Sequence[PageLine],
    title: str | None,
    *,
    bodies: Iterable[str] = (),
    places: AuthorPlaces | None = None,
) -> AuthorLine | None:
    """The first author line under `title` in a page's own `lines`; None when there is none. `bodies` are
    the site's and any organization's names, which are nobody's. `places` are the places of the same page's
    lines, by which another article's line is known.

    A line whose "By" may be joined to a name (:attr:`PageLine.may_say`) is no author line, and one beside
    it is in doubt. One whose names may go on into the next words is read as an author line that names
    nobody."""
    start = the_title_line([line.text for line in lines], title)
    if start is None and places is not None:
        start = places.title_line
    if start is None:
        return None
    not_people = Bodies(bodies)
    under = before_the_text(lines, start)
    found = _first_author_line(lines, start, under, not_people, places)
    for line in under:
        by = next(
            filter(None, (_BY.fullmatch(way) or _BY_AFTER_A_DAY.fullmatch(way) for way in line.may_say)), None
        )
        if by is None or line.text in not_people:
            continue
        if not (people := people_on(by["rest"], not_people, a_byline=True)):
            continue
        if found is None or not found.names:
            return AuthorLine(line.text, (), may_name=(people, people_on(line.text, not_people)))
        return replace(found, doubt=found.doubt or "a second line may say By")
    return found


def _first_author_line(
    lines: Sequence[PageLine],
    start: int,
    under: Sequence[PageLine],
    not_people: Bodies,
    places: AuthorPlaces | None,
) -> AuthorLine | None:
    """The first line of `under`, the lines after the title at `start`, that names the author. One that begins
    with its day may only say who posted the article, so any other line comes before it."""
    a_bodys: AuthorLine | None = None
    after_a_day: AuthorLine | None = None
    for offset, line in enumerate(under):
        if line.as_printed in not_people:
            continue
        below = lines[start + 2 + offset : start + 1 + _LINES_READ]
        found = _line_on(line.text, [other.text for other in below], not_people)
        if found is None:
            continue
        stated, last = found
        first = start + 1 + offset
        printed = " ".join(one.as_printed for one in (line, *below[:last]))
        stated = replace(stated, before_a_role=_is_two_words_and_a_role(printed, stated.names))
        if any(other.may_say for other in (line, *below[:last])):
            stated = AuthorLine(stated.text, (), may_name=_each_reading(line, below, stated, not_people))
        elif last == 0 and line.quoted != line.text:
            stated = replace(stated, text=line.quoted)
        own = range(offset, offset + last + 1)
        if _BY_AFTER_A_DAY.fullmatch(line.text) is not None:
            anothers = places is not None and places.opens_anothers_entry(first, first + last, stated.names)
            if after_a_day is None and not anothers and (stated.names or stated.may_name):
                after_a_day = replace(stated, doubt=_doubt(stated, under, own, not_people))
            continue
        if not stated.names and a_bodys is None and _names_only_a_body(line.text, not_people):
            a_bodys = stated
            continue
        if not stated.names:
            return a_bodys or stated
        if places is not None and places.opens_anothers_entry(first, first + last, stated.names):
            return a_bodys or after_a_day
        doubt = _doubt(stated, under, own, not_people)
        if after_a_day is not None and not _are_all_on(after_a_day.names, stated.names):
            doubt = doubt or "a line with its day says By"
        return replace(stated, doubt="a second line says By" if a_bodys else doubt)
    return after_a_day or a_bodys


def _is_two_words_and_a_role(printed: str, names: Sequence[str]) -> bool:
    """Whether a line that the page has as `printed` says no more of who wrote the article than the two words
    of `names` and a role right after them."""
    if len(names) != 1:
        return False
    before, name, after = printed.partition(names[0])
    return bool(name) and not states_an_office(before) and words_before_a_role(name + after) == name


def _are_all_on(names: Iterable[str], line: Iterable[str]) -> bool:
    return all(any(same_person(name, other) for other in line) for name in names)


def _each_reading(
    line: PageLine, below: Sequence[PageLine], stated: AuthorLine, not_people: Bodies
) -> tuple[tuple[str, ...], ...]:
    """Whom an unclear `line` names with the shortest names it may give, with the longest, and as `stated`;
    nobody when it is a body's own name ("By Harbor Fisheries Council")."""
    if _names_only_a_body(line.as_printed, not_people):
        return ()
    found: list[tuple[str, ...]] = []
    for way in (0, -1):
        said = [one.may_say[way] if one.may_say else one.text for one in (line, *below)]
        if (read := _line_on(said[0], said[1:], not_people)) is not None:
            found += read[0].may_name or (read[0].names,)
    return (*found, stated.names)


def before_the_text(lines: Sequence[PageLine], title_line: int) -> Sequence[PageLine]:
    """The `lines` between the title and the article's text, or another article's title."""
    under = lines[title_line + 1 : title_line + 1 + _LINES_READ]
    long_lines = 0
    for index, line in enumerate(under):
        long_lines += len(line.text) > _STANDFIRST_CHARS
        if line.leads_elsewhere or len(line.text) > _TEXT_CHARS or long_lines > 1:
            return under[:index]
    return under


def is_a_book_review(headings_and_links: Iterable[str], json_ld: Iterable[str], names: Sequence[str]) -> bool:
    """Whether a page is a review of a book, whose author stands under the title as its own would: one of the
    `headings_and_links` of the article's own column says "book review", or its typed data gives a review of a
    work by one of `names`."""
    if any(_BOOK_REVIEW.search(text) for text in headings_and_links):
        return True
    return any(same_person(author, name) for author in reviewed_authors(json_ld) for name in names)


def says_another_wrote_it(text: str) -> bool:
    """Whether a line says somebody besides the person named wrote the article: "Reviewed by", "As told
    to"."""
    return _ANOTHER_WROTE_IT.search(text) is not None


class Bodies:
    """Names on a page that are nobody's: the site's, and those the metadata gives an organization."""

    def __init__(self, names: Iterable[str]) -> None:
        self._names = {_without_the(name) for name in names if name.strip()}

    def __contains__(self, name: str) -> bool:
        return _without_the(name) in self._names

    def hold(self, said: str) -> bool:
        """Whether `said` is one of them, or one's first word, as an outlet signs its service's stories."""
        stated = _without_the(said)
        return bool(stated) and any(name == stated or name.startswith(f"{stated} ") for name in self._names)


def _names_only_a_body(text: str, not_people: Bodies) -> bool:
    match = _BY.fullmatch(text)
    return match is not None and match["rest"].strip() in not_people


def _line_on(text: str, rest: Sequence[str], not_people: Bodies) -> tuple[AuthorLine, int] | None:
    """The author line `text` opens, and how many of the lines after it (`rest`) it goes on for."""
    if (byline := _BY.fullmatch(text) or _BY_AFTER_A_DAY.fullmatch(text)) is not None:
        return _line(byline, *_listed(byline["rest"], rest, many=False), not_people)
    if (label := _AUTHORS.fullmatch(text)) is not None:
        many = label["many"] is not None
        return _line(label, *_listed(label["rest"], rest, many=many), not_people)
    if (guest := _GUEST_POST_BY.fullmatch(text)) is not None:
        line, last = _line(guest, *_listed(guest["rest"], rest, many=False), not_people)
        return (line, last) if line.names else None
    return None


def _line(opening: re.Match[str], listed: str, last: int, not_people: Bodies) -> tuple[AuthorLine, int]:
    names = people_on(listed, not_people, a_byline=True)
    text = f"{opening.string[: opening.start('rest')].strip()} {listed}".strip()
    if any(name in not_people for name in names):
        return AuthorLine(text, ()), last
    may_name = () if names or listed in not_people else _may_name(listed) or names_it_may_give(listed)
    return AuthorLine(text, names, may_name=may_name, behind_a_comma=only_behind_a_comma(listed)), last


def _may_name(listed: str) -> tuple[tuple[str, ...], ...]:
    """The people on a list that credits nobody though it begins with a full name: before a comma and
    something unknown ("Mara Quell, Harbor Times"), or with another writer after a role ("Mara Quell, Staff
    Writer, and Tobin Asher, Editor")."""
    names = _AFTER_THE_NAMES.split(listed, maxsplit=1)[0].strip()
    items = _BETWEEN_NAMES.split(names)
    people = tuple(item for item in items if reads_as_a_writer(item))
    if not people or people[0] != items[0]:
        return ()
    described = False
    for separator, item in zip(_BETWEEN_NAMES.findall(names), items[1:], strict=True):
        after_an_and = _AND.search(separator) is not None
        if (described and item in people) if after_an_and else not (item in people or states_an_office(item)):
            return (people,)
        described = described or states_an_office(item)
    return ()


def _doubt(line: AuthorLine, under: Sequence[PageLine], own: range, not_people: Bodies) -> str | None:
    """What stands between the title and the text that speaks against `line`, on the lines `own` of
    `under`."""

    def another(names: Iterable[str]) -> bool:
        return any(
            person not in not_people and not any(same_person(person, name) for name in line.names)
            for person in names
        )

    said = [other.text for other in under]
    if any(map(says_another_wrote_it, said)):
        return "the page says somebody else wrote it"
    after_its_day = _BY_AFTER_A_DAY.fullmatch(line.text)
    beside = line.text if after_its_day is None else after_its_day["rest"]
    for name in line.names:
        beside = beside.replace(name, "|")
    if another(filter(reads_as_a_person, _CAPITALIZED.findall(beside))):
        return "a further name stands on the line"
    for text in said[own.stop :]:
        again = _BY.fullmatch(text)
        after_its_day = _BY_AFTER_A_DAY.fullmatch(text)
        said_by = again or after_its_day
        named = people_on(said_by["rest"] if said_by is not None else _WITH.sub("", text), not_people)
        if again is not None and (not named or another(named)):
            return "a second line says By"
        if another(named):
            return "a further name stands under the line"
    return None


def _listed(stated: str, below: Sequence[str], *, many: bool) -> tuple[str, int]:
    """What follows the label on its own line (`stated`), or on the lines `below` it: one, or as many as it
    says there are ("Authors:"), or as the names go on ("Mara Quell and"); and how many lines that took."""
    listed = [stated] if stated.strip() else []
    waiting = list(below)
    while waiting and (
        not listed
        or _GOES_ON.search(listed[-1]) is not None
        or _GOES_ON_WITH.match(waiting[0]) is not None
        or (many and not stated.strip() and bool(people_on(waiting[0])))
    ):
        listed.append(waiting.pop(0))
    return re.sub(r"(?:\s*,)+\s*", ", ", ", ".join(listed)).strip(), len(below) - len(waiting)


def people_on(listed: str, not_people: Bodies | None = None, *, a_byline: bool = False) -> tuple[str, ...]:
    """The people a list names; nobody when one of its names is no person's, or when a name stands after a
    role, where it may be a place. Letters after a name are no name: "Mara Quell, PhD, and Tobin Asher". In
    `a_byline` "Mara Dean" is a name, first on the list or after an "and"."""
    names = _AFTER_THE_NAMES.split(listed, maxsplit=1)[0].strip()
    items = (
        [natural_order(name.strip()) for name in names.split(";")]
        if ";" in names
        else _BETWEEN_NAMES.split(names)
    )
    separators = ["and", *_BETWEEN_NAMES.findall(names)]
    after_an_and = [_AND.search(one) is not None for one in separators]
    people: list[str] = []
    described = False
    for index, item in enumerate(stated.rstrip(_FOOTNOTE_MARKS) for stated in items):
        may_be_an_office = a_byline and ";" not in names and after_an_and[index] and not described
        reads_as_one = reads_as_a_writer if may_be_an_office else reads_as_a_person
        if not item or (people and _LETTERS_AFTER_A_NAME.fullmatch(item)):
            continue
        an_outlet = not_people is not None and not_people.hold(item)
        if reads_as_one(item) and not (people and an_outlet):
            if described:
                return ()
            people.append(item)
        elif people and (
            described or an_outlet or states_an_office(item) or _is_nobodys(item, separators[index])
        ):
            described = True
        else:
            return ()
    return tuple(dict.fromkeys(people))[:_NAMES_READ]


def people_after_by(text: str) -> tuple[str, ...]:
    """The people a line that starts "By" names, by :func:`people_on`; nobody for any other line."""
    said_by = _BY.fullmatch(text)
    return people_on(said_by["rest"], a_byline=True) if said_by is not None else ()


def people_marked(text: str, not_people: Bodies) -> tuple[str, ...]:
    """The people an element marked as an author's lists: its first name, and each full name behind a comma or
    an "and" up to the first entry that is none ("Mara Quell, Tobin Asher, Associated Press"); nobody when it
    begins with no full name, or lists nothing. So a writer behind a role is not read: "Mara Quell, Staff
    Writer, and Tobin Asher". One name is a list when an outlet is set off from it: "Mara Quell | Associated
    Press"."""
    names, *set_off = (part.strip() for part in _AFTER_THE_NAMES.split(text, maxsplit=1))
    if ";" in names:
        people = tuple(natural_order(name.strip()) for name in names.split(";") if name.strip())
        return people if len(people) > 1 and all(map(reads_as_a_person, people)) else ()
    names = names.rstrip(" -–—")
    first, *others = (item.strip().rstrip(_FOOTNOTE_MARKS) for item in _BETWEEN_NAMES.split(names))
    before_an_outlet = any(not_people.hold(part) or names_a_body(part) for part in set_off)
    if (
        not (others or before_an_outlet)
        or not reads_as_a_writer(_without_letters(first))
        or (others and others[0].strip(".").casefold() in _PART_OF_A_NAME)
    ):
        return ()
    found = [first]
    for separator, item in zip(_BETWEEN_NAMES.findall(names), others, strict=True):
        if _LETTERS_AFTER_A_NAME.fullmatch(item):
            continue
        reads_as_one = reads_as_a_writer if _AND.search(separator) is not None else reads_as_a_person
        if not_people.hold(item) or not reads_as_one(_without_letters(item)):
            break
        found.append(item)
    return tuple(dict.fromkeys(found))[:_NAMES_READ]


def only_behind_a_comma(listed: str) -> tuple[str, ...]:
    """The people `listed` names after its first with nothing but a comma before them, where a name's outlet
    stands too: "Silt Tides" in "Mara Quell, Silt Tides". Nobody when it has an "and" or a semicolon, which
    show that it is a list of writers."""
    names = _AFTER_THE_NAMES.split(listed, maxsplit=1)[0]
    if ";" in names or _AND.search(names) is not None:
        return ()
    return tuple(item.strip().rstrip(_FOOTNOTE_MARKS) for item in names.split(",")[1:])


def _without_letters(name: str) -> str:
    """`name` without the letters after it: "Tobin Asher" for "Tobin Asher III"."""
    before, _, last = name.rpartition(" ")
    return before if _LETTERS_AFTER_A_NAME.fullmatch(last) is not None else name


def _is_nobodys(item: str, separator: str) -> bool:
    """Whether an entry after a name is the staff ("and Staff", "and Harbor News Staff"), or a body or a place
    behind a comma, where the name's outlet stands: "Mara Quell, Associated Press"."""
    behind_a_comma = _AND.search(separator) is None
    return is_the_staff(item) or (behind_a_comma and (names_a_body(item) or names_a_beat(item)))


def _without_the(body: str) -> str:
    return body.casefold().strip().removeprefix("the ")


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
    return _once(_labelled(lines, _EDITED))


def labelled_otherwise(lines: Sequence[PageLine]) -> tuple[str, ...]:
    """The people the page itself labels its editor, reviewer, translator or photographer."""
    return _once((*_labelled(lines, _EDITED), *_labelled(lines, _OTHERWISE)))


def labels_another(lines: Sequence[PageLine], index: int) -> bool:
    """Whether line `index` stands under a label for an editor, a reviewer, a translator or a photographer."""
    above = lines[index - 1].text if index else ""
    return any(
        one.fullmatch(lines[index].text) is not None
        or ((label := one.fullmatch(above)) is not None and not label["rest"].strip())
        for one in _OTHERS
    )


def _labelled(lines: Sequence[PageLine], label: re.Pattern[str]) -> Iterator[str]:
    for index, line in enumerate(lines):
        if len(line.text) < _TEXT_CHARS and (match := label.fullmatch(line.text)) is not None:
            listed, _ = _listed(
                match["rest"], [below.text for below in lines[index + 1 : index + 3]], many=False
            )
            yield from people_on(listed)


def _once(names: Iterable[str]) -> tuple[str, ...]:
    return tuple(dict.fromkeys(names))[:_NAMES_READ]

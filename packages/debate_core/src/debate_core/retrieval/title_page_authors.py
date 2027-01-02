"""The author whom a PDF's first pages print with its title, where no byline names anybody (v1-e09-t105).

A paper often sets its author's name under its title with no "By" on the same line, or with "by" on a line of
its own. :func:`read_title_page_authors` reads such a name by where it stands, and only as the last resort: a
caller with an author from any other rule keeps that one. What it finds is a guess from how the page looks.

## When a name is the author's

A missing author is better than a wrong one, so all of this must hold on one of the first pages:

* **It stands directly under the work's title** (:func:`_title_over`): nothing is between them but "by", a
  rule or "A Thesis Presented". The title is the largest type above the name, or the first thing on its page.
* **It is the work's own title, and no heading inside it** (:func:`_is_the_works`): a report's second page may
  set "Who We Are Today" over its president's name. After the first page, an earlier page or the file must
  give the same title. A heading that says what a page is, such as "Message from the President", never counts.
* **The page says who the person is** (:func:`~debate_core.retrieval.printed_credentials.credentials_on`,
  `v1-e09-t102`): a marked note, a place, a post or a thesis's heading goes with every name on the list, or
  the page lists the authors' institutions by their marks. With one name left over, nobody is named.
* **It is a person.** "Coastal Futures" over "Harbor Institute" is shaped as an author and a place. So unless
  "by" stands before the name, something else must show a person (:func:`_is_shown_to_be_a_person`): a post or
  a degree, an initial, the surname printed first elsewhere, or an e-mail address made of the name.
* **Nobody else may be meant.** A label of another part near the name, such as an editor's, an adviser's or a
  speaker's, a second name below it in the same type, a review, a letter and a title that goes on into the
  name each leave it with nobody. So do two pages that name different people.
"""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Final

from debate_core.retrieval.author_line import says_another_wrote_it
from debate_core.retrieval.author_names import natural_order
from debate_core.retrieval.carried_on_lines import goes_on_with_by
from debate_core.retrieval.page_title import folded, is_the_title, letters, title_forms
from debate_core.retrieval.pdf_layout import PdfPageText
from debate_core.retrieval.person_names import ROLE, name_words, same_person
from debate_core.retrieval.printed_credentials import (
    PrintedPerson,
    PrintedRow,
    credentials_on,
    gives_a_credential,
    gives_a_degree,
    gives_a_post,
    is_a_legend_of_authors,
    opens_a_thesis_statement,
    page_rows,
)

__all__ = ["read_title_page_authors", "same_people"]

_BY_ALONE: Final = re.compile(r"\W*(?:(?:written\s+)?by|authors?(?:\(s\))?)\W*", re.IGNORECASE)
_BY_FIRST: Final = re.compile(r"\W*(?:(?:written\s+)?by|authors?(?:\(s\))?\s*:)\s", re.IGNORECASE)
_A_THESIS: Final = re.compile(
    r"\W*(?:an?\s+)?(?:[\w’'-]+\s+){0,2}(?:thesis|dissertation)(?:\s+(?:presented|submitted))?\W*",
    re.IGNORECASE,
)
_LETTER: Final = re.compile(r"[^\W\d_]")
_ANOTHERS_PART: Final = re.compile(
    r"\b(?:edit(?:ors?|ed)|eds?\.|translat(?:ors?|ed|ion)|trans\.|advis[eo]rs?(?!\s+to\b)|advised|"
    r"supervis(?:ors?|ed)|mentors?|committee|examiners?|readers?|referees?|review(?:ers?|ed)|discussants?|"
    r"respondents?|moderat(?:ors?|ed)|interview(?:s|ers?|ees?|ed)?|speakers?|keynote|panelists?|chaired|"
    r"sponsor(?:s|ed)?|fund(?:ed|ers?)|donors?|patrons?|publishers?|recipients?|award(?:s|ed|ees?)?|honor(?:s|ed|ees?|ing)|"
    r"laureates?|dedicated|memor(?:y|iam|ial)|foreword|preface|afterword|introduc(?:ed|tion\s+by)|"
    r"illustrat(?:ors?|ed|ions?)|photo\w*|designed|compil(?:ers?|ed)|commissioned|prepared|presented|directed|"
    r"approved\s+by|isbn|pp\.|dear|attention|attn)(?!\w)"
    r"|^\W*(?:to|for|from|cc|re)\b\s*:|^\W*(?:committee\s+)?chair(?:man|woman|person)?\W*$",
    re.IGNORECASE,
)
"""Words beside a name that say it is, or may be, another's: an editor's, an adviser's, a recipient's."""
_A_LETTER_OR_REVIEW: Final = re.compile(r"^\W*(?:dear\s+\w|to\s*:)|\bbook[\s-]+reviews?\b", re.IGNORECASE)
_A_TITLE_ABOUT_SOMEBODY: Final = re.compile(
    r"\b(?:conversations?|dialogue|profile|portrait|tribute|festschrift|obituary|remembering|biograph\w*|"
    r"celebrat\w+|life\s+of|prize|minutes|agenda|participants|contributors|review\s*$|about\s+the|letter\s+to)\b",
    re.IGNORECASE,
)
_SAYS_WHAT_THE_PAGE_IS: Final = re.compile(
    r"^\W*(?:"
    r"(?:(?:an?|the|our)\s+)?(?:\w+\s+)?(?:message|letter|welcome|statement|remarks|greetings?)\s+(?:from|of|by|to)\b"
    rf"|from\s+(?:the|our)\s+(?:\w+\s+)?{ROLE}\W*$"
    r"|(?:(?:the|our|meet\s+(?:the|our))\s+)?(?:\w+\s+)?"
    r"(?:staff|team|leadership|board(?:\s+of\s+(?:directors|trustees|governors|advis[eo]rs))?)\W*$"
    r"|about\b)",
    re.IGNORECASE,
)
"""A heading that says what a page is, and not what a work is called."""
_GOES_ON_INTO_THE_NAME: Final = re.compile(
    r"(?:[,;&–—-]|\b(?:of|for|to|with|by|from|on|in|at|and|or|the|a|an|as|about|via|featuring|honou?ring))\s*$",
    re.IGNORECASE,
)
_NO_NAMES_WORD: Final = frozenset(
    (
        "by",
        "to",
        "for",
        "from",
        "with",
        "of",
        "the",
        "and",
        "in",
        "on",
        "at",
        "as",
        "or",
        "about",
        "via",
        "re",
    )
    + ("ed", "eds", "trans", "dear", "cc", "attn", "working", "paper", "report", "brief", "draft")
)
"""What is in a heading or a label that is shaped like a name, and in no name: "Edited By Dana Pike"."""
_THE_TEXT_BEGINS: Final = re.compile(
    r"^\W*(?:\d+\W+)?(?:abstract|(?:table\s+of\s+)?contents|introduction|(?:executive\s+)?summary|key\s?words?|"
    r"acknowledge?ments?)\b",
    re.IGNORECASE,
)
_ANOTHER_NAME_COMES: Final = re.compile(r"^\W*(?:with|and|&)\s", re.IGNORECASE)
_A_LINE_OF_TEXT: Final = 60
_ONE_SIZE: Final = 1.08
_NEXT_LINE: Final = 1.9
_LARGER: Final = 1.1
_LIKE_THE_NAME: Final = 1.25
"""How far another author's type may differ from the first's, where the page says nothing of who they are. A
publisher's mark is set larger or smaller."""
_AN_INITIAL: Final = re.compile(r"\s[A-Z]\.(?=\s)")


def read_title_page_authors(pages: Sequence[PdfPageText], *, file_title: str = "") -> tuple[str, ...]:
    """The authors `pages`, the first of a PDF, print under its title; nobody when that is not clear.
    `file_title` is the title the file states of itself, if it does."""
    read = [page_rows(page) for page in pages]
    text = "\n".join(row.text for rows in read for row in rows)
    found = [names for at in range(len(read)) if (names := _authors_on(read, at, text, file_title))]
    if not found or any(not same_people(found[0], names) for names in found[1:]):
        return ()
    return tuple(_as_written(name, text) for name in found[0])


def same_people(first: Sequence[str], second: Sequence[str]) -> bool:
    """Whether two lists of authors name the same people, in one order."""
    return len(first) == len(second) and all(map(same_person, first, second))


def _authors_on(
    pages: Sequence[Sequence[PrintedRow]], number: int, text: str, file_title: str
) -> tuple[str, ...]:
    """The authors the page at `number` names under the work's title. `text` is what all the `pages` say."""
    rows = pages[number]
    if any(says_another_wrote_it(row.text) or _A_LETTER_OR_REVIEW.search(row.text) for row in rows):
        return ()
    said: dict[PrintedPerson, list[str]] = defaultdict(list)
    for person, credential in credentials_on(rows):
        said[person].append(credential)
    for at, row in enumerate(rows):
        if not row.is_names or (title := _title_over(rows, row)) is None:
            continue
        people = list(row.people)
        last = at
        while rows[last].goes_on:
            last += 1
            if last == len(rows) or not rows[last].is_names:
                return ()
            people += rows[last].people
        # A line of the title may be shaped like a name, and has nothing to say who it is.
        if any(said[person] for person in people):
            if number and not _is_the_works(title, pages, number, file_title):
                return ()
            return _credited(rows, people, rows[last], title, text, said)
    return ()


@dataclass(frozen=True, slots=True)
class _Title:
    """The title over a name."""

    text: str
    size: float
    stands_out: bool
    """Whether its type is larger than the page's text; otherwise it only comes first on its page."""
    has_by: bool
    """Whether "by" stands between it and the name."""


def _credited(
    rows: Sequence[PrintedRow],
    people: Sequence[PrintedPerson],
    last: PrintedRow,
    title: _Title,
    text: str,
    said: Mapping[PrintedPerson, Sequence[str]],
) -> tuple[str, ...]:
    """The names of `people`, who stand under `title` and end on the row `last`, when they are its authors.
    `said` is what the page prints with each name."""
    told = [credential for person in people for credential in said[person]]
    by_a_legend = any(map(is_a_legend_of_authors, rows)) and all(person.marks for person in people)
    beside = _down_to_the_text(rows, last)
    if (
        not (by_a_legend or all(said[person] for person in people))
        or any(_NO_NAMES_WORD & {folded(word).strip(".") for word in one.name.split()} for one in people)
        or any(_may_be_another(row, last, said, " ".join(told)) for row in beside)
    ):
        return ()
    names = tuple(person.name for person in people)
    if title.has_by:
        return names
    if any(map(_ANOTHERS_PART.search, (*told, *names, *(row.text for row in beside)))):
        return ()
    if not title.stands_out:
        return names if by_a_legend or any(map(gives_a_degree, told)) else ()
    if by_a_legend or any(gives_a_post(one) or gives_a_degree(one) for one in told):
        return names
    return names if any(_is_shown_to_be_a_person(name, beside, text) for name in names) else ()


def _is_the_works(title: _Title, pages: Sequence[Sequence[PrintedRow]], number: int, file_title: str) -> bool:
    """Whether `title`, over a name on the page at `number`, is the whole work's, and no heading inside it.

    The file or the first earlier page that could be a cover must give the same title. A page that shows no
    words may be a cover in a picture, and gives none. Where the earlier pages are only running text and the
    file states nothing, it is the title when its type is the largest of all."""
    if is_the_title(letters(title.text), [letters(form) for form in title_forms(file_title)]):
        return True
    cover = next((rows for rows in pages[:number] if not _is_running_text(rows)), None)
    if cover is not None:
        return _is_its_title(cover, title.text)
    others = [row.size for at, rows in enumerate(pages) if at != number for row in rows]
    return not file_title and title.size >= _LARGER * max(others)


def _is_running_text(rows: Sequence[PrintedRow]) -> bool:
    """Whether a page has only lines of text in one type: an epigraph, and no cover."""
    lines = [row for row in rows if _LETTER.search(row.text)]
    return bool(lines) and all(
        len(row.text) > _A_LINE_OF_TEXT and _is_one_size(row, lines[0]) for row in lines
    )


def _is_its_title(rows: Sequence[PrintedRow], title: str) -> bool:
    """Whether a page sets `title` as its own: in its largest type, or, all in one type, before all but one
    heading. A list of contents names the headings inside a work, and not the work; a page without words
    sets no title."""
    if not rows or any("contents" in folded(row.text) for row in rows):
        return False
    wanted = letters(title)
    largest = max(row.size for row in rows)
    in_one_type = all(_is_one_size(row, rows[0]) for row in rows)
    for first in range(min(2, len(rows)) if in_one_type else len(rows)):
        said = ""
        for row in rows[first:]:
            said += letters(row.text)
            if largest > _ONE_SIZE * row.size or not wanted.startswith(said):
                break
            if said == wanted:
                return True
    return False


def _title_over(rows: Sequence[PrintedRow], name: PrintedRow) -> _Title | None:
    """The title directly above the row of a `name`, and how it is known; None when there is none."""
    higher = sorted(
        (row for row in rows if row.y > name.y and _LETTER.search(row.text)), key=lambda row: row.y
    )
    over = [row for row in higher if _overlap(row, name)]
    has_by = _BY_FIRST.match(name.text) is not None
    while over and (_BY_ALONE.fullmatch(over[0].text) or _A_THESIS.fullmatch(over[0].text)):
        has_by = has_by or _BY_ALONE.fullmatch(over[0].text) is not None
        over = over[1:]
    if not over:
        return None
    lines = [over[0]]
    for row in over[1:]:
        if not (_is_one_size(row, lines[0]) and lines[0].is_right_under(row, _NEXT_LINE)):
            break
        lines.insert(0, row)
    text = " ".join(" ".join(row.text for row in lines).split())
    rest = Counter[float]()
    for row in rows:
        if row not in lines:
            rest[round(row.size, 1)] += len(row.text)
    size = min(row.size for row in lines)
    stands_out = (
        bool(rest)
        and size >= _LARGER * rest.most_common(1)[0][0]
        and all(row.size <= _ONE_SIZE * size for row in (*higher, name))
    )
    if not (stands_out or higher[-1] in lines) or not _reads_as_a_title(text, name, has_by=has_by):
        return None
    if goes_on_with_by(text, name.text, in_running_text=not stands_out):
        return None
    return _Title(text, size, stands_out, has_by)


def _reads_as_a_title(text: str, name: PrintedRow, *, has_by: bool) -> bool:
    """Whether `text` may be the title of a work by the people on the row `name`."""
    words = [word for word in text.split() if _LETTER.search(word)]
    if _SAYS_WHAT_THE_PAGE_IS.search(text) is not None:
        return False
    if has_by:
        return len(words) > 1 and _ANOTHERS_PART.search(" ".join(words[-2:])) is None
    surnames = {folded(one) for person in name.people for one in name_words(person.name)[-1:]}
    return (
        len(words) > 2
        and not (text[0] in '“"' and text[-1] in '”"')
        and not gives_a_credential(text)
        and _GOES_ON_INTO_THE_NAME.search(text) is None
        and _ANOTHERS_PART.search(text) is None
        and _A_TITLE_ABOUT_SOMEBODY.search(text) is None
        and not surnames & {folded(word).strip(".,:;?!’'") for word in words}
    )


def _down_to_the_text(rows: Sequence[PrintedRow], last: PrintedRow) -> list[PrintedRow]:
    """The rows under `last`, the last of the names, down to where the text or a thesis's heading begins."""
    found: list[PrintedRow] = []
    for row in sorted((row for row in rows if row.y < last.y), key=lambda row: -row.y):
        if (
            _THE_TEXT_BEGINS.match(row.text)
            or opens_a_thesis_statement(row)
            or is_a_legend_of_authors(row)
            or (len(row.text) > _A_LINE_OF_TEXT and not row.people)
        ):
            break
        found.append(row)
    return found


def _may_be_another(
    row: PrintedRow, name: PrintedRow, said: Mapping[PrintedPerson, Sequence[str]], told: str
) -> bool:
    """Whether a row under the last `name` may hold one more author, whom the list would leave out. A
    publisher's mark over two lines looks like a name and its place, and says again what `told` says of the
    authors: "PORT TIDE" over "HYDROLOGY INSTITUTE"."""
    theirs = {folded(word).strip(".,;") for word in told.split()}
    if any(said.get(one) and not {folded(word) for word in one.name.split()} <= theirs for one in row.people):
        return True
    alike = max(row.size, name.size) <= _LIKE_THE_NAME * min(row.size, name.size)
    return alike and (bool(row.people) or _ANOTHER_NAME_COMES.match(row.text) is not None)


def _is_shown_to_be_a_person(name: str, beside: Sequence[PrintedRow], text: str) -> bool:
    """Whether something on the first pages shows that `name` is somebody's, and no heading."""
    given, surname = (folded(word) for word in (name_words(name)[0], name_words(name)[-1]))
    if _AN_INITIAL.search(name) is not None:
        return True
    if re.search(rf"(?<!\w){re.escape(surname)},\s+{re.escape(given)}(?!\w)", folded(text)):
        return True
    for row in beside:
        for address in re.findall(r"([\w.+-]+)@[\w-]+\.", row.text):
            local = re.sub(r"[^a-z]", "", folded(address))
            shortened = local[:1] == given[0] and len(local) > 2 and surname.startswith(local[1:])
            if shortened or local in (given + surname, surname + given[0]):
                return True
    return False


def _as_written(name: str, text: str) -> str:
    """`name` as the first pages also print it, when its own line is all in capitals."""
    if not name.isupper():
        return name
    words = [re.escape(word) for word in name_words(name)]
    first, last, between = words[0], words[-1], r"\.?\s+(?:[\w.'’-]+\s+){0,2}?"
    plain = text.replace("’", "'")
    for either in (rf"{first}{between}{last}", rf"{last},\s+{first}\b(?:[ \t]+[^\W\d_]\.)*"):
        for match in re.finditer(rf"(?<!\w){either}(?!\w)", plain, re.IGNORECASE):
            written = natural_order(" ".join(text[slice(*match.span())].split()))
            if not any(len(word) > 2 and word.isupper() for word in written.split()) and same_person(
                written, name
            ):
                return written
    return name


def _overlap(one: PrintedRow, other: PrintedRow) -> bool:
    """Whether two rows stand over one another, and not side by side."""
    first, second = ((row.x, row.x + len(row.text) * row.size / 2) for row in (one, other))
    return first[0] < second[1] and second[0] < first[1]


def _is_one_size(one: PrintedRow, other: PrintedRow) -> bool:
    return max(one.size, other.size) <= _ONE_SIZE * min(one.size, other.size)

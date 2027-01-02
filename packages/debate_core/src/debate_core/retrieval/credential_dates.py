"""What a page says about when an author held a role (v1-e09-t52).

A credential is written from a page's words about its author. Two things about it can be told from those words
by rule, and are told here, with no model:

* **whether the role is a past one** (:func:`roles_as_the_page_dates_them`): "Mara Quell was a researcher at
  the Harbor Institute" makes them a *former* one, whatever the page's hidden data says. A role no sentence
  dates, such as the title under a name, is left as it is. Where a page has both and they cannot be told
  apart, there is no credential;
* **whether a job in the page's hidden data is one the bio on the page calls former**
  (:func:`without_former_jobs`, `v1-e09-t101`): the bio its reader sees wins, and the hidden job is no
  credential. Only when it is plainly the same author and the same job: a former job elsewhere, or another
  one there ("former assistant editor", beside a hidden "Managing editor"), says nothing about it;
* **which year a bio is as of** (:func:`year_of_the_bio`): the year the page prints for the bio itself ("bio
  updated May 2021"), or the latest year the bio names after the article's own, because it was written then
  or later.

Nothing here reads a page's hidden "modified" date: it does not say that the bio changed.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass, replace
from enum import Enum, auto
from typing import Final

from debate_core.retrieval.author_notes import (
    HiddenJob,
    SourcePage,
    sentences,
    shown_about,
    states_role,
    unstated_words,
)
from debate_core.retrieval.person_names import ROLE, same_person

__all__ = [
    "Said",
    "names_a_former_job",
    "names_only_past_roles",
    "roles_as_the_page_dates_them",
    "without_former_jobs",
    "year_of_the_bio",
]


class _Tense(Enum):
    PRESENT = auto()
    PAST = auto()
    UNDATED = auto()
    """No sentence says: a title under a name, a job title in the page's data."""
    UNCLEAR = auto()
    """The page gives the role as past and as present, and nothing says which of the two is meant."""


_ARTICLES: Final = r"(?:(?:an?|the|his|her|their|its)\s+)?"
_PAST_WORD: Final = r"(?:former|formerly|previously|once|retired|late|ex)"
_MARKED: Final = re.compile(rf"^\W*{_ARTICLES}{_PAST_WORD}\b|\bemerit(?:us|a|i)\b|\bretired\b", re.IGNORECASE)
"""A credential that says itself that the role is over, or, as an emeritus title, stays true."""
_NOW: Final = re.compile(r"^\W*(?:now|currently)\b", re.IGNORECASE)
_NOT_IN_A_TITLE: Final = r"(?!(?:of|for|at|in|on|with|the|to|from)\s)"
_ROLE_CLAUSE: Final = re.compile(
    rf"^\W*{_ARTICLES}(?:{_NOT_IN_A_TITLE}[\w&’'.-]+\s+){{0,6}}?(?P<role>{ROLE})(?<!s)\b", re.IGNORECASE
)
"""A piece of a credential that opens with a role: "deputy head of ...", and not "Bulletin of the Atomic
Scientists", which is the rest of an institution's name."""
_ANY_ROLE: Final = re.compile(rf"\b{ROLE}\b", re.IGNORECASE)
_PIECES: Final = re.compile(r"(?P<mark>;\s+|,\s+(?:and\s+)?|\s+and\s+)")

_MARKERS: Final = re.compile(
    r"\b(?:"
    r"(?P<neither>(?:was|were|been)\s+(?:\w+ly\s+)?(?:\w+ed|born|chosen|made|won|given)\b"
    r"|ha[sd]\b(?!\s+(?:\w+\s+)?been\b)|have\b(?!\s+(?:\w+\s+)?been\b)|join\w*\b|bec[ao]me\b|before\b|prior\s+to\b|after\b|until\b|since\b|when\b|while\b"
    r"|at\s+the\s+time\b)"
    r"|(?P<past>(?:was|were)\b|(?P<perfect>served|worked)\b|(?:formerly|previously)\b|(?P<former>former)\b)"
    r"|(?P<present>(?:ha(?:s|ve)\s+(?:\w+\s+)?been|is|are|now|currently|serves|works|remains|continues)\b)"
    r")",
    re.IGNORECASE,
)
"""The words that date a role named after them in the same sentence; the nearest one counts."""
_HAS: Final = re.compile(r"\bha(?:s|ve)\s+(?!previously|formerly)(?:\w+\s+)?$", re.IGNORECASE)
"""Before "served" or "worked": "has served as director since ..." is about today."""
_HELD_AT: Final = re.compile(r"\s*,?\s*(?:at|of|for|with|in)\s+(?P<place>[^,;.]+)")
_FORMER_ENDS: Final = re.compile(r"[,;:]|\band\s+(?:an?|the|now|currently)\b", re.IGNORECASE)
_LONGEST_TITLE: Final = 200


@dataclass(frozen=True, slots=True)
class Said:
    """What one page says about one author, a passage a line."""

    visible: str = ""
    hidden: str = ""
    """What only the page's JSON-LD says. A visible sentence wins over it."""

    def passages_with(self, credentials: str) -> tuple[str, ...]:
        """The passages that each state all of `credentials`, or every passage when none does."""
        passages = [line for line in (*self.visible.split("\n"), *self.hidden.split("\n")) if line]
        return tuple(line for line in passages if not unstated_words(credentials, line)) or tuple(passages)

    def is_only_hidden(self, credentials: str) -> bool:
        """Whether the hidden data states `credentials`, and what a reader sees gives another role instead."""
        return (
            bool(unstated_words(credentials, self.visible))
            and not unstated_words(credentials, self.hidden)
            and states_role(self.visible)
        )


@dataclass(frozen=True, slots=True)
class _Named:
    """One sentence that names the role, how it dates it, and what follows the role: where it was held."""

    sentence: str
    tense: _Tense
    after: str
    before: str = ""
    """The words between what dates the role and the role: "assistant", in "a former assistant editor"."""


def roles_as_the_page_dates_them(
    credentials: str, article: Said, linked: Said | None = None, *, here: str | None = None
) -> str | None:
    """`credentials` with each role the page gives as past marked "former"; None when it cannot be told.

    `article` is what the source says about this author and `linked` what the author's own page says. The
    author's page was read today, so a tense its sentences state wins over the article's. `here` is the
    publication's name: a past job there, or at a place the title beside the name gives, is that title's.
    """
    written: list[str] = []
    marked = False
    for mark, piece in _role_pieces(credentials):
        written.append(mark)
        if _MARKED.search(piece) is not None:
            marked = True
        elif _ROLE_CLAUSE.match(piece) is not None:
            tense = _tense(piece, article, linked, here)
            if tense is _Tense.UNCLEAR:
                return None
            if tense is _Tense.PAST and not marked:
                piece = "former " + re.sub(rf"^\W*{_ARTICLES}", "", piece, count=1, flags=re.IGNORECASE)
            marked = marked and tense is _Tense.PAST
        written.append(piece)
    return "".join(written)


def names_only_past_roles(credentials: str, article: Said, linked: Said | None = None) -> bool:
    """Whether every role `credentials` names is marked as past, so that it stays true in any year."""
    marked = False
    for _, piece in _role_pieces(credentials):
        if _MARKED.search(piece) is not None:
            marked = True
        elif _ANY_ROLE.search(piece) is not None and (
            not marked or _NOW.match(piece) or _tense(piece, article, linked, None) is _Tense.PRESENT
        ):
            return False
    return marked


def _role_pieces(credentials: str) -> list[tuple[str, str]]:
    """`credentials` cut before each role it names, with what joined the piece to the one before."""
    parts = _PIECES.split(credentials)
    pieces: list[tuple[str, str]] = [("", parts[0])]
    for mark, part in zip(parts[1::2], parts[2::2], strict=True):
        if _ROLE_CLAUSE.match(part) is not None or _MARKED.match(part) is not None or _NOW.match(part):
            pieces.append((mark, part))
        else:
            before, piece = pieces[-1]
            pieces[-1] = (before, f"{piece}{mark}{part}")
    return pieces


def _tense(piece: str, article: Said, linked: Said | None, here: str | None) -> _Tense:
    """How the pages date the role `piece` names: the author's own page first, then what is seen."""
    for page in filter(None, (linked, article)):
        seen, whole = _tense_in(piece, page.visible, here)
        if not whole or seen is _Tense.UNDATED:
            seen, whole = _tense_in(piece, f"{page.visible}\n{page.hidden}", here)
        if page is article or (whole and seen in (_Tense.PRESENT, _Tense.PAST)):
            return seen
    return _Tense.UNDATED


def _tense_in(piece: str, text: str, here: str | None) -> tuple[_Tense, bool]:
    """How `text` dates the role `piece` names, and whether one of its sentences states all of `piece`."""
    opening = _ROLE_CLAUSE.match(piece) or _ANY_ROLE.search(piece)
    if opening is None:
        return _Tense.UNDATED, False
    role = (opening.groupdict().get("role") or opening[0]).casefold().removesuffix("s")
    said = [found for line in text.split("\n") for one in sentences(line) for found in _named(one, role)]
    whole = [found for found in said if not unstated_words(piece, found.sentence)]
    said = whole or said
    if any(found.tense is _Tense.PRESENT for found in said):
        return _Tense.PRESENT, bool(whole)
    past = [found for found in said if found.tense is _Tense.PAST]
    titles = [found.sentence for found in said if found.tense is _Tense.UNDATED]
    if not past or (titles and not whole):
        return _Tense.UNDATED, bool(whole)
    if not whole:
        # The role is past, and the credential puts it at a place no sentence does.
        return _Tense.UNCLEAR, False
    if not titles:
        return _Tense.PAST, True
    beside = " ".join((here or "", *titles))
    the_same = any(not found.after or _share_a_word(found.after, beside) for found in past)
    told = re.sub(rf"\b{re.escape(role)}s?\b", " ", piece, flags=re.IGNORECASE)
    elsewhere = _share_a_word(told, " ".join(found.after for found in past))
    return (_Tense.PAST if the_same or elsewhere else _Tense.UNCLEAR), True


def _share_a_word(first: str, second: str) -> bool:
    """Whether one word of `first`, small words aside, stands in `second`."""
    return any(not unstated_words(word, second) and unstated_words(word, "") for word in first.split())


def _named(sentence: str, role: str) -> list[_Named]:
    """Each place `sentence` names `role`, with the tense of the nearest word before it that has one."""
    found: list[_Named] = []
    for place in re.finditer(rf"\b{re.escape(role)}s?\b", sentence, re.IGNORECASE):
        marker = None
        for candidate in _MARKERS.finditer(sentence, 0, place.start()):
            if candidate["former"] and _FORMER_ENDS.search(sentence, candidate.end(), place.start()):
                continue
            marker = candidate
        held = _HELD_AT.match(sentence, place.end())
        after = held["place"] if held is not None else ""
        if marker is None:
            if len(sentence) <= _LONGEST_TITLE:
                found.append(_Named(sentence, _Tense.UNDATED, after))
        elif marker["present"] or (
            marker["perfect"] and _HAS.search(sentence, 0, marker.start()) is not None
        ):
            found.append(_Named(sentence, _Tense.PRESENT, after, sentence[marker.end() : place.start()]))
        elif marker["past"]:
            found.append(_Named(sentence, _Tense.PAST, after, sentence[marker.end() : place.start()]))
    return found


# --------------------------------------------------------------------------------------------
# A job in the hidden data that the bio calls former
# --------------------------------------------------------------------------------------------

_APART: Final = re.compile(r",|\band\b", re.IGNORECASE)


def without_former_jobs(
    page: SourcePage, name: str, others: Sequence[str], *, here: str | None = None
) -> SourcePage:
    """`page` without each job its hidden data gives `name` as present, and the bio it shows calls former.
    `here` is the publication, where a job is that names no employer. The rest of the entry stays."""
    theirs = [job for job in page.jobs if same_person(job.name, name) and states_role(job.said)]
    if not theirs:
        return page
    shown = shown_about(page, name, others)
    people = dict.fromkeys(page.people)
    for job in theirs:
        said = [one for one in sentences(job.description) if not _gives_a_former_job(one, shown, here)]
        if not _has_a_former_title(job, shown, here):
            said = [replace(job, description=" ".join(said)).said]
        people = dict.fromkeys(
            (job.name, " ".join(said)) if entry == (job.name, job.said) else entry for entry in people
        )
    return page if tuple(people) == page.people else replace(page, people=tuple(people))


def names_a_former_job(
    credentials: str, page: SourcePage, name: str, others: Sequence[str], *, here: str | None = None
) -> bool:
    """Whether the job `credentials` takes from the hidden data of `page` is itself one the bio it shows calls
    former. Another job there may be: "a former editor at Tide News", beside "Director, Harbor Institute"."""
    theirs = [
        job
        for job in page.jobs
        if same_person(job.name, name) and job.title and not unstated_words(job.title, credentials)
    ]
    placed = [job for job in theirs if any(place and place in credentials for place in job.employers)]
    shown = shown_about(page, name, others) if theirs else ""
    return bool(theirs) and all(_has_a_former_title(job, shown, here) for job in placed or theirs)


def _has_a_former_title(job: HiddenJob, shown: str, here: str | None) -> bool:
    """Whether the bio calls every role of the job's title former: not "Director and editor", for "a former
    editor"."""
    told = f"{shown}\n{job.description}"
    return all(_is_former(role, job.employers, told, here) for _, role in _role_pieces(job.title))


def _gives_a_former_job(sentence: str, shown: str, here: str | None) -> bool:
    """Whether a `sentence` of the hidden data gives a job as present that the page's `shown` text calls
    former."""
    return any(
        found.tense is _Tense.PRESENT
        and _is_former(f"{_APART.split(found.before)[-1]} {role}", (found.after,), shown, here)
        for role in _roles(sentence)
        for found in _named(sentence, role)
    )


def _is_former(title: str, employers: Sequence[str], told: str, here: str | None) -> bool:
    """Whether a sentence of `told` gives the job `title`, held at one of `employers`, as past, and none as
    present. It is that job when it is held there, or at no place the sentence names, and is called nothing
    the title does not say: "a former editor at Harbor News", for its "Tides editor"."""
    held_at = [place for place in employers if place] or [place for place in (here,) if place]
    is_past = False
    for sentence in (one for line in told.split("\n") for one in sentences(line)):
        for found in (found for role in _roles(title) for found in _named(sentence, role)):
            if found.tense is _Tense.UNDATED or unstated_words(_APART.split(found.before)[-1], title):
                continue
            if held_at and any(map(str.isalpha, found.after)):
                if not any(_is_one_place(found.after, place) for place in held_at):
                    continue
            elif unstated_words(title, sentence):
                continue
            if found.tense is _Tense.PRESENT:
                return False
            is_past = True
    return is_past


def _roles(text: str) -> set[str]:
    return {role[0].casefold().removesuffix("s") for role in _ANY_ROLE.finditer(text)}


def _is_one_place(first: str, second: str) -> bool:
    """Whether one of two places is named wholly within the other: "Harbor News" and "Harbor News in Ohio"."""
    return not unstated_words(first, second) or not unstated_words(second, first)


# --------------------------------------------------------------------------------------------
# The year a bio is as of
# --------------------------------------------------------------------------------------------

_MONTH: Final = (
    r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sept?(?:ember)?|"
    r"oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\.?"
)
_BIO_DATED: Final = re.compile(
    r"\b(?:bio(?:graphy)?|profile|biographical (?:note|information|details))\b[^.;\n]{0,30}?"
    r"\b(?:updated|current|accurate|correct|revised|written|as\s+of)\b(?:\s+(?:as\s+of|on|in))?[\s:(]*"
    rf"(?:\d{{1,2}}\s+)?(?:{_MONTH}\s+)?(?:\d{{1,2}},\s*)?(?P<year>(?:19|20)\d\d)\b",
    re.IGNORECASE,
)
_YEAR: Final = re.compile(r"(?<![\w$£€.,/-])(?:19|20)\d\d(?![\w%-]|[.,]\d)")
_STILL_TO_COME: Final = re.compile(r"\b(?:forthcoming|upcoming|will)\b|\bin press\b", re.IGNORECASE)
"""A bio that names a book still to come was written before that book's year."""
_SHORTEST_SHARED: Final = 25
_LONGEST_BIO: Final = 4000
"""A longer block is not a bio: the whole article, on a page that sets nothing apart."""
_BLOCKS_AFTER: Final = 2


def year_of_the_bio(
    page: SourcePage, author: str | None, passages: Sequence[str], *, published: int | None, fetched: int
) -> int | None:
    """The year the bio that holds `passages` is as of, when `page` tells it from the article's own year.

    The date the page prints for the bio, or the latest year the bio names that is after `published`; a year
    after `fetched`, the year the page was read, is neither. None when the bio says nothing of the kind.
    """
    held = [index for index, block in enumerate(page.blocks) if _shares(block, passages)]
    near = [
        page.blocks[at]
        for index in held
        for at in range(index, index + _BLOCKS_AFTER + 1)
        if at < len(page.blocks)
    ]
    hidden = [said for name, said in page.people if author is not None and same_person(name, author)]
    bio = [*(page.blocks[index] for index in held), *(said for said in hidden if _shares(said, passages))]
    printed = [int(match["year"]) for text in (*near, *bio) for match in _BIO_DATED.finditer(text)]
    if stated := [year for year in printed if year <= fetched]:
        return max(stated)
    if published is None:
        return None
    named = [
        int(year)
        for text in (*bio, *passages)
        for one in sentences(text)
        if _STILL_TO_COME.search(one) is None
        for year in _YEAR.findall(one)
    ]
    return max((year for year in named if published < year <= fetched), default=None)


def _shares(block: str, passages: Sequence[str]) -> bool:
    """Whether `block` is where one of `passages` was read: it holds a sentence of it, or stands in it."""
    text = " ".join(block.split())
    if not _SHORTEST_SHARED <= len(text) <= _LONGEST_BIO:
        return False
    return any(
        text in passage or any(len(one) >= _SHORTEST_SHARED and one in text for one in sentences(passage))
        for passage in (" ".join(passage.split()) for passage in passages)
    )

"""What a person answered for a gap in a web card's cite, and the checks on it (`v1-e42-t27`).

The coach's decision of 2026-12-28: a web card whose cite has a gap
(:mod:`~debate_core.application.cite_gaps`) can't be copied or downloaded until the person who cut it has
typed in each missing part, or said that the article names no author or gives no date. A title and a
publication have no such answer.

**One type.** :class:`GapAnswer` is one part and its value, and :data:`None` for "the article gives none".
It checks itself, so a page, a store and a test can only make one a cite may hold. :func:`answers_from`
reads what was typed, and says for each part what is wrong with it.

**What is checked** is that a part is filled in, and that a date is a real one and not in the future.
Whether it is the *right* one, nobody here can tell. Nothing compares it with a value the site found: the
worker takes that out before it stores a card, and no code here can ask for one.

**What a value may hold.** One line, with its white space made single spaces, and the invisible marks a
paste can bring, such as a soft hyphen, left out. A control character is refused. Markup is plain text like
any other, and each page and the Word file escapes it.

Nothing here logs, and no `repr` and no error holds what was typed.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from enum import StrEnum
from types import MappingProxyType
from typing import Any, Final, cast

from debate_core.application.cite_gaps import GAP_MARKS
from debate_core.application.errors import DomainError
from debate_core.domain.citation import Citation, CitationField
from debate_core.domain.enums import CitationFieldSource, DatePrecision

__all__ = [
    "ANSWER_FIELDS",
    "MAX_AUTHORS",
    "MAX_TYPED_CHARACTERS",
    "MAY_BE_NONE",
    "AnswerProblem",
    "AnswersRefused",
    "CiteAnswers",
    "GapAnswer",
    "StatedDate",
    "answers_from",
    "with_answers",
]

MAX_AUTHORS: Final = 100
"""More names than anybody types. A cite lists ten, and past that the first and "et al."."""

MAX_TYPED_CHARACTERS: Final[Mapping[str, int]] = MappingProxyType(
    {"authors": 1_000, "title": 500, "publication": 200}
)
"""The most characters each part may have. The authors' are for all the names together, as they are typed."""

MAY_BE_NONE: Final = frozenset({"authors", "published_at"})
"""The parts an article can lack. A title and a publication it always has."""

ANSWER_FIELDS: Final[Mapping[str, tuple[str, ...]]] = MappingProxyType(
    {
        "authors": ("authors", "organization", "no_author"),
        "title": ("title",),
        "publication": ("publication",),
        "published_at": ("year", "month", "day", "no_date"),
    }
)
"""The form fields each part is typed in, by the part's cite field. A box that is ticked has any value."""

_BETWEEN_AUTHORS: Final = ";"
_YEAR: Final = re.compile(r"[1-9][0-9]{3}")
_MONTH_OR_DAY: Final = re.compile(r"[0-9]{1,2}")
_CONTROL, _INVISIBLE = "Cc", "Cf"


class AnswerProblem(StrEnum):
    """What is wrong with what was typed for one part. The page's sentence for each is `page_words`'."""

    MISSING = "missing"
    NOT_A_DATE = "not-a-date"
    BOTH = "both"
    """A value was typed, and the article is said to give none."""
    NOT_USABLE = "not-usable"
    """Longer than the form allows, more authors than it allows, or a character it does not take."""


class AnswersRefused(DomainError):
    """What was typed does not answer every gap. Nothing was kept, and nothing typed is in here."""

    def __init__(self, problems: Mapping[str, AnswerProblem]) -> None:
        self.problems: Final = MappingProxyType(dict(problems))
        """By cite field, in cite order."""
        said = ", ".join(f"{part}: {problem.value}" for part, problem in problems.items())
        super().__init__(f"the cite was not filled in: {said}")


@dataclass(frozen=True, slots=True)
class StatedDate:
    """A date as far as an article gives it: a year, a year and a month, or a whole day."""

    year: int
    month: int | None = None
    day: int | None = None

    def __post_init__(self) -> None:
        if not 1000 <= self.year <= 9999 or (self.day is not None and self.month is None):
            raise ValueError("not a date an article can have")
        _ = self.first_day

    @property
    def first_day(self) -> date:
        """The day itself, or the first of its month or year. A :class:`ValueError` for February 30."""
        return date(self.year, 1 if self.month is None else self.month, 1 if self.day is None else self.day)

    @property
    def precision(self) -> DatePrecision:
        if self.month is None:
            return DatePrecision.YEAR
        return DatePrecision.MONTH if self.day is None else DatePrecision.DAY


@dataclass(frozen=True, slots=True)
class GapAnswer:
    """What a person answered for one missing part of a cite."""

    part: str
    """The cite field, one of :data:`~debate_core.application.cite_gaps.GAP_MARKS`."""
    value: tuple[str, ...] | str | StatedDate | None = field(repr=False)
    """The authors' names, the title or the publication, or the date. None says that the article gives
    none."""
    is_organization: bool = False
    """Whether the authors are organizations, whose names a cite keeps whole."""

    def __post_init__(self) -> None:
        if not self._fits():
            raise ValueError("not an answer to a gap in a cite")

    @property
    def gives_none(self) -> bool:
        return self.value is None

    def _fits(self) -> bool:
        if self.is_organization and (self.part != "authors" or self.value is None):
            return False
        match self.value:
            case None:
                return self.part in MAY_BE_NONE
            case StatedDate():
                return self.part == "published_at"
            case str(text):
                return self.part in {"title", "publication"} and _is_usable(text, self.part)
            case names:
                return (
                    self.part == "authors"
                    and 1 <= len(names) <= MAX_AUTHORS
                    and all(_is_usable(name, self.part) for name in names)
                )


@dataclass(frozen=True, slots=True)
class CiteAnswers:
    """The answers a cut's record keeps: one for each gap, all from one save, and when that was."""

    given: tuple[GapAnswer, ...]
    at: datetime

    def __post_init__(self) -> None:
        if not self.given or self.parts != tuple(name for name in GAP_MARKS if name in self.parts):
            raise ValueError("a cite's answers are one for each part, in cite order")

    @property
    def parts(self) -> tuple[str, ...]:
        return tuple(answer.part for answer in self.given)

    @property
    def added(self) -> tuple[str, ...]:
        """The parts a person typed in."""
        return tuple(answer.part for answer in self.given if not answer.gives_none)

    @property
    def said_to_be_none(self) -> tuple[str, ...]:
        """The parts a person says the article does not give."""
        return tuple(answer.part for answer in self.given if answer.gives_none)

    def of(self, part: str) -> GapAnswer | None:
        return next((answer for answer in self.given if answer.part == part), None)


def answers_from(typed: Mapping[str, str], gaps: Sequence[str], *, today: date) -> tuple[GapAnswer, ...]:
    """The answers to `gaps`, in cite order, that `typed` holds under :data:`ANSWER_FIELDS`' names.

    Raises :class:`AnswersRefused` with what is wrong with each part, unless every one is answered. A field
    that is not there is an empty one.
    """
    answers: list[GapAnswer] = []
    problems: dict[str, AnswerProblem] = {}
    for part in (name for name in GAP_MARKS if name in gaps):
        answer = _answer(part, typed, today)
        if isinstance(answer, AnswerProblem):
            problems[part] = answer
        else:
            answers.append(answer)
    if problems:
        raise AnswersRefused(problems)
    return tuple(answers)


def with_answers(citation: Citation, answers: Sequence[GapAnswer]) -> Citation:
    """`citation` with each answer that has a value in its part, never verified.

    To be formatted, and never stored: no card and no manifest holds a part a person typed as a cite field."""
    changes: dict[str, object] = {}
    for answer in answers:
        if answer.value is None:
            continue
        value: object = answer.value
        if isinstance(answer.value, StatedDate):
            first = answer.value.first_day
            value = datetime(first.year, first.month, first.day, tzinfo=UTC)
            changes["published_at_precision"] = answer.value.precision
        kind = cast(type[CitationField[Any]], type(getattr(citation, answer.part)))
        changes[answer.part] = kind(value=value, source=CitationFieldSource.HEURISTIC)
        if answer.part == "authors":
            changes["authors_are_organizations"] = answer.is_organization
    return citation.evolve(**changes) if changes else citation


def _answer(part: str, typed: Mapping[str, str], today: date) -> GapAnswer | AnswerProblem:
    if part == "authors":
        return _authors(typed)
    if part == "published_at":
        return _published(typed, today)
    text = _one_line(typed.get(part, ""))
    if text is None:
        return AnswerProblem.NOT_USABLE
    if not text:
        return AnswerProblem.MISSING
    return _made(part, text)


def _authors(typed: Mapping[str, str]) -> GapAnswer | AnswerProblem:
    text, none = _one_line(typed.get("authors", "")), bool(typed.get("no_author"))
    if text is None or len(text) > MAX_TYPED_CHARACTERS["authors"]:
        return AnswerProblem.NOT_USABLE
    names = tuple(name for one in text.split(_BETWEEN_AUTHORS) if (name := one.strip()))
    if none:
        return AnswerProblem.BOTH if names else GapAnswer("authors", None)
    if not names:
        return AnswerProblem.MISSING
    return _made("authors", names, is_organization=bool(typed.get("organization")))


def _published(typed: Mapping[str, str], today: date) -> GapAnswer | AnswerProblem:
    year, month, day = (typed.get(name, "").strip() for name in ("year", "month", "day"))
    if typed.get("no_date"):
        return AnswerProblem.BOTH if year or month or day else GapAnswer("published_at", None)
    if not year:
        return AnswerProblem.MISSING
    if not _YEAR.fullmatch(year) or not all(_MONTH_OR_DAY.fullmatch(one) for one in (month, day) if one):
        return AnswerProblem.NOT_A_DATE
    try:
        stated = StatedDate(int(year), int(month) if month else None, int(day) if day else None)
    except ValueError:
        return AnswerProblem.NOT_A_DATE
    return AnswerProblem.NOT_A_DATE if stated.first_day > today else GapAnswer("published_at", stated)


def _made(
    part: str, value: tuple[str, ...] | str, *, is_organization: bool = False
) -> GapAnswer | AnswerProblem:
    try:
        return GapAnswer(part, value, is_organization)
    except ValueError:
        return AnswerProblem.NOT_USABLE


def _one_line(text: str) -> str | None:
    """`text` with single spaces and no invisible marks; None when it holds a control character."""
    kinds = [unicodedata.category(character) for character in text]
    if _CONTROL in kinds:
        return None
    return " ".join("".join(c for c, kind in zip(text, kinds, strict=True) if kind != _INVISIBLE).split())


def _is_usable(text: str, part: str) -> bool:
    """Whether `text` is as :func:`_one_line` leaves one, with nothing no page and no Word file can show."""
    return (
        bool(text)
        and text.isprintable()
        and _one_line(text) == text
        and len(text) <= MAX_TYPED_CHARACTERS[part]
    )

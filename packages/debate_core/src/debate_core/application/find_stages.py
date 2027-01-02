"""The stage each article of a find ends in, and the one line of counts a find leaves (v1-e43-t02).

**The one list of stages is :class:`ArticleStage`,** and :func:`stage_of` is the one place that reads an
entry's stage. Every article a find tried ends in exactly one. A task that adds an ending adds it there. An
ending with no stage raises, and `test_find_stages.py` goes through every status, fetch error and refusal
there is, so it fails before a find does.

**Tried** is v1-e43-t13's: every result the walk took up, one an earlier find learned was closed among them.
An article that was refused before anyone was asked for it, by one of a web cut's limits, its clock or the
coach's switch, was **not reached**, whatever its entry says. Found = tried + not reached.

**A page that was read may not be the article.** Each stage of a page that was read has two counts. A page is
short by v1-e43-t13's own test (:func:`~debate_core.application.batch_cut_service.is_short_page`), and only
the whole ones are "opened in full".

**A line holds no words.** :class:`FindLine` is counts, codes, versions, dates and ids from the config. It has
no sentence, query, link, title, name, host or path, and refuses a code that is not shaped like one. What
could not be counted or measured says :data:`NOT_RECORDED`, never 0, and nothing here raises to the find.
"""

from __future__ import annotations

import datetime
import re
from collections import Counter
from collections.abc import Sequence
from enum import StrEnum
from typing import Annotated, Final, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, NonNegativeInt, StringConstraints, model_validator

from debate_core.application.article_service import InvalidSourceUrl
from debate_core.application.batch_cut_service import BatchEntry, BatchEntryStatus, is_short_page
from debate_core.application.card_types import CardFailureReason, EvidenceDoesNotSupportNeed
from debate_core.application.errors import InvalidModelOutput, OutOfTimeError, ProviderError
from debate_core.application.find_meter import Measured, Work
from debate_core.domain import AccessStatus
from debate_core.retrieval.access import AccessEvidence
from debate_core.retrieval.extraction import DocumentKind, UnreadableDocument

__all__ = [
    "INTERRUPTED",
    "NOTHING_FOUND",
    "NOT_RECORDED",
    "NOT_STARTED",
    "READ_STAGES",
    "SEARCH_FAILED",
    "UNEXPECTED_ERROR",
    "ArticleCounts",
    "ArticleStage",
    "FindCommand",
    "FindLine",
    "Parts",
    "ReadCount",
    "count_articles",
    "find_line",
    "stage_of",
    "why_no_usable_answer",
]

NOT_RECORDED: Final = "not recorded"
"""In place of figures nobody has. A figure that is there is one somebody counted."""

NOTHING_FOUND: Final = "NOTHING_FOUND"
"""Every source answered, and nothing matched."""
SEARCH_FAILED: Final = "SEARCH_FAILED"
NOT_STARTED: Final = "NOT_STARTED"
"""A web job that ended before it searched or asked for an article."""
UNEXPECTED_ERROR: Final = "UNEXPECTED_ERROR"
"""A bug, or an error the find has no ending for. What its articles became was not recorded."""
INTERRUPTED: Final = "INTERRUPTED"
"""The person stopped the command."""
# These are the endings `BatchStopReason` can't say, being the walk's own.

LINE_VERSION: Final = 1
_KEPT_BY_A_SEARCH: Final = 20
"""How many results a find looked at before v1-e43-t13. One tried past it is counted as such."""


class ArticleStage(StrEnum):
    """Where one article a find tried ended. Values are stable: they are written into each find's line."""

    # Not opened
    KNOWN_CLOSED = "known_closed"
    """An earlier find recorded it as closed, so it was not asked for."""
    PAYWALL = "paywall"
    BLOCKED = "blocked"
    ROBOTS_RULE = "robots_rule"
    NOT_FOUND = "not_found"
    TYPE_NOT_READ = "type_not_read"
    NO_USABLE_ANSWER = "no_usable_answer"
    """A failed or refused request, counted by :func:`why_no_usable_answer` too."""
    TOO_LITTLE_TEXT = "too_little_text"
    ARTICLE_IN_A_PDF = "article_in_a_pdf"
    PDF_UNREADABLE = "pdf_unreadable"
    MARKUP_REFUSED = "markup_refused"
    # Read
    DOES_NOT_SUPPORT = "does_not_support"
    MODEL_FAILED = "model_failed"
    """A model call failed, and no card was made."""
    MONEY_REFUSED = "money_refused"
    OUT_OF_TIME = "out_of_time"
    NO_CARD = "no_card"
    """Any other failure after the page was read."""
    ONLY_THE_CITE = "only_the_cite"
    """A card was made, and its cite is the only thing not confirmed."""
    CARD_NOT_VERIFIED = "card_not_verified"
    CARD_VERIFIED = "card_verified"


READ_STAGES: Final = tuple(ArticleStage)[tuple(ArticleStage).index(ArticleStage.DOES_NOT_SUPPORT) :]
"""The stages of a page that was read, each counted as whole and short."""

_MISSING_FIXTURE_CODE: Final = "MISSING_FIXTURE_ERROR"
"""A model call nobody recorded, refused in replay: its class is an adapter's, so its code is read."""


def stage_of(entry: BatchEntry) -> ArticleStage:
    """The one stage `entry`'s article ended in. Raises :class:`ValueError` for an ending that has none."""
    if entry.snapshot_id is not None:
        return _stage_once_read(entry)
    if entry.fetch is None:
        return ArticleStage.KNOWN_CLOSED if entry.failure is None else ArticleStage.NO_USABLE_ANSWER
    match entry.fetch.access_status:
        case AccessStatus.PAYWALLED:
            return ArticleStage.PAYWALL
        case AccessStatus.BLOCKED:
            return ArticleStage.BLOCKED
        case AccessStatus.ROBOTS_DISALLOWED:
            return ArticleStage.ROBOTS_RULE
        case AccessStatus.NOT_FOUND:
            return ArticleStage.NOT_FOUND
        case AccessStatus.UNSUPPORTED_TYPE:
            return ArticleStage.TYPE_NOT_READ
        case AccessStatus.ERROR:
            return _stage_of_an_error(entry)
        case AccessStatus.ACCESSIBLE | AccessStatus.UNKNOWN:
            raise ValueError("a page with no saved text has a status that says it was read, or none")


def _stage_of_an_error(entry: BatchEntry) -> ArticleStage:
    evidence = _evidence_of(entry)
    if evidence.article_in_pdf:
        return ArticleStage.ARTICLE_IN_A_PDF
    if evidence.extraction_refusal == UnreadableDocument.__name__:
        assert entry.fetch is not None
        match entry.fetch.unreadable_document:
            case DocumentKind.PDF:
                return ArticleStage.PDF_UNREADABLE
            case DocumentKind.HTML:
                return ArticleStage.MARKUP_REFUSED
            case None:
                raise ValueError("a document nobody could read has no kind")
    # The thresholds are only there once a page's text was taken out and measured.
    return ArticleStage.TOO_LITTLE_TEXT if evidence.thresholds is not None else ArticleStage.NO_USABLE_ANSWER


def _stage_once_read(entry: BatchEntry) -> ArticleStage:
    match entry.status:
        case BatchEntryStatus.CUT:
            if entry.is_verified:
                return ArticleStage.CARD_VERIFIED
            only_the_cite = entry.reasons == (CardFailureReason.CITATION_UNVERIFIED.value,)
            return ArticleStage.ONLY_THE_CITE if only_the_cite else ArticleStage.CARD_NOT_VERIFIED
        case BatchEntryStatus.BUDGET_EXCEEDED:
            return ArticleStage.MONEY_REFUSED
        case BatchEntryStatus.FAILED:
            return _stage_of_a_failed_cut(entry)
        case BatchEntryStatus.SKIPPED:
            raise ValueError("a page that was read is not one that was skipped")


def _stage_of_a_failed_cut(entry: BatchEntry) -> ArticleStage:
    failure = entry.failure
    if failure is None:
        raise ValueError("a failed cut says no failure")
    if issubclass(failure, EvidenceDoesNotSupportNeed):
        return ArticleStage.DOES_NOT_SUPPORT
    if issubclass(failure, OutOfTimeError):
        return ArticleStage.OUT_OF_TIME
    if issubclass(failure, ProviderError | InvalidModelOutput) or _MISSING_FIXTURE_CODE in entry.reasons:
        return ArticleStage.MODEL_FAILED
    return ArticleStage.NO_CARD


def _evidence_of(entry: BatchEntry) -> AccessEvidence:
    if entry.fetch is None or entry.fetch.evidence is None:
        raise ValueError("a page that could not be read says nothing of why")
    return entry.fetch.evidence


_WORD_START: Final = re.compile(r"(?<!^)(?=[A-Z])")


def why_no_usable_answer(entry: BatchEntry) -> str:
    """The code of why an entry has no usable answer: `http_503` for an HTTP status."""
    if entry.failure is not None:
        if issubclass(entry.failure, InvalidSourceUrl):
            return "link_not_allowed"
        return "out_of_time" if issubclass(entry.failure, OutOfTimeError) else entry.reasons[0].lower()
    evidence = _evidence_of(entry)
    if evidence.extraction_refusal is not None:
        return f"refused_{_WORD_START.sub('_', evidence.extraction_refusal).lower()}"
    if evidence.extracted_characters == 0:
        return "empty"
    if evidence.fetch_error is not None and evidence.fetch_error != "http_status":
        return evidence.fetch_error
    return f"http_{evidence.status_code}" if evidence.status_code is not None else "no_response"


# ------------------------------------------------------------------------------------------------
# The line
# ------------------------------------------------------------------------------------------------

type Code = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_.:+-]{1,120}$")]
"""A version, or an id from the config. With no space and no slash, it is never a title, a link or a path."""
type EndCode = Annotated[str, StringConstraints(pattern=r"^[A-Z_]{1,80}$")]
type ReasonCode = Annotated[str, StringConstraints(pattern=r"^[a-z0-9_]{1,80}$")]

type FindCommand = Literal["find", "search --auto-cut", "web"]


class _Record(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", strict=True)


class ReadCount(_Record):
    """How many of the pages in one stage were whole articles, and how many were short."""

    whole: NonNegativeInt = 0
    short: NonNegativeInt = 0


class ArticleCounts(_Record):
    """What became of a find's articles. The stages add up to the articles tried, or this can't be made."""

    found: NonNegativeInt
    """Every ranked result handed to the walk."""
    tried: NonNegativeInt
    not_reached: NonNegativeInt
    tried_past_the_20th: NonNegativeInt
    opened_in_full: NonNegativeInt
    """The pages read that were whole articles."""
    short_pages_read: NonNegativeInt
    not_opened: dict[ArticleStage, NonNegativeInt]
    no_usable_answer: dict[ReasonCode, NonNegativeInt]
    """:attr:`ArticleStage.NO_USABLE_ANSWER`'s articles, by reason."""
    read: dict[ArticleStage, ReadCount]
    second_way_of_reading: NonNegativeInt
    """The pages read whose text the second extractor gave. It is not a stage: those articles go on."""

    @model_validator(mode="after")
    def _check_it_adds_up(self) -> Self:
        whole = sum(count.whole for count in self.read.values())
        short = sum(count.short for count in self.read.values())
        if (whole, short) != (self.opened_in_full, self.short_pages_read):
            raise ValueError("the stages of the pages read do not add up")
        if sum(self.not_opened.values()) + whole + short != self.tried:
            raise ValueError("the stages do not add up to the articles tried")
        if self.tried + self.not_reached != self.found:
            raise ValueError("the articles tried and not reached do not add up to those found")
        if sum(self.no_usable_answer.values()) != self.not_opened.get(ArticleStage.NO_USABLE_ANSWER, 0):
            raise ValueError("the reasons for no usable answer do not add up")
        return self


class Parts[Amount: (float, float | None)](_Record):
    """An amount for the whole command, and its parts, which add up to it."""

    command: Amount
    parts: dict[Work, Amount]

    @model_validator(mode="after")
    def _check_it_adds_up(self) -> Self:
        parts = [part for part in self.parts.values() if part is not None]
        unknown = len(parts) < len(self.parts)
        if self.command is None:
            return self
        if unknown or abs(sum(parts) - self.command) > _ROUNDING:
            raise ValueError("the parts do not add up to the command's")
        return self


class FindLine(_Record):
    """One find's figures: one line of the file `add_up_finds.py` reads, and the report's `stages`."""

    version: Literal[1] = LINE_VERSION
    command: FindCommand
    date: datetime.date
    """The day it ended, in UTC."""
    topic: Code | None
    """The topic's id."""
    tool: Code
    """The tool's version."""
    ended: EndCode
    """Why the find ended: the walk's own reason, or one it can't say."""
    outcome: EndCode | None = None
    """A web job's outcome, as its record has it."""
    left_out_for_age: NonNegativeInt | Literal["not recorded"] = Field(
        default=NOT_RECORDED, exclude_if=lambda count: count == NOT_RECORDED
    )
    """The older articles a `find` left out for the date it was given, 0 with no date. They were never found,
    so this stands beside the stages and is in none of their sums. A line that can't say has no such key:
    one from before v1-e43-t16, or a command that leaves none out itself."""
    articles: ArticleCounts | Literal["not recorded"]
    seconds: Parts[float] | Literal["not recorded"]
    usd: Parts[float | None] | Literal["not recorded"]
    """None is an unknown cost: a call nobody can price makes its part and the command unknown."""
    prompts: dict[Code, tuple[Code, ...]] | Literal["not recorded"]
    models: tuple[Code, ...] | Literal["not recorded"]


_ROUNDING: Final = 1e-6


def count_articles(
    entries: Sequence[BatchEntry], *, found: int, short_text_characters: int
) -> ArticleCounts | None:
    """What became of the `found` results of a walk with these `entries`, or None when it can't be said."""
    try:
        return _counted(entries, found, short_text_characters)
    except Exception:
        return None


def _counted(entries: Sequence[BatchEntry], found: int, short_text_characters: int) -> ArticleCounts:
    tried = [entry for entry in entries if entry.asked]
    stages = [(entry, stage_of(entry)) for entry in tried]
    read = Counter(
        (stage, is_short_page(entry.fetch, short_text_characters))
        for entry, stage in stages
        if stage in READ_STAGES
    )
    not_opened = Counter(stage for _, stage in stages if stage not in READ_STAGES)
    return ArticleCounts(
        found=found,
        tried=len(tried),
        not_reached=found - len(tried),
        tried_past_the_20th=sum(entry.rank > _KEPT_BY_A_SEARCH for entry in tried),
        opened_in_full=sum(count for (_, short), count in read.items() if not short),
        short_pages_read=sum(count for (_, short), count in read.items() if short),
        not_opened={stage: not_opened[stage] for stage in ArticleStage if stage not in READ_STAGES},
        no_usable_answer=dict(
            sorted(
                Counter(
                    why_no_usable_answer(entry)
                    for entry, stage in stages
                    if stage is ArticleStage.NO_USABLE_ANSWER
                ).items()
            )
        ),
        read={stage: ReadCount(whole=read[stage, False], short=read[stage, True]) for stage in READ_STAGES},
        second_way_of_reading=sum(_read_the_second_way(entry) for entry in tried),
    )


_SECOND_EXTRACTOR: Final = "readability-lxml/"


def _read_the_second_way(entry: BatchEntry) -> bool:
    snapshot = entry.fetch.snapshot if entry.fetch is not None else None
    return snapshot is not None and snapshot.extractor_version.startswith(_SECOND_EXTRACTOR)


def find_line(
    *,
    command: FindCommand,
    day: datetime.date,
    topic: str | None,
    tool: str,
    ended: str,
    articles: ArticleCounts | None,
    measured: Measured | None,
    command_usd: float | None,
    outcome: str | None = None,
    left_out_for_age: int | None = None,
) -> FindLine | None:
    """A find's line. `articles`, `measured` and `left_out_for_age` are "not recorded" when None, and so is a
    part that can't be said or does not add up to `command_usd`, the command's own cost. None only when no
    line can be made."""
    try:
        return FindLine(
            command=command,
            date=day,
            topic=topic,
            tool=tool,
            ended=ended,
            outcome=outcome,
            left_out_for_age=left_out_for_age if left_out_for_age is not None else NOT_RECORDED,
            articles=articles if articles is not None else NOT_RECORDED,
            seconds=_seconds(measured) or NOT_RECORDED,
            usd=_usd(measured, command_usd) or NOT_RECORDED,
            prompts=dict(measured.prompts) if measured is not None else NOT_RECORDED,
            models=measured.models if measured is not None else NOT_RECORDED,
        )
    except Exception:
        return None


def _seconds(measured: Measured | None) -> Parts[float] | None:
    if measured is None:
        return None
    parts = {work: round(seconds, 3) for work, seconds in measured.seconds.items()}
    return Parts[float](command=round(sum(parts.values()), 3), parts=parts)


def _usd(measured: Measured | None, command_usd: float | None) -> Parts[float | None] | None:
    if measured is None:
        return None
    if None in measured.usd.values():
        command_usd = None
    try:
        return Parts[float | None](command=command_usd, parts=measured.usd)
    except ValueError:
        return None

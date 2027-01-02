"""Many finds' figures added up, for `scripts/add_up_finds.py` (v1-e43-t02).

:func:`find_of_line` reads a find's line of counts, and :func:`find_of_report` a report an earlier build
wrote, which holds fewer figures. **What a find did not record stays unrecorded.** Each total says how many
finds it rests on. One that no find has a figure for is "not recorded", and a share is of the articles tried
by the finds that have the figure. Nothing is ever taken to be 0.

What comes out is counts, seconds, dollars, codes, versions and ids from the config. A report also holds its
sentence, links and titles, and none of them is kept here.
"""

from __future__ import annotations

import math
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from statistics import median
from typing import Final, Literal

from pydantic import BaseModel, ConfigDict

from debate_core.application.batch_cut_service import BatchEntryStatus, BatchStopReason
from debate_core.application.card_types import CardFailureReason, EvidenceDoesNotSupportNeed
from debate_core.application.errors import error_code_of_class
from debate_core.application.find_stages import NOT_RECORDED, READ_STAGES, ArticleStage, FindLine
from debate_core.domain import AccessStatus, VerificationStatus

__all__ = [
    "LEFT_OUT_FOR_AGE",
    "PAGES_READ",
    "AddedUp",
    "Amounts",
    "Find",
    "Total",
    "add_up",
    "find_of_line",
    "find_of_report",
]

PAGES_READ: Final = "pages_read"
"""The pages read, whole and short. A report from before v1-e43-t02 does not tell the two apart."""
LEFT_OUT_FOR_AGE: Final = "left_out_for_age"
"""The older articles left out for the date a find was given. They were never found, so no share is given."""
_COMMAND: Final = "command"
_OPENED: Final = "opened_in_full"


@dataclass(frozen=True, slots=True)
class Find:
    """What is known of one find. A figure that is not in its mapping was not recorded."""

    web: bool
    ended: str | None = None
    outcome: str | None = None
    counts: Mapping[str, int] = field(default_factory=dict[str, int])
    """By the name of a stage or of another count; `<stage>.whole` and `<stage>.short` too."""
    reasons: Mapping[str, int] | None = None
    """Why articles gave no usable answer."""
    seconds: Mapping[str, float] = field(default_factory=dict[str, float])
    """Of each part, and of the whole command as `command`."""
    usd: Mapping[str, float | None] = field(default_factory=dict[str, float | None])
    """The same of the dollars. None is a cost nobody knows."""
    versions: Mapping[str, tuple[str, ...]] = field(default_factory=dict[str, tuple[str, ...]])
    """What it ran with: its topic, tool, prompts and models."""


def find_of_line(line: FindLine) -> Find:
    counts: dict[str, int] = {}
    reasons = None
    if line.articles != NOT_RECORDED:
        articles = line.articles
        counts = {
            "found": articles.found,
            "tried": articles.tried,
            "not_reached": articles.not_reached,
            "tried_past_the_20th": articles.tried_past_the_20th,
            PAGES_READ: articles.opened_in_full + articles.short_pages_read,
            _OPENED: articles.opened_in_full,
            "short_pages_read": articles.short_pages_read,
            "second_way_of_reading": articles.second_way_of_reading,
            **{stage.value: count for stage, count in articles.not_opened.items()},
        }
        for stage, pages in articles.read.items():
            counts[stage.value] = pages.whole + pages.short
            counts[f"{stage.value}.whole"], counts[f"{stage.value}.short"] = pages.whole, pages.short
        reasons = articles.no_usable_answer
    if line.left_out_for_age != NOT_RECORDED:
        counts[LEFT_OUT_FOR_AGE] = line.left_out_for_age
    versions: dict[str, tuple[str, ...]] = {
        "tool": (line.tool,),
        "topic": (line.topic,) if line.topic is not None else (),
    }
    if line.prompts != NOT_RECORDED:
        versions["prompts"] = tuple(
            f"{name}@{version}" for name, all_ in line.prompts.items() for version in all_
        )
    if line.models != NOT_RECORDED:
        versions["models"] = line.models
    return Find(
        web=line.command == "web",
        ended=line.ended,
        outcome=line.outcome,
        counts=counts,
        reasons=reasons,
        seconds=(
            {_COMMAND: line.seconds.command, **{work.value: s for work, s in line.seconds.parts.items()}}
            if line.seconds != NOT_RECORDED
            else {}
        ),
        usd=(
            {_COMMAND: line.usd.command, **{work.value: usd for work, usd in line.usd.parts.items()}}
            if line.usd != NOT_RECORDED
            else {}
        ),
        versions=versions,
    )


# ------------------------------------------------------------------------------------------------
# A report an earlier build wrote
# ------------------------------------------------------------------------------------------------


class _OlderEntry(BaseModel):
    status: BatchEntryStatus | VerificationStatus
    """A card's own status, or what became of an article that gave none."""
    access_status: AccessStatus | None
    fetched: bool
    reasons: tuple[str, ...]
    snapshot_id: str | None


class _OlderReport(BaseModel):
    model_config = ConfigDict(extra="ignore")

    stop_reason: BatchStopReason
    entries: tuple[_OlderEntry, ...]
    command_cost_usd: float | None = None


_CLOSED: Final = {
    AccessStatus.PAYWALLED: ArticleStage.PAYWALL,
    AccessStatus.BLOCKED: ArticleStage.BLOCKED,
    AccessStatus.ROBOTS_DISALLOWED: ArticleStage.ROBOTS_RULE,
    AccessStatus.NOT_FOUND: ArticleStage.NOT_FOUND,
    AccessStatus.UNSUPPORTED_TYPE: ArticleStage.TYPE_NOT_READ,
}
_TOLD_BY_AN_OLDER_REPORT: Final = (
    ArticleStage.KNOWN_CLOSED,
    *_CLOSED.values(),
    ArticleStage.DOES_NOT_SUPPORT,
    ArticleStage.MONEY_REFUSED,
    ArticleStage.ONLY_THE_CITE,
    ArticleStage.CARD_NOT_VERIFIED,
    ArticleStage.CARD_VERIFIED,
)
"""The stages an older report's entries tell apart. The rest it gives one code between several."""
_DOES_NOT_SUPPORT: Final = error_code_of_class(EvidenceDoesNotSupportNeed)


def find_of_report(document: object) -> Find:
    """The figures of a report with no `stages`. Raises :class:`ValueError` for what is no such report, whose
    text can hold the report's own words, so it is never to be printed."""
    report = _OlderReport.model_validate(document)
    stages = Counter(stage for entry in report.entries if (stage := _older_stage(entry)) is not None)
    given = isinstance(document, Mapping) and "command_cost_usd" in document
    return Find(
        web=False,
        ended=report.stop_reason.value,
        counts={
            "tried": len(report.entries),
            PAGES_READ: sum(entry.snapshot_id is not None for entry in report.entries),
            **{stage.value: stages[stage] for stage in _TOLD_BY_AN_OLDER_REPORT},
        },
        usd={_COMMAND: report.command_cost_usd} if given else {},
    )


def _older_stage(entry: _OlderEntry) -> ArticleStage | None:
    if entry.snapshot_id is None:
        closed = None if entry.access_status is None else _CLOSED.get(entry.access_status)
        return closed if closed is None or entry.fetched else ArticleStage.KNOWN_CLOSED
    if entry.status == VerificationStatus.VERIFIED:
        return ArticleStage.CARD_VERIFIED
    if entry.status == VerificationStatus.UNVERIFIED:
        only_the_cite = entry.reasons == (CardFailureReason.CITATION_UNVERIFIED.value,)
        return ArticleStage.ONLY_THE_CITE if only_the_cite else ArticleStage.CARD_NOT_VERIFIED
    if entry.status == BatchEntryStatus.BUDGET_EXCEEDED:
        return ArticleStage.MONEY_REFUSED
    return ArticleStage.DOES_NOT_SUPPORT if _DOES_NOT_SUPPORT in entry.reasons else None


# ------------------------------------------------------------------------------------------------
# Added up
# ------------------------------------------------------------------------------------------------


class _Figures(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class Total(_Figures):
    """One count over the finds that recorded it."""

    count: int
    finds: int
    share_of_tried: float | None
    """Of the articles those finds tried. None when they tried none, and for :data:`LEFT_OUT_FOR_AGE`."""


class Amounts(_Figures):
    """One part's seconds or dollars over the finds that know it."""

    finds: int
    unknown: int
    """Finds that recorded it as unknown, which are in no other figure here."""
    total: float
    middle: float | None
    slowest_tenth: float | None
    """Nine finds in ten took, or cost, this or less."""


class AddedUp(_Figures):
    finds: int
    ended: dict[str, int]
    outcomes: dict[str, int]
    counts: dict[str, Total | Literal["not recorded"]]
    no_usable_answer: dict[str, int] | Literal["not recorded"]
    seconds: dict[str, Amounts | Literal["not recorded"]]
    usd: dict[str, Amounts | Literal["not recorded"]]
    usd_for_each_verified_card: float | Literal["not recorded"] | None
    """Of the finds whose cost and cards are both known. None when they have no verified card."""
    versions: dict[str, dict[str, int]]
    """How many finds ran with each topic, tool, prompt and model, or did not record which."""


_STAGE_COUNTS: Final = tuple(
    name
    for stage in ArticleStage
    for name in (
        (stage.value, f"{stage.value}.whole", f"{stage.value}.short")
        if stage in READ_STAGES
        else (stage.value,)
    )
)
COUNTS: Final = (
    LEFT_OUT_FOR_AGE,
    "found",
    "tried",
    "not_reached",
    "tried_past_the_20th",
    PAGES_READ,
    _OPENED,
    "short_pages_read",
    "second_way_of_reading",
    *_STAGE_COUNTS,
)


def add_up(finds: Sequence[Find], parts: Iterable[str]) -> AddedUp:
    """The figures of `finds` together. `parts` names the parts of a find's seconds and dollars."""
    names = (_COMMAND, *parts)
    reasons = [find.reasons for find in finds if find.reasons is not None]
    return AddedUp(
        finds=len(finds),
        ended=_how_many(find.ended for find in finds),
        outcomes=_how_many(find.outcome for find in finds if find.outcome is not None),
        counts={name: _total(finds, name) for name in COUNTS},
        no_usable_answer=(
            dict(sorted(sum((Counter(each) for each in reasons), Counter[str]()).items()))
            if reasons
            else NOT_RECORDED
        ),
        seconds={name: _amounts([find.seconds for find in finds], name) for name in names},
        usd={name: _amounts([find.usd for find in finds], name) for name in names},
        usd_for_each_verified_card=_usd_for_each_card(finds),
        versions={
            what: _how_many(version for find in finds for version in find.versions.get(what, (NOT_RECORDED,)))
            for what in ("topic", "tool", "prompts", "models")
        },
    )


def _how_many(codes: Iterable[str | None]) -> dict[str, int]:
    return dict(sorted(Counter(code or NOT_RECORDED for code in codes).items()))


def _total(finds: Sequence[Find], name: str) -> Total | Literal["not recorded"]:
    known = [find.counts for find in finds if name in find.counts]
    if not known:
        return NOT_RECORDED
    count = sum(counts[name] for counts in known)
    if name == LEFT_OUT_FOR_AGE:
        return Total(count=count, finds=len(known), share_of_tried=None)
    tried = sum(counts["tried"] for counts in known)
    return Total(count=count, finds=len(known), share_of_tried=count / tried if tried else None)


def _amounts(
    finds: Sequence[Mapping[str, float] | Mapping[str, float | None]], name: str
) -> Amounts | Literal["not recorded"]:
    recorded = [amounts[name] for amounts in finds if name in amounts]
    if not recorded:
        return NOT_RECORDED
    known = sorted(amount for amount in recorded if amount is not None)
    return Amounts(
        finds=len(known),
        unknown=len(recorded) - len(known),
        total=sum(known),
        middle=median(known) if known else None,
        slowest_tenth=known[math.ceil(0.9 * len(known)) - 1] if known else None,
    )


def _usd_for_each_card(finds: Sequence[Find]) -> float | Literal["not recorded"] | None:
    known = [
        (usd, find.counts[ArticleStage.CARD_VERIFIED.value])
        for find in finds
        if ArticleStage.CARD_VERIFIED.value in find.counts and (usd := find.usd.get(_COMMAND)) is not None
    ]
    if not known:
        return NOT_RECORDED
    cards = sum(verified for _, verified in known)
    return sum(usd for usd, _ in known) / cards if cards else None

"""The calendar month so far against the coach's $400: models, web cuts and hosting (`v1-e05-t27`).

`debate-research usage --month` prints what :class:`MonthSpendingService` reads:

* **the command line's models**, dev's and prod's, each from that environment's own usage log on this
  machine, with what AWS bills (Bedrock) and what Anthropic bills (the Claude API) apart;
* **web cuts**, dev's and prod's, from the job table's tallies, as `tub cutting usage` reads them, with the
  part Anthropic bills apart (`v1-e42-t14`);
* **hosting**, from the AWS bill, only when a reader of it is given: each request costs $0.01.

**No call is counted twice.** Bedrock's calls are in our own figures and on the AWS bill. The two are set
side by side and the higher counts: what AWS billed for models above what we logged is a line of its own.
The Claude API is on no AWS bill, so what it billed is in neither side of that: beside the AWS bill it would
hide as many dollars of AWS charges we had not logged.

**A part that could not be read is never a zero.** It is an :class:`Unread`, with why and what cures it, and
the month is then incomplete: its total is a floor. So is a month with a call that had no known price.

**What no part of this sees** is in `docs/process/branching-and-environments.md`, "Model spend".

This module adds up and judges. The readers are integrations, and the words are the command's.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Final, Protocol

from debate_core.application.budget import CalendarMonth, budget_day
from debate_core.application.cut_jobs.spending import WEB_CUT_CAPS
from debate_core.application.errors import DomainError
from debate_core.application.ports.cut_jobs import CutSpendReader
from debate_core.application.settings import (
    DAILY_BUDGET_BACKSTOP_USD,
    HOSTING_MONTHLY_SHARE_USD,
    MONTHLY_MODEL_BUDGET_CEILING_USD,
    PLATFORM_MONTHLY_LIMIT_USD,
)

__all__ = [
    "ENVIRONMENTS",
    "NOTICE_PERCENTS",
    "AwsBill",
    "AwsBillReader",
    "CommandLineMonth",
    "HostingMonth",
    "ModelMonth",
    "ModelMonthReader",
    "MonthNotice",
    "MonthSpending",
    "MonthSpendingService",
    "Unread",
    "WebCutMonth",
    "command_line_day_usd",
    "command_line_share_usd",
    "month_notice",
    "notice_passed",
    "web_share_usd",
]

ENVIRONMENTS: Final = ("dev", "prod")

NOTICE_PERCENTS: Final = (90, 75)
"""The parts of a limit a warning is given at, the higher first."""


def notice_passed(spent_usd: float, limit_usd: float | None) -> int | None:
    """The highest of :data:`NOTICE_PERCENTS` that `spent_usd` has reached, or `None`."""
    if not limit_usd:
        return None
    return next((percent for percent in NOTICE_PERCENTS if spent_usd >= limit_usd * percent / 100), None)


@dataclass(frozen=True, slots=True)
class MonthNotice:
    """One environment's command line is near its month's limit."""

    environment: str
    spent_usd: float
    limit_usd: float
    percent: int
    """Which of :data:`NOTICE_PERCENTS` it has reached."""


def month_notice(environment: str, spent_usd: float, limit_usd: float | None) -> MonthNotice | None:
    """The warning a command that made a paid call gives, or `None` while the month has room."""
    percent = notice_passed(spent_usd, limit_usd)
    if percent is None or limit_usd is None:
        return None
    return MonthNotice(environment, spent_usd, limit_usd, percent)


def web_share_usd(environment: str) -> float:
    """What web cuts may spend in `environment` in a month."""
    return WEB_CUT_CAPS[environment].team_month_microusd / 1e6


def command_line_share_usd(environment: str) -> float:
    """What the command line may spend on models in `environment` in a month: the rest of its figure."""
    return MONTHLY_MODEL_BUDGET_CEILING_USD[environment] - web_share_usd(environment)


def command_line_day_usd(environment: str) -> float:
    """What the command line may spend on models in `environment` in a day."""
    return DAILY_BUDGET_BACKSTOP_USD[environment] - WEB_CUT_CAPS[environment].team_day_microusd / 1e6


@dataclass(frozen=True, slots=True)
class Unread:
    """A part that could not be read. What it cost is unknown, which is not nothing."""

    reason: str
    cure: str | None = None
    """The command that would let it be read, when there is one."""


@dataclass(frozen=True, slots=True)
class ModelMonth:
    """One usage log's calendar month, by who bills it."""

    bedrock_usd: float
    claude_api_usd: float
    unpriced_calls: int
    """Calls to a model with no known price. Their cost is in neither figure."""

    @property
    def spent_usd(self) -> float:
        return self.bedrock_usd + self.claude_api_usd


@dataclass(frozen=True, slots=True)
class AwsBill:
    """The account's charges over some days, sorted into ours and not."""

    models_usd: float
    """Every model charge, whatever tag it carries: calls carry none."""
    hosting_tagged_usd: float
    """What carries one of our `Environment` tags, models left out."""
    hosting_fargate_usd: float
    """The untagged Fargate charge. Matched to the weekly cloud run by its usage type, not proved by a tag."""
    others: tuple[tuple[str, float], ...]
    """Every other charge by service, the largest first. Some of it could be ours."""


class ModelMonthReader(Protocol):
    """One environment's usage log."""

    @property
    def directory(self) -> Path:
        """Where its day files are."""
        ...

    def model_month(self, month: CalendarMonth) -> ModelMonth:
        """`month`'s calls; raises when the log is missing or unreadable."""
        ...


class AwsBillReader(Protocol):
    """The AWS bill."""

    def bill(self, first: date, end: date) -> AwsBill:
        """The charges from `first` up to, and not including, `end`, both UTC days."""
        ...


@dataclass(frozen=True, slots=True)
class CommandLineMonth:
    """One environment's models on the command line."""

    environment: str
    share_usd: float
    read: ModelMonth | Unread


@dataclass(frozen=True, slots=True)
class WebCutMonth:
    """One environment's web cuts. A cut that never said what it cost counts whole."""

    environment: str
    share_usd: float
    read: float | Unread
    anthropic_usd: float = 0.0
    """The part of it Anthropic bills, which is on no AWS bill (`v1-e42-t14`)."""


@dataclass(frozen=True, slots=True)
class HostingMonth:
    """AWS hosting, with the bill it comes from."""

    share_usd: float
    read: AwsBill | Unread


@dataclass(frozen=True, slots=True)
class MonthSpending:
    """The month so far."""

    month: CalendarMonth
    command_line: tuple[CommandLineMonth, ...]
    web_cuts: tuple[WebCutMonth, ...]
    hosting: HostingMonth
    limit_usd: float = PLATFORM_MONTHLY_LIMIT_USD

    @property
    def logged_on_aws_usd(self) -> float:
        """What we counted ourselves of what AWS bills for models: Bedrock's calls, web cuts' among them."""
        logged = sum(part.read.bedrock_usd for part in self.command_line if isinstance(part.read, ModelMonth))
        return logged + sum(
            part.read - part.anthropic_usd for part in self.web_cuts if not isinstance(part.read, Unread)
        )

    @property
    def billed_above_logged_usd(self) -> float | None:
        """What AWS billed for models above what we counted, or `None` when the bill was not read."""
        if isinstance(self.hosting.read, Unread):
            return None
        return max(0.0, self.hosting.read.models_usd - self.logged_on_aws_usd)

    @property
    def total_usd(self) -> float:
        """Every part that was read, once. A floor unless :attr:`complete`."""
        total = self.billed_above_logged_usd or 0.0
        total += sum(part.read.spent_usd for part in self.command_line if isinstance(part.read, ModelMonth))
        total += sum(part.read for part in self.web_cuts if not isinstance(part.read, Unread))
        if isinstance(self.hosting.read, AwsBill):
            total += self.hosting.read.hosting_tagged_usd + self.hosting.read.hosting_fargate_usd
        return total

    @property
    def parts_not_read(self) -> int:
        parts = (*self.command_line, *self.web_cuts, self.hosting)
        return sum(1 for part in parts if isinstance(part.read, Unread))

    @property
    def unpriced_calls(self) -> int:
        return sum(
            part.read.unpriced_calls for part in self.command_line if isinstance(part.read, ModelMonth)
        )

    @property
    def complete(self) -> bool:
        """Whether every part was read and every call had a price."""
        return self.parts_not_read == 0 and self.unpriced_calls == 0

    @property
    def notice_percent(self) -> int | None:
        return notice_passed(self.total_usd, self.limit_usd)


class MonthSpendingService:
    """Reads the month's parts, each on its own, so one that fails hides no other.

    Each reader is given as a factory: naming an AWS profile this machine does not have fails as it is
    built, and that too is a part that was not read. `bill` is `None` when the bill was not asked for.
    """

    def __init__(
        self,
        *,
        logs: Mapping[str, Callable[[], ModelMonthReader]],
        web_cuts: Mapping[str, Callable[[], CutSpendReader]],
        bill: Callable[[], AwsBillReader] | None,
        clock: Callable[[], datetime],
    ) -> None:
        self._logs = logs
        self._web_cuts = web_cuts
        self._bill = bill
        self._clock = clock

    def so_far(self) -> MonthSpending:
        """The calendar month it is now in America/Chicago, up to now."""
        now = self._clock()
        month = CalendarMonth.of(now)
        directories: dict[Path, str] = {}
        return MonthSpending(
            month=month,
            command_line=tuple(
                CommandLineMonth(
                    name, command_line_share_usd(name), self._command_line(name, month, directories)
                )
                for name in ENVIRONMENTS
            ),
            web_cuts=tuple(
                WebCutMonth(name, web_share_usd(name), *self._web(name, month, budget_day(now)))
                for name in ENVIRONMENTS
            ),
            hosting=HostingMonth(HOSTING_MONTHLY_SHARE_USD, self._hosting(month, now)),
        )

    def _command_line(
        self, name: str, month: CalendarMonth, directories: dict[Path, str]
    ) -> ModelMonth | Unread:
        try:
            log = self._logs[name]()
            owner = directories.setdefault(log.directory.resolve(), name)
            if owner != name:
                return Unread(f"its usage log is the same folder as {owner}'s, and is counted there")
            return log.model_month(month)
        except DomainError as error:
            return _unread(error)

    def _web(self, name: str, month: CalendarMonth, today: date) -> tuple[float | Unread, float]:
        """What `name`'s web cuts cost, and the part of it Anthropic bills."""
        try:
            tallies = self._web_cuts[name]()
            days = [
                tallies.team_day(month.first_day + timedelta(days=number))[0] for number in range(today.day)
            ]
        except DomainError as error:
            return _unread(error), 0.0
        return (
            sum(day.committed_microusd for day in days) / 1e6,
            sum(day.anthropic_microusd for day in days) / 1e6,
        )

    def _hosting(self, month: CalendarMonth, now: datetime) -> AwsBill | Unread:
        if self._bill is None:
            return Unread("the AWS bill is read only with --aws: two requests, $0.02")
        end = min(now.astimezone(UTC).date(), month.last_day + timedelta(days=1))
        if end <= month.first_day:
            return Unread("AWS has no whole day of this month to show yet")
        try:
            return self._bill().bill(month.first_day, end)
        except DomainError as error:
            return _unread(error)


def _unread(error: DomainError) -> Unread:
    cure = getattr(error, "hint", None)
    reason = str(error)
    if cure:
        reason = reason.removesuffix(f": {cure}")
    return Unread(reason, cure)

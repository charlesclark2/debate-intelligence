"""The coach's switch and spend report: `tub cutting on|off|status` and `usage` (`v1-e42-t09`, ADR-0021 (2)).

**The switch** is one item every submission and every worker checks. Turning it on is recorded first and
done second, and turning it off is done first and recorded second. So when the audit log does not answer,
cutting never opens unrecorded, and nothing delays closing it.

**The spend** is :class:`~debate_core.application.cut_jobs.usage.CutUsageService`'s figures with each
account's username beside its id. The usernames are looked up when the report is made, and are kept nowhere
and logged nowhere. An account that was removed has none. When the lookup fails the figures are given all
the same, with no name on any of them.
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import date, datetime

from debate_core.application.cut_jobs.usage import CutUsageService, DayUsage
from debate_core.application.errors import StoreError
from debate_core.application.ports.cut_jobs import CoachCutSwitch, CutSpendReader
from debate_core.application.ports.tub import AccountDirectory, AuditSink
from debate_core.application.tub.accounts import account_change
from debate_core.application.tub.audit import AuditAction

__all__ = ["CuttingControl", "CuttingSpend", "NamedUsage"]

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class NamedUsage:
    """What web cuts cost, and whose accounts those are."""

    days: tuple[DayUsage, ...]
    usernames: Mapping[str, str] | None
    """The username of each account in `days` that still exists, or None when they were not looked up."""


class CuttingControl:
    """The coach's switch, each turn of it audited."""

    def __init__(self, *, switch: CoachCutSwitch, audit: AuditSink, clock: Callable[[], datetime]) -> None:
        self._switch = switch
        self._audit = audit
        self._clock = clock

    def is_on(self) -> bool:
        """Whether students who were given cutting can start a cut now."""
        return self._switch.is_on()

    def turn(self, *, on: bool) -> None:
        """Turn cutting on or off for everyone."""
        now = self._clock()
        if on:
            self._audit.record(account_change(AuditAction.CUTTING_TURNED_ON, now))
            self._switch.turn(on=True, at=now)
        else:
            self._switch.turn(on=False, at=now)
            self._audit.record(account_change(AuditAction.CUTTING_TURNED_OFF, now))


class CuttingSpend:
    """What web cuts cost, by day and by account."""

    def __init__(self, *, tallies: CutSpendReader, directory: AccountDirectory | None) -> None:
        self._usage = CutUsageService(tallies)
        self._directory = directory

    def usage(self, first: date, last: date) -> NamedUsage:
        """Each day from `first` to `last` on which a cut counts, oldest first."""
        days = self._usage.usage(first, last)
        return NamedUsage(days, self._usernames({who.account for day in days for who in day.accounts}))

    def _usernames(self, accounts: set[str]) -> Mapping[str, str] | None:
        if self._directory is None:
            return None
        try:
            known = self._directory.list_accounts()
        except StoreError as unanswered:
            logger.warning("the usernames could not be looked up: %s", type(unanswered).__name__)
            return None
        return {account.subject: account.username for account in known if account.subject in accounts}

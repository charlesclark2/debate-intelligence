"""`tub users remove`: an account, its cuts and the counts of its use, for good (`v1-e42-t09`, ADR-0021 (1)).

In this order, and each step waits for the one before:

1. Read the account, ask the job table for its jobs, and delete its day of use from 100 days ago, which is
   past its end already. Nothing is changed yet, so an environment whose apply has not given `TubAccounts`
   both tables refuses here and leaves the account as it was.
2. Sign it out everywhere and disable it, so that it cannot sign in again. Recorded as `account-disabled`.
3. Keep it from cutting, in one step on the table. A session that is still open for its last five minutes
   can then ask for nothing.
4. If a cut it asked for before may still be running, stop. Nothing has been deleted, and a worker could
   still write a result nobody would then find.
5. For each of its jobs, one its student took off their list too, delete the two files and then the record,
   since the record is what finds them. The coach's pages lose them with it (`v1-e42-t23`).
6. Erase the counts of how it used the site (`v1-e42-t30`): today's, tomorrow's and its line with the username
   become an empty mark, which a session still open can't count past, and the days before them are deleted.
   The team's months name nobody, and stay.
7. Delete the account. It goes after those, because without it nobody can say whose jobs are whose.
8. Have the job table erase a coach's stop of the account's cutting (`v1-e42-t24`), a day on. It waits for the
   account to be gone, so that a removal that is given up never leaves a stop that ends by itself.
9. Record `account-removed`.

**A failure up to step 7 is answered by running the command again.** Each step does nothing when it was
already done, and what is left is found afresh. Steps 8 and 9 cannot be repeated, because by then there is no
account to name. :class:`AccountRemovedUnrecorded` says that the removal itself is complete, and
:class:`AccountRemovedStopLeft` that only the stop may stay: an opaque id, a yes and a date.

What the account spent stays counted for 400 days under its subject, and so does the audit log (ADR-0021
(5)). A result whose record has already expired is erased by the bucket's own 90-day rule.
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Generator
from contextlib import contextmanager
from datetime import date, datetime, timedelta
from typing import Final

from debate_core.application.budget import BUDGET_MONTH_ZONE, budget_day
from debate_core.application.errors import DomainError, NotFound, StoreAccessDenied, StoreError
from debate_core.application.ports.cut_jobs import AccountCutRemover, CutResultRemover
from debate_core.application.ports.tub import AccountDirectory, AuditSink, DirectoryAccount
from debate_core.application.ports.tub_usage import UsageEraser
from debate_core.application.tub.accounts import AccountSummary, account_change, summary_of
from debate_core.application.tub.audit import AuditAction
from debate_core.application.tub.identity import parse_username

__all__ = [
    "KEPT_FROM_CUTTING",
    "AccountRemoval",
    "AccountRemovalNotFinished",
    "AccountRemovedStopLeft",
    "AccountRemovedUnrecorded",
]

logger = logging.getLogger(__name__)

KEPT_FROM_CUTTING: Final = timedelta(days=1)
"""How long a removal keeps the account from cutting. Longer than any session or cut lasts, and not for
ever: an account whose removal was given up and that was enabled again can cut the next day."""

COUNTS_MARKED_FOR: Final = timedelta(days=2)
"""How long an account's counts stay refused after a removal: past tomorrow, and so past any open session. An
account whose removal was given up and that was enabled again is counted once the table deleted the marks."""

_OLDEST_COUNTS: Final = 100
"""Days back to where no count can be left: it is kept for 90, and the table deletes it within a few more."""

COUNTS_NEED_THEIR_APPLY: Final = (
    "tub users remove also erases the counts of how the account used the site, and may not reach them here "
    'yet. Their permission comes with v1-e42-t30\'s apply in this environment: "How the site is used" in '
    "docs/runbooks/cut-worker.md. tub users disable works without it"
)

_NOTHING_CHANGED: Final = "the account was not removed, and nothing was changed"
_NOTHING_DELETED: Final = "the removal is not finished, and nothing is deleted yet"
_PARTLY_DELETED: Final = (
    "the removal is not finished: the account can neither sign in nor cut, but it and some of its cuts "
    "or counts are still there"
)


class AccountRemovalNotFinished(DomainError):
    """A removal stopped before the account was deleted. Running it again finishes it.

    The message says how far it got and why it stopped, and names no account.
    """

    def __init__(
        self, how_far: str, why: str, *, hint: str | None = None, run_again_after: str | None = None
    ) -> None:
        self.hint = hint
        self.run_again_after = run_again_after
        """When only time is missing: the clock time from which running it again finishes it."""
        super().__init__(f"{how_far}: {why}")


class AccountRemovedUnrecorded(DomainError):
    """The account, its cuts and its counts are gone; only the audit record of it could not be written."""

    def __init__(self, account_subject: str) -> None:
        self.account_subject = account_subject
        super().__init__(
            "the account, its cuts and its counts are deleted, but the audit log could not record it. Do "
            "not run the command again: there is no account left to remove. Note the account id and the time "
            "by hand"
        )


class AccountRemovedStopLeft(DomainError):
    """The account, its cuts and its counts are gone; the stop of its cutting may still be there."""

    def __init__(self) -> None:
        super().__init__(
            "the account, its cuts and its counts are deleted, but the mark that a coach had stopped its "
            "cutting may still be in the job table. It holds an account id that names nobody any more, that "
            "it was stopped and when. Do not run the command again: there is no account left to remove"
        )


class AccountRemoval:
    """Removes one account. See the module docstring for the order and why."""

    def __init__(
        self,
        *,
        directory: AccountDirectory,
        jobs: AccountCutRemover,
        results: CutResultRemover,
        counts: UsageEraser,
        audit: AuditSink,
        clock: Callable[[], datetime],
    ) -> None:
        self._directory = directory
        self._jobs = jobs
        self._results = results
        self._counts = counts
        self._audit = audit
        self._clock = clock

    def remove(self, username: str) -> AccountSummary:
        """Delete the account, its cuts and its counts; :class:`AccountRemovalNotFinished` if it can't."""
        account = self._directory.get(parse_username(username))
        with _stopping(_NOTHING_CHANGED):
            self._jobs.jobs_of(account.subject)
        try:
            self._counts.delete_day(account.subject, self._days_ago(_OLDEST_COUNTS))
        except StoreAccessDenied as refused:
            raise AccountRemovalNotFinished(
                _NOTHING_CHANGED, str(refused), hint=COUNTS_NEED_THEIR_APPLY
            ) from refused
        except StoreError as stopped:
            raise _stopped(_NOTHING_CHANGED, stopped) from stopped
        with _stopping(_NOTHING_DELETED):
            self._shut_out(account)
            now = self._clock()
            may_run_until = self._jobs.keep_from_cutting(
                account.subject, now=now, until=now + KEPT_FROM_CUTTING
            )
        if may_run_until is not None:
            over = _clock_time(may_run_until)
            raise AccountRemovalNotFinished(
                _NOTHING_DELETED,
                f"a cut this account asked for may still be running until {over}. "
                "The account can neither sign in nor ask for another",
                run_again_after=over,
            )
        with _stopping(_PARTLY_DELETED):
            for job_id in self._jobs.jobs_of(account.subject):
                self._results.delete(job_id)
                self._jobs.delete_job(job_id)
            self._erase_counts(account.subject)
            self._delete(account)
        stop_left = self._stop_left(account.subject)
        try:
            self._record(AuditAction.ACCOUNT_REMOVED, account)
        except StoreError as unrecorded:
            raise AccountRemovedUnrecorded(account.subject) from unrecorded
        if stop_left:
            raise AccountRemovedStopLeft
        return summary_of(account)

    def _stop_left(self, account: str) -> bool:
        """Have the stop erased, and say whether it may have been left. The removal is recorded either way."""
        try:
            self._jobs.forget_stop(account, until=self._clock() + KEPT_FROM_CUTTING)
        except StoreError as problem:
            logger.warning("a removed account's stop may be left: %s", type(problem).__name__)
            return True
        return False

    def _shut_out(self, account: DirectoryAccount) -> None:
        """An account that is already disabled was signed out before it was, and is left as it is."""
        if not account.enabled:
            return
        self._directory.sign_out_everywhere(account.username)
        self._directory.disable(account.username)
        self._record(AuditAction.ACCOUNT_DISABLED, account)

    def _erase_counts(self, account: str) -> None:
        """The marks go first: after them no count is added, so none is left behind by a day deleted early."""
        self._counts.mark_removed(
            account, (self._days_ago(0), self._days_ago(-1)), until=self._clock() + COUNTS_MARKED_FOR
        )
        for number in range(1, _OLDEST_COUNTS + 1):
            self._counts.delete_day(account, self._days_ago(number))

    def _days_ago(self, number: int) -> date:
        return budget_day(self._clock()) - timedelta(days=number)

    def _delete(self, account: DirectoryAccount) -> None:
        """A second try after a lost answer finds no account, which is what was asked for."""
        try:
            self._directory.delete(account.username)
        except NotFound:
            return

    def _record(self, action: AuditAction, account: DirectoryAccount) -> None:
        self._audit.record(account_change(action, self._clock(), account.subject))


@contextmanager
def _stopping(how_far: str) -> Generator[None]:
    """Say how far the removal got when a service stops it, and keep that service's own advice."""
    try:
        yield
    except StoreError as stopped:
        raise _stopped(how_far, stopped) from stopped


def _stopped(how_far: str, why: StoreError) -> AccountRemovalNotFinished:
    return AccountRemovalNotFinished(how_far, str(why), hint=getattr(why, "hint", None))


def _clock_time(moment: datetime) -> str:
    """The first whole minute by which `moment` has passed, as a clock in Chicago shows it."""
    minute = (moment + timedelta(minutes=1, microseconds=-1)).astimezone(BUDGET_MONTH_ZONE)
    return f"{minute:%I:%M %p} on {minute:%Y-%m-%d} (Chicago)".removeprefix("0")

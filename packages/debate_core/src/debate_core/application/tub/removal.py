"""`tub users remove`: an account, its cuts, the counts of its use, its feature requests and its reviews of
the site, for good (`v1-e42-t09`, ADR-0021 (1)).

In this order, and each step waits for the one before:

1. Read the account, ask the job table for its jobs, delete its day of use from 100 days ago, which is past
   its end already, and ask which feature requests and which reviews it sent. Nothing is changed yet, so an
   environment whose applies have not given `TubAccounts` all of that refuses here and leaves the account as
   it was.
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
7. Erase its feature requests (`v1-e42-t31`): today and tomorrow are marked first, so that a session still
   open sends no more, and then every request goes, each before what finds it.
8. Erase its reviews of the site (`v1-e42-t32`) in the same way. The mark replaces the record of when it was
   asked for one.
9. Delete the account. It goes after those, because without it nobody can say whose jobs are whose.
10. Have the job table erase a coach's stop of the account's cutting (`v1-e42-t24`), a day on. It waits for
   the account to be gone, so that a removal that is given up never leaves a stop that ends by itself.
11. Record `account-removed`.

**A failure up to step 9 is answered by running the command again.** Each step does nothing when it was
already done, and what is left is found afresh. Steps 10 and 11 cannot be repeated, because by then there is
no account to name. :class:`AccountRemovedUnrecorded` says that the removal itself is complete, and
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
from debate_core.application.ports.feature_requests import RequestEraser
from debate_core.application.ports.reviews import ReviewEraser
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

REQUESTS_MARKED_FOR: Final = COUNTS_MARKED_FOR
"""How long an account's feature requests stay refused after a removal, for the same reason."""

REVIEWS_MARKED_FOR: Final = COUNTS_MARKED_FOR
"""How long an account is neither asked for a review nor can send one after a removal, for the same reason."""

_OLDEST_COUNTS: Final = 100
"""Days back to where no count can be left: it is kept for 90, and the table deletes it within a few more."""

COUNTS_NEED_THEIR_APPLY: Final = (
    "tub users remove also erases the counts of how the account used the site, and may not reach them here "
    'yet. Their permission comes with v1-e42-t30\'s apply in this environment: "How the site is used" in '
    "docs/runbooks/cut-worker.md. tub users disable works without it"
)

REQUESTS_NEED_THEIR_APPLY: Final = (
    "tub users remove also erases the feature requests the account sent, and may not reach them here yet. "
    'Their permission comes with v1-e42-t31\'s apply in this environment: "Feature requests" in '
    "docs/runbooks/cut-worker.md. tub users disable works without it"
)

REVIEWS_NEED_THEIR_APPLY: Final = (
    "tub users remove also erases the reviews the account sent and when it was asked for them, and may not "
    "reach them here yet. Their permission comes with v1-e42-t32's apply in this environment: \"Reviews of "
    'the site" in docs/runbooks/cut-worker.md. tub users disable works without it'
)

_NOTHING_CHANGED: Final = "the account was not removed, and nothing was changed"
_NOTHING_DELETED: Final = "the removal is not finished, and nothing is deleted yet"
_PARTLY_DELETED: Final = (
    "the removal is not finished: the account can neither sign in nor cut, but it and some of its cuts, "
    "counts, requests or reviews are still there"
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
    """The account and all that was kept of it are gone; only the audit record of it could not be written."""

    def __init__(self, account_subject: str) -> None:
        self.account_subject = account_subject
        super().__init__(
            "the account, its cuts, its counts, its requests and its reviews are deleted, but the audit log "
            "could not record it. Do not run the command again: there is no account left to remove. Note the "
            "account id and the time by hand"
        )


class AccountRemovedStopLeft(DomainError):
    """The account and all that was kept of it are gone; the stop of its cutting may still be there."""

    def __init__(self) -> None:
        super().__init__(
            "the account, its cuts, its counts, its requests and its reviews are deleted, but the mark that "
            "a coach had stopped its cutting may still be in the job table. It holds an account id that "
            "names nobody any more, that it was stopped and when. Do not run the command again: there is no "
            "account left to remove"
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
        requests: RequestEraser,
        reviews: ReviewEraser,
        audit: AuditSink,
        clock: Callable[[], datetime],
    ) -> None:
        self._directory = directory
        self._jobs = jobs
        self._results = results
        self._counts = counts
        self._requests = requests
        self._reviews = reviews
        self._audit = audit
        self._clock = clock

    def remove(self, username: str) -> AccountSummary:
        """Delete the account and all that is kept of it; :class:`AccountRemovalNotFinished` if it can't."""
        account = self._directory.get(parse_username(username))
        with _stopping(_NOTHING_CHANGED):
            self._jobs.jobs_of(account.subject)
        with _stopping(_NOTHING_CHANGED, without_its_apply=COUNTS_NEED_THEIR_APPLY):
            self._counts.delete_day(account.subject, self._days_ago(_OLDEST_COUNTS))
        with _stopping(_NOTHING_CHANGED, without_its_apply=REQUESTS_NEED_THEIR_APPLY):
            self._requests.requests_of(account.subject)
        with _stopping(_NOTHING_CHANGED, without_its_apply=REVIEWS_NEED_THEIR_APPLY):
            self._reviews.reviews_of(account.subject)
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
            self._erase_requests(account.subject)
            self._erase_reviews(account.subject)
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

    def _erase_requests(self, account: str) -> None:
        """The marks go first here too: after them none is sent, so the list that follows is all of them."""
        self._requests.mark_removed(
            account, (self._days_ago(0), self._days_ago(-1)), until=self._clock() + REQUESTS_MARKED_FOR
        )
        for key in self._requests.requests_of(account):
            self._requests.erase(account, key)

    def _erase_reviews(self, account: str) -> None:
        """One mark, which no day limits: after it the account is not asked and sends nothing."""
        self._reviews.mark_removed(account, until=self._clock() + REVIEWS_MARKED_FOR)
        for key in self._reviews.reviews_of(account):
            self._reviews.erase(account, key)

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
def _stopping(how_far: str, *, without_its_apply: str | None = None) -> Generator[None]:
    """Say how far the removal got when a service stops it, and keep that service's own advice, or say which
    apply is missing when the coach may not do this yet."""
    try:
        yield
    except StoreError as stopped:
        hint = getattr(stopped, "hint", None)
        if without_its_apply is not None and isinstance(stopped, StoreAccessDenied):
            hint = without_its_apply
        raise AccountRemovalNotFinished(how_far, str(stopped), hint=hint) from stopped


def _clock_time(moment: datetime) -> str:
    """The first whole minute by which `moment` has passed, as a clock in Chicago shows it."""
    minute = (moment + timedelta(minutes=1, microseconds=-1)).astimezone(BUDGET_MONTH_ZONE)
    return f"{minute:%I:%M %p} on {minute:%Y-%m-%d} (Chicago)".removeprefix("0")

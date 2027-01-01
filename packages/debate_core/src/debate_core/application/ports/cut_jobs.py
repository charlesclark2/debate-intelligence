"""What a cut job needs of the outside: a table, a bucket and a way to start the worker (`v1-e42-t02`).

The adapters are :mod:`debate_core.integrations.cut_jobs`; tests use
:mod:`debate_core.testing.fakes.cut_jobs`, and both answer to
:mod:`debate_core.testing.contracts.cut_job_store`. Every method raises a
:class:`~debate_core.application.errors.StoreError` when the service does not answer, and none puts what
the student typed in a message.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime
from typing import Protocol

from debate_core.application.budget import CalendarMonth
from debate_core.application.cite_answers import CiteAnswers
from debate_core.application.cut_jobs.record import CutJob, CutJobEnd, CutStage
from debate_core.application.cut_jobs.spending import CutCaps, CutRefusal, Tally
from debate_core.application.errors import StoreError

__all__ = [
    "AccountCutRemover",
    "CardsCounted",
    "CoachCutGiver",
    "CoachCutJobs",
    "CoachCutResults",
    "CoachCutStopper",
    "CoachCutSwitch",
    "CutCreation",
    "CutJobStore",
    "CutResultRemover",
    "CutResultStore",
    "CutSpendReader",
    "CutStopReader",
    "CutSwitch",
    "CutWorkerNotStarted",
    "CutWorkerStarter",
    "SpendingCutJobs",
    "StudentCutJobs",
    "StudentCutResults",
    "TeamMonthReader",
]


class CutWorkerNotStarted(StoreError):
    """The worker was certainly not started. Any other `StoreError` from a start leaves that unknown."""

    def __init__(self) -> None:
        super().__init__("the cut worker was not started")


@dataclass(frozen=True, slots=True)
class CutCreation:
    """What came of asking for a job: it was made, it was there already, or it was refused."""

    refusal: CutRefusal | None = None
    already_there: bool = False
    running_job: str | None = None
    """Of `ALREADY_RUNNING`, the job that holds the account's place. None when no job does and the
    account is being kept from cutting (`v1-e42-t09`'s removal)."""


@dataclass(frozen=True, slots=True)
class CardsCounted:
    """How many cards were cut on the site that their owners can save, and since when (`v1-e42-t29`)."""

    cards: int
    since: date
    """The day, in Chicago, that the first card counted was finished on. That card wrote it."""


class CutSwitch(Protocol):
    """The coach's switch. One that was never set is off."""

    def is_on(self) -> bool:
        """Whether web cutting is on."""
        ...


class CoachCutSwitch(CutSwitch, Protocol):
    """The switch as the coach's command line has it: it can be turned as well as read."""

    def turn(self, *, on: bool, at: datetime) -> None:
        """Set the switch."""
        ...


class CutSpendReader(Protocol):
    """Reads the tallies of :mod:`~debate_core.application.cut_jobs.spending`, and no job."""

    def account_day(self, account: str, day: date) -> Tally:
        """One account's day; an empty tally when it asked for nothing."""
        ...

    def team_day(self, day: date) -> tuple[Tally, frozenset[str]]:
        """The team's day, and the accounts that asked for a cut on it."""
        ...


class CutStopReader(Protocol):
    """Whether a coach stopped one account's cutting (`v1-e42-t24`).

    The stop is a record of its own. It has no end: only a coach's giving back ends it, and nothing that
    changes the account's running place does. One that can't be read raises, and is never taken for none.
    """

    def stopped_since(self, account: str) -> datetime | None:
        """When the stop that stands was made; None when none does."""
        ...


class CoachCutGiver(CutStopReader, Protocol):
    """The stop as the coach's command line has it: it can be ended, and not made."""

    def give_cutting_back(self, account: str, *, at: datetime) -> None:
        """End the account's stop; nothing changes for one that has none."""
        ...


class CoachCutStopper(CoachCutGiver, Protocol):
    """The stop as the coach's page has it, which finds the account by one of its cuts."""

    def read(self, job_id: str) -> CutJob | None:
        """The job as written, expired or not."""
        ...

    def stop_cutting(self, account: str, *, at: datetime) -> None:
        """Refuse the account every new job from here on, in one step. One that is running goes on."""
        ...


class CutJobStore(CutSwitch, CutStopReader, Protocol):
    """The job table. Each write names the state it expects, so two writers cannot both win."""

    def count_submission(self, account: str, now: datetime, *, past_limit: bool = False) -> bool:
        """Count one more submission in this clock hour; False when the account has had all of them.

        One that is refused is not counted, unless it is to go `past_limit`: then it is counted all the same.
        """
        ...

    def create(self, job: CutJob, *, caps: CutCaps, instead_of: str | None = None) -> CutCreation:
        """Write a new job with its reservation, in one step, or write nothing and say why.

        It is refused while the switch is off, while a coach's stop stands for the account, while another job
        holds the account's place, and when a whole reservation would pass a cap. For a job that is
        `past_limit`, the account's own two caps are not asked and its tally still goes up; the team's are
        asked as always. `instead_of` names a job that is known to be over and may be put out of that place.
        """
        ...

    def read(self, job_id: str) -> CutJob | None:
        """The job as written, expired or not: :func:`~debate_core.application.cut_jobs.record.standing`
        says what it is now."""
        ...

    def claim(self, job_id: str, *, claim_id: str, now: datetime) -> CutJob | None:
        """Move a job that may be claimed to RUNNING under `claim_id`, and return it; None otherwise."""
        ...

    def record_stage(self, job_id: str, *, claim_id: str, stage: CutStage) -> None:
        """Say what the running job is doing, if `claim_id` still holds it."""
        ...

    def finish(self, job: CutJob, *, claim_id: str, end: CutJobEnd) -> bool:
        """End the running job and settle its reservation, in one step, if `claim_id` still holds it;
        False when it does not, and then nothing is written.

        One that ends with a card its owner can save adds one to the site's count of cards in that same step.
        """
        ...

    def fail_unstarted(self, job: CutJob, *, end: CutJobEnd) -> bool:
        """End a job no worker was started for, and settle it, if it is still QUEUED; False when not."""
        ...


class AccountCutRemover(Protocol):
    """What removing an account does to the job table (`v1-e42-t09`). It reads no job, so no sentence."""

    def jobs_of(self, account: str) -> Sequence[str]:
        """The ids of every job the account asked for that is still kept, oldest first."""
        ...

    def keep_from_cutting(self, account: str, *, now: datetime, until: datetime) -> datetime | None:
        """Refuse the account every new job until `until`, in one step.

        Returns until when a job it asked for before may still be running, or None when none can be.
        Asked again, it still knows. A job that ends in between settles as always and does not give the
        account's place back.
        """
        ...

    def delete_job(self, job_id: str) -> None:
        """Delete the job's record; nothing if it is gone. What it spent stays counted."""
        ...

    def forget_stop(self, account: str, *, until: datetime) -> None:
        """Have the table erase the stop of an account that is gone, once `until` has passed; nothing if
        there is none. Until then it stands."""
        ...


class CutResultRemover(Protocol):
    """What removing an account does to the result bucket (`v1-e42-t09`)."""

    def delete(self, job_id: str) -> None:
        """Delete both files of one job; nothing if they are gone."""
        ...


class CutResultStore(Protocol):
    """The result bucket: each finished job's card, as a manifest and as a .docx."""

    def write(self, job_id: str, *, manifest: bytes, document: bytes) -> None:
        """Keep both files of one job."""
        ...

    def read_manifest(self, job_id: str) -> bytes | None:
        """The card's manifest, or None when there is none."""
        ...


class StudentCutJobs(CutJobStore, Protocol):
    """The job table as the tub has it for a student: their jobs can be counted, listed and taken off their
    list (`v1-e42-t04`, `v1-e42-t23`). Nothing here deletes one.

    `jobs_of` gives ids alone. Whoever shows or removes a job reads it first and checks whose it is.
    """

    def account_day(self, account: str, day: date) -> Tally:
        """One account's day; an empty tally when it asked for nothing."""
        ...

    def submissions_in_hour(self, account: str, now: datetime) -> int:
        """How many submissions of the account this clock hour has counted."""
        ...

    def jobs_of(self, account: str, *, since: datetime) -> Sequence[str]:
        """The ids of the jobs the account asked for at `since` or later, oldest first."""
        ...

    def take_off_the_list(self, job_id: str, *, at: datetime) -> None:
        """Keep on the job's record that its student removed it at `at`, and change nothing else.

        The first time stands. Nothing when the record is gone, which this never writes again.
        """
        ...

    def keep_cite_answers(
        self, job_id: str, *, account: str, answers: CiteAnswers, asked_after: datetime
    ) -> bool:
        """Keep `answers` on the job's record in one step, in place of any it has, and change nothing else
        (`v1-e42-t27`).

        Only while the record is there, is `account`'s, is of a finished card whose gaps are exactly the parts
        `answers` has, is not off its owner's list, and was asked for after `asked_after`. False when any of
        that is not so, and then nothing is written. Of two saves at once one stands, whole.
        """
        ...


class StudentCutResults(CutResultStore, Protocol):
    """The result bucket as the tub has it for a student: their card's file can be downloaded."""

    def read_document(self, job_id: str) -> bytes | None:
        """The card's .docx, or None when there is none."""
        ...


class CoachCutJobs(CutStopReader, Protocol):
    """The job table as the coach's pages read it (`v1-e42-t23`, `v1-e42-t28`): by day, then by account. It
    only reads."""

    def team_day(self, day: date) -> tuple[Tally, frozenset[str]]:
        """The team's day, and the accounts that asked for a cut on it."""
        ...

    def account_day(self, account: str, day: date) -> Tally:
        """One account's day; an empty tally when it asked for nothing."""
        ...

    def jobs_of(self, account: str, *, since: datetime, before: datetime) -> Sequence[str]:
        """The ids of the jobs the account asked for from `since` up to and not at `before`, oldest first."""
        ...

    def read(self, job_id: str) -> CutJob | None:
        """The job as written, expired or not."""
        ...


class TeamMonthReader(Protocol):
    """Reads the team's month and nothing else: all that prod's page may ask of dev (`v1-e42-t29`)."""

    def team_month(self, month: CalendarMonth) -> Tally:
        """The team's month; an empty tally when nobody asked for a cut in it."""
        ...


class SpendingCutJobs(CutSwitch, CoachCutJobs, TeamMonthReader, Protocol):
    """The job table as the coach's page of spending reads it (`v1-e42-t29`). It only reads."""

    def cards_counted(self) -> CardsCounted | None:
        """The site's count of cards; None before the first one."""
        ...


class CoachCutResults(Protocol):
    """The result bucket as the coach's pages read it: the card to show, and never its file."""

    def read_manifest(self, job_id: str) -> bytes | None:
        """The card's manifest, or None when there is none."""
        ...


class CutWorkerStarter(Protocol):
    """Starts the worker on one job, and does not wait for it."""

    def start(self, job_id: str) -> None:
        """Hand the worker the job's id and nothing else.

        Raises :class:`CutWorkerNotStarted` only when no worker can have received it.
        """
        ...

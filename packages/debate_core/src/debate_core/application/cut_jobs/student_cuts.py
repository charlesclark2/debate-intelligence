"""The coach's reads of students' cuts: the debaters, one debater's cuts, and one cut (`v1-e42-t23`,
`v1-e42-t28`, the coach's decisions of 2026-12-27 and 2026-12-28, ADR-0021 (4) and (5)).

**Who and what.** A coach, and every cut a student asked for in the last 90 days
(:data:`~debate_core.application.cut_jobs.record.JOB_LIFETIME`), also one the student took off their list. A
coach's own cut is not one. These methods only read, and the ones that serve a student are
:class:`~debate_core.application.cut_jobs.service.CutJobService`'s and do not change whom they serve.

**The debaters.** Each with a cut that is still kept. The cuts asked for are counted from the jobs. The count
toward the daily limit and the dollars are the tallies `tub cutting usage` reads
(:mod:`~debate_core.application.cut_jobs.usage`), for the same days of Chicago's, so the two agree. A tally is
kept longer than a job, so an account with tallies and no job is not listed.

**Whose cuts.** A tally names an account by its opaque id. The username is the one the account's newest job
keeps, None where that job is from before it was kept. Its role is that job's too: an account is made with its
role, and no command changes it.

**What a page reads.** Nothing lists the table. The list of debaters reads the team's tally of each of the 90
days, which names that day's accounts. For each account it then makes one query of the owner index, or two
when it has no cut in the last 30 days, and reads one job and a tally for each of those 30 days it cut on. It
reads no other job, however many there are. One debater's page makes one query and reads the jobs it shows and
one more: whole days, newest first, until it has :data:`CUTS_ON_A_PAGE`, and it names the day an older page
starts from. Neither opens a card: one cut's own page does, and it alone reads whether a coach stopped the
student's cutting (`v1-e42-t24`).

**Recorded first.** The list of debaters, each page of one debater's cuts and each cut is written to the audit
log with the coach's account before it is given: one debater's page with that account's opaque id, and a cut
with the job's. When the record cannot be written, nothing is given:
:class:`~debate_core.application.tub.access_audit.AccessNotRecorded`. An id with nothing to show is no access.
"""

from __future__ import annotations

import logging
import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field, replace
from datetime import date, datetime, timedelta
from typing import Final, Protocol

from debate_core.application.cite_answers import CiteAnswers
from debate_core.application.cut_jobs.finished_card import FinishedCard
from debate_core.application.cut_jobs.record import (
    JOB_LIFETIME,
    CutFailure,
    CutJob,
    CutState,
    is_job_id,
    standing,
)
from debate_core.application.cut_jobs.result import card_of
from debate_core.application.cut_jobs.spending import day_bounds, job_day
from debate_core.application.errors import StoreError
from debate_core.application.ports.cut_jobs import CoachCutJobs, CoachCutResults
from debate_core.application.ports.tub import AuditSink
from debate_core.application.tub.access_audit import AccessNotRecorded
from debate_core.application.tub.audit import ACCOUNT_SUBJECT_PATTERN, AuditAction, AuditRecord
from debate_core.application.tub.identity import Role

__all__ = [
    "COUNTED_DAYS",
    "CUTS_ON_A_PAGE",
    "Debater",
    "StudentCut",
    "StudentCuts",
    "StudentCutsPage",
    "still_there",
    "students_job",
]

logger = logging.getLogger(__name__)

CUTS_ON_A_PAGE: Final = 25
"""How many cuts are enough for one page of a debater's. The day that reaches it is given whole."""

COUNTED_DAYS: Final = 30
"""The days the list of debaters counts, today among them."""

_ONE_DAY: Final = timedelta(days=1)

_ACCOUNT: Final = re.compile(ACCOUNT_SUBJECT_PATTERN)


@dataclass(frozen=True, slots=True)
class StudentCut:
    """One student's cut as the coach may see it. Its `repr` leaves out who asked and what they typed."""

    job_id: str
    account: str
    """The student's account, by its opaque id."""
    student: str | None = field(repr=False)
    """The student's username; None on a record from before it was kept."""
    asked_at: datetime
    sentence: str = field(repr=False)
    link: str | None = field(repr=False)
    state: CutState
    failure: CutFailure | None
    is_joined: bool
    """Whether its record says that the card joins two distant parts. One with no answer is not marked."""
    is_removed: bool
    """Whether the student took it off their own list."""
    cite_gaps: tuple[str, ...] = ()
    """The parts of its card's cite nobody could confirm (`v1-e42-t26`)."""
    cite_answers: CiteAnswers | None = field(default=None, repr=False)
    """What the student answered for them, and when (`v1-e42-t27`), also once they took the cut off their
    list."""
    card: FinishedCard | None = None
    """The card, where one cut was opened. The list has none."""
    card_unreadable: bool = False
    """That the card could not be opened just now. It may well be there."""
    stopped_since: datetime | None = None
    """Where one cut was opened, since when a coach has its student's cutting stopped; None when it isn't."""


@dataclass(frozen=True, slots=True)
class Debater:
    """One student with a cut that is still kept, and what they cut in the last :data:`COUNTED_DAYS` days. Its
    `repr` leaves out who they are."""

    account: str
    """Their account's opaque id, which is what an address and a record name them by."""
    username: str | None = field(repr=False)
    """None when their newest cut is from before it was kept."""
    cuts: int
    """The cuts they asked for, whatever became of each."""
    counted: int
    """How many of those count toward the daily limit."""
    cost_microusd: int
    """What all of them cost, with the whole reservation for one that has not said."""
    last_cut: datetime
    """When they asked for their newest cut, which may be from before those days."""


@dataclass(frozen=True, slots=True)
class StudentCutsPage:
    """One page of one student's cuts, newest first, and never an empty one."""

    cuts: tuple[StudentCut, ...]
    before: date | None = None
    """What to ask the next page for: the cuts before this day. None when there are no older ones."""

    @property
    def student(self) -> str | None:
        """Whose they are: the username the newest of them that has one keeps."""
        return next((cut.student for cut in self.cuts if cut.student is not None), None)


class StudentCuts:
    """Gives a coach the debaters and their cuts, and records each time."""

    def __init__(
        self,
        *,
        jobs: CoachCutJobs,
        results: CoachCutResults,
        audit: AuditSink,
        clock: Callable[[], datetime],
    ) -> None:
        self._jobs = jobs
        self._results = results
        self._audit = audit
        self._clock = clock

    def debaters(self, *, subject: str, role: Role) -> tuple[Debater, ...]:
        """Every debater with a cut that is still kept, by username, with their last 30 days."""
        now = self._clock()
        today = job_day(now)
        first_counted = today - (COUNTED_DAYS - 1) * _ONE_DAY
        cut_on: dict[str, list[date]] = {}
        day = job_day(now - JOB_LIFETIME)
        while day <= today:
            _, accounts = self._jobs.team_day(day)
            for account in accounts:
                counted = cut_on.setdefault(account, [])
                if day >= first_counted:
                    counted.append(day)
            day += _ONE_DAY
        found = [self._debater(account, days, first_counted, now) for account, days in cut_on.items()]
        self._record(AuditAction.STUDENT_CUTS_LISTED, subject, role, now)
        return tuple(sorted((one for one in found if one is not None), key=_by_username))

    def page(
        self, account: str, *, subject: str, role: Role, before: date | None = None
    ) -> StudentCutsPage | None:
        """The newest cuts of the student `account` is, or the newest of those from before the day `before`,
        in Chicago's days. None, with no record, when there are none to show."""
        now = self._clock()
        oldest, tomorrow = now - JOB_LIFETIME, job_day(now) + _ONE_DAY
        until, _ = day_bounds(tomorrow if before is None else min(before, tomorrow))
        if _ACCOUNT.fullmatch(account) is None or until <= oldest:
            return None
        cuts: list[StudentCut] = []
        older: date | None = None
        for job_id in reversed(self._jobs.jobs_of(account, since=oldest, before=until)):
            job = students_job(self._jobs, job_id, now)
            if job is None:
                continue
            day = job_day(job.created_at)
            if len(cuts) >= CUTS_ON_A_PAGE and day != job_day(cuts[-1].asked_at):
                older = day + _ONE_DAY
                break
            cuts.append(_cut_of(job))
        if not cuts:
            return None
        self._record(AuditAction.ONE_STUDENTS_CUTS_LISTED, subject, role, now, account=account)
        return StudentCutsPage(tuple(cuts), older)

    def cut(self, job_id: str, *, subject: str, role: Role) -> StudentCut | None:
        """One student's cut with its card; None for an id that is not one, with no record."""
        now = self._clock()
        job = students_job(self._jobs, job_id, now)
        if job is None:
            return None
        cut = replace(_cut_of(job), stopped_since=self._jobs.stopped_since(job.owner))
        if job.state is CutState.DONE:
            cut = self._with_its_card(cut, job)
        self._record(AuditAction.STUDENT_CUT_VIEWED, subject, role, now, job_id=job_id)
        return cut

    def _debater(
        self, account: str, cut_on: Iterable[date], first_counted: date, now: datetime
    ) -> Debater | None:
        """The student `account` is, from what they cut on the days `cut_on`. None for a coach, and for an
        account whose cuts are all gone."""
        counted_from, _ = day_bounds(first_counted)
        _, until = day_bounds(job_day(now))
        asked, newest = still_there(self._jobs, account, since=counted_from, before=until)
        if newest is None:
            _, newest = still_there(self._jobs, account, since=now - JOB_LIFETIME, before=counted_from)
        if newest is None or newest.owner_role is not Role.STUDENT or standing(newest, now) is None:
            return None
        tallies = [self._jobs.account_day(account, day) for day in cut_on]
        return Debater(
            account=account,
            username=newest.username,
            cuts=asked,
            counted=sum(tally.cuts for tally in tallies),
            cost_microusd=sum(tally.committed_microusd for tally in tallies),
            last_cut=newest.created_at,
        )

    def _with_its_card(self, cut: StudentCut, job: CutJob) -> StudentCut:
        try:
            card = card_of(self._results, job)
        except StoreError as problem:
            logger.warning(
                "the card of cut job %s could not be opened: %s", cut.job_id, type(problem).__name__
            )
            return replace(cut, card_unreadable=True)
        if card is None:
            return replace(
                cut,
                state=CutState.FAILED,
                failure=CutFailure.RESULT_MISSING,
                is_joined=False,
                cite_gaps=(),
                cite_answers=None,
            )
        return replace(cut, card=card)

    def _record(
        self,
        action: AuditAction,
        subject: str,
        role: Role,
        now: datetime,
        *,
        account: str | None = None,
        job_id: str | None = None,
    ) -> None:
        record = AuditRecord(
            time=now,
            action=action,
            actor_role=role,
            actor_subject=subject,
            account_subject=account,
            cut_job=job_id,
        )
        try:
            self._audit.record(record)
        except StoreError as problem:
            logger.warning("tub audit: a %s record was not written, so the page was not sent", action.value)
            raise AccessNotRecorded(action) from problem


class _JobReader(Protocol):
    def read(self, job_id: str) -> CutJob | None: ...


def students_job(jobs: _JobReader, job_id: str, now: datetime) -> CutJob | None:
    """The job as it stands, when a student asked for it and its 90 days are not over."""
    written = jobs.read(job_id) if is_job_id(job_id) else None
    if written is None or written.owner_role is not Role.STUDENT:
        return None
    return standing(written, now)


def still_there(
    jobs: CoachCutJobs, account: str, *, since: datetime, before: datetime
) -> tuple[int, CutJob | None]:
    """How many jobs the account asked for between the two, and the newest. The index may name one for a
    moment after its account was removed: such a job is left out."""
    job_ids = list(jobs.jobs_of(account, since=since, before=before))
    while job_ids:
        newest = jobs.read(job_ids[-1])
        if newest is not None:
            return len(job_ids), newest
        job_ids.pop()
    return 0, None


def _by_username(debater: Debater) -> tuple[bool, str, str]:
    """One with no username recorded comes last."""
    return debater.username is None, (debater.username or "").casefold(), debater.account


def _cut_of(job: CutJob) -> StudentCut:
    return StudentCut(
        job_id=job.job_id,
        account=job.owner,
        student=job.username,
        asked_at=job.created_at,
        sentence=job.sentence,
        link=job.link,
        state=job.state,
        failure=job.failure,
        is_joined=job.joins_distant_parts is True,
        is_removed=job.removed_at is not None,
        cite_gaps=job.cite_gaps,
        cite_answers=job.cite_answers,
    )

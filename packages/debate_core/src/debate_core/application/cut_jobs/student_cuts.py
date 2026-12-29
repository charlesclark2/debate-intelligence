"""The coach's reads of every student's cuts: a list, and one cut (`v1-e42-t23`, the coach's decision of
2026-12-27, ADR-0021 (4) and (5)).

**Who and what.** A coach, and every cut a student asked for in the last 90 days
(:data:`~debate_core.application.cut_jobs.record.JOB_LIFETIME`), also one the student took off their list. A
coach's own cut is not one. These methods only read, and the ones that serve a student are
:class:`~debate_core.application.cut_jobs.service.CutJobService`'s and do not change whom they serve.

**How the list stays fast.** Nothing lists the table. The team's tally of a day names the accounts that asked
for a cut on it, the owner index gives each one's jobs of that day, and each job is then read. A page is whole
days, newest first, until it has :data:`CUTS_ON_A_PAGE` cuts, and names the day an older page starts from. So
it costs one small read for each day it passes, and then only the jobs it shows, however many the 90 days
hold. It opens no card: one cut's own page does.

**Recorded first.** Each page of the list, and each cut, is written to the audit log with the coach's account,
and the job's id where there is one, before it is given. When the record cannot be written, nothing is given:
:class:`~debate_core.application.tub.access_audit.AccessNotRecorded`. An id with no cut to show is no access.
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass, field, replace
from datetime import date, datetime, timedelta
from typing import Final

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
from debate_core.application.tub.audit import AuditAction, AuditRecord
from debate_core.application.tub.identity import Role

__all__ = ["CUTS_ON_A_PAGE", "StudentCut", "StudentCuts", "StudentCutsPage"]

logger = logging.getLogger(__name__)

CUTS_ON_A_PAGE: Final = 25
"""How many cuts are enough for one page of the list. The day that reaches it is given whole."""

_ONE_DAY: Final = timedelta(days=1)


@dataclass(frozen=True, slots=True)
class StudentCut:
    """One student's cut as the coach may see it. Its `repr` leaves out who asked and what they typed."""

    job_id: str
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


@dataclass(frozen=True, slots=True)
class StudentCutsPage:
    """One page of the list, newest first."""

    cuts: tuple[StudentCut, ...]
    before: date | None = None
    """What to ask the next page for: the cuts before this day. None when there are no older ones."""


class StudentCuts:
    """Gives a coach students' cuts, and records each time."""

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

    def page(self, *, subject: str, role: Role, before: date | None = None) -> StudentCutsPage:
        """The newest cuts, or the newest of those asked for before the day `before`, in Chicago's days."""
        now = self._clock()
        oldest, day = job_day(now - JOB_LIFETIME), job_day(now)
        if before is not None:
            day = min(day, max(before, oldest) - _ONE_DAY)
        cuts: list[StudentCut] = []
        older: date | None = None
        while day >= oldest:
            _, accounts = self._jobs.team_day(day)
            if accounts and len(cuts) >= CUTS_ON_A_PAGE:
                older = day + _ONE_DAY
                break
            asked = [_cut_of(job) for job in self._asked_on(day, accounts, now)]
            cuts.extend(sorted(asked, key=lambda cut: cut.asked_at, reverse=True))
            day -= _ONE_DAY
        self._record(AuditAction.STUDENT_CUTS_LISTED, subject, role, now)
        return StudentCutsPage(tuple(cuts), older)

    def cut(self, job_id: str, *, subject: str, role: Role) -> StudentCut | None:
        """One student's cut with its card; None for an id that is not one, with no record."""
        now = self._clock()
        job = self._students(job_id, now) if is_job_id(job_id) else None
        if job is None:
            return None
        cut = _cut_of(job)
        if job.state is CutState.DONE:
            cut = self._with_its_card(cut, job)
        self._record(AuditAction.STUDENT_CUT_VIEWED, subject, role, now, job_id=job_id)
        return cut

    def _asked_on(self, day: date, accounts: Iterable[str], now: datetime) -> Iterator[CutJob]:
        since, before = day_bounds(day)
        for account in accounts:
            for job_id in self._jobs.jobs_of(account, since=since, before=before):
                job = self._students(job_id, now)
                if job is not None:
                    yield job

    def _students(self, job_id: str, now: datetime) -> CutJob | None:
        """The job as it stands, when a student asked for it and its 90 days are not over."""
        written = self._jobs.read(job_id)
        if written is None or written.owner_role is not Role.STUDENT:
            return None
        return standing(written, now)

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
        self, action: AuditAction, subject: str, role: Role, now: datetime, *, job_id: str | None = None
    ) -> None:
        record = AuditRecord(time=now, action=action, actor_role=role, actor_subject=subject, cut_job=job_id)
        try:
            self._audit.record(record)
        except StoreError as problem:
            logger.warning("tub audit: a %s record was not written, so the page was not sent", action.value)
            raise AccessNotRecorded(action) from problem


def _cut_of(job: CutJob) -> StudentCut:
    return StudentCut(
        job_id=job.job_id,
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

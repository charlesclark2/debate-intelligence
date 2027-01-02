"""In-memory stand-ins for a cut job's table, bucket and worker (`v1-e42-t02`).

The table answers to :class:`~debate_core.testing.contracts.cut_job_store.CutJobStoreContract`, as the
DynamoDB one does. Each can be told to fail its next calls, which is how a test takes a service away.
"""

from __future__ import annotations

import threading
from collections.abc import Callable
from dataclasses import replace
from datetime import date, datetime

from debate_core.application.budget import CalendarMonth
from debate_core.application.cite_answers import CiteAnswers
from debate_core.application.cut_jobs.record import CutJob, CutJobEnd, CutStage, CutState
from debate_core.application.cut_jobs.spending import (
    LONGEST_JOB,
    SUBMISSIONS_AN_HOUR,
    CutCaps,
    CutRefusal,
    Tally,
    job_day,
    job_month,
    settlement_of,
    submission_hour,
    team_refusal,
)
from debate_core.application.errors import StoreUnavailable
from debate_core.application.ports.cut_jobs import CardsCounted, CutCreation, CutWorkerNotStarted

__all__ = ["InMemoryCutJobStore", "InMemoryCutResultStore", "RecordingCutWorkerStarter"]


class _MayFail:
    """Fails each named operation for as long as `failing` holds it, and says which were called."""

    def __init__(self) -> None:
        self.failing: set[str] = set()
        self.calls: list[str] = []

    def _called(self, operation: str) -> None:
        self.calls.append(operation)
        if operation in self.failing:
            raise StoreUnavailable(operation, type(self).__name__, "told to fail")


class InMemoryCutJobStore(_MayFail):
    """The job table, in a dictionary under one lock."""

    def __init__(self) -> None:
        super().__init__()
        self.jobs: dict[str, CutJob] = {}
        self.on = False
        """The coach's switch: off until it is set, as the table's is."""
        self.tallies: dict[tuple[str | None, date | CalendarMonth], Tally] = {}
        """By account, or None for the team, and by day or month."""
        self.places: dict[str, tuple[str | None, datetime]] = {}
        """The job that holds each account's one place, and until when."""
        self.last_cut_until: dict[str, datetime] = {}
        """Of an account kept from cutting, until when a cut it asked for before may still be running."""
        self.stops: dict[str, datetime] = {}
        """Each account a coach stopped, and since when."""
        self.stops_erased_at: dict[str, datetime] = {}
        """Of an account that was removed, when the table erases its stop."""
        self.submissions: dict[tuple[str, datetime], int] = {}
        self.cards: CardsCounted | None = None
        """The site's count of cards."""
        self.stages: list[CutStage] = []
        """Every stage written, in order."""
        self._lock = threading.Lock()

    def is_on(self) -> bool:
        self._called("is_on")
        return self.on

    def turn(self, *, on: bool, at: datetime) -> None:
        self._called("turn")
        self.on = on

    def stopped_since(self, account: str) -> datetime | None:
        self._called("stopped_since")
        return self.stops.get(account)

    def stop_cutting(self, account: str, *, at: datetime) -> None:
        self._called("stop_cutting")
        with self._lock:
            self.stops[account] = at

    def give_cutting_back(self, account: str, *, at: datetime) -> None:
        self._called("give_cutting_back")
        with self._lock:
            self.stops.pop(account, None)

    def forget_stop(self, account: str, *, until: datetime) -> None:
        self._called("forget_stop")
        if account in self.stops:
            self.stops_erased_at[account] = until

    def account_day(self, account: str, day: date) -> Tally:
        self.calls.append("account_day")
        return self.tallies.get((account, day), Tally())

    def team_day(self, day: date) -> tuple[Tally, frozenset[str]]:
        self.calls.append("team_day")
        accounts = frozenset(who for who, when in self.tallies if when == day and who is not None)
        return self.tallies.get((None, day), Tally()), accounts

    def team_month(self, month: CalendarMonth) -> Tally:
        self._called("team_month")
        return self.tallies.get((None, month), Tally())

    def cards_counted(self) -> CardsCounted | None:
        self._called("cards_counted")
        return self.cards

    def submissions_in_hour(self, account: str, now: datetime) -> int:
        self._called("submissions_in_hour")
        return self.submissions.get((account, submission_hour(now)), 0)

    def count_submission(self, account: str, now: datetime, *, past_limit: bool = False) -> bool:
        self._called("count_submission")
        with self._lock:
            hour = (account, submission_hour(now))
            within = self.submissions.get(hour, 0) < SUBMISSIONS_AN_HOUR
            if within or past_limit:
                self.submissions[hour] = self.submissions.get(hour, 0) + 1
            return within

    def create(self, job: CutJob, *, caps: CutCaps, instead_of: str | None = None) -> CutCreation:
        self._called("create")
        with self._lock:
            if job.job_id in self.jobs:
                return CutCreation(already_there=True)
            if not self.on:
                return CutCreation(CutRefusal.TURNED_OFF)
            if job.owner in self.stops:
                return CutCreation(CutRefusal.STOPPED)
            running, until = self.places.get(job.owner, (None, job.created_at))
            if job.created_at < until and (running is None or running != instead_of):
                return CutCreation(CutRefusal.ALREADY_RUNNING, running_job=running)
            account, day, month = (self.tallies.get(key, Tally()) for key in _tallies_of(job))
            if not job.past_limit and caps.day_limits_reached(account):
                return CutCreation(CutRefusal.ACCOUNT_DAY)
            for tally, limit, used in (
                (day, caps.team_day_microusd, CutRefusal.TEAM_DAY),
                (month, caps.team_month_microusd, CutRefusal.TEAM_MONTH),
            ):
                if not tally.has_room(limit):
                    return CutCreation(
                        team_refusal(tally, limit_microusd=limit, now=job.created_at, used=used)
                    )
            until = job.created_at + LONGEST_JOB
            for key, tally in zip(_tallies_of(job), (account, day, month), strict=True):
                self.tallies[key] = tally.reserved(until, job.sent_to, past_limit=job.past_limit)
            self.places[job.owner] = (job.job_id, until)
            self.jobs[job.job_id] = job
            return CutCreation()

    def read(self, job_id: str) -> CutJob | None:
        self._called("read")
        return self.jobs.get(job_id)

    def claim(self, job_id: str, *, claim_id: str, now: datetime) -> CutJob | None:
        self._called("claim")
        if not self._changed(
            job_id, lambda job: job.may_be_claimed(now), lambda job: job.claimed(claim_id, now)
        ):
            return None
        return self.jobs[job_id]

    def record_stage(self, job_id: str, *, claim_id: str, stage: CutStage) -> None:
        self._called("record_stage")
        if self._changed(job_id, _held_by(claim_id), lambda job: replace(job, stage=stage)):
            self.stages.append(stage)

    def finish(self, job: CutJob, *, claim_id: str, end: CutJobEnd) -> bool:
        self._called("finish")
        return self._ended(job, _held_by(claim_id), end)

    def fail_unstarted(self, job: CutJob, *, end: CutJobEnd) -> bool:
        self._called("fail_unstarted")
        return self._ended(job, lambda held: held.state is CutState.QUEUED, end)

    def jobs_of(
        self, account: str, *, since: datetime | None = None, before: datetime | None = None
    ) -> tuple[str, ...]:
        self._called("jobs_of")
        owned = (
            job
            for job in self.jobs.values()
            if job.owner == account
            and (since is None or job.created_at >= since)
            and (before is None or job.created_at < before)
        )
        return tuple(job.job_id for job in sorted(owned, key=lambda job: job.created_at))

    def keep_from_cutting(self, account: str, *, now: datetime, until: datetime) -> datetime | None:
        self._called("keep_from_cutting")
        with self._lock:
            running, busy_until = self.places.get(account, (None, now))
            if running is not None:
                self.last_cut_until[account] = busy_until
            self.places[account] = (None, until)
            may_run_until = self.last_cut_until.get(account)
            return may_run_until if may_run_until is not None and may_run_until > now else None

    def take_off_the_list(self, job_id: str, *, at: datetime) -> None:
        self._called("take_off_the_list")
        self._changed(job_id, lambda job: job.removed_at is None, lambda job: replace(job, removed_at=at))

    def keep_cite_answers(
        self, job_id: str, *, account: str, answers: CiteAnswers, asked_after: datetime
    ) -> bool:
        self._called("keep_cite_answers")
        return self._changed(
            job_id,
            lambda job: (
                job.owner == account
                and job.state is CutState.DONE
                and job.cite_gaps == answers.parts
                and job.removed_at is None
                and job.created_at > asked_after
            ),
            lambda job: replace(job, cite_answers=answers),
        )

    def delete_job(self, job_id: str) -> None:
        self._called("delete_job")
        self.jobs.pop(job_id, None)

    def _ended(self, job: CutJob, allowed: Callable[[CutJob], bool], end: CutJobEnd) -> bool:
        if not self._changed(job.job_id, allowed, lambda held: held.ended(end)):
            return False
        with self._lock:
            settlement = settlement_of(end, job.sent_to, job.owner_role)
            for key in _tallies_of(job):
                self.tallies[key] = self.tallies.get(key, Tally()).settled(settlement)
            if self.places.get(job.owner, (None,))[0] == job.job_id:
                self.places[job.owner] = (job.job_id, end.at)
            if end.gives_a_card_to(job.owner_role):
                counted = self.cards or CardsCounted(0, job_day(end.at))
                self.cards = replace(counted, cards=counted.cards + 1)
        return True

    def _changed(
        self, job_id: str, allowed: Callable[[CutJob], bool], change: Callable[[CutJob], CutJob]
    ) -> bool:
        with self._lock:
            job = self.jobs.get(job_id)
            if job is None or not allowed(job):
                return False
            self.jobs[job_id] = change(job)
            return True


def _tallies_of(job: CutJob) -> tuple[tuple[str | None, date | CalendarMonth], ...]:
    day = job_day(job.created_at)
    return (job.owner, day), (None, day), (None, job_month(job.created_at))


def _held_by(claim_id: str) -> Callable[[CutJob], bool]:
    return lambda job: job.state is CutState.RUNNING and job.claim_id == claim_id


class InMemoryCutResultStore(_MayFail):
    """The result bucket: each job's manifest and document."""

    def __init__(self) -> None:
        super().__init__()
        self.manifests: dict[str, bytes] = {}
        self.documents: dict[str, bytes] = {}

    def write(self, job_id: str, *, manifest: bytes, document: bytes) -> None:
        self._called("write")
        self.manifests[job_id] = manifest
        self.documents[job_id] = document

    def read_manifest(self, job_id: str) -> bytes | None:
        self._called("read_manifest")
        return self.manifests.get(job_id)

    def read_document(self, job_id: str) -> bytes | None:
        self._called("read_document")
        return self.documents.get(job_id)

    def delete(self, job_id: str) -> None:
        self._called("delete")
        self.manifests.pop(job_id, None)
        self.documents.pop(job_id, None)


class RecordingCutWorkerStarter(_MayFail):
    """Remembers which jobs a worker was started for, and starts none."""

    def __init__(self) -> None:
        super().__init__()
        self.started: list[str] = []
        self.refuses = False
        """Whether each start is refused outright. A `failing` one may or may not have been taken."""

    def start(self, job_id: str) -> None:
        self._called("start")
        if self.refuses:
            raise CutWorkerNotStarted
        self.started.append(job_id)

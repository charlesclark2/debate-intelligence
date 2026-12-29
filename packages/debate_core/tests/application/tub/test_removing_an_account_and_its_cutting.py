"""`tub users remove`: a student's account goes last, after every cut it asked for (`v1-e42-t09` ac5).

What is deleted here is gone for good, and once the account is gone nobody can find its cuts. So every
outside call a removal makes is failed in turn, before it is made and after, and the rules are the same
each time: nothing goes while a cut may be running, the account goes last, and the same command run again
finishes the job.

Every name, subject and sentence is synthetic.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from datetime import datetime, timedelta
from typing import Any

import pytest

from debate_core.application.cut_jobs.record import CutCost, CutJob, CutJobEnd
from debate_core.application.cut_jobs.spending import LONGEST_JOB, CutRefusal
from debate_core.application.cut_jobs.student_cuts import StudentCuts
from debate_core.application.errors import NotFound, StoreAccessDenied, StoreUnavailable
from debate_core.application.ports.cut_jobs import CutCreation
from debate_core.application.ports.tub import DirectoryAccount
from debate_core.application.tub.audit import AuditRecord
from debate_core.application.tub.identity import Role
from debate_core.application.tub.removal import (
    AccountRemoval,
    AccountRemovalNotFinished,
    AccountRemovedUnrecorded,
)
from debate_core.testing.contracts.cut_job_store import (
    ACCOUNT,
    CREATED_AT,
    DAY,
    OTHER_ACCOUNT,
    ROOMY_CAPS,
    a_cut_job,
    reserve,
)
from debate_core.testing.fakes.cut_jobs import InMemoryCutJobStore, InMemoryCutResultStore

NAME = "debater.one"
FIRST, SECOND, OTHERS = "a" * 32, "b" * 32, "c" * 32


class Directory:
    """The one account to remove, and what was done to it."""

    def __init__(self, world: World) -> None:
        self._world = world
        self.account: DirectoryAccount | None = DirectoryAccount(NAME, ACCOUNT, frozenset({"student"}), True)
        self.signed_out = False

    def get(self, username: str) -> DirectoryAccount:
        if self.account is None or username != NAME:
            raise NotFound("account", username)
        return self.account

    def sign_out_everywhere(self, username: str) -> None:
        self.signed_out = True

    def disable(self, username: str) -> None:
        self.account = replace(self.get(username), enabled=False)

    def delete(self, username: str) -> None:
        self.get(username)
        assert self._world.cuts_left() == [], "the account went before its cuts"
        self.account = None


class Audit:
    def __init__(self) -> None:
        self.records: list[AuditRecord] = []

    def record(self, record: AuditRecord) -> None:
        self.records.append(record)


class OutsideCalls:
    """Passes each call on, and fails one of them: before it is made, or after, when its answer is lost."""

    def __init__(self) -> None:
        self.made: list[str] = []
        self.fail_at: int | None = None
        self.answer_lost = False
        self.error: Exception = StoreUnavailable("Any", "anything", "told to fail")

    def through(self, target: object) -> Any:
        calls = self

        class Passing:
            def __getattr__(self, name: str) -> Callable[..., Any]:
                def call(*arguments: Any, **named: Any) -> Any:
                    calls.made.append(name)
                    fails = calls.fail_at == len(calls.made)
                    if fails and not calls.answer_lost:
                        raise calls.error
                    answer = getattr(target, name)(*arguments, **named)
                    if fails:
                        raise calls.error
                    return answer

                return call

        return Passing()


class World:
    """An account with two finished cuts, and another student's one."""

    def __init__(self) -> None:
        self.now = CREATED_AT + timedelta(hours=2)
        self.calls = OutsideCalls()
        self.directory, self.audit = Directory(self), Audit()
        self.jobs, self.results = InMemoryCutJobStore(), InMemoryCutResultStore()
        for number, (job_id, owner) in enumerate(
            ((FIRST, ACCOUNT), (SECOND, ACCOUNT), (OTHERS, OTHER_ACCOUNT))
        ):
            self.finish(self.start(job_id, owner, CREATED_AT + timedelta(minutes=30 * number)))
        self.spent = self.jobs.team_day(DAY)

    def start(self, job_id: str, owner: str, at: datetime) -> CutJob:
        job = reserve(self.jobs, a_cut_job(job_id, owner=owner, created_at=at))
        self.jobs.claim(job_id, claim_id="claim", now=at)
        return job

    def finish(self, job: CutJob) -> None:
        self.results.write(job.job_id, manifest=b"{}", document=b"PK")
        end = CutJobEnd(at=job.created_at + timedelta(minutes=3), cost=CutCost(100_000))
        assert self.jobs.finish(job, claim_id="claim", end=end)

    def remove(self) -> None:
        self.calls.made.clear()
        AccountRemoval(
            directory=self.calls.through(self.directory),
            jobs=self.calls.through(self.jobs),
            results=self.calls.through(self.results),
            audit=self.calls.through(self.audit),
            clock=lambda: self.now,
        ).remove(NAME)

    def cuts_left(self) -> list[str]:
        """The removed account's jobs, and the results under the ids it ever had."""
        jobs = [job.job_id for job in self.jobs.jobs.values() if job.owner == ACCOUNT]
        files = [*self.results.manifests, *self.results.documents]
        return sorted({*jobs, *(job_id for job_id in files if job_id != OTHERS)})

    def coach_sees(self) -> list[str]:
        cuts = StudentCuts(jobs=self.jobs, results=self.results, audit=Audit(), clock=lambda: self.now)
        debaters = cuts.debaters(subject="the-coach", role=Role.COACH)
        pages = [cuts.page(one.account, subject="the-coach", role=Role.COACH) for one in debaters]
        return [cut.job_id for page in pages if page for cut in page.cuts]

    def asks_for_a_cut(self) -> CutCreation:
        return self.jobs.create(a_cut_job("d" * 32, created_at=self.now), caps=ROOMY_CAPS)

    def recorded(self) -> list[tuple[str, str | None]]:
        return [(record.action.value, record.account_subject) for record in self.audit.records]


@pytest.fixture
def world() -> World:
    return World()


def test_removing_an_account_deletes_its_cuts_first_and_keeps_the_spend_and_everyone_elses(
    world: World,
) -> None:
    """Also one its student took off their list, and from the coach's pages too (`v1-e42-t23`)."""
    world.jobs.take_off_the_list(SECOND, at=world.now)
    world.now += timedelta(days=60)
    assert world.coach_sees() == [SECOND, FIRST, OTHERS]

    world.remove()

    assert world.coach_sees() == [OTHERS]

    assert (world.directory.account, world.cuts_left()) == (None, [])
    assert world.asks_for_a_cut() == CutCreation(CutRefusal.ALREADY_RUNNING), (
        "a session still open cuts nothing"
    )
    assert world.recorded() == [("account-disabled", ACCOUNT), ("account-removed", ACCOUNT)]
    assert list(world.jobs.jobs) == list(world.results.manifests) == list(world.results.documents) == [OTHERS]
    assert world.jobs.team_day(DAY) == world.spent
    assert NAME not in str([record.to_json() for record in world.audit.records])


CALLS_OF_A_REMOVAL = [
    "get",
    "jobs_of",
    "sign_out_everywhere",
    "disable",
    "record",
    "keep_from_cutting",
    "jobs_of",
    "delete",
    "delete_job",
    "delete",
    "delete_job",
    "delete",
    "record",
]
"""In order. The first two only read; the third `delete` is the account's, and the others a result's."""


def test_the_calls_a_removal_of_cutting_and_account_makes(world: World) -> None:
    """The list the next test walks: a call added to a removal is failed there too."""
    world.remove()

    assert world.calls.made == CALLS_OF_A_REMOVAL


@pytest.mark.parametrize("answer_lost", [False, True], ids=["not-made", "made-but-no-answer"])
@pytest.mark.parametrize(
    "fail_at",
    range(1, len(CALLS_OF_A_REMOVAL) + 1),
    ids=[f"{number:02}-{name}" for number, name in enumerate(CALLS_OF_A_REMOVAL, 1)],
)
def test_a_removal_that_fails_partway_is_finished_by_running_it_again(
    world: World, fail_at: int, answer_lost: bool
) -> None:
    world.calls.fail_at, world.calls.answer_lost = fail_at, answer_lost

    with pytest.raises((StoreUnavailable, AccountRemovalNotFinished, AccountRemovedUnrecorded)) as stopped:
        world.remove()

    account_gone = world.directory.account is None
    assert account_gone is (fail_at == 13 or (fail_at == 12 and answer_lost))
    assert isinstance(stopped.value, AccountRemovedUnrecorded) is (fail_at == 13)
    if fail_at <= 7:
        assert world.cuts_left() == [FIRST, SECOND]
    if fail_at <= 2:
        assert (world.directory.signed_out, world.recorded()) == (False, [])
        assert world.directory.account == DirectoryAccount(NAME, ACCOUNT, frozenset({"student"}), True)
        assert world.asks_for_a_cut() == CutCreation()
        world.jobs.delete_job("d" * 32)
        world.jobs.places.clear()
    if fail_at > 6:
        assert world.directory.signed_out
        assert account_gone or not world.directory.get(NAME).enabled
        assert world.asks_for_a_cut() == CutCreation(CutRefusal.ALREADY_RUNNING)

    world.calls.fail_at = None
    if account_gone:
        with pytest.raises(NotFound):
            world.remove()
    else:
        world.remove()
        assert world.recorded()[-1] == ("account-removed", ACCOUNT)

    assert (world.directory.account, world.cuts_left()) == (None, [])
    assert list(world.jobs.jobs) == list(world.results.manifests) == [OTHERS]


def test_an_account_whose_cut_is_running_loses_nothing_until_the_cut_must_be_over(world: World) -> None:
    started = world.now - timedelta(minutes=2)
    running = world.start("e" * 32, ACCOUNT, started)

    with pytest.raises(AccountRemovalNotFinished) as stopped:
        world.remove()

    # Asked for at 10:58:00.25 in Chicago, so over at 11:25:00.25, and the minute is rounded up.
    assert "may still be running" in str(stopped.value) and "nothing is deleted yet" in str(stopped.value)
    assert "11:26 AM" in str(stopped.value)
    assert NAME not in str(stopped.value)
    assert world.cuts_left() == [FIRST, SECOND, "e" * 32]
    assert world.directory.signed_out and not world.directory.get(NAME).enabled
    assert world.asks_for_a_cut() == CutCreation(CutRefusal.ALREADY_RUNNING)
    assert world.recorded() == [("account-disabled", ACCOUNT)]

    world.finish(running)
    world.now = started + LONGEST_JOB - timedelta(seconds=1)
    with pytest.raises(AccountRemovalNotFinished):
        world.remove()
    assert world.cuts_left() == [FIRST, SECOND, "e" * 32]

    world.now = started + LONGEST_JOB
    world.remove()
    assert (world.directory.account, world.cuts_left()) == (None, [])
    assert world.recorded() == [("account-disabled", ACCOUNT), ("account-removed", ACCOUNT)]


def test_an_account_already_gone_when_its_turn_comes_is_removed_and_recorded(world: World) -> None:
    """botocore sends a delete again when its answer is lost, and the pool then says there is no account."""
    world.calls.fail_at, world.calls.answer_lost = 12, True
    world.calls.error = NotFound("account", NAME)

    world.remove()

    assert world.directory.account is None
    assert world.recorded()[-1] == ("account-removed", ACCOUNT)


def test_before_the_apply_a_removal_with_no_cutting_permission_says_nothing_was_changed(world: World) -> None:
    world.calls.fail_at = 2
    world.calls.error = StoreAccessDenied("Query", "debate-test-tub-cut", hint="the apply comes first")

    with pytest.raises(AccountRemovalNotFinished) as refused:
        world.remove()

    assert "nothing was changed" in str(refused.value)
    assert refused.value.hint == "the apply comes first"
    assert isinstance(refused.value.__cause__, StoreAccessDenied)
    assert world.calls.made == ["get", "jobs_of"]

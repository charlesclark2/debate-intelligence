"""`tub users remove`: a student's account goes last, after every cut it asked for (`v1-e42-t09` ac5), the
counts of how it used the site (`v1-e42-t30` ac6), its feature requests (`v1-e42-t31` ac8) and its reviews of
the site (`v1-e42-t32` ac4).

What is deleted here is gone for good, and once the account is gone nobody can find its cuts. So every
outside call a removal makes is failed in turn, before it is made and after, and the rules are the same
each time: nothing goes while a cut may be running, the account goes last, and the same command run again
finishes the job.

Every name, subject and sentence is synthetic.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from datetime import date, datetime, timedelta
from typing import Any

import pytest

from debate_core.application.cut_jobs.record import CutCost, CutJob, CutJobEnd
from debate_core.application.cut_jobs.spending import LONGEST_JOB, CutRefusal
from debate_core.application.cut_jobs.student_cuts import StudentCuts
from debate_core.application.errors import NotFound, StoreAccessDenied, StoreUnavailable
from debate_core.application.ports.cut_jobs import CutCreation
from debate_core.application.ports.tub import DirectoryAccount
from debate_core.application.tub.audit import AuditRecord
from debate_core.application.tub.feature_requests import RequestSent
from debate_core.application.tub.identity import Role
from debate_core.application.tub.removal import (
    COUNTS_NEED_THEIR_APPLY,
    REQUESTS_NEED_THEIR_APPLY,
    REVIEWS_NEED_THEIR_APPLY,
    AccountRemoval,
    AccountRemovalNotFinished,
    AccountRemovedStopLeft,
    AccountRemovedUnrecorded,
)
from debate_core.application.tub.usage import UsageCount
from debate_core.testing.contracts.cut_job_store import (
    ACCOUNT,
    CREATED_AT,
    DAY,
    OTHER_ACCOUNT,
    ROOMY_CAPS,
    a_cut_job,
    reserve,
)
from debate_core.testing.contracts.feature_requests import a_request, sent
from debate_core.testing.contracts.reviews import a_review, asked_and_sent
from debate_core.testing.fakes.cut_jobs import InMemoryCutJobStore, InMemoryCutResultStore
from debate_core.testing.fakes.feature_requests import InMemoryFeatureRequests
from debate_core.testing.fakes.reviews import InMemoryReviews
from debate_core.testing.fakes.tub_usage import InMemoryUsageCounts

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
        assert self._world.counts_left() == set(), "the account went before its counts"
        assert self._world.requests_left() == set(), "the account went before its requests"
        assert self._world.reviews_left() == set(), "the account went before its reviews"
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
    """An account with two finished cuts, some days of use, two feature requests and two reviews, and another
    student's one cut, use, request and review."""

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
        for owner in (ACCOUNT, OTHER_ACCOUNT):
            self.jobs.stop_cutting(owner, at=CREATED_AT)
        self.counts = InMemoryUsageCounts()
        for owner in (ACCOUNT, OTHER_ACCOUNT):
            for days_ago in (0, 1, 30):
                self.uses_the_site(owner, DAY - timedelta(days=days_ago))
        self.requests = InMemoryFeatureRequests()
        for number, owner in enumerate((ACCOUNT, OTHER_ACCOUNT, ACCOUNT)):
            sent(self.requests, a_request(number, account=owner), day=DAY)
        self.reviews = InMemoryReviews()
        for number, owner in enumerate((ACCOUNT, OTHER_ACCOUNT, ACCOUNT)):
            asked_at = self.now - timedelta(days=60 - 30 * number)
            asked_and_sent(self.reviews, a_review(number, account=owner, sent_at=asked_at))

    def uses_the_site(self, account: str, day: date) -> bool:
        """What a sign-in counts, and whether the day took it."""
        self.counts.signed_in(account, f"{account}.name", day)
        counted = self.counts.count_day(account, day, UsageCount.SIGN_INS, 1)
        if counted:
            self.counts.count_month(day, UsageCount.SIGN_INS, 1)
        return counted

    def counts_left(self) -> set[object]:
        """The removed account's days of use, and its line."""
        days: set[object] = {day for account, day in self.counts.by_day if account == ACCOUNT}
        return days | {one.username for one in self.counts.by_account.values() if one.account == ACCOUNT}

    def requests_left(self) -> set[str]:
        """The removed account's requests, and what is left to find one by."""
        kept = {one.key for one in self.requests.kept.values() if one.account == ACCOUNT}
        return kept | {key for account, key in self.requests.finders if account == ACCOUNT}

    def reviews_left(self) -> set[str]:
        """The removed account's reviews, what is left to find one by, and when it was asked."""
        kept = {one.key for one in self.reviews.kept.values() if one.account == ACCOUNT}
        found = {key for account, key in self.reviews.finders if account == ACCOUNT}
        return (
            kept | found | {one.asking for account, one in self.reviews.asked.items() if account == ACCOUNT}
        )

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
            counts=self.calls.through(self.counts),
            requests=self.calls.through(self.requests),
            reviews=self.calls.through(self.reviews),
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
        """Whether the removal alone keeps the account from cutting: its stop is set aside."""
        self.jobs.stops.pop(ACCOUNT, None)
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
    assert world.jobs.stops_erased_at == {ACCOUNT: world.now + timedelta(days=1)}, "a coach's stop goes too"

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
    "delete_day",
    "requests_of",
    "reviews_of",
    "sign_out_everywhere",
    "disable",
    "record",
    "keep_from_cutting",
    "jobs_of",
    "delete",
    "delete_job",
    "delete",
    "delete_job",
    "mark_removed",
    *["delete_day"] * 100,
    "mark_removed",
    "requests_of",
    "erase",
    "erase",
    "mark_removed",
    "reviews_of",
    "erase",
    "erase",
    "delete",
    "forget_stop",
    "record",
]
"""In order. The first five change nothing: the third deletes a day past its end. The third `delete` is the
account's, and the others a result's."""

RECORD = len(CALLS_OF_A_REMOVAL)
THE_STOP, THE_ACCOUNT = RECORD - 1, RECORD - 2
FAILED_ONE_BY_ONE = [*range(1, 18), *range(THE_ACCOUNT - 9, RECORD + 1)]
"""Every call but 98 of the hundred days, which are one call made over and over."""


def test_the_calls_a_removal_of_cutting_and_account_makes(world: World) -> None:
    """The list the next test walks: a call added to a removal is failed there too."""
    world.remove()

    assert world.calls.made == CALLS_OF_A_REMOVAL


@pytest.mark.parametrize("answer_lost", [False, True], ids=["not-made", "made-but-no-answer"])
@pytest.mark.parametrize(
    "fail_at",
    FAILED_ONE_BY_ONE,
    ids=[f"{number:03}-{CALLS_OF_A_REMOVAL[number - 1]}" for number in FAILED_ONE_BY_ONE],
)
def test_a_removal_that_fails_partway_is_finished_by_running_it_again(
    world: World, fail_at: int, answer_lost: bool
) -> None:
    world.calls.fail_at, world.calls.answer_lost = fail_at, answer_lost

    problems = (AccountRemovalNotFinished, AccountRemovedUnrecorded, AccountRemovedStopLeft)
    with pytest.raises((StoreUnavailable, *problems)) as stopped:
        world.remove()

    account_gone = world.directory.account is None
    assert account_gone is (fail_at >= THE_STOP or (fail_at == THE_ACCOUNT and answer_lost))
    assert isinstance(stopped.value, AccountRemovedUnrecorded) is (fail_at == RECORD)
    assert isinstance(stopped.value, AccountRemovedStopLeft) is (fail_at == THE_STOP)
    assert (world.recorded()[-1:] == [("account-removed", ACCOUNT)]) is (
        fail_at == THE_STOP or (fail_at == RECORD and answer_lost)
    )
    assert bool(world.jobs.stops_erased_at) is (fail_at == RECORD or (fail_at == THE_STOP and answer_lost)), (
        "a removal that is given up leaves a stop that never ends by itself"
    )
    if fail_at <= 10:
        assert world.cuts_left() == [FIRST, SECOND]
        assert len(world.counts_left()) == 4
        assert len(world.requests_left()) == 2
        assert len(world.reviews_left()) == 3
    if fail_at <= 5:
        assert (world.directory.signed_out, world.recorded()) == (False, [])
        assert world.directory.account == DirectoryAccount(NAME, ACCOUNT, frozenset({"student"}), True)
        assert world.asks_for_a_cut() == CutCreation()
        world.jobs.delete_job("d" * 32)
        world.jobs.places.clear()
    if fail_at > 9:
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
    assert (world.counts_left(), world.requests_left(), world.reviews_left()) == (set(), set(), set())
    assert list(world.jobs.jobs) == list(world.results.manifests) == [OTHERS]


def test_an_account_whose_cut_is_running_loses_nothing_until_the_cut_must_be_over(world: World) -> None:
    started = world.now - timedelta(minutes=2)
    world.jobs.give_cutting_back(ACCOUNT, at=started)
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
    world.calls.fail_at, world.calls.answer_lost = THE_ACCOUNT, True
    world.calls.error = NotFound("account", NAME)

    world.remove()

    assert world.directory.account is None
    assert world.recorded()[-1] == ("account-removed", ACCOUNT)


@pytest.mark.parametrize(
    ("fail_at", "hint"),
    [
        (2, "the apply comes first"),
        (3, COUNTS_NEED_THEIR_APPLY),
        (4, REQUESTS_NEED_THEIR_APPLY),
        (5, REVIEWS_NEED_THEIR_APPLY),
    ],
    ids=["cuts", "counts", "requests", "reviews"],
)
def test_before_an_apply_a_removal_says_nothing_was_changed_and_what_it_waits_for(
    world: World, fail_at: int, hint: str
) -> None:
    def left() -> tuple[object, ...]:
        account = world.directory.account
        return world.counts_left(), world.requests_left(), world.reviews_left(), account

    before = left()
    world.calls.fail_at = fail_at
    world.calls.error = StoreAccessDenied("Query", "debate-test-tub-cut", hint="the apply comes first")

    with pytest.raises(AccountRemovalNotFinished) as refused:
        world.remove()

    assert "nothing was changed" in str(refused.value)
    assert refused.value.hint == hint
    assert isinstance(refused.value.__cause__, StoreAccessDenied)
    assert world.calls.made == CALLS_OF_A_REMOVAL[:fail_at]
    assert left() == before


def test_a_removal_erases_the_accounts_counts_alone_and_an_open_session_cant_bring_them_back(
    world: World,
) -> None:
    for days_ago in (89, 99):
        world.uses_the_site(ACCOUNT, DAY - timedelta(days=days_ago))
    months = dict(world.counts.by_month)

    world.remove()

    tomorrow = DAY + timedelta(days=1)
    assert [world.uses_the_site(ACCOUNT, day) for day in (DAY, tomorrow)] == [False, False]
    assert world.counts_left() == set()
    assert world.counts.by_month == months, "the team's totals name nobody, and stay"
    assert [one.account for one in world.counts.by_account.values()] == [OTHER_ACCOUNT]
    assert {account for account, _ in world.counts.by_day} == {OTHER_ACCOUNT}
    assert len(world.counts.by_day) == 3
    for (account, _), until in world.counts.marks.items():
        assert account == ACCOUNT
        assert until - world.now == timedelta(days=2)


def test_a_removal_erases_the_accounts_requests_alone_and_an_open_session_cant_send_another(
    world: World,
) -> None:
    """Also when the session is open over midnight."""
    world.remove()

    tomorrow = DAY + timedelta(days=1)
    for day in (DAY, tomorrow):
        assert sent(world.requests, a_request(7, account=ACCOUNT), day=day) is RequestSent.ACCOUNT_REMOVED
    assert [one.account for one in world.requests.newest(50)] == [OTHER_ACCOUNT]
    two_days_on = world.now + timedelta(days=2)
    assert world.requests.marks == {(ACCOUNT, DAY): two_days_on, (ACCOUNT, tomorrow): two_days_on}


def test_a_removal_erases_the_accounts_reviews_alone_and_an_open_page_cant_send_another(world: World) -> None:
    """Nor is the account asked again."""
    unanswered = a_review(3, account=ACCOUNT, sent_at=world.now + timedelta(days=30))
    world.now = unanswered.sent_at
    assert world.reviews.ask(ACCOUNT, unanswered.key[-32:], at=world.now)

    world.remove()

    assert world.reviews_left() == set()
    assert not world.reviews.send(unanswered)
    assert not world.reviews.ask(ACCOUNT, "d" * 32, at=world.now + timedelta(days=1))
    assert [one.account for one in world.reviews.newest(50)] == [OTHER_ACCOUNT]
    assert world.reviews.marks == {ACCOUNT: world.now + timedelta(days=2)}

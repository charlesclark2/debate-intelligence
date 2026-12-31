"""What every `CutJobStore` must do, wherever it keeps the jobs (`v1-e42-t02`).

A job is spent on once. That rests on the table's conditions and nothing else: two deliveries of one
event reach two workers at once, and the store must let one of them have it. So each write here is tried
from every state it must refuse, by a second writer holding a different claim.

Nor is it paid for twice, or for nothing (`v1-e42-t03`): a job exists only with its reservation in all
three tallies, and its end settles all three.

Subclass :class:`CutJobStoreContract` in a `Test...` class and give it a `store` fixture that starts empty.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import replace
from datetime import UTC, date, datetime, timedelta
from typing import Protocol

import pytest

from debate_core.application.budget import CalendarMonth
from debate_core.application.cite_answers import CiteAnswers, GapAnswer, StatedDate
from debate_core.application.cut_jobs.model_company import ModelCompany
from debate_core.application.cut_jobs.record import (
    QUEUED_LIMIT,
    UNKNOWN_COST,
    CutCost,
    CutFailure,
    CutJob,
    CutJobEnd,
    CutStage,
    CutState,
)
from debate_core.application.cut_jobs.spending import (
    LONGEST_JOB,
    RESERVED_MICROUSD,
    SUBMISSIONS_AN_HOUR,
    CutCaps,
    CutRefusal,
    Tally,
)
from debate_core.application.ports.cut_jobs import (
    AccountCutRemover,
    CardsCounted,
    CoachCutStopper,
    CoachCutSwitch,
    CutCreation,
    CutSpendReader,
    SpendingCutJobs,
    StudentCutJobs,
)
from debate_core.application.tub.identity import Role
from debate_core.evidence.card_types import CardType
from debate_core.retrieval.passage_check import MissingCount, PassageCounts, TextKind, Uncheckable

__all__ = [
    "ACCOUNT",
    "CREATED_AT",
    "DAY",
    "JOB_ID",
    "OTHER_ACCOUNT",
    "ROOMY_CAPS",
    "CutJobStoreContract",
    "SwitchedCutJobStore",
    "a_cut_job",
    "reserve",
]

JOB_ID = "0123456789abcdef0123456789abcdef"
OTHER_JOB_ID = "f" * 32
CREATED_AT = datetime(2026, 12, 22, 15, 0, 0, 250_000, tzinfo=UTC)
DAY = date(2026, 12, 22)
DAY_BEFORE = CREATED_AT - timedelta(days=1)
ACCOUNT = "11111111-2222-3333-4444-555555555555"
OTHER_ACCOUNT = "99999999-8888-7777-6666-555555555555"
ROOMY_CAPS = CutCaps(100, 100_000_000, 100_000_000, 100_000_000)
DONE = CutJobEnd(at=CREATED_AT + timedelta(minutes=3), cost=CutCost(123_456))
AT_ITS_LIMIT = CutJobEnd(DONE.at, DONE.cost, CutFailure.LIMIT_REACHED)
TWO_GAPS = replace(DONE, cite_gaps=("authors", "published_at"))
ALL_GAPS = replace(DONE, cite_gaps=("authors", "title", "publication", "published_at"))
TWO_ANSWERS = CiteAnswers(
    (GapAnswer("authors", None), GapAnswer("published_at", StatedDate(1987, 3))),
    DONE.at + timedelta(minutes=1),
)


class SwitchedCutJobStore(
    CutSpendReader,
    CoachCutSwitch,
    CoachCutStopper,
    AccountCutRemover,
    StudentCutJobs,
    SpendingCutJobs,
    Protocol,
):
    """A whole store: the tub's and the worker's part, and what the coach's pages and commands use."""

    def jobs_of(
        self, account: str, *, since: datetime | None = None, before: datetime | None = None
    ) -> Sequence[str]:
        """The account's jobs: the student's list bounds it on one side, the coach's on both."""
        ...


def reserve(store: SwitchedCutJobStore, job: CutJob) -> CutJob:
    """Put `job` in `store` with cutting on and nothing near a cap."""
    store.turn(on=True, at=job.created_at)
    assert store.create(job, caps=ROOMY_CAPS) == CutCreation()
    return job


def a_cut_job(
    job_id: str = JOB_ID,
    *,
    owner: str = ACCOUNT,
    link: str | None = None,
    card_type: CardType | None = None,
    created_at: datetime = CREATED_AT,
    sent_to: ModelCompany | None = None,
    owner_role: Role = Role.STUDENT,
    username: str | None = "debater.one",
    past_limit: bool = False,
) -> CutJob:
    """A queued job, as the tub writes one."""
    return CutJob(
        job_id=job_id,
        owner=owner,
        owner_role=owner_role,
        sentence="Autonomous weapons lower the threshold for war",
        topic_id="ld-2027-jan-feb-military-ai",
        created_at=created_at,
        link=link,
        card_type=card_type,
        sent_to=sent_to,
        username=username,
        past_limit=past_limit,
    )


class CutJobStoreContract:
    """The rules, for a `store` that starts empty."""

    def test_a_cut_job_comes_back_as_it_was_written(self, store: SwitchedCutJobStore) -> None:
        plain = a_cut_job()
        full = a_cut_job(
            OTHER_JOB_ID,
            owner=OTHER_ACCOUNT,
            link="https://example.org/a?b=1",
            card_type=next(iter(CardType)),
            sent_to=ModelCompany.ANTHROPIC,
            username=None,
            owner_role=Role.COACH,
            past_limit=True,
        )

        reserve(store, plain)
        reserve(store, full)

        assert store.read(JOB_ID) == plain
        assert store.read(OTHER_JOB_ID) == full

    def test_a_cut_job_nobody_wrote_is_none(self, store: SwitchedCutJobStore) -> None:
        assert store.read(JOB_ID) is None
        assert store.claim(JOB_ID, claim_id="first", now=CREATED_AT) is None
        assert not store.finish(a_cut_job(), claim_id="first", end=DONE)
        assert not store.fail_unstarted(a_cut_job(), end=DONE)
        store.record_stage(JOB_ID, claim_id="first", stage=CutStage.CUTTING)
        assert store.read(JOB_ID) is None

    def test_a_cut_job_id_is_written_once(self, store: SwitchedCutJobStore) -> None:
        first = a_cut_job()
        reserve(store, first)
        store.turn(on=False, at=CREATED_AT)

        again = store.create(replace(first, sentence="Another sentence"), caps=ROOMY_CAPS)

        assert again == CutCreation(already_there=True)
        assert store.read(JOB_ID) == first
        assert store.team_day(DAY)[0].cuts == 1

    def test_a_cut_job_is_claimed_once(self, store: SwitchedCutJobStore) -> None:
        job = a_cut_job()
        reserve(store, job)
        now = CREATED_AT + timedelta(seconds=2)

        claimed = store.claim(JOB_ID, claim_id="first", now=now)

        assert claimed == replace(job, state=CutState.RUNNING, claim_id="first", started_at=now)
        assert store.claim(JOB_ID, claim_id="second", now=now) is None
        assert store.read(JOB_ID) == claimed

    @pytest.mark.parametrize(
        ("waited", "claimable"),
        [(QUEUED_LIMIT - timedelta(milliseconds=1), True), (QUEUED_LIMIT, False), (timedelta(days=8), False)],
    )
    def test_a_cut_job_that_waited_too_long_is_not_claimed(
        self, store: SwitchedCutJobStore, waited: timedelta, claimable: bool
    ) -> None:
        reserve(store, a_cut_job())

        claimed = store.claim(JOB_ID, claim_id="late", now=CREATED_AT + waited)

        assert (claimed is not None) is claimable

    def test_only_the_claim_that_holds_a_cut_job_writes_to_it(self, store: SwitchedCutJobStore) -> None:
        reserve(store, a_cut_job())
        store.record_stage(JOB_ID, claim_id="first", stage=CutStage.SEARCHING)
        assert not store.finish(a_cut_job(), claim_id="first", end=DONE), "a queued job has no holder"
        claimed = store.claim(JOB_ID, claim_id="first", now=CREATED_AT)
        assert claimed is not None

        store.record_stage(JOB_ID, claim_id="second", stage=CutStage.CUTTING)
        assert not store.finish(a_cut_job(), claim_id="second", end=DONE)
        assert store.read(JOB_ID) == claimed

        store.record_stage(JOB_ID, claim_id="first", stage=CutStage.CUTTING)
        assert store.read(JOB_ID) == replace(claimed, stage=CutStage.CUTTING)

    @pytest.mark.parametrize(
        "end",
        [
            DONE,
            replace(DONE, passage=PassageCounts()),
            replace(DONE, passage=PassageCounts((MissingCount(TextKind.BOX, 3, 2_467),))),
            replace(DONE, passage=PassageCounts(uncheckable=Uncheckable.NOT_A_WEB_PAGE)),
            replace(
                DONE,
                passage=PassageCounts(
                    (MissingCount(TextKind.RAISED_NUMBER, 2, 3),), uncheckable=Uncheckable.NOT_A_WEB_PAGE
                ),
            ),
            replace(DONE, passage=PassageCounts(may_be_only_an_abstract=True)),
            replace(
                DONE,
                passage=PassageCounts(
                    uncheckable=Uncheckable.PAGE_DOES_NOT_MATCH, may_be_only_an_abstract=True
                ),
            ),
            replace(DONE, every_word_underlined=True),
            replace(DONE, every_word_underlined=False),
            replace(DONE, joins_distant_parts=True),
            replace(DONE, joins_distant_parts=False),
            replace(DONE, cite_gaps=("published_at",)),
            replace(
                DONE,
                joins_distant_parts=True,
                cite_gaps=("authors", "title", "publication", "published_at"),
                stopped_by=CutFailure.TOOK_TOO_LONG,
            ),
            CutJobEnd(at=DONE.at, cost=CutCost(0), failure=CutFailure.NO_ARTICLE_FOUND),
            CutJobEnd(at=DONE.at, cost=UNKNOWN_COST, failure=CutFailure.TOOK_TOO_LONG),
        ],
        ids=[
            "done-unchecked",
            "done-nothing-missing",
            "done-text-missing",
            "done-not-checkable",
            "done-not-checkable-with-a-raised-number",
            "done-from-a-short-text",
            "done-from-a-short-text-and-not-checkable",
            "done-every-word-underlined",
            "done-a-word-left-bare",
            "done-joins-distant-parts",
            "done-joins-none",
            "done-a-gap-in-its-cite",
            "done-joined-with-four-gaps-and-stopped",
            "failed-free",
            "failed-unknown-cost",
        ],
    )
    def test_an_ended_cut_job_stays_ended(self, store: SwitchedCutJobStore, end: CutJobEnd) -> None:
        reserve(store, a_cut_job())
        claimed = store.claim(JOB_ID, claim_id="first", now=CREATED_AT)
        assert claimed is not None

        assert store.finish(a_cut_job(), claim_id="first", end=end)

        ended = replace(
            claimed,
            state=end.state,
            finished_at=end.at,
            failure=end.failure,
            cost=end.cost,
            passage=end.passage,
            every_word_underlined=end.every_word_underlined,
            joins_distant_parts=end.joins_distant_parts,
            cite_gaps=end.cite_gaps,
        )
        other = CutJobEnd(
            at=end.at + timedelta(minutes=1), cost=CutCost(9), failure=CutFailure.INTERNAL_ERROR
        )
        assert store.read(JOB_ID) == ended
        assert not store.finish(a_cut_job(), claim_id="first", end=other)
        assert not store.fail_unstarted(a_cut_job(), end=other)
        assert store.claim(JOB_ID, claim_id="again", now=CREATED_AT + timedelta(minutes=5)) is None
        store.record_stage(JOB_ID, claim_id="first", stage=CutStage.CHECKING)
        assert store.read(JOB_ID) == ended

    def test_a_cut_job_no_worker_was_started_for_is_ended_only_while_it_waits(
        self, store: SwitchedCutJobStore
    ) -> None:
        end = CutJobEnd(at=CREATED_AT, cost=CutCost(0), failure=CutFailure.COULD_NOT_START)
        reserve(store, a_cut_job())
        reserve(store, a_cut_job(OTHER_JOB_ID, owner=OTHER_ACCOUNT))
        store.claim(OTHER_JOB_ID, claim_id="first", now=CREATED_AT)

        assert store.fail_unstarted(a_cut_job(), end=end)
        assert not store.fail_unstarted(a_cut_job(OTHER_JOB_ID, owner=OTHER_ACCOUNT), end=end)

        assert store.read(JOB_ID) == replace(
            a_cut_job(), state=CutState.FAILED, finished_at=CREATED_AT, failure=end.failure, cost=end.cost
        )
        assert store.claim(JOB_ID, claim_id="late", now=CREATED_AT) is None

    # What a job may spend -----------------------------------------------------------------------

    @pytest.mark.parametrize(
        ("caps", "refusal"),
        [
            (replace(ROOMY_CAPS, account_day_cuts=1), CutRefusal.ACCOUNT_DAY),
            (replace(ROOMY_CAPS, account_day_microusd=1_499_999), CutRefusal.ACCOUNT_DAY),
            (replace(ROOMY_CAPS, team_day_microusd=1_499_999), CutRefusal.TEAM_DAY),
            (replace(ROOMY_CAPS, team_month_microusd=1_499_999), CutRefusal.TEAM_MONTH),
            (replace(ROOMY_CAPS, account_day_cuts=2, team_day_microusd=1_500_000), None),
        ],
        ids=["account-count", "account-day", "team-day", "team-month", "to-the-last-dollar"],
    )
    def test_a_cut_job_that_would_pass_a_cap_is_not_written(
        self, store: SwitchedCutJobStore, caps: CutCaps, refusal: CutRefusal | None
    ) -> None:
        unknown = CutJobEnd(at=CREATED_AT, cost=UNKNOWN_COST, failure=CutFailure.TOOK_TOO_LONG)
        first = reserve(store, a_cut_job())
        store.claim(JOB_ID, claim_id="first", now=CREATED_AT)
        assert store.finish(first, claim_id="first", end=unknown)
        before = store.team_day(DAY)

        made = store.create(a_cut_job(OTHER_JOB_ID), caps=caps)

        assert made == CutCreation(refusal)
        assert (store.read(OTHER_JOB_ID) is None) is (refusal is not None)
        assert (store.team_day(DAY) == before) is (refusal is not None)

    @pytest.mark.parametrize(
        "caps",
        [replace(ROOMY_CAPS, account_day_cuts=1), replace(ROOMY_CAPS, account_day_microusd=1_499_999)],
        ids=["account-count", "account-day"],
    )
    def test_a_cut_job_past_its_accounts_limit_is_reserved_counted_and_settled_as_any_other(
        self, store: SwitchedCutJobStore, caps: CutCaps
    ) -> None:
        """`v1-e42-t18`. It leaves out the account's own two conditions and nothing else of the write."""
        self._spent_one(store, UNKNOWN_COST)
        assert store.create(a_cut_job(OTHER_JOB_ID), caps=caps) == CutCreation(CutRefusal.ACCOUNT_DAY)
        past = a_cut_job(OTHER_JOB_ID, owner_role=Role.COACH, past_limit=True)

        assert store.create(past, caps=caps) == CutCreation()

        for tally in (store.team_day(DAY)[0], store.account_day(ACCOUNT, DAY)):
            assert (tally.cuts, tally.past_limit) == (2, 1)
            assert (tally.committed_microusd, tally.held_microusd) == (1_500_000, RESERVED_MICROUSD)
        store.claim(OTHER_JOB_ID, claim_id="first", now=CREATED_AT)
        assert store.finish(past, claim_id="first", end=AT_ITS_LIMIT)
        for tally in (store.team_day(DAY)[0], store.account_day(ACCOUNT, DAY)):
            assert (tally.cuts, tally.past_limit) == (1, 1), "the count comes back, and it did go past"
            assert (tally.committed_microusd, tally.held_microusd) == (750_000 + 123_456, 0)

    @pytest.mark.parametrize(
        ("caps", "refusal"),
        [
            (replace(ROOMY_CAPS, team_day_microusd=1_499_999), CutRefusal.TEAM_DAY),
            (replace(ROOMY_CAPS, team_month_microusd=1_499_999), CutRefusal.TEAM_MONTH),
            (ROOMY_CAPS, CutRefusal.ALREADY_RUNNING),
            (ROOMY_CAPS, CutRefusal.TURNED_OFF),
        ],
        ids=["team-day", "team-month", "another-is-running", "cutting-is-off"],
    )
    def test_a_cut_job_past_its_accounts_limit_is_refused_by_every_other_rule(
        self, store: SwitchedCutJobStore, caps: CutCaps, refusal: CutRefusal
    ) -> None:
        if refusal is CutRefusal.ALREADY_RUNNING:
            reserve(store, a_cut_job())
        else:
            self._spent_one(store, UNKNOWN_COST)
        store.turn(on=refusal is not CutRefusal.TURNED_OFF, at=CREATED_AT)
        before = (store.team_day(DAY), store.account_day(ACCOUNT, DAY))
        past = a_cut_job(OTHER_JOB_ID, owner_role=Role.COACH, past_limit=True)

        made = store.create(past, caps=replace(caps, account_day_cuts=1))

        assert made.refusal is refusal
        assert store.read(OTHER_JOB_ID) is None
        assert (store.team_day(DAY), store.account_day(ACCOUNT, DAY)) == before

    @staticmethod
    def _spent_one(store: SwitchedCutJobStore, cost: CutCost) -> None:
        """One ended cut of the account's, at `cost`. It ends as it is asked for, so nothing is running."""
        job = reserve(store, a_cut_job())
        store.claim(JOB_ID, claim_id="first", now=CREATED_AT)
        assert store.finish(job, claim_id="first", end=replace(DONE, at=CREATED_AT, cost=cost))

    def test_a_cut_job_waits_only_for_dollars_that_may_come_back(self, store: SwitchedCutJobStore) -> None:
        reserve(store, a_cut_job())
        caps = replace(ROOMY_CAPS, team_day_microusd=1_000_000)
        over = CREATED_AT + LONGEST_JOB

        def refused_at(now: datetime) -> CutCreation:
            return store.create(a_cut_job(OTHER_JOB_ID, owner=OTHER_ACCOUNT, created_at=now), caps=caps)

        assert refused_at(over - timedelta(seconds=1)) == CutCreation(CutRefusal.TEAM_BUSY)
        assert refused_at(over) == CutCreation(CutRefusal.TEAM_DAY), "a dead job's $0.75 stays"

    def test_an_account_has_one_cut_job_running(self, store: SwitchedCutJobStore) -> None:
        first = reserve(store, a_cut_job())
        second = a_cut_job(OTHER_JOB_ID)

        assert store.create(second, caps=ROOMY_CAPS) == CutCreation(
            CutRefusal.ALREADY_RUNNING, running_job=JOB_ID
        )
        assert store.create(second, caps=ROOMY_CAPS, instead_of="0" * 32).refusal is not None

        assert store.create(second, caps=ROOMY_CAPS, instead_of=JOB_ID) == CutCreation()
        store.claim(JOB_ID, claim_id="late", now=CREATED_AT)
        assert store.finish(first, claim_id="late", end=DONE), "it settles though its place is taken"
        third = a_cut_job("2" * 32)
        assert store.create(third, caps=ROOMY_CAPS).running_job == OTHER_JOB_ID

    def test_a_stopped_account_starts_no_cut_job_until_a_coach_gives_it_back(
        self, store: SwitchedCutJobStore
    ) -> None:
        """`v1-e42-t24`. No time ends the stop, and no other account is held by it."""
        store.turn(on=True, at=CREATED_AT)
        assert store.stopped_since(ACCOUNT) is None
        store.stop_cutting(ACCOUNT, at=CREATED_AT)

        for asked_at in (CREATED_AT, CREATED_AT + timedelta(days=400)):
            refused = store.create(a_cut_job(created_at=asked_at), caps=ROOMY_CAPS)
            assert refused == CutCreation(CutRefusal.STOPPED)
        assert store.stopped_since(ACCOUNT) == CREATED_AT
        assert (store.read(JOB_ID), store.team_day(DAY)) == (None, (Tally(), frozenset()))
        assert store.stopped_since(OTHER_ACCOUNT) is None
        assert store.create(a_cut_job(OTHER_JOB_ID, owner=OTHER_ACCOUNT), caps=ROOMY_CAPS) == CutCreation()

        store.give_cutting_back(ACCOUNT, at=DONE.at)

        assert store.stopped_since(ACCOUNT) is None
        assert store.create(a_cut_job(created_at=DONE.at), caps=ROOMY_CAPS) == CutCreation()

    def test_a_cut_job_that_is_running_when_its_account_is_stopped_finishes_and_lifts_no_stop(
        self, store: SwitchedCutJobStore
    ) -> None:
        running = reserve(store, a_cut_job())
        store.stop_cutting(ACCOUNT, at=CREATED_AT)
        assert store.claim(JOB_ID, claim_id="first", now=CREATED_AT) is not None, "a queued one starts too"
        assert store.finish(running, claim_id="first", end=DONE)
        assert store.team_day(DAY)[0].committed_microusd == 123_456, "it settles as any other"

        next_one = a_cut_job(OTHER_JOB_ID, created_at=DONE.at)
        for instead_of in (None, JOB_ID):
            refused = store.create(next_one, caps=ROOMY_CAPS, instead_of=instead_of)
            assert refused == CutCreation(CutRefusal.STOPPED)

    def test_giving_cutting_back_leaves_a_cut_job_that_still_runs_in_its_place(
        self, store: SwitchedCutJobStore
    ) -> None:
        reserve(store, a_cut_job())
        store.stop_cutting(ACCOUNT, at=CREATED_AT)
        store.stop_cutting(ACCOUNT, at=CREATED_AT)
        store.give_cutting_back(ACCOUNT, at=CREATED_AT)

        one_more = a_cut_job(OTHER_JOB_ID, created_at=CREATED_AT + timedelta(minutes=1))
        refused = store.create(one_more, caps=ROOMY_CAPS)

        assert refused == CutCreation(CutRefusal.ALREADY_RUNNING, running_job=JOB_ID)
        assert store.create(one_more, caps=ROOMY_CAPS, instead_of=JOB_ID) == CutCreation()

    @pytest.mark.parametrize("cut_first", [False, True], ids=["nothing-running", "a-cut-running"])
    def test_what_a_removal_does_to_an_accounts_place_neither_ends_a_stop_nor_is_ended_by_one(
        self, store: SwitchedCutJobStore, cut_first: bool
    ) -> None:
        """A removal that was given up keeps the account from cutting for a day, whatever a coach does."""
        store.turn(on=True, at=CREATED_AT)
        if cut_first:
            reserve(store, a_cut_job())
        store.stop_cutting(ACCOUNT, at=CREATED_AT)
        may_run_until = store.keep_from_cutting(ACCOUNT, now=CREATED_AT, until=CREATED_AT + timedelta(days=1))
        assert may_run_until == (CREATED_AT + LONGEST_JOB if cut_first else None), "it waits for a cut"

        def asked_after(hours: int) -> CutCreation:
            asked = a_cut_job(OTHER_JOB_ID, created_at=CREATED_AT + timedelta(hours=hours))
            return store.create(asked, caps=ROOMY_CAPS)

        assert asked_after(48) == CutCreation(CutRefusal.STOPPED), "the block is over and the stop is not"
        store.give_cutting_back(ACCOUNT, at=CREATED_AT)
        assert asked_after(1) == CutCreation(CutRefusal.ALREADY_RUNNING)
        assert asked_after(48) == CutCreation()

    @pytest.mark.parametrize("stopped", [False, True], ids=["", "stopped-too"])
    @pytest.mark.parametrize(
        ("caps", "refusal"),
        [
            (ROOMY_CAPS, None),
            (ROOMY_CAPS, CutRefusal.TURNED_OFF),
            (ROOMY_CAPS, CutRefusal.ALREADY_RUNNING),
            (replace(ROOMY_CAPS, account_day_cuts=1), CutRefusal.ACCOUNT_DAY),
            (replace(ROOMY_CAPS, team_day_microusd=1_499_999), CutRefusal.TEAM_DAY),
            (replace(ROOMY_CAPS, team_month_microusd=1_499_999), CutRefusal.TEAM_MONTH),
        ],
        ids=[
            "already-there",
            "cutting-is-off",
            "another-is-running",
            "account-day",
            "team-day",
            "team-month",
        ],
    )
    def test_each_refusal_is_told_apart_beside_a_stop(
        self, store: SwitchedCutJobStore, caps: CutCaps, refusal: CutRefusal | None, stopped: bool
    ) -> None:
        """`v1-e42-t24`: the stop is one more condition of the write, and moves the place of no other."""
        if refusal is CutRefusal.ALREADY_RUNNING:
            reserve(store, a_cut_job())
        else:
            self._spent_one(store, UNKNOWN_COST)
        store.turn(on=refusal is not CutRefusal.TURNED_OFF, at=CREATED_AT)
        if stopped:
            store.stop_cutting(ACCOUNT, at=CREATED_AT)
        before = (store.team_day(DAY), store.account_day(ACCOUNT, DAY))

        made = store.create(a_cut_job(OTHER_JOB_ID if refusal else JOB_ID), caps=caps)

        if refusal is None:
            assert made == CutCreation(already_there=True)
        elif stopped and refusal is not CutRefusal.TURNED_OFF:
            assert made == CutCreation(CutRefusal.STOPPED)
        else:
            assert made.refusal is refusal
        assert (store.team_day(DAY), store.account_day(ACCOUNT, DAY)) == before

    def test_no_cut_job_is_written_until_cutting_is_turned_on(self, store: SwitchedCutJobStore) -> None:
        assert not store.is_on()
        assert store.create(a_cut_job(), caps=ROOMY_CAPS) == CutCreation(CutRefusal.TURNED_OFF)

        store.turn(on=True, at=CREATED_AT)
        assert store.is_on()
        store.turn(on=False, at=CREATED_AT)

        assert store.create(a_cut_job(), caps=ROOMY_CAPS) == CutCreation(CutRefusal.TURNED_OFF)
        assert store.read(JOB_ID) is None
        assert store.team_day(DAY) == (Tally(), frozenset())

    @pytest.mark.parametrize(
        ("end", "left"),
        [
            (DONE, Tally(1, 123_456)),
            (CutJobEnd(DONE.at, CutCost(900_000), CutFailure.NO_VERIFIED_CARD), Tally(1, 900_000)),
            (CutJobEnd(DONE.at, UNKNOWN_COST, CutFailure.TOOK_TOO_LONG), Tally(1, 750_000, 0, 1)),
            (CutJobEnd(DONE.at, CutCost(0), CutFailure.NO_ARTICLE_FOUND), Tally()),
            (None, Tally(1, 750_000, 750_000, 1)),
        ],
        ids=["done", "cost-more", "unknown-cost", "failed-free", "never-ended"],
    )
    def test_a_cut_job_is_settled_at_what_it_cost_or_keeps_its_reservation(
        self, store: SwitchedCutJobStore, end: CutJobEnd | None, left: Tally
    ) -> None:
        job = reserve(store, a_cut_job())
        assert store.account_day(ACCOUNT, DAY).committed_microusd == RESERVED_MICROUSD
        store.claim(JOB_ID, claim_id="first", now=CREATED_AT)
        if end is not None:
            assert store.finish(job, claim_id="first", end=end)
            assert not store.finish(job, claim_id="first", end=end), "and is settled once"

        team, accounts = store.team_day(DAY)

        left = replace(left, held_until=CREATED_AT + LONGEST_JOB)
        assert (team, store.account_day(ACCOUNT, DAY)) == (left, left)
        assert accounts == {ACCOUNT}

    @pytest.mark.parametrize(
        ("sent_to", "end", "anthropics"),
        [
            (ModelCompany.ANTHROPIC, replace(DONE, anthropic_cost=CutCost(100_000)), 100_000),
            (ModelCompany.ANTHROPIC, replace(DONE, anthropic_cost=CutCost(0)), 0),
            (ModelCompany.ANTHROPIC, replace(DONE, cost=UNKNOWN_COST, anthropic_cost=UNKNOWN_COST), 750_000),
            (ModelCompany.ANTHROPIC, CutJobEnd(DONE.at, CutCost(0), CutFailure.COULD_NOT_START), 0),
            (ModelCompany.ANTHROPIC, None, 750_000),
            (ModelCompany.AMAZON, replace(DONE, anthropic_cost=CutCost(0)), 0),
            (ModelCompany.AMAZON, replace(DONE, cost=UNKNOWN_COST, anthropic_cost=CutCost(0)), 0),
            (ModelCompany.AMAZON, None, 0),
            (None, DONE, 0),
        ],
        ids=[
            "known",
            "ended-before-anthropic-was-asked",
            "unknown",
            "never-started",
            "never-ended",
            "on-bedrock",
            "on-bedrock-unknown",
            "on-bedrock-never-ended",
            "from-before-the-company-was-kept",
        ],
    )
    def test_a_tally_keeps_apart_what_anthropic_bills_for_cut_jobs(
        self,
        store: SwitchedCutJobStore,
        sent_to: ModelCompany | None,
        end: CutJobEnd | None,
        anthropics: int,
    ) -> None:
        """A cost nobody knows is the whole reservation there too (`v1-e42-t14`)."""
        job = reserve(store, a_cut_job(sent_to=sent_to))
        store.claim(JOB_ID, claim_id="first", now=CREATED_AT)
        if end is not None:
            assert store.finish(job, claim_id="first", end=end)

        assert store.team_day(DAY)[0].anthropic_microusd == anthropics
        assert store.account_day(ACCOUNT, DAY).anthropic_microusd == anthropics

    @pytest.mark.parametrize("cost", [CutCost(3_000), CutCost(0)], ids=["billed", "not-billed"])
    @pytest.mark.parametrize(
        "ended",
        [
            CutJobEnd(DONE.at, DONE.cost, CutFailure.MODEL_DECLINED),
            replace(DONE, cite_gaps=("authors",), stopped_by=CutFailure.MODEL_DECLINED),
        ],
        ids=["with-no-card", "after-a-card-with-a-gap"],
    )
    def test_a_declined_cut_job_is_counted_whatever_it_cost(
        self, store: SwitchedCutJobStore, ended: CutJobEnd, cost: CutCost
    ) -> None:
        job = reserve(store, a_cut_job())
        store.claim(JOB_ID, claim_id="first", now=CREATED_AT)
        assert store.finish(job, claim_id="first", end=replace(ended, cost=cost))

        for tally in (store.team_day(DAY)[0], store.account_day(ACCOUNT, DAY)):
            assert (tally.cuts, tally.declined, tally.committed_microusd) == (1, 1, cost.microusd)

    @pytest.mark.parametrize("cost", [CutCost(104_000), UNKNOWN_COST], ids=["known-cost", "unknown-cost"])
    @pytest.mark.parametrize(
        ("owner_role", "joins", "counted"),
        [
            (Role.STUDENT, True, 0),
            (Role.STUDENT, False, 1),
            (Role.STUDENT, None, 1),
            (Role.COACH, True, 1),
        ],
        ids=["a-students-joined-card", "a-students-other-card", "a-record-with-no-answer", "the-coachs-own"],
    )
    def test_a_students_joined_cut_job_gives_back_its_count_once_and_no_dollar(
        self, store: SwitchedCutJobStore, owner_role: Role, joins: bool | None, counted: int, cost: CutCost
    ) -> None:
        """`v1-e42-t22`: the coach's ruling of 2026-12-27. Neither a worker that ends the job again, nor its
        student's removal, nor a delete gives anything more back."""
        job = reserve(store, a_cut_job(owner_role=owner_role))
        store.claim(JOB_ID, claim_id="first", now=CREATED_AT)
        end = replace(DONE, cost=cost, joins_distant_parts=joins)

        assert store.finish(job, claim_id="first", end=end)
        for claim_id in ("first", "second"):
            assert not store.finish(job, claim_id=claim_id, end=end)
        store.take_off_the_list(JOB_ID, at=DONE.at)
        store.delete_job(JOB_ID)

        spent = RESERVED_MICROUSD if cost.microusd is None else cost.microusd
        for tally in (store.team_day(DAY)[0], store.account_day(ACCOUNT, DAY)):
            assert (tally.cuts, tally.committed_microusd, tally.held_microusd) == (counted, spent, 0)
            assert tally.at_full_price == (cost.microusd is None)

        # The month is read by what still fits in it.
        def asked(month_microusd: int) -> CutCreation:
            caps = replace(ROOMY_CAPS, team_month_microusd=month_microusd)
            return store.create(a_cut_job(OTHER_JOB_ID, owner=OTHER_ACCOUNT), caps=caps)

        assert asked(spent + RESERVED_MICROUSD - 1).refusal is CutRefusal.TEAM_MONTH
        assert asked(spent + RESERVED_MICROUSD) == CutCreation()

    @pytest.mark.parametrize(
        ("end", "owner_role", "counted"),
        [
            (AT_ITS_LIMIT, Role.STUDENT, 0),
            (AT_ITS_LIMIT, Role.COACH, 0),
            (replace(AT_ITS_LIMIT, cost=UNKNOWN_COST), Role.STUDENT, 0),
            (replace(AT_ITS_LIMIT, cost=CutCost(0)), Role.STUDENT, 0),
            (replace(DONE, cite_gaps=("authors",), stopped_by=CutFailure.LIMIT_REACHED), Role.STUDENT, 1),
            (
                replace(
                    DONE,
                    cite_gaps=("authors",),
                    stopped_by=CutFailure.LIMIT_REACHED,
                    joins_distant_parts=True,
                ),
                Role.STUDENT,
                0,
            ),
            (replace(AT_ITS_LIMIT, failure=CutFailure.MODEL_LIMIT_REACHED), Role.STUDENT, 1),
            (replace(AT_ITS_LIMIT, failure=CutFailure.TOOK_TOO_LONG), Role.STUDENT, 1),
        ],
        ids=[
            "a-students",
            "the-coachs",
            "unknown-cost",
            "cost-nothing",
            "stopped-with-a-card",
            "stopped-with-a-card-kept-back",
            "the-months-money-is-used",
            "took-too-long",
        ],
    )
    def test_a_cut_job_that_reached_its_own_spending_limit_gives_back_its_count_once_and_no_dollar(
        self, store: SwitchedCutJobStore, end: CutJobEnd, owner_role: Role, counted: int
    ) -> None:
        """`v1-e42-t25`: nobody can know how long an article is before it is cut. One cut comes back where
        two rules would each give it, and none where the job has a card its owner can use."""
        job = reserve(store, a_cut_job(owner_role=owner_role))
        # Another cut of the day, so a count given back twice shows.
        assert store.create(a_cut_job(OTHER_JOB_ID), caps=ROOMY_CAPS, instead_of=JOB_ID) == CutCreation()
        store.claim(JOB_ID, claim_id="first", now=CREATED_AT)

        assert store.finish(job, claim_id="first", end=end)
        for claim_id in ("first", "second"):
            assert not store.finish(job, claim_id=claim_id, end=end), "a worker that runs twice"

        spent = RESERVED_MICROUSD if end.cost.microusd is None else end.cost.microusd
        for tally in (store.team_day(DAY)[0], store.account_day(ACCOUNT, DAY)):
            assert tally.cuts == 1 + counted
            assert tally.committed_microusd == RESERVED_MICROUSD + spent
            assert tally.held_microusd == RESERVED_MICROUSD
            assert tally.at_full_price == 1 + int(end.cost.microusd is None)

    # What the coach's page of spending reads (`v1-e42-t29`) -------------------------------------------

    @pytest.mark.parametrize(
        ("end", "owner_role", "counted"),
        [
            (replace(DONE, joins_distant_parts=False), Role.STUDENT, True),
            (replace(TWO_GAPS, joins_distant_parts=False), Role.STUDENT, True),
            (replace(DONE, joins_distant_parts=True), Role.STUDENT, False),
            (replace(DONE, joins_distant_parts=None), Role.STUDENT, False),
            (replace(DONE, joins_distant_parts=True), Role.COACH, True),
            (AT_ITS_LIMIT, Role.STUDENT, False),
        ],
        ids=["a-card", "a-gap-in-its-cite", "joined", "nobody-measured", "the-coachs-joined", "failed"],
    )
    def test_a_cut_job_that_ends_with_a_card_its_owner_can_save_is_counted_once_for_good(
        self, store: SwitchedCutJobStore, end: CutJobEnd, owner_role: Role, counted: bool
    ) -> None:
        job = reserve(store, a_cut_job(owner_role=owner_role))
        store.claim(JOB_ID, claim_id="first", now=CREATED_AT)
        assert store.cards_counted() is None

        assert store.finish(job, claim_id="first", end=end)
        for claim_id in ("first", "second"):
            assert not store.finish(job, claim_id=claim_id, end=end), "a worker that runs twice"
        store.take_off_the_list(JOB_ID, at=DONE.at)
        store.delete_job(JOB_ID)

        assert store.cards_counted() == (CardsCounted(1, DAY) if counted else None)

    def test_the_count_of_cards_starts_on_the_first_ones_day_in_chicago_and_keeps_it(
        self, store: SwitchedCutJobStore
    ) -> None:
        """The first ends as another cut holds its account's place, so without giving that up."""
        ended = datetime(2027, 1, 13, 5, 30, tzinfo=UTC)
        first, second = a_cut_job(created_at=ended), a_cut_job(OTHER_JOB_ID, created_at=ended)
        reserve(store, first)
        assert store.create(second, caps=ROOMY_CAPS, instead_of=JOB_ID) == CutCreation()

        for job, at in ((first, ended), (second, ended + timedelta(days=2))):
            store.claim(job.job_id, claim_id="first", now=ended)
            end = CutJobEnd(at, CutCost(1), joins_distant_parts=False)
            assert store.finish(job, claim_id="first", end=end)

        assert store.cards_counted() == CardsCounted(2, date(2027, 1, 12))

    def test_the_teams_month_of_cut_jobs_is_the_sum_of_its_days(self, store: SwitchedCutJobStore) -> None:
        for number, day in enumerate((1, 22, 32)):
            at = datetime(2026, 12, 1, 18, tzinfo=UTC) + timedelta(days=day - 1)
            reserve(store, a_cut_job(f"{number:032x}", owner=f"account-{number}", created_at=at))
        store.claim("0" * 32, claim_id="first", now=datetime(2026, 12, 1, 18, tzinfo=UTC))
        assert store.finish(
            a_cut_job("0" * 32, owner="account-0", created_at=datetime(2026, 12, 1, 18, tzinfo=UTC)),
            claim_id="first",
            end=DONE,
        )

        month = store.team_month(CalendarMonth(2026, 12))

        days = [store.team_day(date(2026, 12, day))[0].committed_microusd for day in (1, 22)]
        assert days == [123_456, RESERVED_MICROUSD]
        assert (month.cuts, month.committed_microusd) == (2, sum(days))
        assert store.team_month(CalendarMonth(2026, 11)) == Tally()

    def test_a_cut_job_counts_against_chicagos_day_and_month(self, store: SwitchedCutJobStore) -> None:
        new_year = datetime(2027, 1, 1, 6, tzinfo=UTC)
        caps = replace(ROOMY_CAPS, account_day_cuts=1, team_month_microusd=RESERVED_MICROUSD)
        store.turn(on=True, at=CREATED_AT)

        before = a_cut_job(created_at=new_year - timedelta(seconds=1))
        assert store.create(before, caps=caps) == CutCreation()
        after = a_cut_job(OTHER_JOB_ID, created_at=new_year)
        assert store.create(after, caps=caps, instead_of=JOB_ID) == CutCreation()

        assert store.team_day(date(2026, 12, 31))[0].cuts == store.team_day(date(2027, 1, 1))[0].cuts == 1

    def test_a_cut_job_made_as_the_year_ends_settles_in_that_year(self, store: SwitchedCutJobStore) -> None:
        """The worker settles the job it read back, so the moment it reads must be in the day reserved in."""
        last_moment = datetime(2027, 1, 1, 6, tzinfo=UTC) - timedelta(microseconds=400)
        reserve(store, a_cut_job(created_at=last_moment))
        claimed = store.claim(JOB_ID, claim_id="first", now=last_moment)
        assert claimed is not None

        assert store.finish(
            claimed, claim_id="first", end=CutJobEnd(DONE.at, CutCost(0), CutFailure.INTERNAL_ERROR)
        )

        assert store.team_day(date(2026, 12, 31))[0].committed_microusd == 0
        assert store.team_day(date(2027, 1, 1)) == (Tally(), frozenset())

    def test_an_account_asks_for_six_cut_jobs_in_a_clock_hour(self, store: SwitchedCutJobStore) -> None:
        last_of_the_hour = CREATED_AT.replace(minute=59, second=59)

        counted = [store.count_submission(ACCOUNT, last_of_the_hour) for _ in range(SUBMISSIONS_AN_HOUR + 1)]

        assert counted == [True] * 6 + [False]
        assert store.count_submission(OTHER_ACCOUNT, last_of_the_hour)
        assert store.count_submission(ACCOUNT, last_of_the_hour + timedelta(seconds=1))
        assert store.submissions_in_hour(ACCOUNT, last_of_the_hour + timedelta(seconds=1)) == 1

    def test_a_cut_job_asked_for_past_the_hours_six_is_counted_and_a_refused_one_is_not(
        self, store: SwitchedCutJobStore
    ) -> None:
        """`v1-e42-t18`."""
        assert store.submissions_in_hour(ACCOUNT, CREATED_AT) == 0
        within = [store.count_submission(ACCOUNT, CREATED_AT, past_limit=True) for _ in range(6)]
        assert not store.count_submission(ACCOUNT, CREATED_AT)
        assert store.submissions_in_hour(ACCOUNT, CREATED_AT) == 6

        past = [store.count_submission(ACCOUNT, CREATED_AT, past_limit=True) for _ in range(2)]

        assert (within, past) == ([True] * 6, [False] * 2)
        assert store.submissions_in_hour(ACCOUNT, CREATED_AT) == 8
        assert not store.count_submission(ACCOUNT, CREATED_AT), "and the choice was for those alone"

    # What a student's removal does, and what the lists read (`v1-e42-t23`) ---------------------------

    def test_a_cut_job_its_student_removed_keeps_everything_and_the_first_time_it_was_removed(
        self, store: SwitchedCutJobStore
    ) -> None:
        job = reserve(store, a_cut_job(link="https://example.org/a"))
        store.claim(JOB_ID, claim_id="first", now=CREATED_AT)
        assert store.finish(job, claim_id="first", end=DONE)
        before = store.read(JOB_ID)
        assert before is not None and before.removed_at is None

        for minutes in (10, 20):
            store.take_off_the_list(JOB_ID, at=CREATED_AT + timedelta(minutes=minutes))

        assert store.read(JOB_ID) == replace(before, removed_at=CREATED_AT + timedelta(minutes=10))
        assert list(store.jobs_of(ACCOUNT)) == [JOB_ID], "removing the account still finds it"

    def test_removing_a_cut_job_that_is_gone_does_not_write_it_again(
        self, store: SwitchedCutJobStore
    ) -> None:
        reserve(store, a_cut_job())
        store.delete_job(JOB_ID)

        store.take_off_the_list(JOB_ID, at=DONE.at)

        assert (store.read(JOB_ID), list(store.jobs_of(ACCOUNT))) == (None, [])

    def test_an_accounts_cut_jobs_can_be_asked_for_from_one_moment_up_to_another(
        self, store: SwitchedCutJobStore
    ) -> None:
        first, last = CREATED_AT, CREATED_AT + timedelta(days=1)
        instant = timedelta(milliseconds=1)
        for job_id, at in (("a", first - instant), ("b", first), ("c", last - instant), ("d", last)):
            reserve(store, a_cut_job(job_id * 32, created_at=at))
            store.keep_from_cutting(ACCOUNT, now=at, until=at)
        reserve(store, a_cut_job("e" * 32, owner=OTHER_ACCOUNT))

        def asked(**bounds: datetime) -> str:
            return "".join(job_id[0] for job_id in store.jobs_of(ACCOUNT, **bounds))

        assert asked(since=first, before=last) == "bc"
        assert asked(since=first) == "bcd"
        assert asked() == "abcd"

    # What finishing a card's cite does (`v1-e42-t27`) ---------------------------------------------------

    @pytest.mark.parametrize(
        "answers",
        [
            (
                GapAnswer("authors", ("Mara Quell", "Ivo <Reed>")),
                GapAnswer("title", "Gusts & Slate"),
                GapAnswer("publication", "The Slate Bugle"),
                GapAnswer("published_at", StatedDate(1987, 3, 5)),
            ),
            (
                GapAnswer("authors", ("Slate Board",), is_organization=True),
                GapAnswer("title", "Gusts"),
                GapAnswer("publication", "Bugle"),
                GapAnswer("published_at", None),
            ),
        ],
        ids=["people-and-a-day", "an-organization-and-no-date"],
    )
    def test_what_was_typed_for_a_cut_jobs_cite_is_kept_whole_and_the_newest_stands(
        self, store: SwitchedCutJobStore, answers: tuple[GapAnswer, ...]
    ) -> None:
        job = reserve(store, a_cut_job())
        store.claim(JOB_ID, claim_id="first", now=CREATED_AT)
        assert store.finish(job, claim_id="first", end=ALL_GAPS)
        before = store.read(JOB_ID)
        assert before is not None and before.unanswered_gaps == ALL_GAPS.cite_gaps
        first = CiteAnswers(
            (GapAnswer("authors", None), *answers[1:3], GapAnswer("published_at", StatedDate(1987))), DONE.at
        )
        newest = CiteAnswers(answers, DONE.at + timedelta(days=1))

        for given in (first, newest):
            assert store.keep_cite_answers(JOB_ID, account=ACCOUNT, answers=given, asked_after=DAY_BEFORE)

        kept = store.read(JOB_ID)
        assert kept == replace(before, cite_answers=newest)
        assert kept is not None and kept.unanswered_gaps == ()

    @pytest.mark.parametrize(
        "why",
        ["running", "no-card", "no-gap", "other-gaps", "someone-elses", "off-the-list", "too-old", "gone"],
    )
    def test_nothing_is_typed_into_a_cut_job_that_is_not_its_owners_finished_card_with_those_gaps(
        self, store: SwitchedCutJobStore, why: str
    ) -> None:
        job = reserve(store, a_cut_job())
        store.claim(JOB_ID, claim_id="first", now=CREATED_AT)
        ends = {
            "no-card": replace(DONE, failure=CutFailure.CITE_NOT_CONFIRMED),
            "no-gap": DONE,
            "other-gaps": ALL_GAPS,
        }
        if why != "running":
            assert store.finish(job, claim_id="first", end=ends.get(why, TWO_GAPS))
        if why == "off-the-list":
            store.take_off_the_list(JOB_ID, at=DONE.at)
        if why == "gone":
            store.delete_job(JOB_ID)
        before = store.read(JOB_ID)

        kept = store.keep_cite_answers(
            JOB_ID,
            account=OTHER_ACCOUNT if why == "someone-elses" else ACCOUNT,
            answers=TWO_ANSWERS,
            asked_after=CREATED_AT if why == "too-old" else DAY_BEFORE,
        )

        assert (kept, store.read(JOB_ID)) == (False, before)
        assert (before is None) is (why == "gone")

    # What removing an account does ----------------------------------------------------------------

    def test_an_accounts_cut_jobs_are_found_oldest_first_and_deleted_but_stay_counted(
        self, store: SwitchedCutJobStore
    ) -> None:
        later = CREATED_AT + timedelta(minutes=1)
        reserve(store, a_cut_job("b" * 32, created_at=later - LONGEST_JOB))
        reserve(store, a_cut_job("a" * 32, created_at=later))
        others = reserve(store, a_cut_job("c" * 32, owner=OTHER_ACCOUNT))
        spent = store.team_day(DAY), store.account_day(ACCOUNT, DAY)

        found = store.jobs_of(ACCOUNT)
        for job_id in (*found, "d" * 32):
            store.delete_job(job_id)

        assert list(found) == ["b" * 32, "a" * 32]
        assert (list(store.jobs_of(ACCOUNT)), store.read("a" * 32), store.read("b" * 32)) == ([], None, None)
        assert store.read("c" * 32) == others
        assert (store.team_day(DAY), store.account_day(ACCOUNT, DAY)) == spent

    @pytest.mark.parametrize("had_a_cut", [False, True], ids=["never-cut", "its-last-cut-is-over"])
    def test_an_account_kept_from_cutting_has_no_cut_job_written_until_then(
        self, store: SwitchedCutJobStore, had_a_cut: bool
    ) -> None:
        now, until = DONE.at, DONE.at + timedelta(days=1)
        store.turn(on=True, at=CREATED_AT)
        if had_a_cut:
            job = reserve(store, a_cut_job())
            store.claim(JOB_ID, claim_id="first", now=CREATED_AT)
            store.finish(job, claim_id="first", end=DONE)

        assert store.keep_from_cutting(ACCOUNT, now=now, until=until) is None

        def asked(at: datetime, owner: str = ACCOUNT) -> CutCreation:
            return store.create(
                a_cut_job(OTHER_JOB_ID, owner=owner, created_at=at), caps=ROOMY_CAPS, instead_of=JOB_ID
            )

        assert asked(now) == CutCreation(CutRefusal.ALREADY_RUNNING)
        assert asked(until - timedelta(milliseconds=1)) == CutCreation(CutRefusal.ALREADY_RUNNING)
        assert store.read(OTHER_JOB_ID) is None
        assert store.keep_from_cutting(OTHER_ACCOUNT, now=now, until=now) is None
        assert asked(now, owner=OTHER_ACCOUNT) == CutCreation()
        store.delete_job(OTHER_JOB_ID)
        assert asked(until) == CutCreation()

    def test_keeping_an_account_from_cutting_says_how_long_its_cut_job_may_run(
        self, store: SwitchedCutJobStore
    ) -> None:
        job = reserve(store, a_cut_job())
        store.claim(JOB_ID, claim_id="first", now=CREATED_AT)
        over = CREATED_AT + LONGEST_JOB

        def kept(now: datetime) -> datetime | None:
            return store.keep_from_cutting(ACCOUNT, now=now, until=now + timedelta(days=1))

        assert kept(CREATED_AT + timedelta(minutes=1)) == over
        assert store.finish(job, claim_id="first", end=DONE), "the cut ends and settles as always"
        assert store.team_day(DAY)[0].committed_microusd == 123_456
        assert store.create(a_cut_job(OTHER_JOB_ID, created_at=DONE.at), caps=ROOMY_CAPS) == CutCreation(
            CutRefusal.ALREADY_RUNNING
        ), "and does not give the place back"
        assert kept(over - timedelta(milliseconds=1)) == over
        assert kept(over) is None

    def test_an_account_kept_from_cutting_once_and_let_back_is_asked_about_its_new_cut_job(
        self, store: SwitchedCutJobStore
    ) -> None:
        reserve(store, a_cut_job())
        store.keep_from_cutting(ACCOUNT, now=CREATED_AT, until=CREATED_AT + LONGEST_JOB)
        again = CREATED_AT + timedelta(days=2)
        reserve(store, a_cut_job(OTHER_JOB_ID, created_at=again))

        assert store.keep_from_cutting(ACCOUNT, now=again, until=again + timedelta(days=1)) == (
            again + LONGEST_JOB
        )

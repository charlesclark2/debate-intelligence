"""What every `CutJobStore` must do, wherever it keeps the jobs (`v1-e42-t02`).

A job is spent on once. That rests on the table's conditions and nothing else: two deliveries of one
event reach two workers at once, and the store must let one of them have it. So each write here is tried
from every state it must refuse, by a second writer holding a different claim.

Subclass :class:`CutJobStoreContract` in a `Test...` class and give it a `store` fixture that starts empty.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest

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
from debate_core.application.ports.cut_jobs import CutJobStore
from debate_core.application.tub.identity import Role
from debate_core.evidence.card_types import CardType

__all__ = ["CREATED_AT", "JOB_ID", "CutJobStoreContract", "a_cut_job"]

JOB_ID = "0123456789abcdef0123456789abcdef"
OTHER_JOB_ID = "f" * 32
CREATED_AT = datetime(2026, 12, 22, 15, 0, 0, 250_000, tzinfo=UTC)
DONE = CutJobEnd(at=CREATED_AT + timedelta(minutes=3), cost=CutCost(123_456))


def a_cut_job(job_id: str = JOB_ID, *, link: str | None = None, card_type: CardType | None = None) -> CutJob:
    """A queued job, as the tub writes one."""
    return CutJob(
        job_id=job_id,
        owner="11111111-2222-3333-4444-555555555555",
        owner_role=Role.STUDENT,
        sentence="Autonomous weapons lower the threshold for war",
        topic_id="ld-2027-jan-feb-military-ai",
        created_at=CREATED_AT,
        link=link,
        card_type=card_type,
    )


class CutJobStoreContract:
    """The rules, for a `store` that starts empty."""

    def test_a_cut_job_comes_back_as_it_was_written(self, store: CutJobStore) -> None:
        plain = a_cut_job()
        full = a_cut_job(OTHER_JOB_ID, link="https://example.org/a?b=1", card_type=next(iter(CardType)))

        assert store.create(plain) and store.create(full)

        assert store.read(JOB_ID) == plain
        assert store.read(OTHER_JOB_ID) == full

    def test_a_cut_job_nobody_wrote_is_none(self, store: CutJobStore) -> None:
        assert store.read(JOB_ID) is None
        assert store.claim(JOB_ID, claim_id="first", now=CREATED_AT) is None
        assert not store.finish(JOB_ID, claim_id="first", end=DONE)
        assert not store.fail_unstarted(JOB_ID, end=DONE)
        store.record_stage(JOB_ID, claim_id="first", stage=CutStage.CUTTING)
        assert store.read(JOB_ID) is None

    def test_a_cut_job_id_is_written_once(self, store: CutJobStore) -> None:
        first = a_cut_job()
        assert store.create(first)

        assert not store.create(replace(first, sentence="Another sentence"))

        assert store.read(JOB_ID) == first

    def test_a_cut_job_is_claimed_once(self, store: CutJobStore) -> None:
        job = a_cut_job()
        store.create(job)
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
        self, store: CutJobStore, waited: timedelta, claimable: bool
    ) -> None:
        store.create(a_cut_job())

        claimed = store.claim(JOB_ID, claim_id="late", now=CREATED_AT + waited)

        assert (claimed is not None) is claimable

    def test_only_the_claim_that_holds_a_cut_job_writes_to_it(self, store: CutJobStore) -> None:
        store.create(a_cut_job())
        store.record_stage(JOB_ID, claim_id="first", stage=CutStage.SEARCHING)
        assert not store.finish(JOB_ID, claim_id="first", end=DONE), "a queued job has no holder"
        claimed = store.claim(JOB_ID, claim_id="first", now=CREATED_AT)
        assert claimed is not None

        store.record_stage(JOB_ID, claim_id="second", stage=CutStage.CUTTING)
        assert not store.finish(JOB_ID, claim_id="second", end=DONE)
        assert store.read(JOB_ID) == claimed

        store.record_stage(JOB_ID, claim_id="first", stage=CutStage.CUTTING)
        assert store.read(JOB_ID) == replace(claimed, stage=CutStage.CUTTING)

    @pytest.mark.parametrize(
        "end",
        [
            DONE,
            CutJobEnd(at=DONE.at, cost=CutCost(0), failure=CutFailure.NO_ARTICLE_FOUND),
            CutJobEnd(at=DONE.at, cost=UNKNOWN_COST, failure=CutFailure.TOOK_TOO_LONG),
        ],
        ids=["done", "failed-free", "failed-unknown-cost"],
    )
    def test_an_ended_cut_job_stays_ended(self, store: CutJobStore, end: CutJobEnd) -> None:
        store.create(a_cut_job())
        claimed = store.claim(JOB_ID, claim_id="first", now=CREATED_AT)
        assert claimed is not None

        assert store.finish(JOB_ID, claim_id="first", end=end)

        ended = replace(claimed, state=end.state, finished_at=end.at, failure=end.failure, cost=end.cost)
        other = CutJobEnd(
            at=end.at + timedelta(minutes=1), cost=CutCost(9), failure=CutFailure.INTERNAL_ERROR
        )
        assert store.read(JOB_ID) == ended
        assert not store.finish(JOB_ID, claim_id="first", end=other)
        assert not store.fail_unstarted(JOB_ID, end=other)
        assert store.claim(JOB_ID, claim_id="again", now=CREATED_AT + timedelta(minutes=5)) is None
        store.record_stage(JOB_ID, claim_id="first", stage=CutStage.CHECKING)
        assert store.read(JOB_ID) == ended

    def test_a_cut_job_no_worker_was_started_for_is_ended_only_while_it_waits(
        self, store: CutJobStore
    ) -> None:
        end = CutJobEnd(at=CREATED_AT, cost=CutCost(0), failure=CutFailure.COULD_NOT_START)
        store.create(a_cut_job())
        store.create(a_cut_job(OTHER_JOB_ID))
        store.claim(OTHER_JOB_ID, claim_id="first", now=CREATED_AT)

        assert store.fail_unstarted(JOB_ID, end=end)
        assert not store.fail_unstarted(OTHER_JOB_ID, end=end)

        assert store.read(JOB_ID) == replace(
            a_cut_job(), state=CutState.FAILED, finished_at=CREATED_AT, failure=end.failure, cost=end.cost
        )
        assert store.claim(JOB_ID, claim_id="late", now=CREATED_AT) is None

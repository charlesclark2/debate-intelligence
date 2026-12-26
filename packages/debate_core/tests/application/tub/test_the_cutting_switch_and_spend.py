"""The coach's cutting switch, and who spent what (`v1-e42-t09`, ac3)."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import timedelta

import pytest

from debate_core.application.cut_jobs.coach import CuttingControl, CuttingSpend
from debate_core.application.cut_jobs.record import CutCost, CutJobEnd
from debate_core.application.errors import StoreUnavailable
from debate_core.application.ports.tub import AccountDirectory, DirectoryAccount
from debate_core.application.tub.audit import AuditRecord
from debate_core.testing.contracts.cut_job_store import (
    ACCOUNT,
    CREATED_AT,
    DAY,
    OTHER_ACCOUNT,
    a_cut_job,
    reserve,
)
from debate_core.testing.fakes.cut_jobs import InMemoryCutJobStore


class Audit:
    def __init__(self, *, failing: bool = False) -> None:
        self.failing = failing
        self.records: list[AuditRecord] = []

    def record(self, record: AuditRecord) -> None:
        if self.failing:
            raise StoreUnavailable("PutLogEvents", "the audit log", "told to fail")
        self.records.append(record)


@pytest.mark.parametrize("on", [True, False], ids=["on", "off"])
def test_turning_cutting_on_or_off_is_done_and_recorded_with_no_account(on: bool) -> None:
    switch, audit = InMemoryCutJobStore(), Audit()
    switch.on = not on
    control = CuttingControl(switch=switch, audit=audit, clock=lambda: CREATED_AT)

    control.turn(on=on)

    assert control.is_on() is switch.on is on
    assert [(record.action.value, record.account_subject) for record in audit.records] == [
        ("cutting-turned-on" if on else "cutting-turned-off", None)
    ]


def test_when_the_audit_log_does_not_answer_cutting_ends_up_off_either_way() -> None:
    """It never opens unrecorded, and closing it never waits for a log."""
    for was_on in (False, True):
        switch = InMemoryCutJobStore()
        switch.on = was_on
        control = CuttingControl(switch=switch, audit=Audit(failing=True), clock=lambda: CREATED_AT)

        with pytest.raises(StoreUnavailable):
            control.turn(on=not was_on)

        assert not switch.on


class Directory:
    def __init__(self, *, failing: bool = False) -> None:
        self.failing = failing

    def list_accounts(self) -> Sequence[DirectoryAccount]:
        if self.failing:
            raise StoreUnavailable("ListUsers", "the pool", "told to fail")
        return [
            DirectoryAccount("debater.one", ACCOUNT, frozenset({"student"}), True),
            DirectoryAccount("debater.two", "another-subject", frozenset({"student"}), True),
        ]


@pytest.mark.parametrize(
    ("directory", "usernames"),
    [(Directory(), {ACCOUNT: "debater.one"}), (Directory(failing=True), None), (None, None)],
    ids=["looked-up", "lookup-fails", "no-pool-named"],
)
def test_cutting_spend_is_by_day_and_account_and_prints_whether_or_not_names_are_found(
    directory: AccountDirectory | None, usernames: dict[str, str] | None
) -> None:
    jobs = InMemoryCutJobStore()
    for number, owner in enumerate((ACCOUNT, OTHER_ACCOUNT)):
        job = reserve(jobs, a_cut_job(str(number) * 32, owner=owner))
        jobs.claim(job.job_id, claim_id="c", now=CREATED_AT)
        jobs.finish(job, claim_id="c", end=CutJobEnd(at=CREATED_AT, cost=CutCost(50_000 + number)))

    used = CuttingSpend(tallies=jobs, directory=directory).usage(DAY - timedelta(days=3), DAY)

    assert [(day.day, day.cuts, day.cost_microusd) for day in used.days] == [(DAY, 2, 100_001)]
    assert [(who.account, who.cost_microusd) for who in used.days[0].accounts] == [
        (ACCOUNT, 50_000),
        (OTHER_ACCOUNT, 50_001),
    ]
    assert used.usernames == usernames

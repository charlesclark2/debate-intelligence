"""Starting a cut job, what refuses one, and reading one that is the reader's own (`v1-e42-t02`, `t03`)."""

from __future__ import annotations

import html
import io
import logging
import re
import tomllib
import zipfile
from dataclasses import replace
from datetime import datetime, timedelta
from typing import Any

import pytest
from hypothesis import given
from hypothesis import strategies as st
from tests.fixtures.card.card_world import REPOSITORY_ROOT

from debate_core.application.cite_answers import AnswerProblem, AnswersRefused
from debate_core.application.cite_gaps import GAP_MARKS
from debate_core.application.cut_jobs.choices import CutChoices, TopicChoice
from debate_core.application.cut_jobs.model_company import ModelCompany
from debate_core.application.cut_jobs.record import (
    CutCost,
    CutFailure,
    CutInput,
    CutJob,
    CutJobEnd,
    CutState,
    InvalidCutRequest,
    KeptBack,
    job_id_for,
)
from debate_core.application.cut_jobs.service import (
    CardKeptBack,
    CiteNotFinished,
    CutJobService,
    CutNotStarted,
    CutRefused,
    CutRequest,
    CutStillRunning,
    DeskCut,
)
from debate_core.application.cut_jobs.spending import (
    RESERVED_MICROUSD,
    WEB_CUT_CAPS,
    CutCaps,
    CutRefusal,
    OwnLimit,
    OwnLimits,
)
from debate_core.application.cut_jobs.usage import AccountUsage, CutUsageService, DayUsage
from debate_core.application.errors import StoreUnavailable
from debate_core.application.tub.access_audit import AccessNotRecorded
from debate_core.application.tub.audit import AuditAction, AuditRecord
from debate_core.application.tub.identity import Role
from debate_core.domain import VerificationStatus
from debate_core.domain.card import Card
from debate_core.evidence.card_types import CardType
from debate_core.evidence.manifest import (
    MANIFEST_VERSION,
    CardManifest,
    SnapshotReference,
    serialize_manifest,
)
from debate_core.retrieval.passage_check import MissingCount, PassageCounts, TextKind
from debate_core.testing.builders import build_card, build_citation, build_source_snapshot
from debate_core.testing.contracts.cut_job_store import CREATED_AT, DAY, ROOMY_CAPS
from debate_core.testing.docx_builder import build_docx, paragraph_xml, run_xml
from debate_core.testing.fakes.cut_jobs import (
    InMemoryCutJobStore,
    InMemoryCutResultStore,
    RecordingCutWorkerStarter,
)

STUDENT, OTHER = "11111111-2222-3333-4444-555555555555", "99999999-8888-7777-6666-555555555555"
USERNAMES = {STUDENT: "zephyrine.one", OTHER: "zephyrine.two"}
"""Made up, and caught by the search for "zephyr" in every log line and audit record."""
TOKEN = "a-submission-token-0001"
SENTENCE = "Zephyr winds raise granite costs"
LINK = "https://example.org/zephyr-private"
TOPICS = (TopicChoice("ld-2027", "LD: granite"),)
UNTYPED = CutChoices(topics=TOPICS, card_types=(), sent_to=ModelCompany.AMAZON)
TYPED = CutChoices(topics=TOPICS, card_types=(CardType.LINK, CardType.IMPACT), sent_to=ModelCompany.AMAZON)


class Audit:
    def __init__(self) -> None:
        self.records: list[AuditRecord] = []
        self.failing = False

    def record(self, record: AuditRecord) -> None:
        if self.failing:
            raise StoreUnavailable("PutLogEvents", "the audit log", "told to fail")
        self.records.append(record)


class World:
    def __init__(self) -> None:
        self.jobs = InMemoryCutJobStore()
        self.jobs.on = True
        self.caps: CutCaps = ROOMY_CAPS
        self.results = InMemoryCutResultStore()
        self.worker = RecordingCutWorkerStarter()
        self.audit = Audit()
        self.now: datetime = CREATED_AT
        self.tokens = 0
        self.role = Role.STUDENT
        """Whose role a job is submitted under."""
        self.choices = UNTYPED

    @property
    def service(self) -> CutJobService:
        return CutJobService(
            jobs=self.jobs,
            results=self.results,
            worker=self.worker,
            audit=self.audit,
            clock=lambda: self.now,
            caps=self.caps,
            choices=lambda: self.choices,
        )

    def submit(self, *, subject: str | None = None, **changes: Any) -> str:
        asked: dict[str, Any] = {"submission_token": TOKEN, "sentence": SENTENCE, "topic_id": "ld-2027"}
        asked |= changes
        asked_by = subject or STUDENT
        return self.service.submit(
            CutRequest(**asked), subject=asked_by, username=USERNAMES[asked_by], role=self.role
        )

    def ask_again(self, **changes: Any) -> str:
        """The form of a page just opened, which has a token of its own."""
        self.tokens += 1
        return self.submit(submission_token=f"another-submission-{self.tokens}", **changes)

    def end(
        self,
        job_id: str,
        *,
        cost: int | None,
        failure: CutFailure | None = None,
        passage: PassageCounts | None = None,
        joins: bool | None = False,
        gaps: tuple[str, ...] = (),
    ) -> None:
        self.jobs.claim(job_id, claim_id="c", now=self.now)
        end = CutJobEnd(
            at=self.now,
            cost=CutCost(cost),
            failure=failure,
            passage=passage,
            joins_distant_parts=joins if failure is None else None,
            cite_gaps=gaps,
        )
        assert self.jobs.finish(self.jobs.jobs[job_id], claim_id="c", end=end)

    def finished(
        self,
        *cards: Card,
        manifest: bytes | None = None,
        joins: bool | None = False,
        gaps: tuple[str, ...] = (),
    ) -> str:
        """A job of the student's that is DONE, with a manifest of `cards`."""
        job_id = self.submit()
        self.results.write(job_id, manifest=manifest or manifest_of(*cards), document=b"PK")
        self.end(job_id, cost=1, joins=joins, gaps=gaps)
        return job_id


def manifest_of(*cards: Card) -> bytes:
    return serialize_manifest(
        CardManifest(
            manifest_version=MANIFEST_VERSION,
            generated_at=CREATED_AT,
            cards=cards,
            snapshots=(SnapshotReference.of(build_source_snapshot()),),
        )
    )


TAKEN_AWAY = [("copy", "cut-copied"), ("document", "cut-downloaded")]
"""The two ways a card leaves the site, by the service's method and the record each writes."""


def taken_away(
    world: World, way: str, job_id: str, *, subject: str = STUDENT, role: Role = Role.STUDENT
) -> object:
    return getattr(world.service, way)(job_id, subject=subject, role=role)


def verified_card() -> Card:
    return build_card(verification_status=VerificationStatus.VERIFIED)


def card_lacking(*fields: str) -> Card:
    """An UNVERIFIED card whose cite says nothing for `fields`, as the worker stores one with gaps."""
    cite = build_citation()
    nothing = {name: type(getattr(cite, name))() for name in fields}
    return build_card(verification_status=VerificationStatus.UNVERIFIED, citation=cite.evolve(**nothing))


@pytest.fixture
def world() -> World:
    return World()


# ------------------------------------------------------------------------------------------------
# Starting
# ------------------------------------------------------------------------------------------------


def test_a_cut_job_is_written_then_audited_then_started(world: World) -> None:
    job_id = world.submit(link=LINK)

    job = world.jobs.jobs[job_id]
    assert (job.owner, job.sentence, job.link, job.state) == (STUDENT, SENTENCE, LINK, CutState.QUEUED)
    assert (job.username, job.removed_at) == ("zephyrine.one", None)
    assert world.worker.started == [job_id]
    assert world.audit.records == [
        AuditRecord(
            time=CREATED_AT,
            action=AuditAction.CUT_REQUESTED,
            actor_role=Role.STUDENT,
            actor_subject=STUDENT,
            cut_job=job_id,
            cut_input="link",
        )
    ]


def test_the_same_click_twice_is_one_cut_job(world: World) -> None:
    first = world.submit()

    assert world.submit(sentence="Something else") == first

    assert world.jobs.jobs[first].sentence == SENTENCE
    assert world.worker.started == [first]
    assert len(world.audit.records) == 1


@pytest.mark.parametrize("missing", ["audit", "worker"])
def test_a_cut_job_that_was_certainly_not_started_ends_at_once_and_gives_the_cut_back(
    world: World, missing: str
) -> None:
    world.audit.failing = missing == "audit"
    world.worker.refuses = missing == "worker"

    with pytest.raises(CutNotStarted):
        world.submit()

    (job,) = world.jobs.jobs.values()
    assert (job.state, job.failure, job.cost) == (CutState.FAILED, CutFailure.COULD_NOT_START, CutCost(0))
    assert world.worker.started == []
    assert world.jobs.claim(job.job_id, claim_id="late", now=world.now) is None
    assert world.jobs.team_day(DAY)[0].cuts == world.jobs.team_day(DAY)[0].committed_microusd == 0
    if missing == "worker":
        said = world.audit.records[-1]
        assert (said.action, said.cut_job) == (AuditAction.CUT_FINISHED, job.job_id)
        assert (said.cut_outcome, said.cut_cost_microusd) == ("COULD_NOT_START", 0)


def test_a_cut_job_that_may_have_started_keeps_its_reservation_and_may_still_run(world: World) -> None:
    world.worker.failing = {"start"}

    job_id = world.submit()

    assert world.jobs.jobs[job_id].state is CutState.QUEUED
    assert world.jobs.team_day(DAY)[0].committed_microusd == RESERVED_MICROUSD
    assert [record.action for record in world.audit.records] == [AuditAction.CUT_REQUESTED]
    assert world.jobs.claim(job_id, claim_id="it had started", now=world.now) is not None


def test_a_cut_job_not_started_keeps_its_reservation_when_that_cannot_be_recorded(world: World) -> None:
    world.worker.refuses = True
    write = world.audit.record

    def requested_only(record: AuditRecord) -> None:
        world.audit.failing = record.action is AuditAction.CUT_FINISHED
        write(record)

    world.audit.record = requested_only

    with pytest.raises(CutNotStarted):
        world.submit()

    (job,) = world.jobs.jobs.values()
    assert (job.state, job.cost) == (CutState.FAILED, CutCost(None))
    assert world.jobs.team_day(DAY)[0].committed_microusd == RESERVED_MICROUSD


# ------------------------------------------------------------------------------------------------
# What refuses one
# ------------------------------------------------------------------------------------------------


def refused(world: World, **changes: str | bool | None) -> tuple[CutRefusal, str]:
    """Ask from a page just opened, and be refused with nothing reserved, audited or started."""
    before = (dict(world.jobs.jobs), dict(world.jobs.tallies), len(world.audit.records), world.worker.started)
    with pytest.raises(CutRefused) as refusal:
        world.ask_again(**changes)
    after = (world.jobs.jobs, world.jobs.tallies, len(world.audit.records), world.worker.started)
    assert after == before
    return refusal.value.refusal, refusal.value.message


@pytest.mark.parametrize(
    ("caps", "refusal", "message"),
    [
        (
            CutCaps(1, 9_000_000, 9_000_000, 9_000_000),
            CutRefusal.ACCOUNT_DAY,
            "You've used today's cuts. You can cut again tomorrow.",
        ),
        (
            CutCaps(9, 9_000_000, 800_000, 9_000_000),
            CutRefusal.TEAM_DAY,
            "The team has used its cuts for today. Ask your coach if you need a card cut.",
        ),
        (
            CutCaps(9, 9_000_000, 9_000_000, 800_000),
            CutRefusal.TEAM_MONTH,
            "The team has used its cuts for this month. Ask your coach if you need a card cut.",
        ),
    ],
    ids=["account-day", "team-day", "team-month"],
)
def test_a_web_cut_past_a_cap_is_refused_before_the_worker_starts(
    world: World, caps: CutCaps, refusal: CutRefusal, message: str
) -> None:
    world.caps = caps
    world.end(world.submit(), cost=100_000)

    assert refused(world) == (refusal, message)


def test_a_web_cut_is_refused_while_the_students_last_one_runs_and_not_once_it_is_dead(world: World) -> None:
    first = world.submit()
    assert refused(world) == (
        CutRefusal.ALREADY_RUNNING,
        "You already have a cut running. Wait for it to finish.",
    )

    world.now += timedelta(minutes=11)
    second = world.ask_again()

    assert world.worker.started == [first, second]
    assert world.jobs.team_day(DAY)[0].committed_microusd == 2 * RESERVED_MICROUSD, "the dead one's stays"


def test_a_web_cut_is_refused_while_the_coach_has_cutting_off(world: World) -> None:
    world.jobs.on = False

    expected = (CutRefusal.TURNED_OFF, "Your coach has turned off card cutting for now.")
    assert refused(world) == expected
    assert refused(world, sentence="") == expected
    assert world.jobs.submissions == {}


def test_a_stopped_students_web_cut_is_refused_whatever_the_form_says_and_uses_up_nothing(
    world: World,
) -> None:
    """`v1-e42-t24`. Every other account goes on, and the switch's own sentence comes first."""
    world.jobs.stop_cutting(STUDENT, at=world.now)

    expected = (
        CutRefusal.STOPPED,
        "Your coach has stopped card cutting for your account. You can still search. Talk to your coach.",
    )
    assert refused(world) == refused(world, sentence="", link="no link") == expected
    assert world.jobs.submissions == {}
    assert world.service.desk(subject=STUDENT).is_stopped
    assert not world.service.desk(subject=OTHER).is_stopped
    assert world.submit(subject=OTHER) in world.worker.started
    world.jobs.on = False
    assert refused(world)[0] is CutRefusal.TURNED_OFF


def test_a_web_cut_is_asked_for_six_times_an_hour_and_only_a_forms_own_mistake_is_free(world: World) -> None:
    for mistake in ({"sentence": "two\nwhole lines of it"}, {"topic_id": ""}, {"card_type": "link"}):
        with pytest.raises(InvalidCutRequest):
            world.ask_again(**mistake)
    assert world.jobs.submissions == {}

    for _ in range(4):
        with pytest.raises(InvalidCutRequest):
            world.ask_again(link="https://someone:secret@example.org")
    world.submit()
    world.submit()
    assert refused(world)[0] is CutRefusal.ALREADY_RUNNING

    assert refused(world) == (
        CutRefusal.TOO_MANY_THIS_HOUR,
        "You've asked for 6 cuts this hour. Try again at 10:00 AM.",
    )


def test_web_cut_caps_are_the_environments_and_a_reservation_is_the_workers_limit() -> None:
    assert {
        "dev": CutCaps(3, 1_500_000, 2_000_000, 10_000_000, coach_may_go_past_own=True),
        "prod": CutCaps(5, 1_500_000, 3_000_000, 30_000_000, coach_may_go_past_own=False),
    } == WEB_CUT_CAPS
    settings = tomllib.loads((REPOSITORY_ROOT / "config" / "cut_worker.toml").read_text(encoding="utf-8"))
    assert round(settings["models"]["budget_usd_per_run"] * 1_000_000) == RESERVED_MICROUSD


# ------------------------------------------------------------------------------------------------
# The coach's choice to go past the coach's own limits (`v1-e42-t18`)
# ------------------------------------------------------------------------------------------------

OWN_LIMITS = [
    ([70_000] * 3, 0, (OwnLimit.CUTS_A_DAY,)),
    ([800_000], 0, (OwnLimit.DOLLARS_A_DAY,)),
    ([70_000], 5, (OwnLimit.REQUESTS_AN_HOUR,)),
    ([270_000] * 3, 3, tuple(OwnLimit)),
]
"""What each cut of the day cost, how many more requests the hour has had, and which limits that reaches in
dev, whose site still has room for one more cut."""

at_an_own_limit = pytest.mark.parametrize(
    ("costs", "requests", "reached"), OWN_LIMITS, ids=["count", "dollars", "hour", "all-three"]
)


def at_the_limit(world: World, costs: list[int], requests: int, role: Role, environment: str) -> None:
    world.role, world.caps = role, WEB_CUT_CAPS[environment]
    for cost in costs:
        world.end(world.ask_again(), cost=cost)
    for _ in range(requests):
        world.jobs.count_submission(STUDENT, world.now)
    world.audit.records.clear()


@at_an_own_limit
def test_the_coach_at_an_own_limit_starts_one_more_web_cut_by_choosing_it_and_only_that_one(
    world: World, costs: list[int], requests: int, reached: tuple[OwnLimit, ...]
) -> None:
    at_the_limit(world, costs, requests, Role.COACH, "dev")
    before = world.jobs.account_day(STUDENT, DAY)
    own = OwnLimits(reached, before, world.caps)
    assert world.service.desk(subject=STUDENT, role=Role.COACH).own_limits == own
    asked = world.jobs.submissions_in_hour(STUDENT, world.now)
    with pytest.raises(CutRefused) as without_it:
        world.ask_again()
    assert without_it.value.refusal is (CutRefusal.TOO_MANY_THIS_HOUR if requests else CutRefusal.ACCOUNT_DAY)
    assert without_it.value.own_limits == own
    asked += without_it.value.refusal is CutRefusal.ACCOUNT_DAY

    job_id = world.ask_again(past_limit=True)

    assert world.worker.started[-1] == job_id and world.jobs.jobs[job_id].past_limit
    (record,) = world.audit.records
    assert (record.action, record.cut_past_limit) == (AuditAction.CUT_REQUESTED, True)
    after = world.jobs.account_day(STUDENT, DAY)
    assert (after.cuts, after.past_limit) == (before.cuts + 1, 1)
    assert after.committed_microusd == before.committed_microusd + RESERVED_MICROUSD
    assert world.jobs.submissions_in_hour(STUDENT, world.now) == asked + 1
    world.end(job_id, cost=1)
    assert refused(world)[0] is without_it.value.refusal, "the choice does not stay on"


@pytest.mark.parametrize("at_it", [True, False], ids=["at-the-limit", "within-it"])
@pytest.mark.parametrize(
    ("role", "environment"),
    [(Role.STUDENT, "dev"), (Role.STUDENT, "prod"), (Role.COACH, "prod")],
    ids=["student-in-dev", "student-in-prod", "coach-in-prod"],
)
def test_a_web_cut_past_the_limit_is_refused_to_a_student_and_in_prod_with_nothing_counted(
    world: World, role: Role, environment: str, at_it: bool
) -> None:
    """It is refused within the limits too: no page offers it there."""
    at_the_limit(world, [800_000] if at_it else [], 0, role, environment)
    before = (dict(world.jobs.jobs), dict(world.jobs.tallies), dict(world.jobs.submissions))

    with pytest.raises(InvalidCutRequest) as wrong:
        world.ask_again(past_limit=True)

    assert wrong.value.reason == "Reload the page and try again."
    assert (world.jobs.jobs, world.jobs.tallies, world.jobs.submissions) == before
    assert world.audit.records == []
    assert world.service.desk(subject=STUDENT, role=role).own_limits is None
    if at_it:
        with pytest.raises(CutRefused) as without_it:
            world.ask_again()
        assert (without_it.value.refusal, without_it.value.own_limits) == (CutRefusal.ACCOUNT_DAY, None)


def test_a_web_cut_the_coach_chose_past_a_limit_not_reached_is_an_ordinary_one(world: World) -> None:
    """A page left open past midnight, or past the hour."""
    at_the_limit(world, [70_000], 0, Role.COACH, "dev")

    job_id = world.ask_again(past_limit=True)

    assert not world.jobs.jobs[job_id].past_limit
    assert world.jobs.account_day(STUDENT, DAY).past_limit == 0
    assert not world.audit.records[0].cut_past_limit


@pytest.mark.parametrize(
    ("refusal", "message"),
    [
        (
            CutRefusal.TEAM_DAY,
            "The site's money for cutting cards is used up for today, for everyone. No cut can start until "
            "tomorrow, yours included.",
        ),
        (
            CutRefusal.TEAM_MONTH,
            "The site's money for cutting cards is used up for this month, for everyone. No cut can start "
            "until next month, yours included.",
        ),
    ],
    ids=["day", "month"],
)
def test_the_coach_is_told_plainly_that_the_sites_money_for_web_cuts_is_used_up(
    world: World, refusal: CutRefusal, message: str
) -> None:
    at_the_limit(world, [800_000], 0, Role.COACH, "dev")
    which = "team_day_microusd" if refusal is CutRefusal.TEAM_DAY else "team_month_microusd"
    world.caps = replace(world.caps, **{which: 1_500_000})

    with pytest.raises(CutRefused) as told:
        world.ask_again(past_limit=True)

    assert (told.value.refusal, told.value.message) == (refusal, message)
    assert told.value.own_limits is None, "no choice goes past the site's money"


def test_a_web_cut_past_the_limit_that_never_started_gives_its_count_back_and_is_finished_as_any_other(
    world: World,
) -> None:
    at_the_limit(world, [800_000], 0, Role.COACH, "dev")
    world.worker.refuses = True

    with pytest.raises(CutNotStarted):
        world.ask_again(past_limit=True)

    assert [record.cut_past_limit for record in world.audit.records] == [True, False]
    (used,) = CutUsageService(world.jobs).usage(DAY, DAY)
    assert (used.cuts, used.cost_microusd, used.past_limit) == (1, 800_000, 1)
    assert used.accounts == (AccountUsage(STUDENT, 1, 800_000, 0, past_limit=1),)


def test_web_cut_usage_counts_a_dead_job_and_an_unknown_cost_at_the_whole_reservation(world: World) -> None:
    world.end(world.submit(), cost=123_456, failure=CutFailure.MODEL_DECLINED)
    world.end(world.ask_again(), cost=None, failure=CutFailure.TOOK_TOO_LONG)
    world.submit(subject=OTHER)
    world.now += timedelta(days=2)

    used = CutUsageService(world.jobs).usage(DAY - timedelta(days=1), DAY + timedelta(days=2))

    assert used == (
        DayUsage(
            day=DAY,
            cuts=3,
            cost_microusd=123_456 + 2 * RESERVED_MICROUSD,
            at_full_price=2,
            declined=1,
            accounts=(
                AccountUsage(STUDENT, 2, 123_456 + RESERVED_MICROUSD, 1, declined=1),
                AccountUsage(OTHER, 1, RESERVED_MICROUSD, 1),
            ),
        ),
    )
    assert "Zephyr" not in repr(used)


def test_web_cut_usage_leaves_a_students_joined_card_out_of_the_count_and_keeps_its_dollars(
    world: World,
) -> None:
    world.end(world.submit(), cost=90_000, joins=True)
    alone = CutUsageService(world.jobs).usage(DAY, DAY)
    world.end(world.ask_again(), cost=100_000)

    both = CutUsageService(world.jobs).usage(DAY, DAY)

    assert alone == (DayUsage(DAY, 0, 90_000, 0, (AccountUsage(STUDENT, 0, 90_000, 0),)),)
    assert both == (DayUsage(DAY, 1, 190_000, 0, (AccountUsage(STUDENT, 1, 190_000, 0),)),)


@pytest.mark.parametrize(
    "changes",
    [
        {"sentence": ""},
        {"sentence": "x" * 301},
        {"link": "ftp://example.org"},
        {"topic_id": " "},
        {"topic_id": "x" * 81},
        {"card_type": "link"},
        {"card_type": "nonsense"},
        {"submission_token": "short"},
    ],
    ids=lambda changes: next(iter(changes)),
)
def test_a_cut_job_nobody_may_ask_for_writes_nothing(world: World, changes: dict[str, str | None]) -> None:
    with pytest.raises(InvalidCutRequest):
        world.submit(**changes)

    assert (world.jobs.jobs, world.audit.records, world.worker.started) == ({}, [], [])
    assert world.jobs.team_day(DAY)[0].cuts == 0


@pytest.mark.parametrize(
    ("named", "said"),
    [
        (None, "Choose a card type."),
        ("", "Choose a card type."),
        ("kritik", "That type of card can't be cut here yet. Reload the page and try again."),
        ("nonsense", "That type of card can't be cut here yet. Reload the page and try again."),
    ],
)
def test_where_types_are_offered_a_cut_without_one_of_them_is_refused_with_nothing_counted(
    world: World, named: str | None, said: str
) -> None:
    world.choices = TYPED

    with pytest.raises(InvalidCutRequest) as refused:
        world.submit(card_type=named)

    assert refused.value.reason == said
    assert (world.jobs.jobs, world.jobs.submissions, world.jobs.tallies) == ({}, {}, {})
    assert (world.audit.records, world.worker.started) == ([], [])


def test_where_types_are_offered_a_cut_job_keeps_the_one_chosen(world: World) -> None:
    world.choices = TYPED

    assert world.jobs.jobs[world.submit(card_type="link")].card_type is CardType.LINK


@pytest.mark.parametrize("company", list(ModelCompany))
def test_a_cut_job_keeps_which_company_its_text_was_sent_to(world: World, company: ModelCompany) -> None:
    """The route may move within the job's seven days, and its page must still say who holds the text."""
    world.choices = CutChoices(topics=TOPICS, card_types=(), sent_to=company)
    job_id = world.submit()
    world.choices = UNTYPED

    view = world.service.view(job_id, subject=STUDENT, role=Role.STUDENT)

    assert view is not None
    assert view.sent_to is company


# ------------------------------------------------------------------------------------------------
# The desk: what is left today, and the student's own recent cuts
# ------------------------------------------------------------------------------------------------


@given(
    caps=st.builds(
        CutCaps,
        account_day_cuts=st.integers(0, 6),
        account_day_microusd=st.integers(0, 4_000_000),
        team_day_microusd=st.just(10**12),
        team_month_microusd=st.just(10**12),
    ),
    ended=st.lists(st.one_of(st.none(), st.integers(0, 900_000)), max_size=6),
)
def test_the_web_cuts_left_are_how_many_would_still_be_accepted(
    caps: CutCaps, ended: list[int | None]
) -> None:
    world = World()
    for cost in ended:
        world.end(world.ask_again(), cost=cost)
    world.now += timedelta(minutes=1)
    world.jobs.submissions.clear()
    world.caps = caps

    left = world.service.desk(subject=STUDENT).cuts_left

    accepted = 0
    while accepted < 10:
        try:
            job_id = world.ask_again()
        except CutRefused as refused:
            assert refused.refusal is CutRefusal.ACCOUNT_DAY
            break
        # At the dearest: each costs its whole reservation.
        world.end(job_id, cost=RESERVED_MICROUSD)
        world.jobs.submissions.clear()
        accepted += 1
    assert left == accepted


@pytest.mark.parametrize(
    ("cost", "left_after_each"),
    [
        (70_000, [1] * 10 + [0]),
        (100_000, [1] * 7 + [0]),
        (RESERVED_MICROUSD, [1, 0]),
        (None, [1, 0]),
    ],
    ids=["seven-cents", "ten-cents", "the-dearest", "unknown-cost"],
)
@pytest.mark.parametrize(
    "endings",
    [("joined",), ("at-its-limit",), ("joined", "at-its-limit")],
    ids=["joined", "at-the-cuts-own-limit", "both-in-turn"],
)
def test_a_student_with_nothing_but_web_cuts_that_give_their_count_back_is_stopped_by_the_days_dollars(
    world: World, cost: int | None, left_after_each: list[int], endings: tuple[str, ...]
) -> None:
    """The worst case of `v1-e42-t22`, and with `v1-e42-t25`'s rule beside it: the count never stops them,
    so the $1.50 does, after as many cuts under both rules as under one."""
    world.caps = WEB_CUT_CAPS["prod"]
    assert world.service.desk(subject=STUDENT).cuts_left == 2
    left: list[int] = []
    with pytest.raises(CutRefused) as refused:
        while len(left) < 40:
            job_id = world.ask_again()
            at_the_most = world.jobs.account_day(STUDENT, DAY).committed_microusd
            assert at_the_most <= world.caps.account_day_microusd, "with the running cut's whole $0.75"
            if endings[len(left) % len(endings)] == "joined":
                world.end(job_id, cost=cost, joins=True)
            else:
                world.end(job_id, cost=cost, failure=CutFailure.LIMIT_REACHED)
            world.jobs.submissions.clear()
            left.append(world.service.desk(subject=STUDENT).cuts_left)

    assert refused.value.refusal is CutRefusal.ACCOUNT_DAY
    assert left == left_after_each
    spent = world.jobs.account_day(STUDENT, DAY)
    each = RESERVED_MICROUSD if cost is None else cost
    assert (spent.cuts, spent.committed_microusd) == (0, each * len(left))


def test_joined_web_cuts_give_back_none_of_the_six_an_hour(world: World) -> None:
    for _ in range(6):
        world.end(world.ask_again(), cost=1, joins=True)

    assert refused(world)[0] is CutRefusal.TOO_MANY_THIS_HOUR


def test_the_web_cuts_left_are_todays_and_the_accounts_own(world: World) -> None:
    world.caps = WEB_CUT_CAPS["dev"]
    world.end(world.submit(), cost=RESERVED_MICROUSD)

    assert world.service.desk(subject=STUDENT).cuts_left == 1
    assert world.service.desk(subject=OTHER).cuts_left == 2
    world.now += timedelta(days=1)
    assert world.service.desk(subject=STUDENT).cuts_left == 2


def test_a_students_recent_cut_jobs_are_their_own_newest_first_and_open_no_result(world: World) -> None:
    done = world.finished(verified_card())
    world.now += timedelta(hours=1)
    failed = world.ask_again(sentence="Basalt is cheaper than granite")
    world.end(failed, cost=0, failure=CutFailure.NO_ARTICLE_FOUND)
    world.now += timedelta(hours=1)
    running = world.ask_again(sentence="Slate roofs outlast all others")
    world.submit(subject=OTHER, sentence="Somebody else's private sentence")
    world.results.calls.clear()

    desk = world.service.desk(subject=STUDENT)

    assert desk.recent == (
        DeskCut(running, "Slate roofs outlast all others", CutState.QUEUED, CREATED_AT + timedelta(hours=2)),
        DeskCut(failed, "Basalt is cheaper than granite", CutState.FAILED, CREATED_AT + timedelta(hours=1)),
        DeskCut(done, SENTENCE, CutState.DONE, CREATED_AT),
    )
    assert desk.running == desk.recent[0]
    assert world.results.calls == []
    assert "Slate" not in repr(desk)


def test_a_cut_job_that_expired_died_or_went_as_the_list_was_read_is_listed_as_it_stands(
    world: World,
) -> None:
    world.end(world.submit(sentence="An old sentence nobody may read"), cost=1)
    world.now += timedelta(days=7)
    dead = world.ask_again()
    world.now += timedelta(minutes=11)
    listed = world.jobs.jobs_of

    def with_one_that_went(account: str, **bounds: datetime | None) -> tuple[str, ...]:
        return (*listed(account, **bounds), "d" * 32)

    world.jobs.jobs_of = with_one_that_went
    world.jobs.calls.clear()

    desk = world.service.desk(subject=STUDENT)

    assert world.jobs.calls.count("read") == 2, "a job kept for the coach alone is not even read"

    assert [(cut.job_id, cut.state) for cut in desk.recent] == [(dead, CutState.FAILED)]
    assert desk.running is None


def test_an_index_that_named_someone_elses_cut_job_would_still_not_show_it(world: World) -> None:
    theirs = world.submit(subject=OTHER)

    def names_theirs(account: str, **bounds: datetime | None) -> tuple[str, ...]:
        return (theirs,)

    world.jobs.jobs_of = names_theirs

    assert world.service.desk(subject=STUDENT).recent == ()


def test_the_desk_says_when_the_coach_has_web_cutting_off(world: World) -> None:
    assert world.service.desk(subject=STUDENT).is_on
    world.jobs.on = False
    assert not world.service.desk(subject=STUDENT).is_on


# ------------------------------------------------------------------------------------------------
# Taking a cut off the student's list (`v1-e42-t23`)
# ------------------------------------------------------------------------------------------------


def test_a_student_removes_their_own_cut_job_and_nothing_is_erased_and_nothing_of_theirs_answers_for_it(
    world: World,
) -> None:
    job_id = world.finished(verified_card())
    kept, spent = world.jobs.jobs[job_id], dict(world.jobs.tallies)
    world.now += timedelta(hours=1)

    assert world.service.remove(job_id, subject=STUDENT)

    assert world.jobs.jobs == {job_id: replace(kept, removed_at=world.now)}
    assert (list(world.results.manifests), list(world.results.documents)) == ([job_id], [job_id])
    assert world.jobs.tallies == spent, "it gives no cut back"
    world.results.calls.clear()
    assert world.service.view(job_id, subject=STUDENT, role=Role.STUDENT) is None
    assert [taken_away(world, way, job_id) for way, _ in TAKEN_AWAY] == [None, None]
    assert world.service.desk(subject=STUDENT).recent == ()
    assert not world.service.remove(job_id, subject=STUDENT), "as an id nobody has"
    assert world.results.calls == []


@pytest.mark.parametrize("over", ["removed", "a-week-old"])
def test_a_form_sent_again_for_a_cut_that_left_the_students_list_starts_nothing_and_names_no_page(
    world: World, over: str
) -> None:
    """The browser's Back button gives the old form, and its token names the old job."""
    world.finished(verified_card())
    if over == "removed":
        assert world.service.remove(job_id_for(STUDENT, TOKEN), subject=STUDENT)
    else:
        world.now += timedelta(days=7)
    started = list(world.worker.started)

    with pytest.raises(InvalidCutRequest) as refused:
        world.submit()

    assert refused.value.reason == "Reload the page and try again."
    assert (world.worker.started, len(world.jobs.jobs)) == (started, 1)


def test_someone_elses_cut_job_is_not_removed_and_looks_like_one_that_does_not_exist(world: World) -> None:
    job_id = world.finished(verified_card())
    before = dict(world.jobs.jobs)
    world.jobs.calls.clear()

    assert not world.service.remove(job_id, subject=OTHER)
    assert not world.service.remove(job_id_for(OTHER, TOKEN), subject=OTHER)

    assert world.jobs.calls == ["read", "read"]
    assert world.jobs.jobs == before


def test_a_cut_job_still_running_is_not_removed_until_it_is_over(world: World) -> None:
    job_id = world.submit()
    with pytest.raises(CutStillRunning):
        world.service.remove(job_id, subject=STUDENT)
    world.jobs.claim(job_id, claim_id="c", now=world.now)
    with pytest.raises(CutStillRunning):
        world.service.remove(job_id, subject=STUDENT)
    assert world.jobs.jobs[job_id].removed_at is None

    world.now += timedelta(minutes=16)

    assert world.service.remove(job_id, subject=STUDENT), "its worker is dead"
    assert world.ask_again() in world.jobs.jobs, "and it no longer holds the account's place"


# ------------------------------------------------------------------------------------------------
# Reading
# ------------------------------------------------------------------------------------------------


def test_a_student_reads_their_own_cut_job_and_its_verified_card(world: World) -> None:
    card = verified_card()
    job_id = world.finished(card)

    view = world.service.view(job_id, subject=STUDENT, role=Role.STUDENT)

    assert view is not None
    assert (view.state, view.failure) == (CutState.DONE, None)
    assert (view.sentence, view.link, view.topic_id) == (SENTENCE, None, "ld-2027")
    assert view.card is not None
    assert (view.card.tag, view.card.text) == (card.tag, card.evidence_text)


def test_someone_elses_cut_job_reads_as_one_that_does_not_exist(world: World) -> None:
    job_id = world.finished(verified_card())
    world.jobs.calls.clear()
    world.results.calls.clear()

    assert world.service.view(job_id, subject=OTHER, role=Role.STUDENT) is None
    assert world.service.view(job_id_for(OTHER, TOKEN), subject=OTHER, role=Role.STUDENT) is None

    assert world.jobs.calls == ["read", "read"], "both are looked up the same way"
    assert world.results.calls == [], "another student's result is never opened"


def test_a_cut_job_past_its_seven_days_is_not_readable(world: World) -> None:
    job_id = world.finished(verified_card())
    world.now = CREATED_AT + timedelta(days=7) - timedelta(seconds=1)
    assert world.service.view(job_id, subject=STUDENT, role=Role.STUDENT) is not None
    world.results.calls.clear()

    world.now = CREATED_AT + timedelta(days=7)

    assert world.service.view(job_id, subject=STUDENT, role=Role.STUDENT) is None
    assert world.results.calls == []


@pytest.mark.parametrize("text", ["", "..", "x" * 32, "a" * 31])
def test_a_cut_job_id_of_the_wrong_shape_never_reaches_the_table(world: World, text: str) -> None:
    assert world.service.view(text, subject=STUDENT, role=Role.STUDENT) is None
    assert world.jobs.calls == []


@pytest.mark.parametrize(
    "manifest",
    [
        pytest.param(None, id="no-file"),
        pytest.param(b"{}", id="not-a-manifest"),
        pytest.param(
            manifest_of(verified_card(), verified_card().model_copy(update={"card_id": "01J" + "0" * 23})),
            id="two-cards",
        ),
        pytest.param(
            manifest_of(build_card(verification_status=VerificationStatus.UNVERIFIED)), id="unverified"
        ),
    ],
)
def test_a_cut_job_without_one_verified_card_shows_none(
    world: World, manifest: bytes | None, caplog: pytest.LogCaptureFixture
) -> None:
    job_id = world.finished(manifest=manifest or b"-")
    if manifest is None:
        world.results.manifests.clear()

    view = world.service.view(job_id, subject=STUDENT, role=Role.STUDENT)

    assert view is not None
    assert (view.state, view.card, view.failure) == (CutState.FAILED, None, CutFailure.RESULT_MISSING)
    assert build_card().tag not in caplog.text


def test_a_cut_job_that_ended_in_failure_says_why(world: World) -> None:
    job_id = world.submit()
    world.end(job_id, cost=None, failure=CutFailure.TOOK_TOO_LONG)

    view = world.service.view(job_id, subject=STUDENT, role=Role.STUDENT)

    assert view is not None
    assert (view.state, view.input, view.card) == (CutState.FAILED, CutInput.SENTENCE, None)
    assert view.failure is CutFailure.TOOK_TOO_LONG


def test_a_finished_cut_job_says_what_its_card_goes_past(world: World) -> None:
    passage = PassageCounts((MissingCount(TextKind.HEADING, 1, 30),))
    job_id = world.submit()
    world.results.write(job_id, manifest=manifest_of(verified_card()), document=b"PK")
    world.end(job_id, cost=1, passage=passage)

    view = world.service.view(job_id, subject=STUDENT, role=Role.STUDENT)

    assert view is not None
    assert view.passage == passage


def test_a_card_that_cannot_be_opened_right_now_is_not_called_missing(world: World) -> None:
    """The tub's role may not list the bucket, so S3 answers it a lost file as one it may not read."""
    job_id = world.finished(verified_card())
    world.results.failing = {"read_manifest"}

    view = world.service.view(job_id, subject=STUDENT, role=Role.STUDENT)

    assert view is not None
    assert (view.state, view.failure, view.card, view.card_unreadable) == (CutState.DONE, None, None, True)


def test_a_cut_jobs_word_file_is_given_only_to_its_owner_and_only_with_a_verified_card(world: World) -> None:
    job_id = world.finished(verified_card())
    world.results.documents[job_id] = b"PK-the-file"

    assert taken_away(world, "document", job_id) == b"PK-the-file"

    assert taken_away(world, "document", job_id, subject=OTHER) is None
    world.results.manifests[job_id] = manifest_of(build_card())
    world.results.calls.clear()
    assert taken_away(world, "document", job_id) is None
    assert "read_document" not in world.results.calls


@pytest.mark.parametrize(("way", "action"), TAKEN_AWAY)
@pytest.mark.parametrize("cost", [104_000, None], ids=["known-cost", "unknown-cost"])
def test_a_cut_copied_or_downloaded_is_recorded_with_its_job_its_outcome_and_its_cost(
    world: World, way: str, action: str, cost: int | None
) -> None:
    job_id = world.submit(link=LINK)
    world.results.write(job_id, manifest=manifest_of(verified_card()), document=b"PK")
    world.end(job_id, cost=cost)
    world.audit.records.clear()
    world.now += timedelta(hours=2)

    assert taken_away(world, way, job_id) is not None

    assert world.audit.records == [
        AuditRecord(
            time=world.now,
            action=AuditAction(action),
            actor_role=Role.STUDENT,
            actor_subject=STUDENT,
            cut_job=job_id,
            cut_input="link",
            cut_outcome="DONE",
            cut_cost_microusd=cost,
            cut_cost_unknown=cost is None,
        )
    ]


@pytest.mark.parametrize(("way", "action"), TAKEN_AWAY)
def test_a_cut_whose_copy_or_download_cannot_be_recorded_is_not_given(
    world: World, way: str, action: str, caplog: pytest.LogCaptureFixture
) -> None:
    job_id = world.finished(verified_card())
    world.audit.failing = True

    with pytest.raises(AccessNotRecorded):
        taken_away(world, way, job_id)

    assert f"tub audit: a {action} record was not written, so the card was not sent" in caplog.messages


@pytest.mark.parametrize(("way", "action"), TAKEN_AWAY)
def test_a_cut_that_is_not_given_has_no_copy_or_download_record(world: World, way: str, action: str) -> None:
    """The log counts what a student was given: not a stranger's try, a refused card or a lost file."""
    job_id = world.finished(verified_card())
    world.audit.records.clear()

    assert taken_away(world, way, job_id, subject=OTHER) is None
    world.results.failing = {"read_manifest" if way == "copy" else "read_document"}
    with pytest.raises(StoreUnavailable):
        taken_away(world, way, job_id)
    world.results.failing = set()
    world.results.manifests[job_id] = manifest_of(build_card())
    assert taken_away(world, way, job_id) is None

    assert world.audit.records == []


@pytest.mark.parametrize("way", ["copy", "document"])
@pytest.mark.parametrize(
    ("joins", "why"),
    [(True, KeptBack.JOINS_DISTANT_PARTS), (None, KeptBack.NOT_KNOWN)],
    ids=["yes", "unsaid"],
)
def test_a_students_cut_that_joins_distant_parts_or_may_is_never_given_and_leaves_no_record(
    world: World, way: str, joins: bool | None, why: KeptBack
) -> None:
    job_id = world.finished(verified_card(), joins=joins)
    world.audit.records.clear()
    world.results.calls.clear()

    with pytest.raises(CardKeptBack) as refused:
        taken_away(world, way, job_id)

    assert refused.value.why is why
    assert (world.audit.records, world.results.calls) == ([], []), "nothing is opened, given or recorded"
    assert taken_away(world, way, job_id, subject=OTHER) is None, "a stranger learns nothing of it"
    view = world.service.view(job_id, subject=STUDENT, role=Role.STUDENT)
    assert view is not None and view.card is not None, "the student still reads it"
    assert (view.joins_distant_parts, view.kept_back) == (joins, why)


@pytest.mark.parametrize(("way", "action"), TAKEN_AWAY)
@pytest.mark.parametrize("joins", [True, None], ids=["yes", "unsaid"])
def test_the_coachs_own_cut_is_given_and_recorded_though_it_joins_distant_parts(
    world: World, way: str, action: str, joins: bool | None
) -> None:
    world.role = Role.COACH
    job_id = world.finished(verified_card(), joins=joins)
    world.audit.records.clear()

    assert taken_away(world, way, job_id, role=Role.COACH) is not None

    assert [record.action.value for record in world.audit.records] == [action]
    view = world.service.view(job_id, subject=STUDENT, role=Role.COACH)
    assert view is not None and view.kept_back is None


ALL_GAPS = ("authors", "title", "publication", "published_at")
ANSWERED: dict[str, dict[str, str]] = {
    "authors": {"authors": "Zephyrine Quarrel"},
    "title": {"title": "Zephyr Gusts Over Slate"},
    "publication": {"publication": "The Zephyr Bugle"},
    "published_at": {"year": "1987", "month": "3", "day": "5"},
}
"""An answer to each gap. All but the date are caught by the search for "zephyr" in logs and audit records."""


def fill_in(
    world: World,
    job_id: str,
    *gaps: str,
    subject: str = STUDENT,
    role: Role = Role.STUDENT,
    **changes: str,
) -> bool:
    typed = {name: value for gap in gaps for name, value in ANSWERED[gap].items()} | changes
    return world.service.fill_in_cite(job_id, typed, subject=subject, role=role)


@pytest.mark.parametrize("role", [Role.STUDENT, Role.COACH])
@pytest.mark.parametrize("gaps", [*((name,) for name in ALL_GAPS), ALL_GAPS])
def test_a_cut_card_with_a_gap_is_given_to_nobody_until_every_gap_is_answered(
    world: World, gaps: tuple[str, ...], role: Role
) -> None:
    """`v1-e42-t27`, the coach's decision of 2026-12-28. A refusal opens nothing and records nothing."""
    world.role = role
    job_id = world.finished(card_lacking(*gaps), gaps=gaps)
    world.results.documents[job_id] = word_file(gaps)
    world.audit.records.clear()
    world.results.calls.clear()

    for way, _ in TAKEN_AWAY:
        with pytest.raises(CiteNotFinished):
            taken_away(world, way, job_id, role=role)

    assert (world.audit.records, world.results.calls) == ([], [])
    view = world.service.view(job_id, subject=STUDENT, role=role)
    assert view is not None and view.card is not None
    assert (view.state, view.card.cite_gaps, view.unanswered_gaps) == (CutState.DONE, gaps, gaps)
    assert fill_in(world, job_id, *gaps, role=role)
    (line,) = world.service.desk(subject=STUDENT).recent
    assert (line.state, line.cite_added_to, line.unanswered_gaps) == (CutState.DONE, True, ())
    given = [taken_away(world, way, job_id, role=role) for way, _ in TAKEN_AWAY]
    assert [record.action.value for record in world.audit.records] == [action for _, action in TAKEN_AWAY]
    view = world.service.view(job_id, subject=STUDENT, role=role)
    assert view is not None and view.card is not None
    assert (view.unanswered_gaps, given[0], cite_in(given[1])) == ((), view.card, view.card.cite)
    assert "[ADD" not in view.card.cite


def word_file(gaps: tuple[str, ...]) -> bytes:
    """A document whose cite has the marks of `gaps`, in the shape the worker's file has."""
    marks = "".join(run_xml(GAP_MARKS[name]) for name in gaps[:1]) + run_xml(
        " ".join(GAP_MARKS[name] for name in gaps)
    )
    return build_docx("".join(paragraph_xml(runs) for runs in (run_xml("A tag"), marks, run_xml("Text"))))


def cite_in(document: object) -> str:
    assert isinstance(document, bytes)
    with zipfile.ZipFile(io.BytesIO(document)) as package:
        cite = package.read("word/document.xml").decode().split("</w:p>")[1]
    return html.unescape(re.sub(r"<[^>]+>", "", cite))


def test_a_changed_answer_replaces_every_earlier_one_in_a_cut_card_already_downloaded(world: World) -> None:
    gaps = ("authors", "published_at")
    job_id = world.finished(card_lacking(*gaps), gaps=gaps)
    world.results.documents[job_id] = word_file(gaps)
    assert fill_in(world, job_id, *gaps)
    first = cite_in(taken_away(world, "document", job_id))

    world.now += timedelta(days=1)
    assert fill_in(world, job_id, authors="Slate Board", organization="yes", no_date="yes")

    then = cite_in(taken_away(world, "document", job_id))
    assert (first.split(" [")[0], then.split(" [")[0]) == ("Quarrel 87", "Slate Board ND")
    assert "Quarrel" not in then and "1987" not in then
    kept = world.jobs.jobs[job_id].cite_answers
    assert kept is not None and kept.at == world.now
    assert world.results.documents[job_id] == word_file(gaps), "no second file is stored"


def test_only_who_asked_for_a_cut_finishes_its_cite_and_only_while_it_is_on_their_list(world: World) -> None:
    """Each of these answers as an id nobody has, a student's own cut for a coach too."""
    job_id = world.finished(card_lacking("title"), gaps=("title",))
    before = world.jobs.jobs[job_id]

    refused = {
        "another student": fill_in(world, job_id, "title", subject=OTHER),
        "a coach": fill_in(world, job_id, "title", subject=OTHER, role=Role.COACH),
        "an id nobody has": fill_in(world, "f" * 32, "title"),
    }
    world.now = before.created_at + timedelta(days=7)
    refused["seven days on"] = fill_in(world, job_id, "title")
    world.now = CREATED_AT
    assert world.service.remove(job_id, subject=STUDENT)
    refused["off the list"] = fill_in(world, job_id, "title")

    assert refused == dict.fromkeys(refused, False)
    assert world.jobs.jobs == {job_id: replace(before, removed_at=CREATED_AT)}


def test_a_cut_erased_as_its_cite_is_saved_is_not_written_again(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    job_id = world.finished(card_lacking("title"), gaps=("title",))
    read = world.jobs.read

    def read_and_then_erased(asked: str) -> CutJob | None:
        job = read(asked)
        world.jobs.delete_job(asked)
        return job

    monkeypatch.setattr(world.jobs, "read", read_and_then_erased)

    assert not fill_in(world, job_id, "title")
    assert world.jobs.jobs == {}


def test_a_cut_cards_cite_with_no_gap_or_with_a_field_for_another_part_takes_nothing(world: World) -> None:
    whole = world.finished(verified_card())
    assert not fill_in(world, whole, "title")
    world.jobs.jobs.clear()
    job_id = world.finished(card_lacking("title"), gaps=("title",))

    with pytest.raises(InvalidCutRequest):
        fill_in(world, job_id, "title", "publication")
    with pytest.raises(AnswersRefused) as refused:
        fill_in(world, job_id)

    assert dict(refused.value.problems) == {"title": AnswerProblem.MISSING}
    assert "keep_cite_answers" not in world.jobs.calls


def test_a_cut_card_whose_file_is_not_the_workers_is_not_given_half_finished(
    world: World, caplog: pytest.LogCaptureFixture
) -> None:
    job_id = world.finished(card_lacking("title"), gaps=("title",))
    assert fill_in(world, job_id, "title")
    world.audit.records.clear()

    with pytest.raises(StoreUnavailable) as refused:
        taken_away(world, "document", job_id)

    assert world.audit.records == [] and "Zephyr" not in caplog.text + str(refused.value)


@pytest.mark.parametrize(
    ("card", "named"),
    [
        (card_lacking("published_at"), ()),
        (card_lacking("authors", "published_at"), ("published_at",)),
        (card_lacking("published_at"), ("authors", "published_at")),
        (card_lacking("published_at", "canonical_url"), ("published_at",)),
        (card_lacking(), ("published_at",)),
        (verified_card().evolve(citation=card_lacking("published_at").citation), ("published_at",)),
    ],
    ids=[
        "record-names-none",
        "record-names-one-of-two",
        "record-names-one-too-many",
        "the-link-too",
        "nothing-wrong-with-its-cite",
        "called-verified-all-the-same",
    ],
)
def test_a_cut_card_that_is_not_what_its_record_names_is_neither_shown_nor_given(
    world: World, card: Card, named: tuple[str, ...]
) -> None:
    job_id = world.finished(card, gaps=named)
    assert fill_in(world, job_id, *named) is bool(named)
    world.audit.records.clear()

    view = world.service.view(job_id, subject=STUDENT, role=Role.STUDENT)

    assert view is not None
    assert (view.state, view.failure, view.card) == (CutState.FAILED, CutFailure.RESULT_MISSING, None)
    assert [taken_away(world, way, job_id) for way, _ in TAKEN_AWAY] == [None, None]
    assert (world.audit.records, "read_document" in world.results.calls) == ([], False)


@pytest.mark.parametrize("way", ["copy", "document"])
def test_a_joined_cut_card_with_a_gap_is_kept_from_its_student_who_is_not_asked_to_finish_its_cite(
    world: World, way: str
) -> None:
    """The rule for joined cards comes first, and nothing is opened. A coach's waits for its cite alone."""
    job_id = world.finished(card_lacking("title"), joins=True, gaps=("title",))
    world.audit.records.clear()
    world.results.calls.clear()

    with pytest.raises(CardKeptBack) as refused:
        taken_away(world, way, job_id)

    assert refused.value.why is KeptBack.JOINS_DISTANT_PARTS
    with pytest.raises(CardKeptBack):
        fill_in(world, job_id, "title")
    assert world.jobs.jobs[job_id].cite_answers is None
    with pytest.raises(CiteNotFinished):
        taken_away(world, way, job_id, role=Role.COACH)
    assert (world.audit.records, world.results.calls) == ([], [])
    world.results.documents[job_id] = word_file(("title",))
    assert fill_in(world, job_id, "title", role=Role.COACH)
    assert taken_away(world, way, job_id, role=Role.COACH) is not None


def test_no_cut_job_log_line_or_audit_record_holds_what_the_student_typed(
    world: World, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    job_id = world.finished(card_lacking(*ALL_GAPS), gaps=ALL_GAPS)
    world.results.documents[job_id] = word_file(ALL_GAPS)
    with pytest.raises(AnswersRefused) as unanswered:
        fill_in(world, job_id, *ALL_GAPS, no_author="yes")
    assert fill_in(world, job_id, *ALL_GAPS)
    assert all(taken_away(world, way, job_id) for way, _ in TAKEN_AWAY)
    world.jobs = InMemoryCutJobStore()
    world.jobs.on = True
    world.submit(link=LINK)
    with pytest.raises(CutRefused) as refusal:
        world.submit(submission_token=TOKEN + "1", link=LINK)
    world.worker.refuses = True
    world.jobs.failing = {"fail_unstarted"}
    with pytest.raises(CutNotStarted) as unstarted:
        world.submit(subject=OTHER, submission_token=TOKEN + "2", link=LINK)

    said = (
        caplog.text
        + str(unanswered.value)
        + str(unstarted.value)
        + str(refusal.value)
        + refusal.value.message
        + "".join(record.to_json() for record in world.audit.records)
    )
    assert "Zephyr" not in said
    assert "zephyr" not in said

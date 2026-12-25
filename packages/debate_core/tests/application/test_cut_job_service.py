"""Starting a cut job, what refuses one, and reading one that is the reader's own (`v1-e42-t02`, `t03`)."""

from __future__ import annotations

import logging
import tomllib
from datetime import datetime, timedelta

import pytest
from tests.fixtures.card.card_world import REPOSITORY_ROOT

from debate_core.application.cut_jobs.record import (
    CutCost,
    CutFailure,
    CutInput,
    CutJobEnd,
    CutState,
    InvalidCutRequest,
    job_id_for,
)
from debate_core.application.cut_jobs.service import (
    CutJobService,
    CutJobView,
    CutNotStarted,
    CutRefused,
    CutRequest,
)
from debate_core.application.cut_jobs.spending import RESERVED_MICROUSD, WEB_CUT_CAPS, CutCaps, CutRefusal
from debate_core.application.cut_jobs.usage import AccountUsage, CutUsageService, DayUsage
from debate_core.application.errors import StoreUnavailable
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
from debate_core.testing.builders import build_card, build_source_snapshot
from debate_core.testing.contracts.cut_job_store import CREATED_AT, DAY, ROOMY_CAPS
from debate_core.testing.fakes.cut_jobs import (
    InMemoryCutJobStore,
    InMemoryCutResultStore,
    RecordingCutWorkerStarter,
)

STUDENT, OTHER = "11111111-2222-3333-4444-555555555555", "99999999-8888-7777-6666-555555555555"
TOKEN = "a-submission-token-0001"
SENTENCE = "Zephyr winds raise granite costs"
LINK = "https://example.org/zephyr-private"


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

    @property
    def service(self) -> CutJobService:
        return CutJobService(
            jobs=self.jobs,
            results=self.results,
            worker=self.worker,
            audit=self.audit,
            clock=lambda: self.now,
            caps=self.caps,
        )

    def submit(self, *, subject: str | None = None, **changes: str | None) -> str:
        asked = {"submission_token": TOKEN, "sentence": SENTENCE, "topic_id": "ld-2027", **changes}
        return self.service.submit(CutRequest(**asked), subject=subject or STUDENT, role=Role.STUDENT)  # pyright: ignore[reportArgumentType]

    def ask_again(self, **changes: str | None) -> str:
        """The form of a page just opened, which has a token of its own."""
        self.tokens += 1
        return self.submit(submission_token=f"another-submission-{self.tokens}", **changes)

    def end(self, job_id: str, *, cost: int | None, failure: CutFailure | None = None) -> None:
        self.jobs.claim(job_id, claim_id="c", now=self.now)
        end = CutJobEnd(at=self.now, cost=CutCost(cost), failure=failure)
        assert self.jobs.finish(self.jobs.jobs[job_id], claim_id="c", end=end)

    def finished(self, *cards: Card, manifest: bytes | None = None) -> str:
        """A job of the student's that is DONE, with a manifest of `cards`."""
        job_id = self.submit()
        self.results.write(job_id, manifest=manifest or manifest_of(*cards), document=b"PK")
        self.end(job_id, cost=1)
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


def verified_card() -> Card:
    return build_card(verification_status=VerificationStatus.VERIFIED)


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


def refused(world: World, **changes: str | None) -> tuple[CutRefusal, str]:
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
        "dev": CutCaps(3, 1_500_000, 2_000_000, 10_000_000),
        "prod": CutCaps(5, 1_500_000, 3_000_000, 30_000_000),
    } == WEB_CUT_CAPS
    settings = tomllib.loads((REPOSITORY_ROOT / "config" / "cut_worker.toml").read_text(encoding="utf-8"))
    assert round(settings["models"]["budget_usd_per_run"] * 1_000_000) == RESERVED_MICROUSD


def test_web_cut_usage_counts_a_dead_job_and_an_unknown_cost_at_the_whole_reservation(world: World) -> None:
    world.end(world.submit(), cost=123_456)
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
            accounts=(
                AccountUsage(STUDENT, 2, 123_456 + RESERVED_MICROUSD, 1),
                AccountUsage(OTHER, 1, RESERVED_MICROUSD, 1),
            ),
        ),
    )
    assert "Zephyr" not in repr(used)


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


def test_a_cut_job_may_name_a_card_type_once_one_is_offered(world: World) -> None:
    service = CutJobService(
        jobs=world.jobs,
        results=world.results,
        worker=world.worker,
        audit=world.audit,
        clock=lambda: world.now,
        caps=ROOMY_CAPS,
        card_types=[CardType.LINK],
    )
    asked = CutRequest(submission_token=TOKEN, sentence=SENTENCE, topic_id="ld-2027", card_type="link")

    job_id = service.submit(asked, subject=STUDENT, role=Role.STUDENT)

    assert world.jobs.jobs[job_id].card_type is CardType.LINK


# ------------------------------------------------------------------------------------------------
# Reading
# ------------------------------------------------------------------------------------------------


def test_a_student_reads_their_own_cut_job_and_its_verified_card(world: World) -> None:
    card = verified_card()
    job_id = world.finished(card)

    view = world.service.view(job_id, subject=STUDENT)

    assert view is not None
    assert (view.state, view.card, view.failure) == (CutState.DONE, card, None)


def test_someone_elses_cut_job_reads_as_one_that_does_not_exist(world: World) -> None:
    job_id = world.finished(verified_card())
    world.jobs.calls.clear()
    world.results.calls.clear()

    assert world.service.view(job_id, subject=OTHER) is None
    assert world.service.view(job_id_for(OTHER, TOKEN), subject=OTHER) is None

    assert world.jobs.calls == ["read", "read"], "both are looked up the same way"
    assert world.results.calls == [], "another student's result is never opened"


def test_a_cut_job_past_its_seven_days_is_not_readable(world: World) -> None:
    job_id = world.finished(verified_card())
    world.now = CREATED_AT + timedelta(days=7) - timedelta(seconds=1)
    assert world.service.view(job_id, subject=STUDENT) is not None
    world.results.calls.clear()

    world.now = CREATED_AT + timedelta(days=7)

    assert world.service.view(job_id, subject=STUDENT) is None
    assert world.results.calls == []


@pytest.mark.parametrize("text", ["", "..", "x" * 32, "a" * 31])
def test_a_cut_job_id_of_the_wrong_shape_never_reaches_the_table(world: World, text: str) -> None:
    assert world.service.view(text, subject=STUDENT) is None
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

    view = world.service.view(job_id, subject=STUDENT)

    assert view is not None
    assert (view.state, view.card, view.failure) == (CutState.FAILED, None, CutFailure.RESULT_MISSING)
    assert build_card().tag not in caplog.text


def test_a_cut_job_that_ended_in_failure_says_why(world: World) -> None:
    job_id = world.submit()
    world.end(job_id, cost=None, failure=CutFailure.TOOK_TOO_LONG)

    view = world.service.view(job_id, subject=STUDENT)

    assert view == CutJobView(
        job_id=job_id, state=CutState.FAILED, input=CutInput.SENTENCE, failure=CutFailure.TOOK_TOO_LONG
    )


def test_no_cut_job_log_line_or_audit_record_holds_what_the_student_typed(
    world: World, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    world.submit(link=LINK)
    with pytest.raises(CutRefused) as refusal:
        world.submit(submission_token=TOKEN + "1", link=LINK)
    world.worker.refuses = True
    world.jobs.failing = {"fail_unstarted"}
    with pytest.raises(CutNotStarted) as unstarted:
        world.submit(subject=OTHER, submission_token=TOKEN + "2", link=LINK)

    said = (
        caplog.text
        + str(unstarted.value)
        + str(refusal.value)
        + refusal.value.message
        + "".join(record.to_json() for record in world.audit.records)
    )
    assert "Zephyr" not in said
    assert "zephyr" not in said

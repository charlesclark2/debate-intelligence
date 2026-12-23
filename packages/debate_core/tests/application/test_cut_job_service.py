"""Starting a cut job, and reading one that is the reader's own (`v1-e42-t02`, ac2 and ac4)."""

from __future__ import annotations

import logging
from datetime import datetime, timedelta

import pytest

from debate_core.application.cut_jobs.record import (
    CutCost,
    CutFailure,
    CutInput,
    CutJobEnd,
    CutState,
    InvalidCutRequest,
    job_id_for,
)
from debate_core.application.cut_jobs.service import CutJobService, CutJobView, CutNotStarted, CutRequest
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
from debate_core.testing.contracts.cut_job_store import CREATED_AT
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
        self.results = InMemoryCutResultStore()
        self.worker = RecordingCutWorkerStarter()
        self.audit = Audit()
        self.now: datetime = CREATED_AT
        self.service = CutJobService(
            jobs=self.jobs,
            results=self.results,
            worker=self.worker,
            audit=self.audit,
            clock=lambda: self.now,
        )

    def submit(self, **changes: str | None) -> str:
        asked = {"submission_token": TOKEN, "sentence": SENTENCE, "topic_id": "ld-2027", **changes}
        return self.service.submit(CutRequest(**asked), subject=STUDENT, role=Role.STUDENT)  # pyright: ignore[reportArgumentType]

    def finished(self, *cards: Card, manifest: bytes | None = None) -> str:
        """A job of the student's that is DONE, with a manifest of `cards`."""
        job_id = self.submit()
        self.jobs.claim(job_id, claim_id="c", now=self.now)
        self.results.write(job_id, manifest=manifest or manifest_of(*cards), document=b"PK")
        self.jobs.finish(job_id, claim_id="c", end=CutJobEnd(at=self.now, cost=CutCost(1)))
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
def test_a_cut_job_that_cannot_be_audited_or_started_ends_at_once(world: World, missing: str) -> None:
    world.audit.failing = missing == "audit"
    world.worker.failing = {"start"} if missing == "worker" else set()

    with pytest.raises(CutNotStarted):
        world.submit()

    (job,) = world.jobs.jobs.values()
    assert (job.state, job.failure, job.cost) == (CutState.FAILED, CutFailure.COULD_NOT_START, CutCost(0))
    assert world.worker.started == []
    assert world.jobs.claim(job.job_id, claim_id="late", now=world.now) is None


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

    assert (world.jobs.calls, world.audit.records, world.worker.started) == ([], [], [])


def test_a_cut_job_may_name_a_card_type_once_one_is_offered(world: World) -> None:
    service = CutJobService(
        jobs=world.jobs,
        results=world.results,
        worker=world.worker,
        audit=world.audit,
        clock=lambda: world.now,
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
    world.jobs.claim(job_id, claim_id="c", now=world.now)
    end = CutJobEnd(at=world.now, cost=CutCost(None), failure=CutFailure.TOOK_TOO_LONG)
    world.jobs.finish(job_id, claim_id="c", end=end)

    view = world.service.view(job_id, subject=STUDENT)

    assert view == CutJobView(
        job_id=job_id, state=CutState.FAILED, input=CutInput.SENTENCE, failure=CutFailure.TOOK_TOO_LONG
    )


def test_no_cut_job_log_line_or_audit_record_holds_what_the_student_typed(
    world: World, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    world.submit(link=LINK)
    world.worker.failing = {"start"}
    world.jobs.failing = {"fail_unstarted"}
    with pytest.raises(CutNotStarted) as refused:
        world.submit(submission_token=TOKEN + "2", link=LINK)

    said = caplog.text + str(refused.value) + "".join(record.to_json() for record in world.audit.records)
    assert "Zephyr" not in said
    assert "zephyr" not in said

"""What the tub's routes call: start a cut job, and read one that is the reader's own (`v1-e42-t02`).

**Starting.** :meth:`CutJobService.submit` writes the record, then the `cut-requested` audit record, then
starts the worker with the job's id alone. The same click sent twice names the same job
(:func:`~debate_core.application.cut_jobs.record.job_id_for`), so the second writes, records and starts
nothing. A cut that cannot be audited is not started, as a card that cannot be is not sent, and a job no
worker was started for is ended at once instead of being left to wait.

The caps, the reservation, the switch and the rest of ADR-0021 (4)'s limits are `v1-e42-t03`'s. Until it
lands no composition root builds this service, so nothing reaches it outside a test.

**Reading.** :meth:`CutJobService.view` is the only way a job is read for a person. Someone else's job,
an expired one and an id nobody has all come back as None, so the route cannot tell them apart and
neither can the reader. A card is given only when its manifest holds one card, and that card is VERIFIED.
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Collection
from dataclasses import dataclass, field, replace
from datetime import datetime

from debate_core.application.cut_jobs.record import (
    NO_COST,
    CutFailure,
    CutInput,
    CutJob,
    CutJobEnd,
    CutStage,
    CutState,
    InvalidCutRequest,
    checked_link,
    checked_sentence,
    is_job_id,
    job_id_for,
    standing,
)
from debate_core.application.errors import DomainError, StoreError
from debate_core.application.ports.cut_jobs import CutJobStore, CutResultStore, CutWorkerStarter
from debate_core.application.ports.tub import AuditSink
from debate_core.application.tub.audit import AuditAction, AuditRecord
from debate_core.application.tub.identity import Role
from debate_core.domain import VerificationStatus
from debate_core.domain.card import Card
from debate_core.evidence.card_types import CardType
from debate_core.evidence.manifest import CardManifest

__all__ = ["CutJobService", "CutJobView", "CutNotStarted", "CutRequest"]

logger = logging.getLogger(__name__)

_MAX_TOPIC_CHARACTERS = 80


class CutNotStarted(DomainError):
    """A cut that was asked for and could not be started; no model call was made."""

    def __init__(self) -> None:
        super().__init__("the cut could not be started")


@dataclass(frozen=True, slots=True)
class CutRequest:
    """What the student sent. Its `repr` leaves out what they typed."""

    submission_token: str = field(repr=False)
    sentence: str = field(repr=False)
    topic_id: str = field(repr=False)
    link: str | None = field(default=None, repr=False)
    card_type: str | None = field(default=None, repr=False)


@dataclass(frozen=True, slots=True)
class CutJobView:
    """One job as its owner may see it."""

    job_id: str
    state: CutState
    input: CutInput
    stage: CutStage | None = None
    failure: CutFailure | None = None
    card: Card | None = field(default=None, repr=False)
    """The verified card, of a DONE job."""


class CutJobService:
    """Starts and reads cut jobs for signed-in students."""

    def __init__(
        self,
        *,
        jobs: CutJobStore,
        results: CutResultStore,
        worker: CutWorkerStarter,
        audit: AuditSink,
        clock: Callable[[], datetime],
        card_types: Collection[CardType] = (),
    ) -> None:
        """`card_types` are the types a cut may name: none until prod has a typed prompt (ADR-0021 (7) 3)."""
        self._jobs = jobs
        self._results = results
        self._worker = worker
        self._audit = audit
        self._clock = clock
        self._card_types = frozenset(card_types)

    def submit(self, request: CutRequest, *, subject: str, role: Role) -> str:
        """Start the job `request` asks for, and return its id.

        Raises :class:`InvalidCutRequest` before anything is written, and :class:`CutNotStarted` when the
        audit log or the worker did not answer.
        """
        job = self._job(request, subject=subject, role=role)
        if not self._jobs.create(job):
            return job.job_id
        try:
            self._audit.record(
                AuditRecord(
                    time=job.created_at,
                    action=AuditAction.CUT_REQUESTED,
                    actor_role=role,
                    actor_subject=subject,
                    cut_job=job.job_id,
                    cut_input=job.input.value,
                )
            )
            self._worker.start(job.job_id)
        except StoreError as problem:
            logger.warning("cut job %s was not started: %s", job.job_id, type(problem).__name__)
            self._end_unstarted(job)
            raise CutNotStarted from problem
        logger.info("cut job %s was queued", job.job_id)
        return job.job_id

    def view(self, job_id: str, *, subject: str) -> CutJobView | None:
        """The job as it stands now, if it is `subject`'s; None for every other id."""
        if not is_job_id(job_id):
            return None
        written = self._jobs.read(job_id)
        if written is None or written.owner != subject:
            return None
        job = standing(written, self._clock())
        if job is None:
            return None
        view = CutJobView(
            job_id=job.job_id, state=job.state, input=job.input, stage=job.stage, failure=job.failure
        )
        if job.state is not CutState.DONE:
            return view
        card = self._verified_card(job.job_id)
        if card is None:
            return replace(view, state=CutState.FAILED, failure=CutFailure.RESULT_MISSING)
        return replace(view, card=card)

    def _job(self, request: CutRequest, *, subject: str, role: Role) -> CutJob:
        topic = request.topic_id.strip()
        if not topic or len(topic) > _MAX_TOPIC_CHARACTERS or not topic.isprintable():
            raise InvalidCutRequest("it names no topic")
        return CutJob(
            job_id=job_id_for(subject, request.submission_token),
            owner=subject,
            owner_role=role,
            sentence=checked_sentence(request.sentence),
            link=checked_link(request.link),
            topic_id=topic,
            card_type=self._card_type(request.card_type),
            created_at=self._clock(),
        )

    def _card_type(self, named: str | None) -> CardType | None:
        if not named:
            return None
        for offered in self._card_types:
            if offered.value == named:
                return offered
        raise InvalidCutRequest("it names a card type that is not offered")

    def _end_unstarted(self, job: CutJob) -> None:
        end = CutJobEnd(at=self._clock(), cost=NO_COST, failure=CutFailure.COULD_NOT_START)
        try:
            self._jobs.fail_unstarted(job.job_id, end=end)
        except StoreError as problem:
            # The status route reports it as never started once it has waited too long.
            logger.warning("cut job %s was left queued: %s", job.job_id, type(problem).__name__)

    def _verified_card(self, job_id: str) -> Card | None:
        content = self._results.read_manifest(job_id)
        if content is None:
            logger.warning("cut job %s is done and has no result", job_id)
            return None
        try:
            cards = CardManifest.model_validate_json(content).cards
        except ValueError:
            # The library's message quotes the card, so only the fact is logged.
            logger.error("cut job %s has a result that does not read", job_id)
            return None
        if len(cards) != 1 or cards[0].verification_status is not VerificationStatus.VERIFIED:
            logger.error("cut job %s has a result that is not one verified card", job_id)
            return None
        return cards[0]

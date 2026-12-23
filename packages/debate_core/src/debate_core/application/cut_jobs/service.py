"""What the tub's routes call: start a cut job, and read one that is the reader's own (`v1-e42-t02`).

**Starting.** :meth:`CutJobService.submit` refuses in this order, all of it before the worker is started
and so before any model call (ADR-0021 (2) and (4), `v1-e42-t03`): the same click again is the same job;
cutting is off; the form; the hour's submissions; the link; then, in the one step that writes the job
with its reservation, the switch again, a cut already running, the account's day, the team's day and
month (:mod:`~debate_core.application.cut_jobs.spending`). Then the `cut-requested` audit record, then
the worker, with the job's id alone. A cut that cannot be audited is not started, as a card that cannot
be is not sent.

**Reading.** :meth:`CutJobService.view` is the only way a job is read for a person. Someone else's job,
an expired one and an id nobody has all come back as None, so the route cannot tell them apart and
neither can the reader. A card is given only when its manifest holds one card, and that card is VERIFIED.
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Collection
from dataclasses import dataclass, field, replace
from datetime import datetime
from typing import Never

from debate_core.application.cut_jobs.record import (
    NO_COST,
    UNKNOWN_COST,
    CutCost,
    CutFailure,
    CutInput,
    CutJob,
    CutJobEnd,
    CutStage,
    CutState,
    InvalidCutRequest,
    checked_link,
    checked_sentence,
    failure_message,
    is_job_id,
    job_id_for,
    standing,
)
from debate_core.application.cut_jobs.spending import CutCaps, CutRefusal, refusal_message
from debate_core.application.errors import DomainError, StoreError
from debate_core.application.ports.cut_jobs import (
    CutJobStore,
    CutResultStore,
    CutWorkerNotStarted,
    CutWorkerStarter,
)
from debate_core.application.ports.tub import AuditSink
from debate_core.application.tub.audit import AuditAction, AuditRecord
from debate_core.application.tub.identity import Role
from debate_core.domain import VerificationStatus
from debate_core.domain.card import Card
from debate_core.evidence.card_types import CardType
from debate_core.evidence.manifest import CardManifest

__all__ = ["CutJobService", "CutJobView", "CutNotStarted", "CutRefused", "CutRequest"]

logger = logging.getLogger(__name__)

_MAX_TOPIC_CHARACTERS = 80


class CutNotStarted(DomainError):
    """A cut that was asked for and could not be started; no model call was made."""

    def __init__(self) -> None:
        super().__init__("the cut could not be started")


class CutRefused(DomainError):
    """A well-formed request no job was made from: a cap, a limit or the coach's switch."""

    def __init__(self, refusal: CutRefusal, now: datetime) -> None:
        self.refusal = refusal
        self.message = refusal_message(refusal, now)
        """What the student is told."""
        super().__init__(f"no cut was started: {refusal.value}")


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
        caps: CutCaps,
        card_types: Collection[CardType] = (),
    ) -> None:
        """`card_types` are the types a cut may name: none until prod has a typed prompt (ADR-0021 (7) 3)."""
        self._jobs = jobs
        self._results = results
        self._worker = worker
        self._audit = audit
        self._clock = clock
        self._caps = caps
        self._card_types = frozenset(card_types)

    def submit(self, request: CutRequest, *, subject: str, role: Role) -> str:
        """Start the job `request` asks for, and return its id.

        Raises, before anything is reserved, :class:`InvalidCutRequest` or :class:`CutRefused`, and
        :class:`CutNotStarted` when the job was made and certainly not started.
        """
        job_id = job_id_for(subject, request.submission_token)
        if self._jobs.read(job_id) is not None:
            return job_id
        now = self._clock()
        if not self._jobs.is_on():
            raise CutRefused(CutRefusal.TURNED_OFF, now)
        # A mistake in the form alone is not one of the hour's submissions; from the link on, it is.
        sentence = checked_sentence(request.sentence)
        topic = _checked_topic(request.topic_id)
        card_type = self._card_type(request.card_type)
        if not self._jobs.count_submission(subject, now):
            raise CutRefused(CutRefusal.TOO_MANY_THIS_HOUR, now)
        job = CutJob(
            job_id=job_id,
            owner=subject,
            owner_role=role,
            sentence=sentence,
            link=checked_link(request.link),
            topic_id=topic,
            card_type=card_type,
            created_at=now,
        )
        if self._reserved(job):
            self._start(job)
        return job_id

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

    def _reserved(self, job: CutJob) -> bool:
        """Write the job with its reservation; False when the same click has written it already."""
        made = self._jobs.create(job, caps=self._caps)
        if made.running_job is not None and self._is_over(made.running_job, job.created_at):
            made = self._jobs.create(job, caps=self._caps, instead_of=made.running_job)
        if made.refusal is not None:
            logger.info("a cut was refused: %s", made.refusal.value)
            raise CutRefused(made.refusal, job.created_at)
        return not made.already_there

    def _is_over(self, job_id: str, now: datetime) -> bool:
        """Whether a job nobody ended is over all the same: its worker never came, or died."""
        written = self._jobs.read(job_id)
        job = None if written is None else standing(written, now)
        return job is None or job.state.is_final

    def _start(self, job: CutJob) -> None:
        """Audit the job and start its worker.

        A start that was refused gives the cut back, once its own `cut-finished` record says it cost
        nothing. One whose answer never came may have been taken, so the job stands as it is: a worker
        runs it, or it waits out its eleven minutes and keeps its whole reservation.
        """
        requested = AuditRecord(
            time=job.created_at,
            action=AuditAction.CUT_REQUESTED,
            actor_role=job.owner_role,
            actor_subject=job.owner,
            cut_job=job.job_id,
            cut_input=job.input.value,
        )
        try:
            self._audit.record(requested)
        except StoreError as problem:
            self._end_unstarted(job, problem, cost=NO_COST)
        try:
            self._worker.start(job.job_id)
        except CutWorkerNotStarted as problem:
            unstarted = replace(
                requested,
                time=self._clock(),
                action=AuditAction.CUT_FINISHED,
                cut_outcome=CutFailure.COULD_NOT_START.value,
                cut_cost_microusd=0,
            )
            self._end_unstarted(job, problem, cost=NO_COST if self._recorded(unstarted) else UNKNOWN_COST)
        except StoreError as problem:
            logger.warning("cut job %s may not have started: %s", job.job_id, type(problem).__name__)
        else:
            logger.info("cut job %s was queued", job.job_id)

    def _recorded(self, record: AuditRecord) -> bool:
        try:
            self._audit.record(record)
        except StoreError as problem:
            logger.error("cut job %s has no cut-finished record: %s", record.cut_job, type(problem).__name__)
            return False
        return True

    def _card_type(self, named: str | None) -> CardType | None:
        if not named:
            return None
        for offered in self._card_types:
            if offered.value == named:
                return offered
        raise InvalidCutRequest(failure_message(CutFailure.CARD_TYPE_NOT_OFFERED))

    def _end_unstarted(self, job: CutJob, why: StoreError, *, cost: CutCost) -> Never:
        logger.warning("cut job %s was not started: %s", job.job_id, type(why).__name__)
        end = CutJobEnd(at=self._clock(), cost=cost, failure=CutFailure.COULD_NOT_START)
        try:
            self._jobs.fail_unstarted(job, end=end)
        except StoreError as problem:
            # The status route reports it as never started once it has waited too long.
            logger.warning("cut job %s was left queued: %s", job.job_id, type(problem).__name__)
        raise CutNotStarted from why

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


def _checked_topic(topic_id: str) -> str:
    topic = topic_id.strip()
    if not topic or len(topic) > _MAX_TOPIC_CHARACTERS or not topic.isprintable():
        raise InvalidCutRequest("Choose a topic.")
    return topic

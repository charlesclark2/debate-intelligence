"""What the tub's routes call: start a cut job, and read one that is the reader's own (`v1-e42-t02`).

**Starting.** :meth:`CutJobService.submit` refuses in this order, all of it before the worker is started
and so before any model call (ADR-0021 (2) and (4), `v1-e42-t03`): the same click again is the same job;
cutting is off; a coach stopped the account's cutting (`v1-e42-t24`); the form; the hour's submissions; the
link; then, in the one step that writes the job with its reservation, the switch and the stop again, a cut
already running, the account's day, the team's day and month
(:mod:`~debate_core.application.cut_jobs.spending`). Then the `cut-requested` audit record, then
the worker, with the job's id alone. A cut that cannot be audited is not started, as a card that cannot
be is not sent.

**One more cut past the coach's own limits** (`v1-e42-t18`, the coach's request of 2026-12-26). Where the
environment's caps allow it, the coach may choose it for one submission: past the hour's submissions, the
account's cuts a day and its dollars a day, and past nothing else. `role` is the signed-in session's. The same
choice from anyone else, or anywhere else, is refused before anything is read or counted, as a form with a
field no page sends is. The job, its `cut-requested` record and the tallies say so, and only when a limit was
in fact reached.

**Reading and removing** (`v1-e42-t04`, `v1-e42-t23`). :meth:`CutJobService.view`,
:meth:`~CutJobService.document`, :meth:`~CutJobService.remove` and each line of :meth:`~CutJobService.desk` go
through one check of whose job it is and whether it is still theirs to open. Someone else's job, one older
than seven days, one its student removed and an id nobody has all come back alike, so the route cannot tell
them apart and neither can the reader. A card or its Word file is given only when the job's manifest holds one
card, and that card is VERIFIED, or is UNVERIFIED for exactly the parts of its cite that the job's record
names as gaps (`v1-e42-t26`, :func:`~debate_core.application.cut_jobs.result.card_of`). The coach's reads of
students' jobs are not here: they are :mod:`~debate_core.application.cut_jobs.student_cuts`'s.

**Taking a card away** (the PM's ruling of 2026-12-26). :meth:`CutJobService.copy` and
:meth:`~CutJobService.document` write `cut-copied` or `cut-downloaded` first, and give nothing when the record
cannot be written. A card that joins two distant parts of its article, and one whose record does not say, is
given to the coach alone (`v1-e42-t22`): for anyone else both raise :class:`CardKeptBack` before the card is
opened, with no audit record. Its page still shows it, so its words can be selected by hand.

**Finishing a cite** (`v1-e42-t27`, the coach's decision of 2026-12-28). After the joined card's rule comes
a second one, for the coach's own cuts too: a card whose cite has a gap nobody has answered is given to
nobody, and both raise :class:`CiteNotFinished`, again before the card is opened and with no record.
:meth:`CutJobService.fill_in_cite` keeps the answers of the person who asked for the cut, all in one step,
for as long as the cut is on their list. The newest stand. The worker wrote the Word file before that, so
:meth:`~CutJobService.document` puts the finished cite into it each time it is asked for, and stores
nothing. What was typed is in no log line, no audit record and no error here.
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from typing import Never

from debate_core.application.cite_answers import ANSWER_FIELDS, CiteAnswers, answers_from
from debate_core.application.cite_gaps import GAP_MARKS
from debate_core.application.cut_jobs.choices import CutChoices
from debate_core.application.cut_jobs.finished_card import FinishedCard
from debate_core.application.cut_jobs.model_company import ModelCompany
from debate_core.application.cut_jobs.record import (
    NO_COST,
    RELOAD_THE_PAGE,
    STUDENT_LIFETIME,
    UNKNOWN_COST,
    CutCost,
    CutFailure,
    CutInput,
    CutJob,
    CutJobEnd,
    CutStage,
    CutState,
    InvalidCutRequest,
    KeptBack,
    checked_link,
    checked_sentence,
    failure_message,
    is_job_id,
    job_id_for,
    kept_back,
    standing,
    standing_for_its_student,
)
from debate_core.application.cut_jobs.result import card_of
from debate_core.application.cut_jobs.spending import (
    SUBMISSIONS_AN_HOUR,
    CutCaps,
    CutRefusal,
    OwnLimit,
    OwnLimits,
    Tally,
    job_day,
    refusal_message,
)
from debate_core.application.errors import DomainError, StoreError, StoreUnavailable
from debate_core.application.ports.cut_jobs import (
    CutWorkerNotStarted,
    CutWorkerStarter,
    StudentCutJobs,
    StudentCutResults,
)
from debate_core.application.ports.tub import AuditSink
from debate_core.application.tub.access_audit import AccessNotRecorded
from debate_core.application.tub.audit import AuditAction, AuditRecord
from debate_core.application.tub.identity import Role
from debate_core.evidence.card_rendering import CiteText
from debate_core.evidence.card_types import CardType
from debate_core.evidence.docx_cite import CiteNotReplaced, with_cite
from debate_core.retrieval.passage_check import PassageCounts

__all__ = [
    "CardKeptBack",
    "CiteNotFinished",
    "CutDesk",
    "CutJobService",
    "CutJobView",
    "CutNotStarted",
    "CutRefused",
    "CutRequest",
    "CutStillRunning",
    "DeskCut",
]

logger = logging.getLogger(__name__)

_MAX_TOPIC_CHARACTERS = 80

_OWN_LIMITS = frozenset({CutRefusal.TOO_MANY_THIS_HOUR, CutRefusal.ACCOUNT_DAY})
"""The refusals that are of the account's own limits."""


class CutNotStarted(DomainError):
    """A cut that was asked for and could not be started; no model call was made."""

    def __init__(self) -> None:
        super().__init__("the cut could not be started")


class CutRefused(DomainError):
    """A well-formed request no job was made from: a cap, a limit or the coach's switch."""

    def __init__(
        self,
        refusal: CutRefusal,
        now: datetime,
        role: Role = Role.STUDENT,
        own_limits: OwnLimits | None = None,
    ) -> None:
        self.refusal = refusal
        self.message = refusal_message(refusal, now, role)
        """What the account is told."""
        self.own_limits = own_limits
        """Of a limit the account may choose to go past, how it stands (`v1-e42-t18`); None for any other."""
        super().__init__(f"no cut was started: {refusal.value}")


class CardKeptBack(DomainError):
    """A finished card its owner asked to copy or download and may not. Nothing was given or recorded."""

    def __init__(self, why: KeptBack) -> None:
        self.why = why
        super().__init__(f"the card was not given: {why.value}")


class CiteNotFinished(DomainError):
    """A card its owner asked to copy or download while a gap in its cite has no answer. Nothing was given or
    recorded."""

    def __init__(self) -> None:
        super().__init__("the card was not given: its cite is not finished")


class CutStillRunning(DomainError):
    """A job its owner asked to remove while a worker may still be running it. Nothing was changed."""

    def __init__(self) -> None:
        super().__init__("the cut is still running, so it was not removed")


@dataclass(frozen=True, slots=True)
class CutRequest:
    """What the student sent. Its `repr` leaves out what they typed."""

    submission_token: str = field(repr=False)
    sentence: str = field(repr=False)
    topic_id: str = field(repr=False)
    link: str | None = field(default=None, repr=False)
    card_type: str | None = field(default=None, repr=False)
    past_limit: bool = False
    """The choice to go past the account's own limits with this one cut (`v1-e42-t18`)."""


@dataclass(frozen=True, slots=True)
class CutJobView:
    """One job as its owner may see it."""

    job_id: str
    state: CutState
    input: CutInput
    sentence: str = field(repr=False)
    topic_id: str
    created_at: datetime
    link: str | None = field(default=None, repr=False)
    card_type: CardType | None = None
    sent_to: ModelCompany | None = None
    stage: CutStage | None = None
    failure: CutFailure | None = None
    passage: PassageCounts | None = None
    """What a DONE job's card goes past in its article; None when nobody checked."""
    every_word_underlined: bool | None = None
    """Whether every word of a DONE job's card is underlined; None when its record does not say."""
    joins_distant_parts: bool | None = None
    """Whether a DONE job's card joins two distant parts of the article; None when its record does not say."""
    kept_back: KeptBack | None = None
    """Why this reader may not copy or download a DONE job's card; None when they may."""
    unanswered_gaps: tuple[str, ...] = ()
    """The gaps in a DONE job's cite that nobody has answered. While there is one, nobody may copy or download
    its card (`v1-e42-t27`)."""
    card: FinishedCard | None = None
    """The card of a DONE job. Its `cite_gaps` names what nobody confirmed, and its `answers` what was
    typed."""
    card_unreadable: bool = False
    """Of a DONE job, that its card could not be opened just now. It may well be there."""


@dataclass(frozen=True, slots=True)
class DeskCut:
    """One job as its owner's list shows it."""

    job_id: str
    sentence: str = field(repr=False)
    state: CutState
    created_at: datetime
    unanswered_gaps: tuple[str, ...] = ()
    """The parts of its card's cite nobody could confirm and its owner has not answered (`v1-e42-t27`)."""
    cite_added_to: bool = False
    """Whether its owner typed in at least one such part (`v1-e42-t05`): a yes or a no, and never which or
    what. No when each answer is that the article gives none."""


@dataclass(frozen=True, slots=True)
class CutDesk:
    """What the Cut a card page starts from: whether cutting is on, what is left today, and what was asked."""

    is_on: bool
    cuts_left: int
    recent: tuple[DeskCut, ...]
    """The student's own jobs of the last seven days that they have not removed, newest first."""
    is_stopped: bool = False
    """Whether a coach stopped this account's cutting (`v1-e42-t24`). Nothing of it is kept in a session."""
    own_limits: OwnLimits | None = None
    """How the account stands against its own limits, where it may go past them; None where it may not."""

    @property
    def running(self) -> DeskCut | None:
        """The one that has not ended. An account has at most one."""
        return next((cut for cut in self.recent if not cut.state.is_final), None)


class CutJobService:
    """Starts and reads cut jobs for signed-in students."""

    def __init__(
        self,
        *,
        jobs: StudentCutJobs,
        results: StudentCutResults,
        worker: CutWorkerStarter,
        audit: AuditSink,
        clock: Callable[[], datetime],
        caps: CutCaps,
        choices: Callable[[], CutChoices],
    ) -> None:
        """`choices` gives what a cut may be asked for. It is asked at each submission, and may read files
        the first time, so it raises a :class:`StoreError` when they do not read."""
        self._jobs = jobs
        self._results = results
        self._worker = worker
        self._audit = audit
        self._clock = clock
        self._caps = caps
        self._choices = choices

    def submit(self, request: CutRequest, *, subject: str, username: str, role: Role) -> str:
        """Start the job `request` asks for, and return its id. `username` is kept for the coach's pages.

        Raises, before anything is reserved, :class:`InvalidCutRequest` or :class:`CutRefused`, and
        :class:`CutNotStarted` when the job was made and certainly not started.
        """
        if request.past_limit and not self._caps.may_go_past(role):
            raise InvalidCutRequest(RELOAD_THE_PAGE)
        job_id = job_id_for(subject, request.submission_token)
        now = self._clock()
        written = self._jobs.read(job_id)
        if written is not None:
            if standing_for_its_student(written, now) is None:
                # An old form, for a job that left the student's list: it starts nothing and has no page.
                raise InvalidCutRequest(RELOAD_THE_PAGE)
            return job_id
        if not self._jobs.is_on():
            raise CutRefused(CutRefusal.TURNED_OFF, now)
        if self._jobs.stopped_since(subject) is not None:
            raise CutRefused(CutRefusal.STOPPED, now)
        # A mistake in the form alone is not one of the hour's submissions; from the link on, it is.
        sentence = checked_sentence(request.sentence)
        topic = _checked_topic(request.topic_id)
        choices = self._choices()
        card_type = _card_type(request.card_type, choices.card_types)
        within_the_hour = self._jobs.count_submission(subject, now, past_limit=request.past_limit)
        if not within_the_hour and not request.past_limit:
            raise self._refused(CutRefusal.TOO_MANY_THIS_HOUR, subject, role, now)
        job = CutJob(
            job_id=job_id,
            owner=subject,
            owner_role=role,
            sentence=sentence,
            link=checked_link(request.link),
            topic_id=topic,
            card_type=card_type,
            created_at=now,
            sent_to=choices.sent_to,
            username=username,
        )
        if request.past_limit:
            today = self._jobs.account_day(subject, job_day(now))
            job = replace(job, past_limit=not within_the_hour or bool(self._caps.day_limits_reached(today)))
        if self._reserved(job):
            self._start(job)
        return job_id

    def view(self, job_id: str, *, subject: str, role: Role) -> CutJobView | None:
        """The job as it stands now, if it is `subject`'s; None for every other id. `role` is the reader's."""
        job = self._owned(job_id, subject)
        if job is None:
            return None
        view = _view_of(job)
        if job.state is not CutState.DONE:
            return view
        view = replace(view, kept_back=kept_back(job.joins_distant_parts, role))
        try:
            card = card_of(self._results, job)
        except StoreError as problem:
            logger.warning("the card of cut job %s could not be opened: %s", job_id, type(problem).__name__)
            return replace(view, card_unreadable=True)
        if card is None:
            return replace(view, state=CutState.FAILED, failure=CutFailure.RESULT_MISSING, kept_back=None)
        return replace(view, card=card)

    def desk(self, *, subject: str, role: Role = Role.STUDENT) -> CutDesk:
        """What `subject` can do now, and the jobs that are still on their list. Opens no result."""
        now = self._clock()
        today = self._jobs.account_day(subject, job_day(now))
        jobs = [
            self._owned(job_id, subject)
            for job_id in self._jobs.jobs_of(subject, since=now - STUDENT_LIFETIME)
        ]
        recent = [
            DeskCut(
                job.job_id,
                job.sentence,
                job.state,
                job.created_at,
                unanswered_gaps=job.unanswered_gaps,
                cite_added_to=bool(job.cite_answers and job.cite_answers.added),
            )
            for job in jobs
            if job
        ]
        return CutDesk(
            is_on=self._jobs.is_on(),
            is_stopped=self._jobs.stopped_since(subject) is not None,
            cuts_left=self._caps.cuts_left(today),
            recent=tuple(sorted(recent, key=lambda cut: cut.created_at, reverse=True)),
            own_limits=self._own_limits(subject, role, now, today),
        )

    def copy(self, job_id: str, *, subject: str, role: Role) -> FinishedCard | None:
        """The card of `subject`'s own finished job to copy, once `cut-copied` is written.

        None for every other id, with no record. Raises :class:`CardKeptBack`, with no record, for a card
        `role` may not take away, and then :class:`CiteNotFinished`, the same way, for one whose cite has a
        gap nobody answered. Raises :class:`AccessNotRecorded`, and gives nothing, when the record cannot be
        written, and :class:`StoreError` when the card cannot be opened.
        """
        job = self._owned(job_id, subject)
        if job is None or job.state is not CutState.DONE:
            return None
        _refuse_if_not_to_be_given(job, role)
        card = card_of(self._results, job)
        if card is not None:
            self._record_taken(AuditAction.CUT_COPIED, job, role)
        return card

    def document(self, job_id: str, *, subject: str, role: Role) -> bytes | None:
        """The Word file of `subject`'s own finished job, and only while its card is one :meth:`copy` gives.

        Given once `cut-downloaded` is written, and otherwise as :meth:`copy` is.
        """
        job = self._owned(job_id, subject)
        if job is None or job.state is not CutState.DONE:
            return None
        _refuse_if_not_to_be_given(job, role)
        card = card_of(self._results, job)
        if card is None:
            return None
        document = self._results.read_document(job.job_id)
        if document is None:
            return None
        document = _with_its_finished_cite(document, card, job)
        self._record_taken(AuditAction.CUT_DOWNLOADED, job, role)
        return document

    def fill_in_cite(self, job_id: str, typed: Mapping[str, str], *, subject: str, role: Role) -> bool:
        """Keep what `subject` typed for the gaps in the cite of their own finished card (`v1-e42-t27`), in
        place of what they typed before. `typed` is by
        :data:`~debate_core.application.cite_answers.ANSWER_FIELDS`' names.

        False for every other id, for a card with no gap, and for a cut that left their list or was erased
        as this ran. Raises :class:`CardKeptBack` for a card `role` may not take away, whose cite nobody is
        asked to finish; :class:`InvalidCutRequest` for a field of a part that is no gap; and
        :class:`~debate_core.application.cite_answers.AnswersRefused` when not every gap is answered.
        Nothing is kept then.
        """
        job = self._owned(job_id, subject)
        if job is None or job.state is not CutState.DONE or not job.cite_gaps:
            return False
        _refuse_if_kept_back(job, role)
        if not typed.keys() <= {name for part in job.cite_gaps for name in ANSWER_FIELDS[part]}:
            raise InvalidCutRequest(RELOAD_THE_PAGE)
        now = self._clock()
        given = answers_from(typed, job.cite_gaps, today=now.astimezone(UTC).date())
        kept = self._jobs.keep_cite_answers(
            job.job_id, account=subject, answers=CiteAnswers(given, now), asked_after=now - STUDENT_LIFETIME
        )
        if kept:
            logger.info("the cite of cut job %s was filled in by its owner", job.job_id)
        return kept

    def remove(self, job_id: str, *, subject: str) -> bool:
        """Take `subject`'s own job off their list for good; False for every other id.

        Nothing is erased: the record keeps when it was removed, and the coach can read it for the rest of
        its 90 days. What it spent stays counted. A job that has not ended raises :class:`CutStillRunning`.
        """
        job = self._owned(job_id, subject)
        if job is None:
            return False
        if not job.state.is_final:
            raise CutStillRunning
        self._jobs.take_off_the_list(job.job_id, at=self._clock())
        logger.info("cut job %s was removed from its owner's list", job.job_id)
        return True

    def _owned(self, job_id: str, subject: str) -> CutJob | None:
        """The job as it stands, when `subject` asked for it and it is still theirs to open."""
        if not is_job_id(job_id):
            return None
        written = self._jobs.read(job_id)
        if written is None or written.owner != subject:
            return None
        return standing_for_its_student(written, self._clock())

    def _reserved(self, job: CutJob) -> bool:
        """Write the job with its reservation; False when the same click has written it already."""
        made = self._jobs.create(job, caps=self._caps)
        if made.running_job is not None and self._is_over(made.running_job, job.created_at):
            made = self._jobs.create(job, caps=self._caps, instead_of=made.running_job)
        if made.refusal is not None:
            logger.info("a cut was refused: %s", made.refusal.value)
            raise self._refused(made.refusal, job.owner, job.owner_role, job.created_at)
        return not made.already_there

    def _refused(self, refusal: CutRefusal, subject: str, role: Role, now: datetime) -> CutRefused:
        """`refusal`, with how the account stands when it is of a limit the account may go past."""
        own = None
        if refusal in _OWN_LIMITS and self._caps.may_go_past(role):
            own = self._own_limits(subject, role, now, self._jobs.account_day(subject, job_day(now)))
        return CutRefused(refusal, now, role, own)

    def _own_limits(self, subject: str, role: Role, now: datetime, today: Tally) -> OwnLimits | None:
        """How the account stands against its own limits; None for one that may not go past them."""
        if not self._caps.may_go_past(role):
            return None
        reached = self._caps.day_limits_reached(today)
        if self._jobs.submissions_in_hour(subject, now) >= SUBMISSIONS_AN_HOUR:
            reached += (OwnLimit.REQUESTS_AN_HOUR,)
        return OwnLimits(reached, today, self._caps)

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
            cut_past_limit=job.past_limit,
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
                cut_past_limit=False,
            )
            self._end_unstarted(job, problem, cost=NO_COST if self._recorded(unstarted) else UNKNOWN_COST)
        except StoreError as problem:
            logger.warning("cut job %s may not have started: %s", job.job_id, type(problem).__name__)
        else:
            logger.info("cut job %s was queued", job.job_id)

    def _record_taken(self, action: AuditAction, job: CutJob, role: Role) -> None:
        """Record that `job`'s card is about to be given; :class:`AccessNotRecorded` if it is not written."""
        cost = job.cost or UNKNOWN_COST
        record = AuditRecord(
            time=self._clock(),
            action=action,
            actor_role=role,
            actor_subject=job.owner,
            cut_job=job.job_id,
            cut_input=job.input.value,
            cut_outcome=job.state.value,
            cut_cost_microusd=cost.microusd,
            cut_cost_unknown=not cost.known,
        )
        try:
            self._audit.record(record)
        except StoreError as problem:
            logger.warning("tub audit: a %s record was not written, so the card was not sent", action.value)
            raise AccessNotRecorded(action) from problem

    def _recorded(self, record: AuditRecord) -> bool:
        try:
            self._audit.record(record)
        except StoreError as problem:
            logger.error("cut job %s has no cut-finished record: %s", record.cut_job, type(problem).__name__)
            return False
        return True

    def _end_unstarted(self, job: CutJob, why: StoreError, *, cost: CutCost) -> Never:
        logger.warning("cut job %s was not started: %s", job.job_id, type(why).__name__)
        end = CutJobEnd(at=self._clock(), cost=cost, failure=CutFailure.COULD_NOT_START)
        try:
            self._jobs.fail_unstarted(job, end=end)
        except StoreError as problem:
            # The status route reports it as never started once it has waited too long.
            logger.warning("cut job %s was left queued: %s", job.job_id, type(problem).__name__)
        raise CutNotStarted from why


def _view_of(job: CutJob) -> CutJobView:
    return CutJobView(
        job_id=job.job_id,
        state=job.state,
        input=job.input,
        sentence=job.sentence,
        topic_id=job.topic_id,
        created_at=job.created_at,
        link=job.link,
        card_type=job.card_type,
        sent_to=job.sent_to,
        stage=job.stage,
        failure=job.failure,
        passage=job.passage,
        every_word_underlined=job.every_word_underlined,
        joins_distant_parts=job.joins_distant_parts,
        unanswered_gaps=job.unanswered_gaps,
    )


def _refuse_if_not_to_be_given(job: CutJob, role: Role) -> None:
    """The one gate a card passes to be copied or downloaded: the joined card's rule, then its cite's."""
    _refuse_if_kept_back(job, role)
    if job.unanswered_gaps:
        logger.info("the card of cut job %s was not given: its cite is not finished", job.job_id)
        raise CiteNotFinished


def _with_its_finished_cite(document: bytes, card: FinishedCard, job: CutJob) -> bytes:
    """The worker's file with the cite the page and the copy have; the file as it is when it has no gap."""
    if not job.cite_gaps:
        return document
    marks = [GAP_MARKS[part] for part in job.cite_gaps]
    try:
        return with_cite(document, CiteText(card.short_cite, card.cite), marks=marks)
    except CiteNotReplaced as problem:
        logger.error("the Word file of cut job %s could not be finished: %s", job.job_id, problem)
        raise StoreUnavailable("finish", "the card's Word file", "not the file of one card") from None


def _refuse_if_kept_back(job: CutJob, role: Role) -> None:
    why = kept_back(job.joins_distant_parts, role)
    if why is not None:
        logger.info("the card of cut job %s was not given: %s", job.job_id, why.value)
        raise CardKeptBack(why)


def _card_type(named: str | None, offered: Sequence[CardType]) -> CardType | None:
    if not named:
        if offered:
            raise InvalidCutRequest("Choose a card type.")
        return None
    for card_type in offered:
        if card_type.value == named:
            return card_type
    raise InvalidCutRequest(failure_message(CutFailure.CARD_TYPE_NOT_OFFERED))


def _checked_topic(topic_id: str) -> str:
    topic = topic_id.strip()
    if not topic or len(topic) > _MAX_TOPIC_CHARACTERS or not topic.isprintable():
        raise InvalidCutRequest("Choose a topic.")
    return topic

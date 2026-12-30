"""The cut job's record: what it holds, its four states, its deadlines and its two lifetimes (ADR-0021 (1)).

A job is written `QUEUED` by the tub, claimed `RUNNING` by the worker with a conditional write, and ends
`DONE` or `FAILED`, which are final. Nothing sweeps the table, so what a job *is* depends on when it is
read, and :func:`standing` is the one place that says so:

* past :data:`JOB_LIFETIME`, 90 days, it does not exist, whatever the table still holds;
* `QUEUED` for :data:`QUEUED_LIMIT`, or `RUNNING` for :data:`RUNNING_LIMIT`, it has failed: Lambda
  drops an event after ten minutes and stops a worker after fifteen. A claim refuses a job that old too,
  so a job once reported failed never starts afterwards.

**One record, two readers** (`v1-e42-t23`, the coach's decision of 2026-12-27). The coach may read a
student's job for all of its 90 days. The student who asked for it has it for :data:`STUDENT_LIFETIME`,
seven days, or until they take it off their list, which erases nothing: :func:`standing_for_its_student` says
so, and every page of theirs asks it.

**Costs.** :class:`CutCost` is whole millionths of a dollar, or unknown. An unknown cost is never 0: a
model call that was cut off, or that got no answer, may still be billed.

**Words.** The record holds a :class:`CutFailure` code; :func:`failure_message` gives the sentence a
student reads, chosen when the job is read. No message repeats what the student typed. What the passage
check found (:class:`~debate_core.retrieval.passage_check.PassageCounts`) is kept as kinds and counts:
the page's words are never in a record. Whether every word of the card is underlined (`v1-e42-t15`) is a yes
or a no, and so is whether the card joins two distant parts of the article (`v1-e42-t22`): never the distance.
How long the card is, is not kept: its page counts that when it is opened.

**A cite with a gap** (`v1-e42-t26`). A job whose card has one is DONE, and its record names the parts of the
cite nobody could confirm: their names, and never a value. A record from before that names none.

**What the person answered for each gap** (`v1-e42-t27`) is on the record too, with the time of the last
change, for as long as the record is kept. :attr:`CutJob.unanswered_gaps` is what still has none, and while
there is one nobody may copy or download the card.
"""

from __future__ import annotations

import hashlib
import math
import re
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta
from enum import StrEnum
from typing import Final
from urllib.parse import urlsplit

from debate_core.application.cite_answers import CiteAnswers
from debate_core.application.cut_jobs.model_company import ModelCompany
from debate_core.application.errors import DomainError
from debate_core.application.tub.identity import Role
from debate_core.domain.refused_link_hosts import is_refused_link_host
from debate_core.evidence.card_types import CardType
from debate_core.retrieval.passage_check import PassageCounts

__all__ = [
    "JOB_ID_PATTERN",
    "JOB_LIFETIME",
    "MAX_LINK_CHARACTERS",
    "MAX_SENTENCE_CHARACTERS",
    "MIN_SENTENCE_CHARACTERS",
    "NO_COST",
    "QUEUED_LIMIT",
    "RELOAD_THE_PAGE",
    "RUNNING_LIMIT",
    "STUDENT_LIFETIME",
    "UNKNOWN_COST",
    "CutCost",
    "CutFailure",
    "CutInput",
    "CutJob",
    "CutJobEnd",
    "CutStage",
    "CutState",
    "InvalidCutRequest",
    "KeptBack",
    "checked_link",
    "checked_sentence",
    "failure_message",
    "is_job_id",
    "job_id_for",
    "kept_back",
    "standing",
    "standing_for_its_student",
]

JOB_LIFETIME: Final = timedelta(days=90)
"""How long a job and its result are kept, from the moment it is created (ADR-0021 (5)). The result bucket's
own rule is as long (`infrastructure/modules/tub_cut`)."""

STUDENT_LIFETIME: Final = timedelta(days=7)
"""How long the pages of the student who asked for a job answer for it. The coach's do for all of
:data:`JOB_LIFETIME` (`v1-e42-t23`)."""

QUEUED_LIMIT: Final = timedelta(minutes=11)
"""How long a job may wait to be claimed: Lambda's ten-minute event age, and a minute over."""

RUNNING_LIMIT: Final = timedelta(minutes=16)
"""How long a claimed job may run: the function's fifteen-minute timeout, and a minute over."""

MIN_SENTENCE_CHARACTERS: Final = 15
MAX_SENTENCE_CHARACTERS: Final = 300
MAX_LINK_CHARACTERS: Final = 2_048
"""How much a student may give of either (ADR-0021 (4))."""

RELOAD_THE_PAGE: Final = "Reload the page and try again."
"""What a form with no usable token is answered: the page makes a new one each time it is opened."""

_LINK_PORTS: Final = frozenset({80, 443})
"""The ports the worker's fetcher follows under `http.strict_links`, for either scheme."""

JOB_ID_PATTERN: Final = "^[0-9a-f]{32}$"
_JOB_ID: Final = re.compile(r"[0-9a-f]{32}")
_SUBMISSION_TOKEN: Final = re.compile(r"[A-Za-z0-9_-]{16,64}")


class CutState(StrEnum):
    QUEUED = "QUEUED"
    RUNNING = "RUNNING"
    DONE = "DONE"
    FAILED = "FAILED"

    @property
    def is_final(self) -> bool:
        return self in {CutState.DONE, CutState.FAILED}


class CutStage(StrEnum):
    """What a running job is doing, as the page shows it (ADR-0021 (1) 6)."""

    READING_SENTENCE = "reading-sentence"
    SEARCHING = "searching"
    READING_ARTICLE = "reading-article"
    CUTTING = "cutting"
    CHECKING = "checking"


class CutInput(StrEnum):
    """What the student gave: a sentence to search for, or a link to cut for a sentence."""

    SENTENCE = "sentence"
    LINK = "link"


class CutFailure(StrEnum):
    """Why a job ended with no card. Values are stable: records and the audit log hold them."""

    COULD_NOT_START = "COULD_NOT_START"
    CUTTING_OFF = "CUTTING_OFF"
    NEVER_STARTED = "NEVER_STARTED"
    WORKER_STOPPED = "WORKER_STOPPED"
    INTERNAL_ERROR = "INTERNAL_ERROR"
    UNKNOWN_TOPIC = "UNKNOWN_TOPIC"
    CARD_TYPE_NOT_OFFERED = "CARD_TYPE_NOT_OFFERED"
    SEARCH_UNAVAILABLE = "SEARCH_UNAVAILABLE"
    NO_ARTICLE_FOUND = "NO_ARTICLE_FOUND"
    LINK_NOT_ALLOWED = "LINK_NOT_ALLOWED"
    ARTICLE_NOT_READABLE = "ARTICLE_NOT_READABLE"
    ARTICLE_IN_PDF = "ARTICLE_IN_PDF"
    """The page at the student's link shows its article as a PDF and holds none of it (`v1-e09-t70`)."""
    MODEL_UNAVAILABLE = "MODEL_UNAVAILABLE"
    MODEL_DECLINED = "MODEL_DECLINED"
    """The AI's own safety checks refused the request, which is never sent again (`v1-e42-t14`)."""
    MODEL_LIMIT_REACHED = "MODEL_LIMIT_REACHED"
    """The provider will run nothing more this month: its spend limit, or its billing (`v1-e42-t14`)."""
    MODEL_NOT_SET_UP = "MODEL_NOT_SET_UP"
    """The key a route needs is missing, is still the placeholder, or was refused (`v1-e42-t14`)."""
    ARTICLE_DOES_NOT_SUPPORT = "ARTICLE_DOES_NOT_SUPPORT"
    """Every article read was cut to an answer that does not support the sentence (`v1-e09-t70`)."""
    NO_VERIFIED_CARD = "NO_VERIFIED_CARD"
    CITE_NOT_CONFIRMED = "CITE_NOT_CONFIRMED"
    """A passage matched its article, and its cite alone kept it from being a card (`v1-e42-t19`): since
    `v1-e42-t26` a link that could not be confirmed, and before it any required part."""
    LIMIT_REACHED = "LIMIT_REACHED"
    TOOK_TOO_LONG = "TOOK_TOO_LONG"
    RESULT_MISSING = "RESULT_MISSING"


_MESSAGES: Final = {
    CutFailure.COULD_NOT_START: "The cut could not be started. Try again in a minute.",
    CutFailure.CUTTING_OFF: "Your coach has turned off card cutting for now.",
    CutFailure.NEVER_STARTED: "The cut waited too long to start. Try again.",
    CutFailure.WORKER_STOPPED: "The cut stopped before it finished. Try again.",
    CutFailure.INTERNAL_ERROR: (
        "Something went wrong on our side. Try again, and tell your coach if it repeats."
    ),
    CutFailure.UNKNOWN_TOPIC: "That topic is not one we can search. Pick another.",
    CutFailure.CARD_TYPE_NOT_OFFERED: (
        "That type of card can't be cut here yet. Reload the page and try again."
    ),
    CutFailure.SEARCH_UNAVAILABLE: "The article search did not answer. Try again in a few minutes.",
    CutFailure.NO_ARTICLE_FOUND: "No article was found for that sentence. Try saying it another way.",
    CutFailure.LINK_NOT_ALLOWED: "That link cannot be used here. Give the address of a public article.",
    CutFailure.ARTICLE_NOT_READABLE: (
        "The article could not be read. It may be behind a paywall, or its site may refuse us. Try another."
    ),
    CutFailure.ARTICLE_IN_PDF: (
        "The article on this page is inside a PDF. Try the PDF's own link, or pick another article."
    ),
    CutFailure.MODEL_UNAVAILABLE: "The model that cuts cards did not answer. Try again in a few minutes.",
    CutFailure.MODEL_DECLINED: (
        "The AI declined this request. Try another article or sentence, or ask your coach."
    ),
    CutFailure.MODEL_LIMIT_REACHED: "Card cutting has used up this month's money. Tell your coach.",
    CutFailure.MODEL_NOT_SET_UP: "Card cutting is not set up right now. Tell your coach.",
    CutFailure.ARTICLE_DOES_NOT_SUPPORT: (
        "This article does not support your sentence. Reword the sentence, or try another article."
    ),
    CutFailure.NO_VERIFIED_CARD: "No passage held up when it was checked against its article. Try another.",
    CutFailure.CITE_NOT_CONFIRMED: (
        "A passage was found, and it matches its article. But part of the cite, such as who wrote the "
        "article or when it was published, could not be confirmed, so no card is shown. Try another article. "
        "If you gave a link, you can also show it to your coach."
    ),
    CutFailure.LIMIT_REACHED: (
        "This cut reached its spending limit before a card was finished. That usually means the article is "
        "very long. Try a shorter article. If you gave a link, you can also show it to your coach."
    ),
    CutFailure.TOOK_TOO_LONG: "The cut took too long, so it was stopped. Try again.",
    CutFailure.RESULT_MISSING: "The card is no longer available. Cut it again.",
}


def failure_message(failure: CutFailure) -> str:
    """What a student is told: a fixed sentence for the code."""
    return _MESSAGES[failure]


class InvalidCutRequest(DomainError):
    """A request no job is made from. `reason` is what the student is told, never what was typed."""

    def __init__(self, reason: str) -> None:
        self.reason = reason
        super().__init__(f"not a cut request: {reason}")


@dataclass(frozen=True, slots=True)
class CutCost:
    """What a job's model calls cost, in millionths of a dollar, or None when that is unknown."""

    microusd: int | None

    def __post_init__(self) -> None:
        if self.microusd is not None and self.microusd < 0:
            raise ValueError("a cost is never negative")

    @classmethod
    def of_usd(cls, usd: float | None) -> CutCost:
        """`usd` rounded up to a whole millionth, so a cost is never recorded as less than it was."""
        return cls(None if usd is None else math.ceil(round(usd * 1_000_000, 3)))

    @property
    def known(self) -> bool:
        return self.microusd is not None


NO_COST: Final = CutCost(0)
UNKNOWN_COST: Final = CutCost(None)


class KeptBack(StrEnum):
    """Why the owner of a finished card may read it on its page and not copy or download it (`v1-e42-t22`)."""

    JOINS_DISTANT_PARTS = "joins-distant-parts"
    NOT_KNOWN = "not-known"
    """The job's record does not say whether the card joins two distant parts."""


def kept_back(joins_distant_parts: bool | None, role: Role) -> KeptBack | None:
    """Why `role` may not copy or download a finished card of their own; None when they may (`v1-e42-t22`).

    The one place that says so: the page, the two routes and the day's count all ask it. The coach may always.
    For anyone else, a record with no answer is never taken for a no.
    """
    if role is Role.COACH or joins_distant_parts is False:
        return None
    return KeptBack.NOT_KNOWN if joins_distant_parts is None else KeptBack.JOINS_DISTANT_PARTS


@dataclass(frozen=True, slots=True)
class CutJobEnd:
    """How a job ended: DONE, or FAILED with its code; when; and what it cost."""

    at: datetime
    cost: CutCost
    failure: CutFailure | None = None
    passage: PassageCounts | None = None
    """What the card's passage goes past on its page (v1-e09-t44); None when no card was checked."""
    every_word_underlined: bool | None = None
    """Whether every word of the finished card is underlined (`v1-e42-t15`). None when there is no card."""
    joins_distant_parts: bool | None = None
    """Whether the finished card joins two distant parts of its article (`v1-e42-t22`). None when there is no
    card, or nobody measured."""
    cite_gaps: tuple[str, ...] = ()
    """The parts of the card's cite nobody could confirm, by field name and in cite order (`v1-e42-t26`)."""
    stopped_by: CutFailure | None = None
    """What stopped the job once it had a card with a gap (`v1-e42-t26`), for the day's count of declined
    cuts. No record holds it: the job is DONE, or could not keep that card."""
    anthropic_cost: CutCost | None = None
    """The part of `cost` that Anthropic bills, which is on no AWS bill (`v1-e42-t14`). None from an end that
    no worker wrote, whose whole cost is the company's the job was to go to."""

    @property
    def state(self) -> CutState:
        return CutState.DONE if self.failure is None else CutState.FAILED

    def gives_a_card_to(self, role: Role) -> bool:
        """Whether the job ended with a card that an owner of `role` can save (`v1-e42-t29`): what the site's
        count of cards counts. A gap in its cite changes nothing, because its owner can fill it in."""
        return self.state is CutState.DONE and kept_back(self.joins_distant_parts, role) is None


@dataclass(frozen=True, slots=True)
class CutJob:
    """One job. Its `repr` leaves out what the student typed and who they are, so no log line can hold either
    by accident."""

    job_id: str
    owner: str
    """The owner's Cognito subject: an opaque identifier."""
    owner_role: Role
    sentence: str = field(repr=False)
    topic_id: str
    created_at: datetime
    link: str | None = field(default=None, repr=False)
    card_type: CardType | None = None
    state: CutState = CutState.QUEUED
    stage: CutStage | None = None
    claim_id: str | None = None
    started_at: datetime | None = None
    finished_at: datetime | None = None
    failure: CutFailure | None = None
    cost: CutCost | None = None
    """Set when the job ends, unknown or not; None until then."""
    passage: PassageCounts | None = None
    """Kinds and counts of page text the card lacks between its first and last words. None on a job that
    made no card, and on one recorded before the check existed: neither says the card is whole."""
    every_word_underlined: bool | None = None
    """Whether every word of its card is underlined, judged on the finished card and never taken from what the
    model was asked (`v1-e42-t15`). None on a job that made no card, and on one recorded before this was kept:
    it does not say that a word was left bare."""
    joins_distant_parts: bool | None = None
    """Whether its card joins two distant parts of the article (`v1-e42-t22`). None on a job that made no
    card, and on one recorded before this was kept, which :func:`kept_back` never takes for a no."""
    cite_gaps: tuple[str, ...] = ()
    """The parts of its card's cite nobody could confirm, which the cite has a mark for (`v1-e42-t26`). Empty
    on a job whose card is VERIFIED, on one that made no card, and on one recorded before gaps were."""
    sent_to: ModelCompany | None = None
    """Which company its sentence and article go to, by the route the tub knew when it was asked for. None on
    a job from before `v1-e42-t04`, when a cut could only go to Amazon."""
    username: str | None = field(default=None, repr=False)
    """Who asked, as the coach knows them (`v1-e42-t23`), for the coach's own pages and nothing else. None on
    a job from before it was kept."""
    removed_at: datetime | None = None
    """When its student took it off their list; None while they have not. The record and its files stay."""
    cite_answers: CiteAnswers | None = field(default=None, repr=False)
    """What its owner answered for :attr:`cite_gaps`, all in one save (`v1-e42-t27`). None until they have,
    and on a record from before that."""
    past_limit: bool = False
    """Whether the coach chose this cut past their own daily or hourly limit (`v1-e42-t18`). No on a record
    from before that. The store leaves the account's own conditions out of the reservation of such a job
    alone, so none goes past them without its record saying so."""

    @property
    def expires_at(self) -> datetime:
        return self.created_at + JOB_LIFETIME

    @property
    def unanswered_gaps(self) -> tuple[str, ...]:
        """The gaps in its card's cite that nobody has answered. The card is given to nobody while there is
        one."""
        answered = self.cite_answers.parts if self.cite_answers else ()
        return tuple(name for name in self.cite_gaps if name not in answered)

    @property
    def input(self) -> CutInput:
        return CutInput.SENTENCE if self.link is None else CutInput.LINK

    def claimed(self, claim_id: str, now: datetime) -> CutJob:
        return replace(self, state=CutState.RUNNING, claim_id=claim_id, started_at=now)

    def ended(self, end: CutJobEnd) -> CutJob:
        return replace(
            self,
            state=end.state,
            finished_at=end.at,
            failure=end.failure,
            cost=end.cost,
            passage=end.passage,
            every_word_underlined=end.every_word_underlined,
            joins_distant_parts=end.joins_distant_parts,
            cite_gaps=end.cite_gaps,
        )

    def may_be_claimed(self, now: datetime) -> bool:
        """Whether a worker may start this job: queued, and neither expired nor waited out."""
        return self.state is CutState.QUEUED and now - self.created_at < QUEUED_LIMIT


def standing(job: CutJob, now: datetime) -> CutJob | None:
    """`job` as it stands at `now`: None once its 90 days are over, and failed once it has waited or run too
    long. For its own student, ask :func:`standing_for_its_student`."""
    if now >= job.expires_at:
        return None
    if job.state is CutState.QUEUED and now - job.created_at >= QUEUED_LIMIT:
        return replace(job, state=CutState.FAILED, failure=CutFailure.NEVER_STARTED)
    if job.state is CutState.RUNNING and now - (job.started_at or job.created_at) >= RUNNING_LIMIT:
        return replace(job, state=CutState.FAILED, failure=CutFailure.WORKER_STOPPED)
    return job


def standing_for_its_student(job: CutJob, now: datetime) -> CutJob | None:
    """`job` as its own student may have it at `now`: None once they removed it, and once it is a week old."""
    if job.removed_at is not None or now >= job.created_at + STUDENT_LIFETIME:
        return None
    return standing(job, now)


def is_job_id(text: str) -> bool:
    """Whether `text` has a job id's shape, checked before a path's words reach the table."""
    return _JOB_ID.fullmatch(text) is not None


def job_id_for(owner: str, submission_token: str) -> str:
    """The job id of one owner's one submission: the same click sent twice names the same job."""
    if _SUBMISSION_TOKEN.fullmatch(submission_token) is None:
        raise InvalidCutRequest(RELOAD_THE_PAGE)
    return hashlib.sha256(f"{owner}\n{submission_token}".encode()).hexdigest()[:32]


def checked_sentence(sentence: str) -> str:
    """The sentence as a job keeps it: one line, single spaces, 15 to 300 characters."""
    lines = sentence.strip().splitlines()
    kept = " ".join(sentence.split())
    if (
        len(lines) != 1
        or not MIN_SENTENCE_CHARACTERS <= len(kept) <= MAX_SENTENCE_CHARACTERS
        or not kept.isprintable()
    ):
        raise InvalidCutRequest(
            f"Write one sentence, on one line, of {MIN_SENTENCE_CHARACTERS} to "
            f"{MAX_SENTENCE_CHARACTERS} characters."
        )
    return kept


def checked_link(link: str | None) -> str | None:
    """The link as a job keeps it, or None for an empty one (ADR-0021 (4)).

    What can be told from the link alone is refused here, before a job exists. Where its name leads is
    the fetcher's to judge, at every redirect.
    """
    kept = (link or "").strip()
    if not kept:
        return None
    try:
        parts = urlsplit(kept)
        allowed = (
            len(kept) <= MAX_LINK_CHARACTERS
            and kept.isprintable()
            and " " not in kept
            and parts.scheme in {"http", "https"}
            and bool(parts.hostname)
            and parts.username is None
            and parts.password is None
            and (parts.port is None or parts.port in _LINK_PORTS)
        )
    except ValueError:
        allowed = False
    if not allowed:
        raise InvalidCutRequest("That link can't be used here. Give the address of a public article.")
    if is_refused_link_host(urlsplit(kept).hostname or ""):
        raise InvalidCutRequest("Cards can't be cut from that site. Give a link to a public article.")
    return kept

"""Runs one cut job in the worker: claim it, run `find`'s and `cut`'s services, keep the card (`v1-e42-t02`).

**Claim first.** :meth:`CutJobRunner.run` moves the job from QUEUED to RUNNING before it opens the
pipeline, so a second delivery of the same event reads no key, searches nothing and calls no model.

**The switch.** The coach's switch is read once the job is claimed and before each article
(`v1-e42-t03`). Off, the job ends `CUTTING_OFF`, and one that had not begun costs nothing.

**The key.** A job whose route needs a key nobody stored ends `MODEL_NOT_SET_UP` before anything is searched
or spent (`v1-e42-t14`).

**One pipeline.** :class:`CutPipeline` is the CLI's own services, built by the worker's composition root:
the claim reader, the federated search, the article fetch, the card service and the exporter. This module
puts them in `find`'s order and asks `BatchCutService` for one card. A link is its one candidate, with no
reading and no search. :mod:`~debate_core.application.cut_jobs.limits` adds the deadlines and counts.

**Every ending is written down.** The files go to the bucket first and then the record says DONE, so a
job that says so has its card. That write settles the job's reservation too. A failure is a code, and
anything unexpected is `INTERNAL_ERROR`. Its log line names the exception's type and where it was raised,
never its message, which can quote the article or the sentence. The `cut-finished` audit record follows,
with the cost or the fact that it is unknown; one that cannot be written changes nothing already settled.

**An article with no text to cut** has one log line (`v1-e42-t05`): the job's id, the access status and the
HTTP status. It names no host, link or title and gives no reason in words. An article that was cut has none.

**A gap in the cite** (`v1-e42-t26`, the coach's decision of 2026-12-28). A verified card always wins. When
none verified, the job gives the first card that failed for its cite and nothing else, by its reason codes,
and whose cite lacks only an author, a title, a publication or a date. What nobody could confirm is taken
out of the card before either file is written, and the cite has a mark in its place. The record names the
parts, and the card stays UNVERIFIED. The job is DONE, also when a limit, the clock or the switch stopped it
after that card was made. The log then has the stop's code, and the day's count of declined cuts a decline.

**Only the cite** (`v1-e42-t19`). A card that failed for its cite alone, with a link that could not be
confirmed, is neither kept nor shown, and the job says that its cite was not confirmed.

**The Word file's cite is Copy card's** (`v1-e42-t11`). The file is written without the "[... unverified]"
marks a command line's file has. The card kept beside it still says which fields are not confirmed, and its
page names them.

**What the card goes past.** A job that made a card also keeps what the passage check found on its page
(`v1-e09-t44`), as kinds and counts and never the page's words. A job that failed keeps nothing.

**Every word underlined** (`v1-e42-t15`). It keeps too whether every word of the card is underlined, judged
on the finished card. Whether the model was asked to choose again (`v1-e09-t58`) does not matter.

**The search's calls** (`v1-e43-t12`). The log has one line for each search, with how many calls each source
answered, refused or never got, and nothing of the sentence, a query or an address.

**The line of counts** (`v1-e43-t02`). As a job ends, the log has one line of what became of its articles,
with the seconds and the dollars of each part (:mod:`~debate_core.application.find_stages`). Nothing of it is
in the record or in the card's files, so no tub reads it.

**Two distant parts** (`v1-e42-t22`). It keeps whether the card joins two distant parts of the article, as the
card service measured it. The card and its Word file are made and kept all the same: who may take them away is
:func:`~debate_core.application.cut_jobs.record.kept_back`'s to say.
"""

from __future__ import annotations

import asyncio
import logging
import traceback
import uuid
from collections.abc import Callable, Sequence
from contextlib import AbstractAsyncContextManager
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import PurePath
from typing import Final, Protocol, cast

from debate_core.application.article_service import InvalidSourceUrl
from debate_core.application.batch_cut_service import (
    BatchCandidate,
    BatchCutRequest,
    BatchCutService,
    BatchEntryStatus,
    BatchNeed,
    BatchReport,
    BatchStopReason,
    CommandSpend,
    Cutting,
    Retrieving,
    batch_candidates,
)
from debate_core.application.card_types import CardFailureReason, CutResult, EvidenceDoesNotSupportNeed
from debate_core.application.cite_gaps import gaps_of, without_gaps
from debate_core.application.claim_reading import ClaimReading
from debate_core.application.cut_jobs.limits import (
    JobFetches,
    MoneyForACard,
    WatchedArticles,
    WatchedCitePages,
    WatchedModel,
)
from debate_core.application.cut_jobs.record import (
    NO_COST,
    UNKNOWN_COST,
    CutCost,
    CutFailure,
    CutJob,
    CutJobEnd,
    CutStage,
)
from debate_core.application.errors import DomainError, StoreError, error_code_of, error_code_of_class
from debate_core.application.export_service import ExportService
from debate_core.application.federated_search import SearchTopics
from debate_core.application.federated_search_types import SearchOutcome, SearchRequest
from debate_core.application.find_meter import FindMeter, MeasuredModel, Work, measuring, working_on
from debate_core.application.find_stages import (
    NOT_RECORDED,
    NOT_STARTED,
    NOTHING_FOUND,
    SEARCH_FAILED,
    UNEXPECTED_ERROR,
    ArticleCounts,
    count_articles,
    find_line,
)
from debate_core.application.ports.cite_pages import CitePages
from debate_core.application.ports.cut_jobs import CutJobStore, CutResultStore
from debate_core.application.ports.model_router import ModelRouter
from debate_core.application.ports.tub import AuditSink
from debate_core.application.query_expansion import UnknownExpansionChoice
from debate_core.application.skipped_queries import calls_by_kind
from debate_core.application.tub.audit import AuditAction, AuditRecord
from debate_core.domain import AccessStatus, SearchStatus, Ulid
from debate_core.evidence.card_types import CardType
from debate_core.evidence.format_profile import ResolvedFormatProfile
from debate_core.evidence.underline_share import card_underlines_every_word
from debate_core.retrieval.passage_check import PassageCounts

__all__ = [
    "WEB_CUT_OWNER_ID",
    "CutJobRunner",
    "CutPipeline",
    "ModelNotSetUp",
    "OpenCutPipeline",
    "Reading",
    "Searching",
    "describe_failure",
]

logger = logging.getLogger(__name__)

WEB_CUT_OWNER_ID: Final[Ulid] = "01KD2WEBCVTS00000000000000"
"""The owner every web cut's card carries. One fixed id, so a card never says which student asked for it."""


class ModelNotSetUp(DomainError):
    """A route of this job needs a key that is missing, is the placeholder, or could not be read
    (`v1-e42-t14`). Raised as the pipeline opens, before anything is searched or spent."""

    def __init__(self) -> None:
        super().__init__("the key a model route needs is not set up")


class Reading(Protocol):
    """Reads a sentence into search queries: `ClaimReader`."""

    async def read(self, sentence: str, *, topic_id: str) -> ClaimReading: ...


class Searching(Protocol):
    """Searches for articles: `FederatedSearchService`."""

    async def search(self, request: SearchRequest) -> SearchOutcome: ...


@dataclass(frozen=True, slots=True)
class CutPipeline:
    """The CLI's `find` and `cut` services, open for one job."""

    topics: SearchTopics
    reading: Reading
    searching: Searching
    fetching: Retrieving
    cutting: Cutting
    export: ExportService
    profile: ResolvedFormatProfile
    spend: CommandSpend
    """What the job's model calls have cost, as the budget guard counts them against its limit."""
    anthropic_usd: Callable[[], float | None] | None = None
    """What part of `spend` Anthropic bills, or None when every route is Bedrock's (`v1-e42-t14`)."""
    short_text_characters: int = field(kw_only=True)
    """A page whose saved text is shorter is not a whole article, as `find` counts it (`v1-e43-t02`)."""
    money: MoneyForACard | None = None
    """What says whether the job may go on past an article its limit refused (`v1-e42-t34`). None when a
    card's calls can't be priced: the first refused call then ends the job."""
    card_types: frozenset[CardType] = frozenset()
    """The types a cut may be made for: none unless a typed version is promoted (v1-e09-t34)."""


class OpenCutPipeline(Protocol):
    """Builds the pipeline for one claimed job, and closes it. Every model router goes through `watch`, and
    whatever reads pages for a cite through `watch_pages`."""

    def __call__(
        self,
        *,
        watch: Callable[[ModelRouter], ModelRouter],
        watch_pages: Callable[[CitePages], CitePages],
    ) -> AbstractAsyncContextManager[CutPipeline]: ...


@dataclass(frozen=True, slots=True)
class _Files:
    manifest: bytes
    document: bytes
    passage: PassageCounts | None
    every_word_underlined: bool
    joins_distant_parts: bool | None
    cite_gaps: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class _Ports:
    """What a run works with, shared by the runner and the job it is running."""

    jobs: CutJobStore
    results: CutResultStore
    audit: AuditSink
    clock: Callable[[], datetime]
    open_pipeline: OpenCutPipeline


class CutJobRunner:
    """Runs cut jobs, one at a time."""

    def __init__(
        self,
        *,
        jobs: CutJobStore,
        results: CutResultStore,
        audit: AuditSink,
        clock: Callable[[], datetime],
        open_pipeline: OpenCutPipeline,
        new_claim_id: Callable[[], str] = lambda: uuid.uuid4().hex,
        version: str = "unknown",
    ) -> None:
        """`version` is the worker's own, for the line of counts."""
        self._ports = _Ports(jobs, results, audit, clock, open_pipeline)
        self._version = version
        self._new_claim_id = new_claim_id

    async def run(self, job_id: str) -> CutJob | None:
        """Run the job `job_id` names to its end, and return it ended; None when it was not this run's.

        Raises a :class:`StoreError` only when the claim itself could not be tried, before any spending.
        """
        claim_id = self._new_claim_id()
        job = await asyncio.to_thread(
            self._ports.jobs.claim, job_id, claim_id=claim_id, now=self._ports.clock()
        )
        if job is None:
            logger.info("cut job %s was not claimed: it is unknown, already claimed, or too old", job_id)
            return None
        logger.info("cut job %s started", job_id)
        attempt = _Attempt(self._ports, job, claim_id)
        with measuring(attempt.meter):
            end = await attempt.ended()
        attempt.log_stages(end, version=self._version)
        return await self._finish(job, claim_id, end)

    async def _finish(self, job: CutJob, claim_id: str, end: CutJobEnd) -> CutJob | None:
        outcome = "DONE" if end.failure is None else end.failure.value
        try:
            held = await asyncio.to_thread(self._ports.jobs.finish, job, claim_id=claim_id, end=end)
        except StoreError as problem:
            logger.error("cut job %s ended %s unrecorded: %s", job.job_id, outcome, error_code_of(problem))
            held = True
        if not held:
            logger.error("cut job %s ended %s after losing its claim", job.job_id, outcome)
            return None
        logger.info("cut job %s ended %s", job.job_id, outcome)
        record = AuditRecord(
            time=end.at,
            action=AuditAction.CUT_FINISHED,
            actor_role=job.owner_role,
            actor_subject=job.owner,
            cut_job=job.job_id,
            cut_input=job.input.value,
            cut_outcome=outcome,
            cut_cost_microusd=end.cost.microusd,
            cut_cost_unknown=not end.cost.known,
        )
        try:
            await asyncio.to_thread(self._ports.audit.record, record)
        except StoreError as problem:
            logger.error("cut job %s has no cut-finished record: %s", job.job_id, error_code_of(problem))
        return job.ended(end)


class _Attempt:
    """One claimed job being run: its watched services, and how it ended."""

    def __init__(self, ports: _Ports, job: CutJob, claim_id: str) -> None:
        self._ports = ports
        self._job = job
        self._claim_id = claim_id
        self._models: list[WatchedModel] = []
        self._fetches = JobFetches()
        self._cost = NO_COST
        """What the pipeline has cost: nothing, until it has been opened."""
        self._anthropic_cost = NO_COST
        """The part of it Anthropic bills."""
        self._stopped_after_a_card: CutFailure | None = None
        """What stopped the job once it had a card with a gap. It counts even when that card can't be kept."""
        self.meter = FindMeter(lambda: (ports.clock() - self._started_at).total_seconds())
        self._topic: str | None = None
        """The job's topic, once it is known to be one."""
        self._spent: float | None = 0.0
        self._walk: BatchReport | None = None
        self._articles: ArticleCounts | None = None

    async def ended(self) -> CutJobEnd:
        failure: CutFailure | None
        files: _Files | None = None
        if not await self._cutting_is_on():
            return self._end(CutFailure.CUTTING_OFF)
        try:
            async with self._ports.open_pipeline(
                watch=self._watched, watch_pages=self._watched_pages
            ) as pipeline:
                self._cost = self._anthropic_cost = UNKNOWN_COST
                try:
                    outcome = await self._cut(pipeline)
                finally:
                    self._cost, self._anthropic_cost = self._costs_of(pipeline)
                    self._spent = self._spend_of(pipeline)
                if isinstance(outcome, _Files):
                    with working_on(Work.WRITING):
                        await asyncio.to_thread(
                            self._ports.results.write,
                            self._job.job_id,
                            manifest=outcome.manifest,
                            document=outcome.document,
                        )
                    failure, files = None, outcome
                else:
                    failure = outcome
        except ModelNotSetUp:
            logger.error("cut job %s: the key a model route needs is not set up", self._job.job_id)
            failure = CutFailure.MODEL_NOT_SET_UP
        except Exception as problem:
            logger.error("cut job %s failed: %s", self._job.job_id, describe_failure(problem))
            failure = CutFailure.INTERNAL_ERROR
        return self._end(failure, files)

    def _end(self, failure: CutFailure | None, files: _Files | None = None) -> CutJobEnd:
        return CutJobEnd(
            at=self._ports.clock(),
            cost=self._cost,
            failure=failure,
            passage=files.passage if files else None,
            every_word_underlined=files.every_word_underlined if files else None,
            joins_distant_parts=files.joins_distant_parts if files else None,
            cite_gaps=files.cite_gaps if files else (),
            stopped_by=self._stopped_after_a_card,
            anthropic_cost=self._anthropic_cost,
        )

    # The pipeline, in find's order -------------------------------------------------------------

    async def _cut(self, pipeline: CutPipeline) -> _Files | CutFailure:
        job = self._job
        try:
            pipeline.topics.check(job.topic_id)
        except UnknownExpansionChoice:
            return CutFailure.UNKNOWN_TOPIC
        self._topic = job.topic_id
        if job.card_type is not None and job.card_type not in pipeline.card_types:
            return CutFailure.CARD_TYPE_NOT_OFFERED
        if job.link is not None:
            candidates: Sequence[BatchCandidate] = (BatchCandidate(rank=1, url=job.link, title="the link"),)
        else:
            await self._report(CutStage.READING_SENTENCE)
            with working_on(Work.READING):
                reading = await pipeline.reading.read(job.sentence, topic_id=job.topic_id)
            await self._report(CutStage.SEARCHING)
            with working_on(Work.SEARCHING):
                found = await pipeline.searching.search(
                    SearchRequest(query=reading.sentence, queries=reading.queries, topic_id=job.topic_id)
                )
            logger.info(
                "cut job %s: the search's calls: %s", job.job_id, calls_by_kind(found.provider_statuses)
            )
            candidates = batch_candidates(found) if found.status is not SearchStatus.FAILED else ()
            if not candidates:
                complete = found.status is SearchStatus.COMPLETE
                return CutFailure.NO_ARTICLE_FOUND if complete else CutFailure.SEARCH_UNAVAILABLE
        money = pipeline.money if job.link is None else None
        articles = WatchedArticles(
            fetching=pipeline.fetching,
            cutting=pipeline.cutting,
            fetches=self._fetches,
            started_at=self._started_at,
            clock=self._ports.clock,
            report=self._report,
            gave_no_text=self._gave_no_text,
            cutting_is_on=self._cutting_is_on,
            model_ended_it=lambda: self._ended_by() is not None,
            enough_is_left=lambda: money is None or money.is_left(pipeline.spend.usd()),
        )
        report = await BatchCutService(fetching=articles, cutting=articles).cut(
            BatchCutRequest(
                candidates=candidates,
                wanted=1,
                need=BatchNeed(
                    argument=None, need=job.sentence, heading=job.sentence, card_type=job.card_type
                ),
                owner_id=WEB_CUT_OWNER_ID,
                concurrency=1,
                format_profile=pipeline.profile.name,
                passes_over_too_dear=money is not None,
            )
        )
        self._walk = report
        self._articles = count_articles(
            report.entries, found=len(candidates), short_text_characters=pipeline.short_text_characters
        )
        if report.verified:
            return await self._files(pipeline, report.verified[0])
        stopped_by = self._stopped_by(report, articles)
        unfinished = next((result for result in report.unverified if _cite_gaps_of(result)), None)
        if unfinished is None:
            return stopped_by or self._why_no_card(report, articles)
        if stopped_by is not None:
            self._stopped_after_a_card = stopped_by
            logger.info(
                "cut job %s was stopped, %s, after a card with a gap in its cite",
                job.job_id,
                stopped_by.value,
            )
        return await self._files(pipeline, unfinished)

    async def _files(self, pipeline: CutPipeline, result: CutResult) -> _Files:
        """What is kept of the card the job gives. A gap's value is in none of it."""
        with working_on(Work.WRITING):
            return await self._written(pipeline, result)

    async def _written(self, pipeline: CutPipeline, result: CutResult) -> _Files:
        gaps = _cite_gaps_of(result)
        card = result.card.evolve(citation=without_gaps(result.card.citation, gaps)) if gaps else result.card
        return _Files(
            manifest=await pipeline.export.export_json([card]),
            document=await pipeline.export.export_docx(
                [card],
                profile=pipeline.profile,
                failures={card.card_id: result.reasons},
                marks_cite=False,
                cite_gaps=gaps,
            ),
            passage=result.passage.counted() if result.passage is not None else None,
            every_word_underlined=card_underlines_every_word(card),
            joins_distant_parts=result.joins_distant_parts,
            cite_gaps=gaps,
        )

    def _stopped_by(self, report: BatchReport, articles: WatchedArticles) -> CutFailure | None:
        """What ended the job before its articles did, if anything."""
        if articles.turned_off:
            return CutFailure.CUTTING_OFF
        ended_by = self._ended_by()
        if ended_by is not None:
            return ended_by
        if report.stop_reason is BatchStopReason.BUDGET_EXCEEDED or articles.too_little_left:
            return CutFailure.LIMIT_REACHED
        if articles.out_of_time or any(model.out_of_time for model in self._models):
            return CutFailure.TOOK_TOO_LONG
        return None

    def _why_no_card(self, report: BatchReport, articles: WatchedArticles) -> CutFailure:
        """Why a job that nothing stopped has no card.

        One article passed over for its size answers for the whole job, whatever the others came to
        (`v1-e42-t34`): the sentence had an article its money could not reach, so the cut is given back.
        """
        if any(entry.passed_over for entry in report.entries):
            return CutFailure.LIMIT_REACHED
        if any(result.reason_codes == _THE_CITE_ALONE for result in report.unverified):
            return CutFailure.CITE_NOT_CONFIRMED
        if report.unverified:
            return CutFailure.NO_VERIFIED_CARD
        if any(model.unavailable for model in self._models):
            return CutFailure.MODEL_UNAVAILABLE
        if self._job.link is not None and (
            articles.last_fetch_error in _LINK_REFUSALS
            or any(error_code_of_class(InvalidSourceUrl) in entry.reasons for entry in report.entries)
        ):
            return CutFailure.LINK_NOT_ALLOWED
        if self._job.link is not None and articles.last_article_in_pdf:
            return CutFailure.ARTICLE_IN_PDF
        read = [entry for entry in report.entries if entry.snapshot_id is not None]
        if read and all(_UNSUPPORTED in entry.reasons for entry in read):
            return CutFailure.ARTICLE_DOES_NOT_SUPPORT
        failed = any(entry.status is BatchEntryStatus.FAILED for entry in read)
        return CutFailure.NO_VERIFIED_CARD if failed else CutFailure.ARTICLE_NOT_READABLE

    # What is watched ---------------------------------------------------------------------------

    @property
    def _started_at(self) -> datetime:
        assert self._job.started_at is not None, "a claimed job says when it started"
        return self._job.started_at

    @staticmethod
    def _spend_of(pipeline: CutPipeline) -> float | None:
        """What the job's calls cost, unrounded, for its line of counts."""
        try:
            return pipeline.spend.usd()
        except Exception:
            return None

    def log_stages(self, end: CutJobEnd, *, version: str) -> None:
        """Write the job's line of counts, which `scripts/add_up_finds.py` reads. It never ends a job."""
        measured = self.meter.finished()
        try:
            line = find_line(
                command="web",
                day=end.at.date(),
                topic=self._topic,
                tool=version,
                ended=self._why_it_ended(end.failure),
                outcome="DONE" if end.failure is None else end.failure.value,
                articles=self._articles or self._nothing_tried(end.failure),
                measured=measured,
                command_usd=self._spent,
            )
            said = line.model_dump_json() if line is not None else NOT_RECORDED
        except Exception:
            said = NOT_RECORDED
        logger.info("cut job %s: stages: %s", self._job.job_id, said)

    def _why_it_ended(self, failure: CutFailure | None) -> str:
        """The walk's own reason, or what kept it from its next article, or why there was no walk."""
        if failure is CutFailure.INTERNAL_ERROR:
            return UNEXPECTED_ERROR
        if self._walk is None:
            return _ENDED_WITHOUT_A_WALK.get(failure, NOT_STARTED) if failure is not None else NOT_STARTED
        kept_from = next((entry.reasons[0] for entry in self._walk.entries if not entry.asked), None)
        return kept_from or self._walk.stop_reason.value

    def _nothing_tried(self, failure: CutFailure | None) -> ArticleCounts | None:
        """No article at all, for a job that ended before its walk; None when one was under way."""
        if self._walk is not None or failure is CutFailure.INTERNAL_ERROR:
            return None
        return count_articles((), found=0, short_text_characters=0)

    def _watched(self, router: ModelRouter) -> ModelRouter:
        model = WatchedModel(
            router, started_at=self._started_at, clock=self._ports.clock, report=self._report
        )
        self._models.append(model)
        return MeasuredModel(model)

    def _watched_pages(self, pages: CitePages) -> CitePages:
        return WatchedCitePages(
            pages, fetches=self._fetches, started_at=self._started_at, clock=self._ports.clock
        )

    def _ended_by(self) -> CutFailure | None:
        """What a failure at Anthropic ends this job as, once there has been one."""
        return next((model.ended_by for model in self._models if model.ended_by is not None), None)

    def _costs_of(self, pipeline: CutPipeline) -> tuple[CutCost, CutCost]:
        """What the job cost, and the part of it Anthropic bills: none while no route of it is Anthropic's."""
        billed = pipeline.anthropic_usd
        if any(model.cost_is_unknown for model in self._models):
            return UNKNOWN_COST, NO_COST if billed is None else UNKNOWN_COST
        return CutCost.of_usd(pipeline.spend.usd()), NO_COST if billed is None else CutCost.of_usd(billed())

    async def _cutting_is_on(self) -> bool:
        """The coach's switch now. One that cannot be read is off: nothing more is spent."""
        try:
            return await asyncio.to_thread(self._ports.jobs.is_on)
        except StoreError as problem:
            logger.error("cut job %s: switch not read: %s", self._job.job_id, error_code_of(problem))
            return False

    async def _report(self, stage: CutStage) -> None:
        """Show the page what the job is doing. A stage that cannot be written never ends a cut."""
        logger.info("cut job %s: %s", self._job.job_id, stage.value)
        try:
            await asyncio.to_thread(
                self._ports.jobs.record_stage, self._job.job_id, claim_id=self._claim_id, stage=stage
            )
        except StoreError as problem:
            logger.warning("cut job %s: stage not written: %s", self._job.job_id, error_code_of(problem))

    def _gave_no_text(self, status: AccessStatus, http_status: int | None) -> None:
        # `scripts/web_cut_dev_journey.py` counts these words, and the journey's runbook looks for them.
        logger.info(
            "cut job %s: an article gave no text to cut: %s, HTTP %s",
            self._job.job_id,
            status.value,
            http_status or "none",
        )


_ENDED_WITHOUT_A_WALK: Final = {
    CutFailure.NO_ARTICLE_FOUND: NOTHING_FOUND,
    CutFailure.SEARCH_UNAVAILABLE: SEARCH_FAILED,
}

_LINK_REFUSALS: Final = frozenset({"non_public_address", "unsupported_scheme"})
"""The fetch errors that say the link itself may not be followed."""

_THE_CITE_ALONE: Final = (CardFailureReason.CITATION_UNVERIFIED,)
"""The reasons of a card whose passage matched its article: the verifier names every check that failed."""


def _cite_gaps_of(result: CutResult) -> tuple[str, ...]:
    """The parts of its cite a person can add, when nothing else is wrong with the card; else none."""
    return gaps_of(result.card.citation) if result.reason_codes == _THE_CITE_ALONE else ()


_UNSUPPORTED: Final = error_code_of_class(EvidenceDoesNotSupportNeed)


def describe_failure(problem: BaseException) -> str:
    """An exception's type and where it was raised, with no word of its message."""
    if isinstance(problem, BaseExceptionGroup):
        inner = cast("BaseExceptionGroup[BaseException]", problem).exceptions
        return "; ".join(describe_failure(one) for one in inner)
    frames = traceback.extract_tb(problem.__traceback__)
    where = f" at {PurePath(frames[-1].filename).name}:{frames[-1].lineno}" if frames else ""
    return f"{type(problem).__name__}{where}"

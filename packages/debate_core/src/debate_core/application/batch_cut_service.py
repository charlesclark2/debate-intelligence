"""BatchCutService: a ranked search in, up to N VERIFIED cards out, and a line for every result it tried.

`debate-research search ... --auto-cut N` (`v1-e08-t06`, architecture proposal §11) runs this after the
search. It composes what `cut` already composes, unchanged:
:class:`~debate_core.application.article_fetch.ArticleFetch` retrieves each result's URL (E04) and
:class:`~debate_core.application.card_service.CardService` cuts, cites, verifies and saves a card from
the snapshot (`v1-e06-t02`). What is here is the walk:

1. **In rank order.** The candidates are the search's ranked results (:func:`batch_candidates`), and a
   candidate is started only when the cards already VERIFIED plus the cuts still running are fewer
   than N, so a run never cuts more than it needs when every cut succeeds. Which candidates are cut
   is therefore the same whatever order the cuts finish in: candidate *k* is cut exactly when fewer
   than N of the candidates before it ended VERIFIED (unless the budget stopped the run first).
2. **Skipping what is known to be inaccessible.** A result whose Article an earlier retrieval
   recorded as PAYWALLED, BLOCKED, ROBOTS_DISALLOWED, NOT_FOUND or UNSUPPORTED_TYPE
   (:data:`KNOWN_INACCESSIBLE`) is not fetched again; a result the retrieval finds is not ACCESSIBLE
   (E04's classifier, robots, the fetcher) is not cut. Each is a SKIPPED entry with its access
   status and the reason, and the walk goes on to the next candidate. ERROR is not on the list: a
   failed fetch may answer next time. No access check of its own is made here.
3. **At most `concurrency` cuts at once.** Each attempt (its fetch and its cut) holds one place of an
   :class:`asyncio.Semaphore`. Per-host pacing is the fetcher's (`http.per_host_interval_seconds`)
   and every retry is the fetcher's or the router's: nothing here retries anything.
4. **Until N cards are VERIFIED, the candidates run out, or the budget stops it.** A model call the
   budget guard refuses (:class:`~debate_core.application.budget.BudgetExceededError`, the guard of
   `v1-e05-t07`, which `--max-cost` sets) ends the run: no candidate is started after it, the cuts
   already running finish, and their cards are kept. The candidate whose call was refused is a
   BUDGET_EXCEEDED entry. A call the guard cannot price while a limit is set
   (:class:`~debate_core.application.budget.UnpricedModelError`) ends the run the same way, with that
   code: an unpriced call is never let past `--max-cost` as though it were free, and the next cut's
   would be refused too. The web's cut from a sentence alone asks for something else
   (:attr:`BatchCutRequest.passes_over_too_dear`): an article the run's own limit has no room for is passed
   over, and the walk goes on.

## Going on past the articles that can't be read (v1-e43-t13)

`find` and `search --auto-cut` give the walk :class:`ReadingLimits`, and the search's next results
(:func:`further_candidates`) after the ones it keeps. The walk then ends on the articles it **read**, not
on the results it was given. `daily --auto-cut` and the web's cut give no limits, and walk as above.

* **What takes no place** (:attr:`BatchEntry.took_a_place`): a result with no snapshot, whatever the reason,
  and a page that does not support the need and whose saved text is under
  :attr:`ReadingLimits.short_text_characters`, which is mostly a catalog entry or an abstract. A short page
  that gives a card, VERIFIED or not, takes one.
* **The limits.** At most `articles_read` articles take a place, and at most twice as many results are
  tried. Past the first `articles_read` tried, none starts once the walk has run :data:`WALK_SECONDS`. The
  budget guard ends the walk as before.
* **The same articles whatever ends first.** A cut still running may yet take a place, so it is counted as
  if it will: a result starts only while the places taken and the cuts running are together fewer than
  `articles_read`. So result *k* is tried exactly when fewer than `articles_read` of the ones before it took
  a place, fewer than N of them verified and fewer than twice `articles_read` were tried. Only the clock and
  the budget can make two runs differ. The first `articles_read` results never wait for this.
* **A further result is matched to its Article when the walk reaches it** (:class:`Matching`), as the search
  matched the ones it keeps: a refusal recorded earlier is not asked for again, and the cite has the
  provider's DOI. One the walk never reaches leaves nothing stored.

A limit is the reason a walk ended only when it kept a result from being tried. A walk that ran out of
results says CANDIDATES_EXHAUSTED, as before.

## What counts

Only the evidence verifier sets VERIFIED
(:class:`~debate_core.application.evidence_verifier.EvidenceVerifier`).
A card it did not pass is an UNVERIFIED entry: saved, as every cut card is, and returned apart from
the VERIFIED ones (:attr:`BatchReport.unverified`), never counted toward N. A failure that is not a
verdict about a card (a model provider that did not answer, a damaged snapshot, an article that does not
support the need) is a FAILED entry
with its error code, and the walk goes on. An exception that is not a
:class:`~debate_core.application.errors.DomainError` is a bug, and propagates.

## Cost

Each entry carries what its model calls cost, read from the usage log as the calls are recorded
(:class:`SpendTally`): every real call is recorded in the task that made it, so a cut's cost is its
own even with others running beside it. A replayed or fake answer costs nothing and records nothing,
so its entry says 0. An entry with a call the pricing file does not price says `None`, not 0.

The report's :attr:`BatchReport.cost_usd` is the cuts' calls alone. Its
:attr:`BatchReport.command_cost_usd` is the whole command's (v1-e08-t22): what the command's one budget
run spent, read from the usage log once the walk is over
(:class:`~debate_core.application.budget.RunSpend`), the figure `--max-cost` limits. With
`--expand-llm` it includes the expansion's call, which no cut made. It is read, never added up from the
entries.

## What an entry never holds

Evidence text, a tag, a cite or a model's words: ranks, URLs, the result's title, statuses, codes,
ids, the classifier's reason (status codes and marker ids, `v1-e04-t03`) and the verifier's details,
which hold none either.
"""

from __future__ import annotations

import asyncio
import time
from collections.abc import Awaitable, Callable, Generator, Sequence
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field, replace
from enum import StrEnum
from functools import partial
from typing import Final, Protocol

from debate_core.application.article_fetch import SOURCE_NOT_ACCESSIBLE_CODE, FetchReport
from debate_core.application.budget import BudgetExceededError, UnpricedModelError
from debate_core.application.card_type_choice import search_card_type
from debate_core.application.card_types import CutRequest, CutResult, EvidenceDoesNotSupportNeed
from debate_core.application.errors import DomainError, error_code_of, reported_error_message
from debate_core.application.federated_ranking import RankedCandidate
from debate_core.application.federated_search_types import SearchOutcome
from debate_core.application.find_meter import Work, working_on
from debate_core.domain import AccessStatus, Article, Ulid, VerificationStatus
from debate_core.domain.argument_taxonomy import ArgumentTaxonomy
from debate_core.domain.card import DEFAULT_FORMAT_PROFILE
from debate_core.domain.search import SearchExpansion
from debate_core.evidence.card_types import CardType
from debate_core.retrieval.fetch_types import RobotsRefusalReason
from debate_core.retrieval.robots_words import HOW_TO_ASK_AGAIN, robots_sentence

__all__ = [
    "BUDGET_EXCEEDED_CODE",
    "KNOWN_INACCESSIBLE",
    "WALK_SECONDS",
    "BatchCandidate",
    "BatchCutRequest",
    "BatchCutService",
    "BatchEntry",
    "BatchEntryStatus",
    "BatchNeed",
    "BatchReport",
    "BatchStopReason",
    "CommandSpend",
    "Cutting",
    "Matching",
    "NotAskedFor",
    "ReadingLimits",
    "Retrieving",
    "SpendReading",
    "SpendTally",
    "batch_candidates",
    "batch_need",
    "further_candidates",
    "is_short_page",
    "typed_batch_need",
]

KNOWN_INACCESSIBLE: Final = frozenset(
    {
        AccessStatus.PAYWALLED,
        AccessStatus.BLOCKED,
        AccessStatus.ROBOTS_DISALLOWED,
        AccessStatus.NOT_FOUND,
        AccessStatus.UNSUPPORTED_TYPE,
    }
)
"""The statuses an earlier retrieval records that make a result not worth fetching again in a batch."""

BUDGET_EXCEEDED_CODE: Final = "BUDGET_EXCEEDED"
"""The code of an entry whose model call the budget guard refused, and of the stop it caused."""

_THE_RUNS_OWN_LIMIT: Final = "per-run"
""":attr:`~debate_core.application.budget.BudgetExceededError.limit_name` of a refusal by the limit one run
has. The day's and the month's have other names, and no other article would fit them better."""


WALK_SECONDS: Final = 600.0
"""How long a walk with :class:`ReadingLimits` runs before it starts nothing past its first results."""

_TRIED_FOR_EACH_READ: Final = 2


@dataclass(frozen=True, slots=True)
class ReadingLimits:
    """How many articles a walk reads, and with it how many it tries (see the module docstring)."""

    articles_read: int
    """The most articles that take a place: the search's `max_results`."""
    short_text_characters: int
    """A page that supports nothing takes no place when its saved text is shorter than this."""

    @property
    def results_tried(self) -> int:
        """The most results the walk tries, read or not."""
        return _TRIED_FOR_EACH_READ * self.articles_read


class NotAskedFor(DomainError):
    """A :class:`Retrieving` that has limits of its own refused an article, and nobody was asked for it."""

    article_was_asked_for: bool = False
    """True on an error of such a kind that ended a request already made."""


class BatchEntryStatus(StrEnum):
    """What became of one candidate. Values are stable: they are written into report.json.

    A cut card's verdict is not one of these: it is the card's own
    :class:`~debate_core.domain.VerificationStatus`, which only the verifier sets, read off the card
    (:attr:`BatchEntry.card_status`). This module never names a verification status itself.
    """

    CUT = "CUT"
    """A card was cut and saved; :attr:`BatchEntry.card_status` is what the verifier made of it."""
    SKIPPED = "SKIPPED"
    """The source is not ACCESSIBLE, as recorded earlier or as the retrieval found: no card was cut."""
    FAILED = "FAILED"
    """The cut could not run (a provider that did not answer, a damaged snapshot): no card was saved."""
    BUDGET_EXCEEDED = "BUDGET_EXCEEDED"
    """The budget guard refused one of its model calls, over the limit or unpriced: no card was saved. It
    ended the run, unless the entry was :attr:`~BatchEntry.passed_over`."""


class BatchStopReason(StrEnum):
    """Why the run ended. Values are stable: they are written into report.json."""

    COMPLETE = "COMPLETE"
    """N cards are VERIFIED."""
    CANDIDATES_EXHAUSTED = "CANDIDATES_EXHAUSTED"
    """Every candidate was tried, and fewer than N cards are VERIFIED."""
    ALL_REMAINING_INACCESSIBLE = "ALL_REMAINING_INACCESSIBLE"
    """Every candidate was tried, fewer than N cards are VERIFIED, and every other one was SKIPPED."""
    BUDGET_EXCEEDED = "BUDGET_EXCEEDED"
    """The budget guard refused a model call before N cards were VERIFIED."""
    READ_LIMIT_REACHED = "READ_LIMIT_REACHED"
    """As many articles as :class:`ReadingLimits` allows were read, and there were more results."""
    TRIED_LIMIT_REACHED = "TRIED_LIMIT_REACHED"
    """As many results as :class:`ReadingLimits` allows were tried, and there were more."""
    TIME_LIMIT_REACHED = "TIME_LIMIT_REACHED"
    """The walk had run :data:`WALK_SECONDS`, and there were more results."""


class Retrieving(Protocol):
    """Retrieves one URL into a snapshot, or says why not: `ArticleFetch`."""

    async def retrieve(self, url: str) -> FetchReport: ...


class Cutting(Protocol):
    """Cuts, verifies and saves one card from a snapshot: `CardService`."""

    async def cut_card(self, request: CutRequest) -> CutResult: ...


class Matching(Protocol):
    """Matches one ranked result to its Article: `ArticleMatchingStage`."""

    async def article_for(
        self, ranked: RankedCandidate, *, owner_id: str | None, organization_id: str | None
    ) -> Article | None: ...


@dataclass(frozen=True, slots=True)
class BatchCandidate:
    """One ranked result a batch may cut: its rank, its URL, and what an earlier retrieval recorded."""

    rank: int
    url: str
    title: str
    known_access: AccessStatus = AccessStatus.UNKNOWN
    """The status on the result's Article: UNKNOWN for a source no retrieval has read."""
    need: BatchNeed | None = None
    """What this candidate's card is cut for, when it is not the request's: a daily digest's results
    come from searches for different arguments and needs (v1-e08-t07). None takes the request's."""
    look_up_access: Callable[[], Awaitable[AccessStatus]] | None = field(
        default=None, repr=False, compare=False
    )
    """Reads what an earlier retrieval recorded, when the walk reaches this result, in place of
    `known_access`: a further result's, which the search matched to no Article (v1-e43-t13)."""


def batch_candidates(outcome: SearchOutcome) -> tuple[BatchCandidate, ...]:
    """The search's ranked results as candidates, in rank order, each with its Article's access status.

    The URL is the result's own (`url` in `search --json`), which is what `cut` would be given.
    """
    access = {
        result.rank: article.access_status
        for result, article in zip(outcome.results, outcome.articles, strict=True)
    }
    return tuple(
        BatchCandidate(
            rank=ranked.rank,
            url=ranked.candidate.url,
            title=ranked.candidate.title,
            known_access=access.get(ranked.rank, AccessStatus.UNKNOWN),
        )
        for ranked in sorted(outcome.ranked_candidates, key=lambda ranked: ranked.rank)
    )


def further_candidates(outcome: SearchOutcome, matching: Matching) -> tuple[BatchCandidate, ...]:
    """What the search ranked past its `max_results`, in rank order, each matched when it is reached."""
    return tuple(
        BatchCandidate(
            rank=ranked.rank,
            url=ranked.candidate.url,
            title=ranked.candidate.title,
            look_up_access=partial(_recorded_access, ranked, outcome, matching),
        )
        for ranked in outcome.further_ranked
    )


async def _recorded_access(
    ranked: RankedCandidate, outcome: SearchOutcome, matching: Matching
) -> AccessStatus:
    article = await matching.article_for(
        ranked, owner_id=outcome.search.owner_id, organization_id=outcome.search.organization_id
    )
    return article.access_status if article is not None else AccessStatus.UNKNOWN


@dataclass(frozen=True, slots=True)
class BatchNeed:
    """What every card of a batch is cut for, and the block heading the bundle files them under."""

    argument: str | None
    """The argument, as the model is told it: the taxonomy's label, `Politics DA`. None for a need that
    names none: a find's sentence is cut for itself alone (v1-e08-t31)."""
    need: str
    """The need within it: the need's label and description, for the query searched; for a find, the
    coach's sentence."""
    heading: str
    """The bundle's block heading: `Politics DA — Link: health insurance`."""
    card_type: CardType | None = None
    """The type every card is cut for, which card.select is given (v1-e09-t17): `search --auto-cut`'s,
    from :func:`typed_batch_need`. None for a find's sentence and for daily's needs, which stay untyped."""


def batch_need(taxonomy: ArgumentTaxonomy, expansion: SearchExpansion, query: str) -> BatchNeed:
    """The research need of a search expanded for an argument and need, in the taxonomy's own words."""
    argument = taxonomy.find_argument(expansion.argument)
    if argument is None:
        raise ValueError(
            f"the taxonomy has no argument {expansion.argument!r}; the search was expanded by another"
        )
    need = taxonomy.family_of(argument).need(expansion.need)
    return BatchNeed(
        argument=argument.label,
        need=f"{need.label} for {query}: {need.description}",
        heading=f"{argument.label} — {need.label}: {query}",
    )


def typed_batch_need(taxonomy: ArgumentTaxonomy, expansion: SearchExpansion, query: str) -> BatchNeed:
    """:func:`batch_need`, with the card type `search --auto-cut` cuts for (v1-e09-t17, the PM's ruling
    Q19 A). :func:`batch_need` itself stays untyped: `daily --auto-cut`'s digest shares it."""
    return replace(batch_need(taxonomy, expansion, query), card_type=search_card_type(taxonomy, expansion))


@dataclass(frozen=True, slots=True)
class BatchCutRequest:
    """Cut until `wanted` cards are VERIFIED from `candidates`, for `need`, at most `concurrency` at once."""

    candidates: Sequence[BatchCandidate]
    wanted: int
    need: BatchNeed
    owner_id: Ulid
    concurrency: int = 1
    format_profile: str = DEFAULT_FORMAT_PROFILE
    limits: ReadingLimits | None = None
    """`find`'s and `search --auto-cut`'s limits. None, for `daily` and the web's cut, tries `candidates`
    and nothing else ends the walk but N cards and the budget."""
    passes_over_too_dear: bool = False
    """Whether an article whose call the run's own limit refuses is passed over for the next one
    (v1-e42-t34). Only the web's cut from a sentence asks: every command ends at its first refused call."""

    def __post_init__(self) -> None:
        if self.wanted < 1:
            raise ValueError(f"a batch cuts at least one card; {self.wanted!r} asks for none")
        if self.concurrency < 1:
            raise ValueError(f"a batch runs at least one cut at a time; {self.concurrency!r} runs none")


@dataclass(frozen=True, slots=True)
class BatchEntry:
    """One candidate a batch tried, and what became of it. Never evidence text, a tag or a cite."""

    rank: int
    url: str
    title: str
    status: BatchEntryStatus
    card_status: VerificationStatus | None
    """For a CUT entry, the saved card's status as the verifier set it; None for every other entry."""
    access_status: AccessStatus | None
    """The source's status: as the retrieval found it, as recorded for a source not fetched again, or
    None when the retrieval itself failed."""
    fetched: bool
    """Whether this run asked the publisher (False for a stored snapshot reused, or a source skipped)."""
    reasons: tuple[str, ...] = ()
    """Codes a program reads: the card's failure codes, `SOURCE_NOT_ACCESSIBLE`, an error's code."""
    details: tuple[str, ...] = ()
    """Sentences for people: the classifier's reason, each failure's detail, an error's message."""
    card_id: Ulid | None = None
    snapshot_id: Ulid | None = None
    cost_usd: float | None = 0.0
    """What its model calls cost at the pricing file's prices; None when one of them is not priced."""
    result: CutResult | None = field(default=None, repr=False, compare=False)
    """The cut, for a CUT entry: what the bundle is rendered from."""
    only_a_short_text: bool = False
    """Whether it was read, does not support the need and is shorter than the walk's
    :attr:`ReadingLimits.short_text_characters`. Always False in a walk with no limits."""
    fetch: FetchReport | None = field(default=None, repr=False, compare=False)
    """What the retrieval said, which a find's counts read (v1-e43-t02). None when nothing was asked for, or
    when the asking itself failed. It is in no report."""
    failure: type[DomainError] | None = field(default=None, repr=False, compare=False)
    """The kind of error a FAILED or BUDGET_EXCEEDED entry ended with."""
    asked: bool = True
    """False when the article was refused before anyone was asked for it: a web cut's limits, its clock and
    the coach's switch still give each result that is left an entry (:class:`NotAskedFor`)."""
    passed_over: bool = False
    """True on a BUDGET_EXCEEDED entry that did not end the walk
    (:attr:`BatchCutRequest.passes_over_too_dear`)."""

    @property
    def took_a_place(self) -> bool:
        """Whether it counts toward :attr:`ReadingLimits.articles_read`: its article was read."""
        return self.snapshot_id is not None and not self.only_a_short_text

    @property
    def verdict(self) -> str:
        """What a person reads: a CUT entry's card status, else the entry's own status."""
        return self.card_status.value if self.card_status is not None else self.status.value

    @property
    def is_verified(self) -> bool:
        """Whether a card was cut and the verifier passed it."""
        return self.card_status is VerificationStatus.VERIFIED


@dataclass(frozen=True, slots=True)
class BatchReport:
    """What a batch did: an entry per candidate it tried, in rank order, and why it ended."""

    wanted: int
    entries: tuple[BatchEntry, ...]
    stop_reason: BatchStopReason
    command_cost_usd: float | None = None
    """What the whole command has spent on model calls, as its budget run counts it (v1-e08-t22): the
    figure `--max-cost` limits, read from the run once the cuts are over. It is the cuts' calls and
    every other call the command made, `--expand-llm`'s among them, so it is never less than
    :attr:`cost_usd`. None when the service was given no run to read, when the run's spend could not
    be read, or when :attr:`cost_usd` is None: the cuts are part of the command, so a cut whose cost is
    unknown makes the command's unknown too."""
    limits: ReadingLimits | None = None
    """The request's: None for a walk that had none."""

    @property
    def articles_read(self) -> int:
        """How many entries took a place."""
        return sum(1 for entry in self.entries if entry.took_a_place)

    @property
    def short_texts(self) -> int:
        """How many entries were read and took no place, being short and no support for the need."""
        return sum(1 for entry in self.entries if entry.only_a_short_text)

    @property
    def could_not_be_read(self) -> int:
        """How many entries gave no text at all."""
        return len(self.entries) - self.articles_read - self.short_texts

    @property
    def verified(self) -> tuple[CutResult, ...]:
        """The VERIFIED cards, in rank order: the bundle's block."""
        return tuple(e.result for e in self.entries if e.is_verified and e.result is not None)

    @property
    def unverified(self) -> tuple[CutResult, ...]:
        """The UNVERIFIED cards, in rank order: only ever the bundle's bannered section."""
        return tuple(e.result for e in self.entries if e.result is not None and not e.is_verified)

    @property
    def complete(self) -> bool:
        """Whether `wanted` cards are VERIFIED."""
        return len(self.verified) >= self.wanted

    @property
    def cost_usd(self) -> float | None:
        """What every entry's model calls cost together; None when any entry's cost is unknown."""
        costs = [entry.cost_usd for entry in self.entries]
        return None if any(cost is None for cost in costs) else sum(cost or 0.0 for cost in costs)


# ------------------------------------------------------------------------------------------------
# Cost, per task
# ------------------------------------------------------------------------------------------------


@dataclass(slots=True)
class SpendReading:
    """What the model calls made inside one :meth:`SpendTally.measuring` block have cost so far."""

    usd: float = 0.0
    unpriced_calls: int = 0

    @property
    def cost_usd(self) -> float | None:
        """`usd`, or None once a call the pricing file does not price was made."""
        return None if self.unpriced_calls else self.usd


_READING: ContextVar[SpendReading | None] = ContextVar("batch_cut_spend_reading", default=None)


class SpendTally:
    """Adds each recorded model call's cost to the reading of the block, and the task, that made it.

    The usage log calls :meth:`record` for every real call it appends (the composition root wires
    it); a call made outside any :meth:`measuring` block is recorded nowhere here. Each asyncio task
    has its own context, so two cuts running at once read only their own calls.
    """

    def record(self, usd: float | None) -> None:
        """Count one call's cost against the current block, if there is one; None is an unpriced call."""
        reading = _READING.get()
        if reading is None:
            return
        if usd is None:
            reading.unpriced_calls += 1
        else:
            reading.usd += usd

    @contextmanager
    def measuring(self) -> Generator[SpendReading]:
        """A reading of every call recorded in this task until the block ends."""
        reading = SpendReading()
        token = _READING.set(reading)
        try:
            yield reading
        finally:
            _READING.reset(token)


class CommandSpend(Protocol):
    """What the whole command has spent so far:
    :class:`~debate_core.application.budget.RunSpend`, over the command's one budget run."""

    def usd(self) -> float | None:
        """The run's spend in USD, or None when it is unknown."""
        ...


# ------------------------------------------------------------------------------------------------
# The walk
# ------------------------------------------------------------------------------------------------


class BatchCutService:
    """Cuts a search's results in rank order until N cards are VERIFIED. Holds no state between runs."""

    def __init__(
        self,
        *,
        fetching: Retrieving,
        cutting: Cutting,
        spend: SpendTally | None = None,
        command_spend: CommandSpend | None = None,
        monotonic: Callable[[], float] = time.monotonic,
    ) -> None:
        """`spend` tallies each cut's own calls; `command_spend` is the command's budget run, read for
        :attr:`BatchReport.command_cost_usd` once the walk is over. `monotonic` counts the seconds a walk
        with :class:`ReadingLimits` has run."""
        self._fetching = fetching
        self._cutting = cutting
        self._spend = spend or SpendTally()
        self._command_spend = command_spend
        self._monotonic = monotonic

    async def cut(self, request: BatchCutRequest) -> BatchReport:
        """Walk `request.candidates`; see the module docstring. Raises only what is not a DomainError."""
        walk = _Walk(request, self._monotonic)
        async with asyncio.TaskGroup() as group:
            for place, candidate in enumerate(request.candidates, start=1):
                if not await walk.room_for(place):
                    break
                if candidate.known_access in KNOWN_INACCESSIBLE:
                    walk.add(_known_inaccessible(candidate))
                    continue
                walk.started()
                group.create_task(self._attempt(place, candidate, request, walk))
        report = walk.report()
        if self._command_spend is None or report.cost_usd is None:
            return report
        return replace(report, command_cost_usd=self._command_spend.usd())

    async def _attempt(
        self, place: int, candidate: BatchCandidate, request: BatchCutRequest, walk: _Walk
    ) -> None:
        """Fetch and cut one candidate under the semaphore, and add its entry; never raises a DomainError."""
        entry: BatchEntry | None = None
        try:
            async with walk.semaphore:
                if walk.stopped or walk.out_of_time_for(place):
                    return
                with self._spend.measuring() as reading:
                    entry = await self._fetch_and_cut(candidate, request, reading)
        finally:
            await walk.finished(entry)

    async def _fetch_and_cut(
        self, candidate: BatchCandidate, request: BatchCutRequest, reading: SpendReading
    ) -> BatchEntry:
        report: FetchReport | None = None
        need = candidate.need or request.need
        try:
            if candidate.look_up_access is not None:
                recorded = await candidate.look_up_access()
                if recorded in KNOWN_INACCESSIBLE:
                    return _known_inaccessible(replace(candidate, known_access=recorded))
            with working_on(Work.OPENING):
                report = await self._fetching.retrieve(candidate.url)
            # ArticleFetch gives a snapshot only for an ACCESSIBLE retrieval, and CardService refuses any
            # other snapshot, so the status itself needs no second check here.
            if report.snapshot is None:
                return _entry(
                    candidate,
                    BatchEntryStatus.SKIPPED,
                    report,
                    reading,
                    reasons=(SOURCE_NOT_ACCESSIBLE_CODE,),
                    details=(
                        (report.reason, HOW_TO_ASK_AGAIN)
                        if report.robots_refusal is RobotsRefusalReason.ROBOTS_UNREACHABLE
                        else (report.reason,)
                    ),
                )
            with working_on(Work.CHECKING):
                result = await self._cutting.cut_card(
                    CutRequest(
                        snapshot_id=report.snapshot.snapshot_id,
                        need=need.need,
                        owner_id=request.owner_id,
                        argument=need.argument,
                        format_profile=request.format_profile,
                        card_type=need.card_type,
                    )
                )
        except (BudgetExceededError, UnpricedModelError) as refused:
            code = (
                BUDGET_EXCEEDED_CODE if isinstance(refused, BudgetExceededError) else error_code_of(refused)
            )
            entry = _entry(
                candidate,
                BatchEntryStatus.BUDGET_EXCEEDED,
                report,
                reading,
                reasons=(code,),
                details=(str(refused),),
                failure=refused,
            )
            too_dear = isinstance(refused, BudgetExceededError) and refused.limit_name == _THE_RUNS_OWN_LIMIT
            return replace(entry, passed_over=request.passes_over_too_dear and too_dear)
        except DomainError as failed:
            entry = _entry(
                candidate,
                BatchEntryStatus.FAILED,
                report,
                reading,
                reasons=(error_code_of(failed),),
                details=(reported_error_message(failed),),
                failure=failed,
            )
            if isinstance(failed, EvidenceDoesNotSupportNeed) and _is_short(report, request.limits):
                short = "Its saved text is too short to be a whole article, so it was not counted as read."
                return replace(entry, only_a_short_text=True, details=(*entry.details, short))
            return entry
        return _entry(
            candidate,
            BatchEntryStatus.CUT,
            report,
            reading,
            reasons=tuple(code.value for code in result.reason_codes),
            details=tuple(failure.detail for failure in result.reasons),
            result=result,
        )


def _is_short(report: FetchReport | None, limits: ReadingLimits | None) -> bool:
    return limits is not None and is_short_page(report, limits.short_text_characters)


def is_short_page(report: FetchReport | None, short_text_characters: int) -> bool:
    """Whether the page's saved text is too short to be a whole article: a catalog entry or an abstract."""
    if report is None or report.text_characters is None:
        return False
    return report.text_characters < short_text_characters


class _Walk:
    """One batch in progress: how many cards are VERIFIED, how many articles were read, how many cuts are
    running, and the entries."""

    def __init__(self, request: BatchCutRequest, monotonic: Callable[[], float]) -> None:
        self.wanted = request.wanted
        self._limits = request.limits
        self._monotonic = monotonic
        self._began = monotonic()
        self._out_of_time = False
        self._held_back = False
        """Set when a limit kept a result from being tried."""
        self.semaphore = asyncio.Semaphore(request.concurrency)
        self.stopped = False
        """Set when the budget guard refused a call: nothing more is started."""
        self._verified = 0
        self._read = 0
        self._running = 0
        self._entries: list[BatchEntry] = []
        self._changed = asyncio.Condition()

    async def room_for(self, place: int) -> bool:
        """Wait until the `place`-th candidate may start, or the run is over; True when it may start."""
        if self._limits is not None and place > self._limits.results_tried:
            self._held_back = True
            return False
        async with self._changed:
            await self._changed.wait_for(lambda: self._is_over() or self._has_room())
        if self.stopped or self._verified >= self.wanted:
            return False
        if self._every_place_is_taken():
            self._held_back = True
            return False
        return not self.out_of_time_for(place)

    def _is_over(self) -> bool:
        return self.stopped or self._verified >= self.wanted or self._every_place_is_taken()

    def _has_room(self) -> bool:
        """Whether another could start even if every cut still running verifies and takes a place."""
        if self._verified + self._running >= self.wanted:
            return False
        return self._limits is None or self._read + self._running < self._limits.articles_read

    def _every_place_is_taken(self) -> bool:
        return self._limits is not None and self._read >= self._limits.articles_read

    def out_of_time_for(self, place: int) -> bool:
        """Whether the walk has run too long to start the `place`-th candidate, which ends it if so."""
        if self._limits is None or place <= self._limits.articles_read:
            return False
        if self._monotonic() - self._began < WALK_SECONDS:
            return False
        self._out_of_time = self._held_back = True
        return True

    def started(self) -> None:
        self._running += 1

    def add(self, entry: BatchEntry) -> None:
        self._entries.append(entry)
        if entry.took_a_place:
            self._read += 1
        if entry.is_verified:
            self._verified += 1
        elif entry.status is BatchEntryStatus.BUDGET_EXCEEDED and not entry.passed_over:
            self.stopped = True

    async def finished(self, entry: BatchEntry | None) -> None:
        """One attempt is over, with its entry, or with none when it was never started."""
        async with self._changed:
            self._running -= 1
            if entry is not None:
                self.add(entry)
            self._changed.notify_all()

    def report(self) -> BatchReport:
        entries = tuple(sorted(self._entries, key=lambda entry: entry.rank))
        verified = sum(1 for entry in entries if entry.is_verified)
        if verified >= self.wanted:
            reason = BatchStopReason.COMPLETE
        elif self.stopped:
            reason = BatchStopReason.BUDGET_EXCEEDED
        elif self._held_back:
            reason = self._limit_reached()
        elif (
            entries
            and all(entry.status is BatchEntryStatus.SKIPPED for entry in entries if not entry.is_verified)
            and verified < len(entries)
        ):
            reason = BatchStopReason.ALL_REMAINING_INACCESSIBLE
        else:
            reason = BatchStopReason.CANDIDATES_EXHAUSTED
        return BatchReport(wanted=self.wanted, entries=entries, stop_reason=reason, limits=self._limits)

    def _limit_reached(self) -> BatchStopReason:
        """Which limit ended the walk, judged once every cut is over."""
        if self._every_place_is_taken():
            return BatchStopReason.READ_LIMIT_REACHED
        if self._out_of_time:
            return BatchStopReason.TIME_LIMIT_REACHED
        return BatchStopReason.TRIED_LIMIT_REACHED


def _known_inaccessible(candidate: BatchCandidate) -> BatchEntry:
    # The article's record has the status alone, so nothing here can say which robots case it was.
    robots = candidate.known_access is AccessStatus.ROBOTS_DISALLOWED
    return BatchEntry(
        rank=candidate.rank,
        url=candidate.url,
        title=candidate.title,
        status=BatchEntryStatus.SKIPPED,
        card_status=None,
        access_status=candidate.known_access,
        fetched=False,
        reasons=(SOURCE_NOT_ACCESSIBLE_CODE,),
        details=(
            f"an earlier retrieval recorded this source as {candidate.known_access.value}, "
            "so it was not fetched again",
            *((robots_sentence(None), HOW_TO_ASK_AGAIN) if robots else ()),
        ),
    )


def _entry(
    candidate: BatchCandidate,
    status: BatchEntryStatus,
    report: FetchReport | None,
    reading: SpendReading,
    *,
    reasons: tuple[str, ...],
    details: tuple[str, ...],
    result: CutResult | None = None,
    failure: DomainError | None = None,
) -> BatchEntry:
    return BatchEntry(
        rank=candidate.rank,
        url=candidate.url,
        title=candidate.title,
        status=status,
        card_status=result.card.verification_status if result is not None else None,
        access_status=report.access_status if report is not None else None,
        fetched=report.fetched if report is not None else False,
        reasons=tuple(dict.fromkeys(reasons)),
        details=tuple(dict.fromkeys(details)),
        card_id=result.card.card_id if result is not None else None,
        snapshot_id=report.snapshot.snapshot_id if report is not None and report.snapshot else None,
        cost_usd=reading.cost_usd,
        result=result,
        fetch=report,
        failure=type(failure) if failure is not None else None,
        asked=not isinstance(failure, NotAskedFor) or failure.article_was_asked_for,
    )

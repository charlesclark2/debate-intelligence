"""One cut job, claimed to finished, over the CLI's own cut services (`v1-e42-t02`, ac1 and ac4).

The cuts are real: `CardService`, the selector, the citation service and the verifier, over the card
world's in-memory stores and pages, so only the verifier makes a card VERIFIED. The model is
`EveryPageRouter`, whose answers are offsets. The reading, the search and the fetch are stand-ins that
say what each test needs. The whole pipeline on recorded pages is the worker's own test.
"""

from __future__ import annotations

import asyncio
import json
import logging
import zipfile
from collections.abc import AsyncGenerator, Callable, Mapping, Sequence
from contextlib import asynccontextmanager
from dataclasses import dataclass, field, fields, replace
from datetime import datetime, timedelta
from io import BytesIO
from typing import Any, Final

import docx
import pytest
from pydantic import BaseModel
from tests.fixtures.card import card_world
from tests.fixtures.card.card_world import REPOSITORY_ROOT, CardWorld, paragraphs_of
from tests.fixtures.card.every_page_router import EVERY_PAGE_SELECTION, EveryPageRouter

from debate_core.application import citation_service
from debate_core.application.article_fetch import FetchReport, SnapshotSummary
from debate_core.application.batch_cut_service import Cutting
from debate_core.application.budget import BudgetExceededError
from debate_core.application.card_selection import CardSelector
from debate_core.application.card_types import CardFailure, CardFailureReason, CutRequest, CutResult
from debate_core.application.citation_service import CitationResolution, CitationService
from debate_core.application.cite_choice import CITE_CHOOSE_PROMPT_ID, CiteChooser
from debate_core.application.claim_reading import ClaimReading
from debate_core.application.cut_jobs import limits, runner
from debate_core.application.cut_jobs.finished_card import FinishedCard
from debate_core.application.cut_jobs.limits import MoneyForACard
from debate_core.application.cut_jobs.record import (
    CutCost,
    CutFailure,
    CutInput,
    CutJob,
    CutJobEnd,
    CutStage,
    CutState,
)
from debate_core.application.cut_jobs.runner import WEB_CUT_OWNER_ID, CutJobRunner, CutPipeline
from debate_core.application.errors import (
    ModelAccessDenied,
    ModelDeclined,
    ModelSpendLimitReached,
    NotFound,
    ProviderUnavailable,
    StoreUnavailable,
)
from debate_core.application.export_service import ExportService
from debate_core.application.federated_ranking import RankedCandidate
from debate_core.application.federated_search import SearchTopics
from debate_core.application.federated_search_types import SearchOutcome, SearchRequest
from debate_core.application.find_meter import cost_of_a_call
from debate_core.application.ports.cite_pages import CitePage, CitePages, CitePageUnavailable
from debate_core.application.ports.model_router import ModelRouter
from debate_core.application.ports.passage_check import PassageChecker
from debate_core.application.structured_output import StructuredOutputGuard, repaired_prompt_id
from debate_core.application.tub.audit import AuditAction, AuditRecord
from debate_core.domain import (
    AccessStatus,
    Card,
    CitationField,
    DatedCredential,
    SearchStatus,
    SpanStyle,
    VerificationStatus,
)
from debate_core.domain.discovery import ProviderOutcome, ProviderQuery, ProviderStatus
from debate_core.domain.enums import CitationFieldSource
from debate_core.domain.model_contracts import (
    ModelParams,
    ModelPrompt,
    ModelProvider,
    ModelResponse,
    TaskClass,
)
from debate_core.evidence.card_types import CardType
from debate_core.evidence.docx_renderer import render_cards_docx
from debate_core.evidence.format_profile import load_format_profiles
from debate_core.evidence.manifest import CardManifest
from debate_core.integrations.models.prompt_registry import PromptRegistry
from debate_core.retrieval.access import AccessEvidence
from debate_core.retrieval.passage_check import (
    MissingCount,
    MissingText,
    PassageCheck,
    PassageCounts,
    TextKind,
)
from debate_core.testing.builders import build_candidate_result, build_provider_status, build_search
from debate_core.testing.contracts.cut_job_store import CREATED_AT, DAY, JOB_ID, a_cut_job, reserve
from debate_core.testing.fakes.cut_jobs import InMemoryCutJobStore, InMemoryCutResultStore
from debate_core.testing.fakes.model_router import ScriptedModelRouter

pytestmark = pytest.mark.anyio

TOPIC: Final = "ld-2027-jan-feb-military-ai"
PROFILE: Final = load_format_profiles(REPOSITORY_ROOT / "config" / "format_profiles")["team-default"]
LINK: Final = "https://news.example/article"
VERIFYING, UNVERIFYING = "news-article", "government-press-release"
"""Card-world pages: one whose card verifies with the router's answers, and one that names no author."""
CITE: Final = CardFailureReason.CITATION_UNVERIFIED
LINK_FIELD: Final = ("canonical_url",)
"""The one required part of a cite that is never a gap."""
PASSAGE: Final = tuple(reason for reason in CardFailureReason if reason is not CITE)
"""Every reason that is about more than the cite, one added later included."""


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


def url(name: str) -> str:
    return f"https://{name}.example/article"


@dataclass(frozen=True)
class Refused:
    """A page that gives no snapshot, and the fetch error that says why."""

    status: AccessStatus = AccessStatus.PAYWALLED
    fetch_error: str | None = None
    in_pdf: bool = False
    http: int | None = None


class FailingFor:
    """Real cuts of pages that do not verify, each failing for the reasons a test names. Every reason's words
    are the other kind's, so nothing that reads them can pass."""

    def __init__(self, cutting: Cutting, reasons: Sequence[Sequence[CardFailureReason]]) -> None:
        self._cutting = cutting
        self._reasons = iter(reasons)

    async def cut_card(self, request: CutRequest) -> CutResult:
        result = await self._cutting.cut_card(request)
        return replace(result, reasons=tuple(_failure_for(reason) for reason in next(self._reasons)))


class PartsNobodyConfirmed:
    """A citation service whose nth cite states the nth fields only as a guess, so the verifier refuses it."""

    def __init__(self, citations: CitationService, unconfirmed: Sequence[Sequence[str]]) -> None:
        self._resolve = citations.resolve
        self._unconfirmed = iter(unconfirmed)

    async def resolve(self, *args: Any, **named: Any) -> CitationResolution:
        found = await self._resolve(*args, **named)
        guesses = {
            name: getattr(found.citation, name).evolve(source=CitationFieldSource.HEURISTIC, verified=False)
            for name in next(self._unconfirmed, ())
        }
        return replace(found, citation=found.citation.evolve(**guesses))


class ReadsAPageForEachCite:
    """Real cuts that each first ask for a page of their own, as an arXiv paper's does (`v1-e42-t33`)."""

    def __init__(self, cutting: Cutting, pages: CitePages, asked: list[bool]) -> None:
        self._cutting = cutting
        self._pages = pages
        self._asked = asked

    async def cut_card(self, request: CutRequest) -> CutResult:
        try:
            await self._pages.fetch(f"https://abstract.example/{request.snapshot_id}")
        except CitePageUnavailable:
            self._asked.append(False)
        else:
            self._asked.append(True)
        return await self._cutting.cut_card(request)


class AnyPage:
    """Cite pages where every address answers."""

    def saved(self, url: str) -> CitePage | None:
        return None

    async def fetch(self, url: str, *, once: bool = False) -> CitePage:
        return CitePage(url, "text/html", CREATED_AT, b"a page")

    def keep(self, page: CitePage) -> None:
        return None


class CredentialsNobodyConfirmed:
    """Real cuts whose cite shows credentials a model wrote, as `cite.choose` leaves them."""

    def __init__(self, cutting: Cutting) -> None:
        self._cutting = cutting

    async def cut_card(self, request: CutRequest) -> CutResult:
        result = await self._cutting.cut_card(request)
        credentials = CitationField[str](
            value="professor of stone", source=CitationFieldSource.MODEL, raw="professor of stone"
        )
        names = result.card.citation.authors.value or ()
        dated = tuple(DatedCredential(credentials="professor of stone", author=name) for name in names)
        cite = result.card.citation.evolve(author_credentials=credentials, credentials_dated=dated)
        return replace(result, card=result.card.evolve(citation=cite))


def _failure_for(reason: CardFailureReason) -> CardFailure:
    if reason is CITE:
        return CardFailure(reason, "SPAN_MISMATCH: the passage is not in the article", fields=("authors",))
    return CardFailure(reason, "CITATION_UNVERIFIED: a required cite field is not verified: authors")


@dataclass
class Stage:
    """Everything one test sets, and everything its job did."""

    pages: Mapping[str, str | Refused] = field(default_factory=lambda: {"news": VERIFYING})
    """What each found page is, in rank order."""
    router: EveryPageRouter = field(default_factory=EveryPageRouter)
    asked_again: ModelRouter | None = None
    """When set, it answers instead, in `card.markup` 1.1.0's offsets."""
    asks_again: bool = True
    """Whether a card with every word underlined is then asked about again."""
    search_status: SearchStatus = SearchStatus.COMPLETE
    spent: float | None = 0.25
    spent_by_article: Sequence[float] = ()
    """When set, what the job has spent before its first article, by the end of it, and so on."""
    money: MoneyForACard | None = MoneyForACard(limit_usd=0.75, least_usd=0.3)
    card_types: frozenset[CardType] = frozenset()
    now: datetime = CREATED_AT + timedelta(seconds=3)
    each_fetch_takes: timedelta = timedelta(0)
    search_takes: timedelta = timedelta(0)
    calls: tuple[ProviderStatus, ...] = ()
    """What the search records of its sources' calls."""
    open_error: Exception | None = None
    search_error: Exception | None = None
    failing_for: Sequence[Sequence[CardFailureReason]] | None = None
    """When set, why each cut's card is UNVERIFIED, in the order they are cut."""
    credentials_unconfirmed: bool = False
    unconfirmed: Sequence[Sequence[str]] = ()
    """The cite fields each cut's page only guesses at, in the order they are cut."""
    asks_for_credentials: bool = False
    """Whether each cite's credentials are asked for, as a web cut's will be (`v1-e42-t10`)."""
    cites_have_pages: bool = False
    """Whether each cut asks for a page for its cite."""
    pages_asked: list[bool] = field(default_factory=list[bool])
    """For each of those, whether the job let it be asked for."""

    opened: int = 0
    closed: int = 0
    readings: list[tuple[str, str]] = field(default_factory=list[tuple[str, str]])
    searches: list[SearchRequest] = field(default_factory=list[SearchRequest])
    fetched: list[str] = field(default_factory=list[str])
    records: list[AuditRecord] = field(default_factory=list[AuditRecord])
    audit_failing: bool = False
    passages: PassageChecker | None = None
    off_after: int | None = None
    """How many articles are fetched before the coach turns cutting off."""
    kept: int | None = None
    """How many of `pages` the search keeps: the rest are its `further_ranked`. None keeps them all."""

    def turn_off_after(self, fetched: int) -> None:
        if self.off_after == fetched:
            self.jobs.turn(on=False, at=self.now)

    def __post_init__(self) -> None:
        self.jobs = InMemoryCutJobStore()
        self.results = InMemoryCutResultStore()
        self.runner = CutJobRunner(
            jobs=self.jobs,
            results=self.results,
            audit=self,
            clock=lambda: self.now,
            open_pipeline=self.open_pipeline,
        )
        self.world: CardWorld | None = None

    async def run(self, job: CutJob | None = None) -> CutJob:
        """Run `job` to its end and return it as the table holds it."""
        reserve(self.jobs, job or a_cut_job())
        self.turn_off_after(0)
        await self.runner.run(JOB_ID)
        return self.jobs.jobs[JOB_ID]

    @asynccontextmanager
    async def open_pipeline(
        self,
        *,
        watch: Callable[[ModelRouter], ModelRouter],
        watch_pages: Callable[[CitePages], CitePages],
    ) -> AsyncGenerator[CutPipeline]:
        self.opened += 1
        if self.open_error is not None:
            raise self.open_error
        router = watch(self.router if self.asked_again is None else self.asked_again)
        self.world = CardWorld(
            router,
            selector=(
                CardSelector(
                    StructuredOutputGuard(router, PromptRegistry.load(REPOSITORY_ROOT / "prompts")),
                    markup_version="1.1.0",
                    mark_again_version="1.0.0" if self.asks_again else None,
                )
                if self.asked_again is not None
                else None
            ),
            passages=self.passages,
        )
        if self.asks_for_credentials:
            asking = CitationService(
                articles=self.world.articles,
                snapshots=self.world.snapshots,
                edit_log=self.world.edit_log,
                chooser=CiteChooser(guard=StructuredOutputGuard(router, self.world.registry)),
                credentials_only=True,
                linked_pages=False,
            )
            self.world.service.resolve = asking.resolve  # pyright: ignore[reportAttributeAccessIssue]
        if self.unconfirmed:
            guessed = PartsNobodyConfirmed(self.world.service, self.unconfirmed)
            self.world.service.resolve = guessed.resolve  # pyright: ignore[reportAttributeAccessIssue]
        cutting: Cutting = self.world.card_service
        if self.failing_for is not None:
            cutting = FailingFor(cutting, self.failing_for)
        elif self.credentials_unconfirmed:
            cutting = CredentialsNobodyConfirmed(cutting)
        if self.cites_have_pages:
            cutting = ReadsAPageForEachCite(cutting, watch_pages(AnyPage()), self.pages_asked)
        try:
            yield CutPipeline(
                topics=SearchTopics(known=(TOPIC,)),
                reading=self,
                searching=self,
                fetching=self,
                cutting=cutting,
                export=self.export(),
                profile=PROFILE,
                spend=self,
                money=self.money,
                card_types=self.card_types,
                short_text_characters=2500,
            )
        finally:
            self.closed += 1

    def export(self) -> ExportService:
        assert self.world is not None
        return ExportService(
            articles=self.world.articles, clock=self.world.clock, render_docx=render_cards_docx
        )

    # The stand-ins ------------------------------------------------------------------------------

    def record(self, record: AuditRecord) -> None:
        if self.audit_failing:
            raise StoreUnavailable("PutLogEvents", "the audit log", "told to fail")
        self.records.append(record)

    def usd(self) -> float | None:
        if self.spent_by_article:
            return self.spent_by_article[min(len(self.fetched), len(self.spent_by_article) - 1)]
        return self.spent

    async def read(self, sentence: str, *, topic_id: str) -> ClaimReading:
        self.readings.append((sentence, topic_id))
        return ClaimReading(sentence=sentence, queries=("one query", "another query"))

    async def search(self, request: SearchRequest) -> SearchOutcome:
        self.searches.append(request)
        self.now += self.search_takes
        if self.search_error is not None:
            raise self.search_error
        ranked = tuple(
            RankedCandidate.model_construct(
                candidate=build_candidate_result(url=url(name), title=f"Title of {name}"), rank=rank
            )
            for rank, name in enumerate(self.pages, start=1)
        )
        return SearchOutcome(
            search=build_search(status=self.search_status),
            provider_statuses=self.calls,
            candidates=(),
            results=(),
            provider_health=(),
            ranked_candidates=ranked[: self.kept],
            further_ranked=ranked[self.kept :] if self.kept is not None else (),
        )

    async def retrieve(self, url: str) -> FetchReport:
        self.fetched.append(url)
        self.now += self.each_fetch_takes
        self.turn_off_after(len(self.fetched))
        page = self.pages[url.removeprefix("https://").split(".")[0]]
        if isinstance(page, Refused):
            return FetchReport.model_construct(
                access_status=page.status,
                reason=f"{url} refused",
                evidence=AccessEvidence(
                    status_code=page.http, fetch_error=page.fetch_error, article_in_pdf=page.in_pdf
                ),
                fetched=True,
                snapshot=None,
            )
        assert self.world is not None
        snapshot = (await self.world.add_page(page)).snapshot
        return FetchReport.model_construct(
            access_status=AccessStatus.ACCESSIBLE,
            reason="read",
            evidence=None,
            fetched=True,
            snapshot=SnapshotSummary.model_construct(
                snapshot_id=snapshot.snapshot_id, extractor_version=snapshot.extractor_version
            ),
        )


# ------------------------------------------------------------------------------------------------
# A verified card
# ------------------------------------------------------------------------------------------------


async def test_a_web_cut_never_goes_on_to_the_results_past_the_ones_its_search_keeps() -> None:
    """v1-e43-t13 is `find`'s: a web cut tries what the search kept, inside its own limits, as before."""
    stage = Stage({"a": Refused(), "b": Refused(), "news": VERIFYING}, kept=2)

    job = await stage.run()

    assert stage.fetched == [url("a"), url("b")]
    assert job.failure is CutFailure.ARTICLE_NOT_READABLE


async def test_a_cut_job_from_a_sentence_ends_with_a_verified_card() -> None:
    stage = Stage()

    job = await stage.run()

    assert (job.state, job.failure, job.cost) == (CutState.DONE, None, CutCost(250_000))
    (card,) = CardManifest.model_validate_json(stage.results.manifests[JOB_ID]).cards
    assert card.verification_status is VerificationStatus.VERIFIED
    assert card.owner_id == WEB_CUT_OWNER_ID
    assert stage.results.documents[JOB_ID].startswith(b"PK")
    assert stage.readings == [(job.sentence, TOPIC)]
    (request,) = stage.searches
    assert (request.query, tuple(request.queries), request.topic_id) == (
        job.sentence,
        ("one query", "another query"),
        TOPIC,
    )
    assert stage.jobs.stages == [
        CutStage.READING_SENTENCE,
        CutStage.SEARCHING,
        CutStage.READING_ARTICLE,
        CutStage.CUTTING,
        CutStage.CHECKING,
    ]
    assert (stage.opened, stage.closed) == (1, 1)


def cite_in(document: bytes, short_cite: str) -> str:
    """The cite as Word shows it: the one paragraph that begins with the short cite."""
    [cite] = [p.text for p in docx.Document(BytesIO(document)).paragraphs if p.text.startswith(short_cite)]
    return cite


async def test_a_web_cards_word_file_has_copy_cards_cite_when_a_field_is_not_confirmed() -> None:
    """The mark is left out of the web's file alone: the page still names the field, from the stored card
    (`v1-e42-t11`), and the coach's own export of the same card still has the mark."""
    stage = Stage(credentials_unconfirmed=True)

    assert (await stage.run()).state is CutState.DONE

    kept = CardManifest.model_validate_json(stage.results.manifests[JOB_ID])
    (card,) = kept.cards
    page = FinishedCard.of(card, kept.snapshots[0])
    assert (card.verification_status, page.unconfirmed) == (
        VerificationStatus.VERIFIED,
        ("author_credentials",),
    )
    coachs = await stage.export().export_docx([card], profile=PROFILE)
    assert cite_in(coachs, page.short_cite) == f"{page.cite} [credentials unverified]"
    assert cite_in(stage.results.documents[JOB_ID], page.short_cite) == page.cite


NEWS_CITE: Final = (
    'Whitfield 26 [Dana Whitfield; "Scientists Say Mammoth Revival Is Years Away"; The Daily Meridian; '
    "September 14, 2026; https://www.dailymeridian.example/science/2026/09/14/mammoth-revival-years-away; "
    "accessed October 26, 2026]"
)
"""The page's whole cite, as `tests/fixtures/citation/news-article.expected.json` gives its parts."""
NAMED_IN_IT: Final = {
    "authors": ("Dana Whitfield", "[ADD AUTHOR]"),
    "title": ("Scientists Say Mammoth Revival Is Years Away", "[ADD TITLE]"),
    "publication": ("The Daily Meridian", "[ADD PUBLICATION]"),
    "published_at": ("September 14, 2026", "[ADD DATE]"),
}
"""Each part that can be a gap: what the page's cite says, and what the marked cite says in its place."""


@pytest.mark.parametrize(
    ("gaps", "short_cite"),
    [
        (("authors",), "[ADD AUTHOR] 26"),
        (("title",), "Whitfield 26"),
        (("publication",), "Whitfield 26"),
        (("published_at",), "Whitfield [ADD YEAR]"),
        (("authors", "title", "publication", "published_at"), "[ADD AUTHOR] [ADD YEAR]"),
    ],
    ids=["author", "title", "publication", "date", "all-four"],
)
async def test_a_cut_job_whose_card_lacks_only_parts_of_its_cite_gives_it_with_their_marks(
    gaps: tuple[str, ...], short_cite: str
) -> None:
    """The coach's decision of 2026-12-28 (`v1-e42-t26`). The page guesses each part, and no guess is kept."""
    stage = Stage(unconfirmed=[gaps])
    expected = NEWS_CITE.replace("Whitfield 26 ", f"{short_cite} ", 1)
    for name in gaps:
        expected = expected.replace(*NAMED_IN_IT[name])

    job = await stage.run()

    assert (job.state, job.failure, job.cite_gaps, job.cost) == (CutState.DONE, None, gaps, CutCost(250_000))
    [record] = stage.records
    assert record.cut_outcome == "DONE"
    kept = CardManifest.model_validate_json(stage.results.manifests[JOB_ID])
    (card,) = kept.cards
    assert card.verification_status is VerificationStatus.UNVERIFIED, "nothing calls it verified"
    assert card.citation.unverified_fields == gaps
    assert all(getattr(card.citation, name) == CitationField() for name in gaps)
    page = FinishedCard.of(card, kept.snapshots[0], cite_gaps=job.cite_gaps)
    assert (page.short_cite, page.cite) == (short_cite, expected)
    shown = [p.text for p in docx.Document(BytesIO(stage.results.documents[JOB_ID])).paragraphs]
    assert shown[:2] == [card.tag, expected], "no banner, and no mark but the cite's own"
    assert "".join(shown[2:]).replace("\n", "") == card.evidence_text.replace("\n", "")


async def test_a_cut_job_keeps_no_name_of_a_withheld_author_beside_their_credentials() -> None:
    """In the stored card and every part of the Word file, its hidden data included (`v1-e42-t10`)."""
    stage = Stage(unconfirmed=[("authors",)], credentials_unconfirmed=True)

    assert (await stage.run()).cite_gaps == ("authors",)

    with zipfile.ZipFile(BytesIO(stage.results.documents[JOB_ID])) as parts:
        file = "".join(parts.read(name).decode() for name in parts.namelist())
    written = {"stored card": stage.results.manifests[JOB_ID].decode(), "Word file": file}
    named = ("Dana Whitfield", "professor of stone")
    assert [(where, name) for where, text in written.items() for name in named if name in text] == []


async def test_a_cut_job_from_a_link_reads_no_sentence_and_searches_nothing() -> None:
    stage = Stage()

    job = await stage.run(a_cut_job(link=LINK))

    assert job.state is CutState.DONE
    assert (stage.readings, stage.searches) == ([], [])
    assert stage.fetched == [LINK]
    assert stage.router.prompts == ["card.select", "card.markup"]


async def test_a_cut_job_goes_on_to_the_next_article_until_one_card_verifies() -> None:
    """Also past one whose card has a gap in its cite: a verified card always wins (`v1-e42-t26`)."""
    stage = Stage({"wall": Refused(), "release": UNVERIFYING, "news": VERIFYING, "unused": VERIFYING})

    job = await stage.run()

    assert (job.state, job.cite_gaps) == (CutState.DONE, ())
    (card,) = CardManifest.model_validate_json(stage.results.manifests[JOB_ID]).cards
    assert card.verification_status is VerificationStatus.VERIFIED
    assert stage.fetched == [url("wall"), url("release"), url("news")]


async def test_a_cut_job_goes_on_past_an_article_that_does_not_support_the_sentence() -> None:
    stage = Stage({"a": VERIFYING, "b": VERIFYING}, EveryPageRouter(tangential={1}))

    job = await stage.run()

    assert job.state is CutState.DONE
    assert stage.router.prompts == ["card.select", "card.select", "card.markup"]


class TwoBoxesAreMissing:
    def check(self, raw: bytes, *, content_type: str | None, text: str, start: int, end: int) -> PassageCheck:
        box = MissingText(TextKind.BOX, 104, "the page's own words")
        return PassageCheck(missing=(box, box))


async def test_a_cut_jobs_record_says_how_much_its_card_goes_past_and_none_of_the_words() -> None:
    stage = Stage(passages=TwoBoxesAreMissing())

    job = await stage.run()

    assert job.state is CutState.DONE
    assert job.passage == PassageCounts(missing=(MissingCount(TextKind.BOX, 2, 208),))


async def test_a_cut_jobs_files_are_kept_before_the_job_says_it_is_done() -> None:
    stage = Stage(passages=TwoBoxesAreMissing())
    stage.results.failing = {"write"}

    job = await stage.run()

    assert (job.state, job.failure) == (CutState.FAILED, CutFailure.INTERNAL_ERROR)
    assert job.cost == CutCost(250_000), "what was spent is still recorded"
    assert (job.passage, job.every_word_underlined, job.joins_distant_parts) == (None, None, None), (
        "it has no card to say anything about"
    )


# ------------------------------------------------------------------------------------------------
# A second delivery
# ------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("case", ["running", "done", "failed", "not-started", "too-old", "unknown"])
async def test_a_second_delivery_of_a_cut_job_opens_nothing(case: str) -> None:
    stage = Stage()
    if case != "unknown":
        reserve(stage.jobs, a_cut_job())
    if case == "too-old":
        stage.now = CREATED_AT + timedelta(minutes=11)
    elif case == "running":
        stage.jobs.claim(JOB_ID, claim_id="the first delivery", now=stage.now)
    elif case == "not-started":
        end = CutJobEnd(at=stage.now, cost=CutCost(0), failure=CutFailure.COULD_NOT_START)
        assert stage.jobs.fail_unstarted(a_cut_job(), end=end), "closed because its start was refused"
    elif case in {"done", "failed"}:
        stage.pages = {"news": VERIFYING if case == "done" else Refused()}
        await stage.runner.run(JOB_ID)
    before = stage.jobs.jobs.get(JOB_ID)
    opened, prompts, records = stage.opened, list(stage.router.prompts), list(stage.records)

    assert await stage.runner.run(JOB_ID) is None

    assert stage.opened == opened, "nothing is opened: no key read, no search, no model"
    assert stage.router.prompts == prompts
    assert stage.records == records
    assert stage.jobs.jobs.get(JOB_ID) == before


async def test_a_cut_job_whose_claim_cannot_be_tried_opens_nothing() -> None:
    stage = Stage()
    stage.jobs.failing = {"claim"}

    with pytest.raises(StoreUnavailable):
        await stage.run()

    assert stage.opened == 0


# ------------------------------------------------------------------------------------------------
# Named failures
# ------------------------------------------------------------------------------------------------

UNAVAILABLE = ProviderUnavailable("bedrock", "no answer")
REFUSED = NotFound("snapshot", "told to fail")
OVER = BudgetExceededError(
    limit_name="per-run", limit_usd=0.75, spent_usd=0.25, ceiling_usd=0.6, model_id="a-model"
)
"""The job's own limit has no room for a call of this size, and has room for a shorter article's."""
TOO_LITTLE_AFTER_TWO: Final = (0.0, 0.25, 0.5)
"""What is spent, so that after the second article less is left than any card needs."""
ANTHROPIC = ModelProvider.ANTHROPIC_API.value
DECLINED = ModelDeclined("card.select", "1.0.0", "declined")


def no_passage() -> ScriptedModelRouter:
    """A model whose choice of a passage is refused, and refused again after its one repair."""
    return ScriptedModelRouter([{}, {}])


@pytest.mark.parametrize(
    ("stage", "job", "failure", "cost"),
    [
        (Stage({}), a_cut_job(), CutFailure.NO_ARTICLE_FOUND, 250_000),
        (Stage({}, search_status=SearchStatus.PARTIAL), a_cut_job(), CutFailure.SEARCH_UNAVAILABLE, 250_000),
        (Stage({}, search_status=SearchStatus.FAILED), a_cut_job(), CutFailure.SEARCH_UNAVAILABLE, 250_000),
        (Stage({"a": Refused(), "b": Refused()}), a_cut_job(), CutFailure.ARTICLE_NOT_READABLE, 250_000),
        (
            Stage({"a": VERIFYING}, unconfirmed=[LINK_FIELD]),
            a_cut_job(),
            CutFailure.CITE_NOT_CONFIRMED,
            250_000,
        ),
        (Stage({"a": UNVERIFYING}), a_cut_job(), None, 250_000),
        (Stage(asked_again=no_passage()), a_cut_job(), CutFailure.NO_VERIFIED_CARD, None),
        (
            Stage({"a": UNVERIFYING}, asked_again=no_passage()),
            a_cut_job(),
            CutFailure.NO_VERIFIED_CARD,
            None,
        ),
        (Stage({"news": Refused()}), a_cut_job(link=LINK), CutFailure.ARTICLE_NOT_READABLE, 250_000),
        (
            Stage({"news": Refused(AccessStatus.ERROR, "non_public_address")}),
            a_cut_job(link=LINK),
            CutFailure.LINK_NOT_ALLOWED,
            250_000,
        ),
        (
            Stage({"news": Refused(AccessStatus.ERROR, in_pdf=True)}),
            a_cut_job(link=LINK),
            CutFailure.ARTICLE_IN_PDF,
            250_000,
        ),
        (
            Stage({"a": Refused(AccessStatus.ERROR, in_pdf=True)}),
            a_cut_job(),
            CutFailure.ARTICLE_NOT_READABLE,
            250_000,
        ),
        (
            Stage({"a": Refused(AccessStatus.ERROR, "non_public_address")}),
            a_cut_job(),
            CutFailure.ARTICLE_NOT_READABLE,
            250_000,
        ),
        (
            Stage(router=EveryPageRouter(tangential={1})),
            a_cut_job(link=LINK),
            CutFailure.ARTICLE_DOES_NOT_SUPPORT,
            250_000,
        ),
        (
            Stage(
                {"wall": Refused(), "news": VERIFYING, "again": VERIFYING},
                EveryPageRouter(tangential={1, 2}),
            ),
            a_cut_job(),
            CutFailure.ARTICLE_DOES_NOT_SUPPORT,
            250_000,
        ),
        (
            Stage(
                {"a": VERIFYING, "b": VERIFYING}, EveryPageRouter(tangential={1}), unconfirmed=[LINK_FIELD]
            ),
            a_cut_job(),
            CutFailure.CITE_NOT_CONFIRMED,
            250_000,
        ),
        (
            Stage({"a": VERIFYING, "b": VERIFYING}, EveryPageRouter(tangential={1}, refuse={2: REFUSED})),
            a_cut_job(),
            CutFailure.NO_VERIFIED_CARD,
            None,
        ),
        (
            Stage(router=EveryPageRouter(refuse={1: UNAVAILABLE})),
            a_cut_job(),
            CutFailure.MODEL_UNAVAILABLE,
            None,
        ),
        (Stage(router=EveryPageRouter(refuse={1: OVER})), a_cut_job(), CutFailure.LIMIT_REACHED, 250_000),
        (Stage(each_fetch_takes=timedelta(minutes=13)), a_cut_job(), CutFailure.TOOK_TOO_LONG, 250_000),
        (
            Stage(card_types=frozenset()),
            a_cut_job(card_type=CardType.LINK),
            CutFailure.CARD_TYPE_NOT_OFFERED,
            250_000,
        ),
        (Stage(open_error=ValueError("x")), a_cut_job(), CutFailure.INTERNAL_ERROR, 0),
        (Stage(search_error=ValueError("x")), a_cut_job(), CutFailure.INTERNAL_ERROR, 250_000),
        (Stage(spent=None), a_cut_job(), None, None),
    ],
    ids=[
        "nothing-found",
        "nothing-found-by-the-providers-that-answered",
        "no-provider-answered",
        "every-article-refused",
        "the-link-not-confirmed",
        "only-the-author-not-confirmed",
        "no-passage",
        "no-passage-and-the-cite-not-confirmed",
        "link-behind-a-paywall",
        "link-to-a-private-address",
        "link-to-a-page-with-its-article-in-a-pdf",
        "found-page-with-its-article-in-a-pdf",
        "found-article-at-a-private-address",
        "link-that-does-not-support-the-sentence",
        "every-article-read-does-not-support-the-sentence",
        "one-does-not-support-it-and-ones-cite-is-not-confirmed",
        "one-does-not-support-it-and-one-could-not-be-cut",
        "model-did-not-answer",
        "over-the-jobs-limit",
        "out-of-time",
        "card-type",
        "pipeline-did-not-open",
        "search-broke",
        "unreadable-spend",
    ],
)
async def test_a_cut_job_ends_by_name_with_its_cost(
    stage: Stage, job: CutJob, failure: CutFailure | None, cost: int | None
) -> None:
    ended = await stage.run(job)

    assert ended.failure is failure
    assert ended.state is (CutState.DONE if failure is None else CutState.FAILED)
    assert ended.cost == CutCost(cost)
    assert (JOB_ID in stage.results.manifests) is (failure is None)
    (record,) = stage.records
    assert record == AuditRecord(
        time=stage.now,
        action=AuditAction.CUT_FINISHED,
        actor_role=job.owner_role,
        actor_subject=job.owner,
        cut_job=JOB_ID,
        cut_input=(CutInput.SENTENCE if job.link is None else CutInput.LINK).value,
        cut_outcome="DONE" if failure is None else failure.value,
        cut_cost_microusd=cost,
        cut_cost_unknown=cost is None,
    )


@pytest.mark.parametrize(
    ("link", "failing_for", "failure"),
    [
        (LINK, [[CITE]], CutFailure.CITE_NOT_CONFIRMED),
        *((LINK, [[reason]], CutFailure.NO_VERIFIED_CARD) for reason in PASSAGE),
        *((LINK, [[reason, CITE]], CutFailure.NO_VERIFIED_CARD) for reason in PASSAGE),
        (LINK, [[CITE, PASSAGE[0]]], CutFailure.NO_VERIFIED_CARD),
        (None, [[CITE], [PASSAGE[0]]], CutFailure.CITE_NOT_CONFIRMED),
        (None, [[PASSAGE[0]], [CITE]], CutFailure.CITE_NOT_CONFIRMED),
        (None, [[PASSAGE[0]], [PASSAGE[1], CITE]], CutFailure.NO_VERIFIED_CARD),
    ],
)
async def test_a_cut_job_says_the_cite_was_not_confirmed_when_one_card_failed_for_nothing_else(
    link: str | None, failing_for: list[list[CardFailureReason]], failure: CutFailure
) -> None:
    """By the reasons' codes and never their words. Either ending counts, costs and keeps the same.

    Each page names no author, which alone would be a gap to mark (`v1-e42-t26`): a card that fails for any
    other reason, or whose link nobody confirmed, is still no card.
    """
    pages = {"news": UNVERIFYING} if link else {"a": UNVERIFYING, "b": UNVERIFYING}
    links = [LINK_FIELD] * 2 if failure is CutFailure.CITE_NOT_CONFIRMED else ()
    stage = Stage(pages, failing_for=failing_for, unconfirmed=links)

    job = await stage.run(a_cut_job(link=link))

    assert (job.state, job.failure, job.cost) == (CutState.FAILED, failure, CutCost(250_000))
    assert len(stage.fetched) == len(failing_for)
    assert (stage.results.manifests, stage.results.documents) == ({}, {}), (
        "no card, whole or in part, is kept"
    )
    assert (job.passage, job.every_word_underlined, job.joins_distant_parts) == (None, None, None)
    tally = stage.jobs.team_day(DAY)[0]
    assert (tally.cuts, tally.committed_microusd, tally.declined) == (1, 250_000, 0)


def refusing_the_second(refusal: Exception, **changes: Any) -> dict[str, Any]:
    return {"router": EveryPageRouter(refuse={2: refusal}), **changes}


@pytest.mark.parametrize(
    ("changes", "stop"),
    [
        (lambda: {"off_after": 1}, CutFailure.CUTTING_OFF),
        (
            lambda: refusing_the_second(OVER, spent_by_article=TOO_LITTLE_AFTER_TWO),
            CutFailure.LIMIT_REACHED,
        ),
        (lambda: refusing_the_second(DECLINED), CutFailure.MODEL_DECLINED),
        (
            lambda: refusing_the_second(
                ModelSpendLimitReached(ANTHROPIC, "a-model", "billing_error", "no more")
            ),
            CutFailure.MODEL_LIMIT_REACHED,
        ),
        (
            lambda: refusing_the_second(ModelAccessDenied(ANTHROPIC, "a-model", "no key")),
            CutFailure.MODEL_NOT_SET_UP,
        ),
        (
            lambda: refusing_the_second(ProviderUnavailable(ANTHROPIC, "down")),
            CutFailure.MODEL_UNAVAILABLE,
        ),
        (lambda: {"each_fetch_takes": timedelta(minutes=4)}, CutFailure.TOOK_TOO_LONG),
    ],
    ids=[
        "turned-off",
        "over-the-jobs-limit",
        "declined",
        "spend-limit",
        "no-key",
        "no-answer",
        "out-of-time",
    ],
)
async def test_a_cut_job_stopped_after_a_card_with_a_gap_gives_it_and_counts_and_costs_as_the_stop_did(
    changes: Callable[[], dict[str, Any]], stop: CutFailure, caplog: pytest.LogCaptureFixture
) -> None:
    """Beside the same job whose card has no confirmed link: it has no card, and says what stopped it. With no
    card, the job's own spending limit gives the day's count back (`v1-e42-t25`)."""
    caplog.set_level(logging.INFO)
    pages = {name: VERIFYING for name in ("a", "b", "c")}
    without = Stage(pages, unconfirmed=[LINK_FIELD] * 3, **changes())
    stopped = await without.run()
    assert (stopped.state, stopped.failure) == (CutState.FAILED, stop)
    assert "card.markup" in without.router.prompts, "the first article's card was cut"
    caplog.clear()

    stage = Stage(pages, unconfirmed=[("published_at",)] * 3, **changes())
    job = await stage.run()

    assert (job.state, job.failure, job.cite_gaps) == (CutState.DONE, None, ("published_at",))
    assert stage.fetched == without.fetched, "it goes no further than the stop let it"
    assert job.cost == stopped.cost
    came_back = int(stop is CutFailure.LIMIT_REACHED)
    assert {tally.cuts for tally in without.jobs.tallies.values()} == {1 - came_back}
    assert stage.jobs.tallies == {
        when: replace(tally, cuts=1) for when, tally in without.jobs.tallies.items()
    }
    assert [record.cut_outcome for record in stage.records] == ["DONE"]
    assert f"was stopped, {stop.value}, after a card with a gap" in caplog.text


# A sentence's cut goes on past an article too long for its limit (v1-e42-t34)


FIVE_GOOD: Final = {name: VERIFYING for name in ("a", "b", "c", "d", "e")}
NO_LINK: Final[dict[str, Any]] = {"unconfirmed": [LINK_FIELD] * 3}


@pytest.mark.parametrize(
    "stage",
    [
        Stage({"a": VERIFYING}, EveryPageRouter(refuse={1: OVER})),
        Stage({"wall": Refused(), "a": VERIFYING}, EveryPageRouter(refuse={1: OVER})),
        Stage({"a": VERIFYING, "wall": Refused()}, EveryPageRouter(refuse={1: OVER})),
        Stage({"a": VERIFYING, "b": VERIFYING}, EveryPageRouter(refuse={1: OVER}, tangential={2})),
        Stage({"a": VERIFYING, "b": VERIFYING}, EveryPageRouter(refuse={1: OVER}), **NO_LINK),
        Stage({"a": VERIFYING, "b": VERIFYING}, EveryPageRouter(refuse={1: OVER, 2: REFUSED}), spent=0.1),
    ],
    ids=["alone", "after-a-paywall", "before-a-paywall", "no-support", "no-confirmed-link", "not-cut"],
)
async def test_a_cut_job_with_no_card_that_passed_one_article_over_ends_at_its_limit(stage: Stage) -> None:
    """Whatever the other articles came to. The day's count comes back and the dollars stay."""
    job = await stage.run()

    assert (job.state, job.failure) == (CutState.FAILED, CutFailure.LIMIT_REACHED)
    assert stage.fetched == [url(name) for name in stage.pages], "every article was tried"
    tally = stage.jobs.team_day(DAY)[0]
    assert job.cost is not None
    spent = 750_000 if job.cost.microusd is None else job.cost.microusd
    assert (tally.cuts, tally.committed_microusd) == (0, spent)


@pytest.mark.parametrize(
    ("changes", "failure"),
    [
        ({"router": EveryPageRouter(refuse={1: OVER, 2: DECLINED})}, CutFailure.MODEL_DECLINED),
        ({"router": EveryPageRouter(refuse={1: OVER}), "off_after": 1}, CutFailure.CUTTING_OFF),
        (
            {"router": EveryPageRouter(refuse={1: OVER}), "each_fetch_takes": timedelta(minutes=9)},
            CutFailure.TOOK_TOO_LONG,
        ),
    ],
    ids=["declined", "turned-off", "out-of-time"],
)
async def test_what_ends_a_cut_job_after_it_passed_one_article_over_still_names_it(
    changes: dict[str, Any], failure: CutFailure
) -> None:
    stage = Stage({"a": VERIFYING, "b": VERIFYING, "c": VERIFYING}, **changes)

    job = await stage.run()

    assert job.failure is failure
    assert url("c") not in stage.fetched
    assert stage.jobs.team_day(DAY)[0].cuts == 1


@pytest.mark.parametrize(
    ("changes", "failure"),
    [
        ({"router": EveryPageRouter(tangential={1, 2, 3})}, CutFailure.ARTICLE_DOES_NOT_SUPPORT),
        (
            {"router": EveryPageRouter(tangential={1}), "each_fetch_takes": timedelta(minutes=9)},
            CutFailure.TOOK_TOO_LONG,
        ),
        ({"router": EveryPageRouter(tangential={1}), "off_after": 1}, CutFailure.CUTTING_OFF),
    ],
    ids=["three-articles-cut", "out-of-time", "turned-off"],
)
async def test_a_cut_job_another_limit_ends_does_not_blame_the_money_it_has_left(
    changes: dict[str, Any], failure: CutFailure
) -> None:
    """Less is left than any card needs, and it would have ended there anyway."""
    fetches = 3 if failure is CutFailure.ARTICLE_DOES_NOT_SUPPORT else 1
    stage = Stage(FIVE_GOOD, spent_by_article=[0.0] * fetches + [0.7], **changes)

    job = await stage.run()

    assert (job.failure, len(stage.fetched)) == (failure, fetches)


def test_money_for_a_card_is_left_up_to_the_last_cent_it_needs() -> None:
    money = MoneyForACard(limit_usd=0.75, least_usd=0.25)

    assert [money.is_left(spent) for spent in (0.0, 0.5, 0.500001, 2.0)] == [True, True, False, False]
    assert money.is_left(None), "the guard itself refuses a call when the spend can't be read"


async def test_a_cut_job_that_breaks_after_a_card_with_a_gap_still_ends_as_our_own_error() -> None:
    """What broke is not known, so nothing it had is kept. It is not one of the stops."""
    broken = Stage(
        {"a": VERIFYING, "b": VERIFYING},
        EveryPageRouter(refuse={2: ValueError("x")}),
        unconfirmed=[("published_at",)],
    )

    job = await broken.run()

    assert (job.failure, job.cite_gaps, broken.results.manifests) == (CutFailure.INTERNAL_ERROR, (), {})


async def test_a_declined_cut_job_whose_card_with_a_gap_cannot_be_kept_still_counts_as_declined() -> None:
    stage = Stage(
        {"a": VERIFYING, "b": VERIFYING}, unconfirmed=[("published_at",)], **refusing_the_second(DECLINED)
    )
    stage.results.failing.add("write")

    job = await stage.run()

    assert (job.failure, job.cite_gaps) == (CutFailure.INTERNAL_ERROR, ())
    assert stage.jobs.team_day(DAY)[0].declined == 1


async def test_a_cut_job_on_an_unknown_topic_asks_nobody_anything() -> None:
    stage = Stage()

    job = await stage.run(_with_topic("not-a-topic"))

    assert job.failure is CutFailure.UNKNOWN_TOPIC
    assert (stage.readings, stage.searches, stage.fetched, stage.router.prompts) == ([], [], [], [])


async def test_a_cut_job_cuts_three_articles_and_no_fourth() -> None:
    """And gives the first one's card when each has a gap in its cite (`v1-e42-t26`)."""
    gaps = [("title",), ("published_at",), ("authors",)]
    stage = Stage({name: VERIFYING for name in ("a", "b", "c", "d", "e")}, unconfirmed=gaps)

    job = await stage.run()

    assert (job.state, job.cite_gaps) == (CutState.DONE, ("title",))
    assert stage.fetched == [url("a"), url("b"), url("c")]


async def test_a_cut_job_fetches_ten_articles_and_no_eleventh() -> None:
    stage = Stage({f"wall-{number}": Refused() for number in range(12)})

    job = await stage.run()

    assert job.failure is CutFailure.ARTICLE_NOT_READABLE
    assert len(stage.fetched) == 10


@pytest.mark.parametrize(
    ("found", "asked", "fetched"),
    [
        ("--------P", [True], 9),
        ("---------P", [False], 10),
        ("P-------P", [True, False], 9),
        ("P-----------", [True], 10),
    ],
    ids=["one-fetch-left", "none-left", "an-earlier-page-took-the-last", "ten-articles-all-the-same"],
)
async def test_a_cut_jobs_cite_page_counts_with_its_articles_and_takes_the_place_of_none(
    found: str, asked: list[bool], fetched: int
) -> None:
    """`v1-e42-t33`. `found` is what the search found: P a paper whose cite has a page, - an article that
    gives no text."""
    pages = {f"n{at}": VERIFYING if kind == "P" else Refused() for at, kind in enumerate(found)}
    stage = Stage(pages, unconfirmed=[("published_at",)] * 2, cites_have_pages=True)

    job = await stage.run()

    assert (job.state, job.cite_gaps) == (CutState.DONE, ("published_at",))
    assert (stage.pages_asked, len(stage.fetched)) == (asked, fetched)


def underlined_to(end: int) -> dict[str, object]:
    """A `card.markup` 1.1.0 answer that underlines the card, paragraph 2 whole, up to `end`."""
    span = {"paragraph": 2, "start_offset": 0, "end_offset": end, "style": "underline", "purpose": None}
    return {"spans": [span], "rationale": "It carries the warrant."}


EVERY_WORD: Final = underlined_to(len(paragraphs_of(VERIFYING)[1]))
ONE_WORD_BARE: Final = underlined_to(paragraphs_of(VERIFYING)[1].rindex(" "))


class SlowMarkup(ScriptedModelRouter):
    """Answers in order, and each `slow` answer, `card.markup`'s by default, arrives 12 and a half minutes
    into the job."""

    stage: Stage
    slow: str = "card.markup"

    async def generate_structured[OutputT: BaseModel](
        self,
        task_class: TaskClass,
        prompt: ModelPrompt,
        schema: type[OutputT],
        params: ModelParams | None = None,
    ) -> ModelResponse[OutputT]:
        response = await super().generate_structured(task_class, prompt, schema, params)
        if prompt.prompt_id == self.slow:
            self.stage.now += timedelta(minutes=12, seconds=30)
        return response


@pytest.mark.parametrize(
    ("slow", "second", "asked"),
    [("card.markup", EVERY_WORD, []), ("card.mark_again", underlined_to(10_000), ["card.mark_again"])],
    ids=["the-second-question", "its-repair"],
)
async def test_a_cut_job_with_no_time_to_ask_again_still_delivers_the_card_it_has(
    slow: str, second: dict[str, object], asked: list[str]
) -> None:
    """v1-e09-t58, the PM's ruling of 2026-12-26: a question about a finished card never costs the card.
    The second question underlines past the card's end, so it needs the repair there is no time for."""
    router = SlowMarkup([EVERY_PAGE_SELECTION, EVERY_WORD, second, ONE_WORD_BARE])
    router.slow = slow
    stage = Stage(asked_again=router)
    router.stage = stage

    job = await stage.run()

    assert [call.prompt.prompt_id for call in router.calls] == ["card.select", "card.markup", *asked]
    assert (job.state, job.failure, job.every_word_underlined) == (CutState.DONE, None, True)
    (card,) = CardManifest.model_validate_json(stage.results.manifests[JOB_ID]).cards
    assert card.verification_status is VerificationStatus.VERIFIED
    assert [(span.start_offset, span.end_offset, span.style) for span in card.spans] == [
        (0, len(card.evidence_text), SpanStyle.UNDERLINE)
    ]


@pytest.mark.parametrize(
    ("first", "second", "asks_again", "slow", "asked", "every_word"),
    [
        (EVERY_WORD, None, False, False, 0, True),
        (ONE_WORD_BARE, None, False, False, 0, False),
        (EVERY_WORD, EVERY_WORD, True, False, 1, True),
        (EVERY_WORD, ONE_WORD_BARE, True, False, 1, False),
        (ONE_WORD_BARE, None, True, False, 0, False),
        (EVERY_WORD, OVER, True, False, 1, True),
        (ONE_WORD_BARE, OVER, True, False, 0, False),
        (EVERY_WORD, ONE_WORD_BARE, True, True, 0, True),
        (ONE_WORD_BARE, EVERY_WORD, True, True, 0, False),
    ],
    ids=[
        "off-every-word",
        "off-one-bare",
        "on-every-word-again",
        "on-one-bare-the-second-time",
        "on-one-bare-at-once",
        "refused-by-the-budget-every-word",
        "refused-by-the-budget-one-bare",
        "out-of-time-every-word",
        "out-of-time-one-bare",
    ],
)
async def test_a_cut_jobs_record_says_whether_every_word_of_its_finished_card_is_underlined(
    first: dict[str, object],
    second: dict[str, object] | Exception | None,
    asks_again: bool,
    slow: bool,
    asked: int,
    every_word: bool,
) -> None:
    """Judged on the card delivered, so it holds whatever became of the second question (`v1-e42-t15`)."""
    answers = [EVERY_PAGE_SELECTION, first, *([] if second is None else [second])]
    router = SlowMarkup(answers) if slow else ScriptedModelRouter(answers)
    stage = Stage(asked_again=router, asks_again=asks_again)
    if isinstance(router, SlowMarkup):
        router.stage = stage

    job = await stage.run()

    assert [call.prompt.prompt_id for call in router.calls].count("card.mark_again") == asked
    assert job.state is CutState.DONE
    assert job.every_word_underlined is every_word


def choosing(*passages: tuple[int, int]) -> dict[str, object]:
    """A `card.select` answer naming whole paragraphs, each passage as (first, last)."""
    named = [
        {"first_paragraph": first, "last_paragraph": last, "start_offset": 0, "end_offset": None}
        for first, last in passages
    ]
    return {**EVERY_PAGE_SELECTION, "passages": named}


FIRST_WORDS_UNDERLINED: Final[dict[str, object]] = {
    "spans": [{"paragraph": 1, "start_offset": 0, "end_offset": 7, "style": "underline", "purpose": None}],
    "rationale": "It carries the warrant.",
}


def an_article_with_gaps(monkeypatch: pytest.MonkeyPatch, *gaps: int) -> None:
    """Every page's text becomes one short paragraph and, for each of `gaps`, a paragraph that puts exactly
    that many characters before the next short one: it, and the two blank lines round it."""
    text = ["Granite is dear."]
    for gap in gaps:
        text += ["x" * (gap - 4), "Granite is dear."]

    def paragraphs(_case: str) -> list[str]:
        return text

    monkeypatch.setattr(card_world, "paragraphs_of", paragraphs)


@pytest.mark.parametrize(
    ("gaps", "chosen", "joins"),
    [
        ((5_000,), [(1, 1), (3, 3)], False),
        ((5_001,), [(1, 1), (3, 3)], True),
        ((5_001,), [(3, 3), (1, 1)], True),
        ((2_500, 2_500, 2_500), [(1, 1), (3, 3), (5, 5), (7, 7)], False),
        ((2_500, 5_001), [(1, 1), (3, 3), (5, 5)], True),
        ((5_001,), [(1, 3)], False),
    ],
    ids=[
        "exactly-5000",
        "5001",
        "5001-named-backwards",
        "small-gaps-that-add-up-to-more",
        "one-far-gap-among-small-ones",
        "one-passage-as-long",
    ],
)
async def test_a_cut_jobs_record_says_whether_its_card_joins_two_distant_parts(
    monkeypatch: pytest.MonkeyPatch, gaps: tuple[int, ...], chosen: list[tuple[int, int]], joins: bool
) -> None:
    """The largest gap between two passages the model named, before they are joined (`v1-e42-t22`)."""
    an_article_with_gaps(monkeypatch, *gaps)
    stage = Stage(asked_again=ScriptedModelRouter([choosing(*chosen), FIRST_WORDS_UNDERLINED]))

    job = await stage.run()

    assert job.state is CutState.DONE
    (card,) = CardManifest.model_validate_json(stage.results.manifests[JOB_ID]).cards
    assert len(card.evidence_text) == sum(gaps) + 16 * (len(gaps) + 1), "the card holds everything between"
    assert job.joins_distant_parts is joins


async def test_a_cut_job_run_twice_gives_a_joined_cards_count_back_once(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    an_article_with_gaps(monkeypatch, 5_001)
    stage = Stage(asked_again=ScriptedModelRouter([choosing((1, 1), (3, 3)), FIRST_WORDS_UNDERLINED]))
    await stage.run()
    once = dict(stage.jobs.tallies)

    assert await stage.runner.run(JOB_ID) is None

    assert stage.jobs.tallies == once
    assert [(tally.cuts, tally.committed_microusd) for tally in once.values()] == [(0, 250_000)] * 3
    assert JOB_ID in stage.results.documents, "the worker still writes the Word file"


async def test_a_cut_jobs_word_file_is_the_same_whatever_its_record_says_of_its_underlining(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """All a reader sees. The file also holds the card's own ids, which are new each time."""
    documents: list[bytes] = []
    for said in (True, False):

        def judged(_card: Card, said: bool = said) -> bool:
            return said

        monkeypatch.setattr(runner, "card_underlines_every_word", judged)
        stage = Stage()
        job = await stage.run()
        assert job.every_word_underlined is said
        with zipfile.ZipFile(BytesIO(stage.results.documents[JOB_ID])) as document:
            documents.append(document.read("word/document.xml"))

    assert documents[0] == documents[1]


async def test_a_cut_job_starts_no_article_after_minute_eight() -> None:
    stage = Stage({"a": Refused(), "b": Refused(), "c": VERIFYING}, each_fetch_takes=timedelta(minutes=4))

    job = await stage.run()

    assert job.failure is CutFailure.TOOK_TOO_LONG
    assert stage.fetched == [url("a"), url("b")]


async def test_a_search_that_took_all_its_seconds_leaves_minute_eight_where_it_was() -> None:
    """The third article would start at 7:50 of the articles' own time, and at 8:05 of the job's."""
    stage = Stage(
        {"a": Refused(), "b": Refused(), "c": VERIFYING},
        search_takes=timedelta(seconds=15),
        each_fetch_takes=timedelta(minutes=3, seconds=55),
    )

    job = await stage.run()

    assert job.failure is CutFailure.TOOK_TOO_LONG
    assert stage.fetched == [url("a"), url("b")]


# ------------------------------------------------------------------------------------------------
# The coach's switch
# ------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("switch", ["off", "unreadable"])
async def test_a_cut_job_asks_nobody_anything_once_cutting_is_off(switch: str) -> None:
    stage = Stage(off_after=0 if switch == "off" else None)
    stage.jobs.failing = {"is_on"} if switch == "unreadable" else set()

    job = await stage.run()

    assert (job.failure, job.cost) == (CutFailure.CUTTING_OFF, CutCost(0))
    assert (stage.opened, stage.router.prompts) == (0, [])
    assert stage.jobs.team_day(DAY)[0].cuts == 0, "the cut is given back"


async def test_a_cut_job_starts_no_further_article_once_cutting_is_off() -> None:
    stage = Stage({"wall": Refused(), "news": VERIFYING}, off_after=1)

    job = await stage.run()

    assert (job.failure, job.cost) == (CutFailure.CUTTING_OFF, CutCost(250_000))
    assert stage.fetched == [url("wall")]


# ------------------------------------------------------------------------------------------------
# What a store's own failures leave
# ------------------------------------------------------------------------------------------------


async def test_a_cut_job_goes_on_when_its_stage_cannot_be_written() -> None:
    stage = Stage()
    stage.jobs.failing = {"record_stage"}

    assert (await stage.run()).state is CutState.DONE


async def test_a_cut_job_whose_claim_was_lost_writes_no_ending() -> None:
    stage = Stage()

    def lose_the_claim(job_id: str, *, manifest: bytes, document: bytes) -> None:
        stage.jobs.jobs[job_id] = a_cut_job().claimed("another", stage.now)

    stage.results.write = lose_the_claim

    job = await stage.run()

    assert (job.state, job.claim_id) == (CutState.RUNNING, "another")
    assert stage.records == []


async def test_a_cut_job_that_cannot_be_audited_keeps_its_ending(caplog: pytest.LogCaptureFixture) -> None:
    stage = Stage(audit_failing=True)

    assert (await stage.run()).state is CutState.DONE
    assert stage.jobs.team_day(DAY)[0].committed_microusd == 250_000, "and its actual cost"
    assert "has no cut-finished record" in caplog.text


async def test_a_cut_job_whose_ending_cannot_be_written_is_still_audited() -> None:
    stage = Stage()
    stage.jobs.failing = {"finish"}

    await stage.run()

    assert [record.cut_outcome for record in stage.records] == ["DONE"]


@pytest.mark.parametrize("link", [None, LINK])
async def test_no_cut_job_log_line_or_audit_record_holds_the_sentence_the_link_the_title_or_the_card(
    link: str | None, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG, logger="debate_core.application.cut_jobs")
    good = Stage()
    await good.run(a_cut_job(link=link))
    (card,) = CardManifest.model_validate_json(good.results.manifests[JOB_ID]).cards
    broken = Stage(
        router=EveryPageRouter(refuse={1: ValueError(f"Autonomous weapons {LINK} Title of news {card.tag}")})
    )
    assert (await broken.run(a_cut_job(link=link))).failure is CutFailure.INTERNAL_ERROR

    logged = [r.getMessage() + str(r.exc_info) for r in caplog.records if ".cut_jobs" in r.name]
    said = "\n".join(logged) + "".join(r.to_json() for r in good.records + broken.records)
    assert "ValueError at" in said, "a failure is still named by its type and its place"
    for words in (
        "Autonomous",
        "weapons",
        "news.example",
        "Title of",
        card.tag,
        card.evidence_text[:30],
        "another query",
    ):
        assert words not in said


async def test_a_cut_job_logs_one_line_of_its_search_with_counts_and_none_of_its_words(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.DEBUG, logger="debate_core.application.cut_jobs")
    query = ProviderQuery(query="autonomous weapons threshold")
    answered = build_provider_status(provider="openalex", query=query)
    refused = build_provider_status(
        provider="crossref",
        query=query,
        outcome=ProviderOutcome.RATE_LIMITED,
        error="crossref: HTTP 429 (no other request open, the first one sent, stated no limits)",
    )
    stage = Stage(calls=(answered, refused))

    await stage.run()

    said = [record.getMessage() for record in caplog.records if "search" in record.getMessage().lower()]
    assert f"cut job {JOB_ID}: the search's calls: openalex 1 answered; crossref 1 rate_limited" in said
    assert sum("the search's calls" in line for line in said) == 1
    assert "weapons" not in caplog.text


async def test_a_cut_job_logs_the_status_of_each_article_that_gave_no_text_and_of_no_other(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """The whole of each line: its job, the access status and the HTTP status, and nothing of the page. The
    dev journey's record counts these words (`scripts/web_cut_dev_journey.py`)."""
    caplog.set_level(logging.INFO, logger="debate_core.application.cut_jobs")
    stage = Stage(
        {
            "refused": Refused(AccessStatus.BLOCKED, http=403),
            "wall": Refused(AccessStatus.PAYWALLED, http=200),
            "gone": Refused(AccessStatus.NOT_FOUND, http=404),
            "rules": Refused(AccessStatus.ROBOTS_DISALLOWED, "robots_disallowed"),
            "news": VERIFYING,
            "never-asked": Refused(),
        }
    )

    assert (await stage.run()).state is CutState.DONE

    said = [line.getMessage() for line in caplog.records if "no text" in line.getMessage()]
    assert said == [
        f"cut job {JOB_ID}: an article gave no text to cut: BLOCKED, HTTP 403",
        f"cut job {JOB_ID}: an article gave no text to cut: PAYWALLED, HTTP 200",
        f"cut job {JOB_ID}: an article gave no text to cut: NOT_FOUND, HTTP 404",
        f"cut job {JOB_ID}: an article gave no text to cut: ROBOTS_DISALLOWED, HTTP none",
    ]


# ------------------------------------------------------------------------------------------------
# The line of counts (v1-e43-t02)
# ------------------------------------------------------------------------------------------------


def stages_of(caplog: pytest.LogCaptureFixture) -> dict[str, Any]:
    """The job's line of counts, which is written once and before the line that says how the job ended."""
    said = [line.getMessage() for line in caplog.records if line.name.endswith("cut_jobs.runner")]
    (place,) = [number for number, line in enumerate(said) if ": stages: " in line]
    assert "ended" in said[place + 1]
    return json.loads(said[place].removeprefix(f"cut job {JOB_ID}: stages: "))


TEN_REFUSED: Final = {f"wall-{number}": Refused() for number in range(12)}
NOTHING: Final = (0, 0, dict[str, int]())


@pytest.mark.parametrize(
    ("stage", "ended", "outcome", "counts"),
    [
        (Stage(kept=1), "COMPLETE", "DONE", (1, 1, {"card_verified": 1})),
        (Stage({}), "NOTHING_FOUND", "NO_ARTICLE_FOUND", NOTHING),
        (
            Stage({}, search_status=SearchStatus.FAILED),
            "SEARCH_FAILED",
            "SEARCH_UNAVAILABLE",
            NOTHING,
        ),
        (Stage(off_after=0), "NOT_STARTED", "CUTTING_OFF", NOTHING),
        (Stage(search_error=ValueError("x")), "UNEXPECTED_ERROR", "INTERNAL_ERROR", None),
        (
            Stage(TEN_REFUSED),
            "ARTICLE_LIMIT_REACHED",
            "ARTICLE_NOT_READABLE",
            (12, 10, {"paywall": 10}),
        ),
        (
            Stage(FIVE_GOOD, unconfirmed=[("title",), ("published_at",), ("authors",)]),
            "ARTICLE_LIMIT_REACHED",
            "DONE",
            (5, 3, {"only_the_cite": 3}),
        ),
        (
            Stage({"a": Refused(), "b": Refused(), "c": VERIFYING}, each_fetch_takes=timedelta(minutes=4)),
            "CUT_TOOK_TOO_LONG",
            "TOOK_TOO_LONG",
            (3, 2, {"paywall": 2}),
        ),
        (
            Stage({"wall": Refused(), "news": VERIFYING}, off_after=1),
            "CUTTING_TURNED_OFF",
            "CUTTING_OFF",
            (2, 1, {"paywall": 1}),
        ),
        (
            Stage(FIVE_GOOD, router=EveryPageRouter(refuse={1: DECLINED})),
            "MODEL_ENDED_THE_CUT",
            "MODEL_DECLINED",
            (5, 1, {"model_failed": 1}),
        ),
        (
            Stage(FIVE_GOOD, router=EveryPageRouter(refuse={1: OVER}), money=None),
            "BUDGET_EXCEEDED",
            "LIMIT_REACHED",
            (5, 1, {"money_refused": 1}),
        ),
        (
            Stage(FIVE_GOOD, router=EveryPageRouter(refuse={1: OVER})),
            "COMPLETE",
            "DONE",
            (5, 2, {"money_refused": 1, "card_verified": 1}),
        ),
        (
            Stage(
                FIVE_GOOD,
                router=EveryPageRouter(refuse={1: OVER}, tangential={2}),
                spent_by_article=TOO_LITTLE_AFTER_TWO,
            ),
            "TOO_LITTLE_LEFT",
            "LIMIT_REACHED",
            (5, 2, {"money_refused": 1, "does_not_support": 1}),
        ),
    ],
    ids=[
        "a-card",
        "nothing-found",
        "search-failed",
        "switched-off-first",
        "unexpected-error",
        "ten-articles",
        "three-cuts-and-a-gap",
        "minute-eight",
        "switched-off",
        "the-model-ended-it",
        "the-jobs-money-where-a-card-has-no-price",
        "one-too-long-then-a-card",
        "one-too-long-then-too-little-left",
    ],
)
async def test_a_cut_jobs_log_has_one_line_of_what_became_of_its_articles(
    stage: Stage,
    ended: str,
    outcome: str,
    counts: tuple[int, int, dict[str, int]] | None,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Whatever ends it, each limit of a web cut included: what a limit kept it from was not reached."""
    caplog.set_level(logging.INFO, logger="debate_core.application.cut_jobs")

    job = await stage.run()

    line = stages_of(caplog)
    assert (line["command"], line["ended"], line["outcome"]) == ("web", ended, outcome)
    assert outcome == ("DONE" if job.failure is None else job.failure.value)
    if counts is None:
        assert line["articles"] == "not recorded"
        return
    articles = line["articles"]
    every = articles["not_opened"] | {name: sum(pages.values()) for name, pages in articles["read"].items()}
    tried = {name: count for name, count in every.items() if count}
    assert (articles["found"], articles["tried"], tried) == counts
    assert articles["not_reached"] == counts[0] - counts[1]
    assert line["seconds"]["parts"]["opening"] == stage.each_fetch_takes.total_seconds() * len(stage.fetched)
    assert line["seconds"]["command"] == (stage.now - CREATED_AT).total_seconds() - 3


A_CALL: Final = timedelta(seconds=4)
"""How long each cite call below takes. Each one that is answered costs $0.004."""
A_REFUSED_ANSWER: Final = {"author_candidate": 9}


class AsksForCredentials(EveryPageRouter):
    """Cuts as `EveryPageRouter` does, and answers a cite call or its repair with `cite`: an answer, an error
    to raise, or None for a call that never ends. The markup's answer arrives `late` into the job."""

    stage: Stage

    def __init__(
        self, cite: Mapping[str, Any] | Exception | None = None, *, late: timedelta | None = None
    ) -> None:
        super().__init__()
        self.cite = cite
        self.late = late
        self.cite_calls = 0

    async def generate_structured[OutputT: BaseModel](
        self,
        task_class: TaskClass,
        prompt: ModelPrompt,
        schema: type[OutputT],
        params: ModelParams | None = None,
    ) -> ModelResponse[OutputT]:
        if CITE_CHOOSE_PROMPT_ID not in (prompt.prompt_id, repaired_prompt_id(prompt)):
            response = await super().generate_structured(task_class, prompt, schema, params)
            if prompt.prompt_id == "card.markup" and self.late is not None:
                self.stage.now = CREATED_AT + timedelta(seconds=3) + self.late
            return response
        self.cite_calls += 1
        if self.cite is None:
            await asyncio.sleep(3600)
        self.stage.now += A_CALL
        if isinstance(self.cite, Exception):
            raise self.cite
        assert self.cite is not None and self.stage.spent is not None
        self.stage.spent += 0.004
        cost_of_a_call(0.004)
        return await ScriptedModelRouter([self.cite]).generate_structured(task_class, prompt, schema, params)


def asking(router: AsksForCredentials, pages: Mapping[str, str | Refused], *, asks: bool = True) -> Stage:
    """A job whose first card has a gap in its cite, so that it goes on to its next article."""
    router.stage = Stage(
        pages, router=router, spent=0.0, unconfirmed=[("published_at",)], asks_for_credentials=asks
    )
    return router.stage


ONE_GOOD: Final = {"a": VERIFYING}
TWO_GOOD: Final = {"a": VERIFYING, "b": VERIFYING}
ALMOST_FOURTEEN: Final = timedelta(minutes=14) - timedelta(milliseconds=20)


@pytest.mark.parametrize(
    ("cite", "late", "pages", "calls", "cost"),
    [
        pytest.param(ValueError("Silt Rises"), None, TWO_GOOD, 0, 0, id="the-reader-breaks"),
        pytest.param(A_REFUSED_ANSWER, None, TWO_GOOD, 4, 16_000, id="refused-after-its-repair"),
        pytest.param(DECLINED, None, TWO_GOOD, 2, None, id="declined"),
        pytest.param(ProviderUnavailable("bedrock", "no answer"), None, TWO_GOOD, 2, None, id="unavailable"),
        pytest.param(OVER, None, TWO_GOOD, 2, 0, id="no-money-left"),
        pytest.param(None, ALMOST_FOURTEEN, ONE_GOOD, 1, None, id="cut-off-at-minute-14"),
        pytest.param({}, timedelta(minutes=13), ONE_GOOD, 0, 0, id="no-time-left"),
    ],
)
async def test_a_cut_job_whose_cite_step_fails_ends_as_it_would_have_without_the_step(
    cite: Mapping[str, Any] | Exception | None,
    late: timedelta | None,
    pages: Mapping[str, str],
    calls: int,
    cost: int | None,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """v1-e42-t10. The same card with the same cite, a later article still tried, the same reason, and the
    same counts of articles; the step's own time and money are in the line, and in the job's cost."""
    caplog.set_level(logging.INFO, logger="debate_core.application.cut_jobs")
    if late == ALMOST_FOURTEEN:
        # The call is cut off after 20 real milliseconds, where the rule asks for two minutes.
        monkeypatch.setattr(limits, "MINIMUM_CALL_TIME", timedelta(0))
    without = asking(AsksForCredentials(late=late), pages, asks=False)
    as_ever = await without.run()
    line_as_ever = stages_of(caplog)
    caplog.clear()
    router = AsksForCredentials(cite, late=late)
    stage = asking(router, pages)
    if isinstance(cite, ValueError):

        def breaks(*_: object, **__: object) -> None:
            raise cite

        monkeypatch.setattr(citation_service, "cite_regions", breaks)

    job = await stage.run()

    assert router.cite_calls == calls
    times = {"claim_id": as_ever.claim_id, "finished_at": as_ever.finished_at}
    assert replace(job, **times, cost=as_ever.cost) == as_ever
    assert job.cost == CutCost(cost)
    assert stage.fetched == without.fetched == [url(name) for name in pages]
    ended, ended_as_ever = (
        CardManifest.model_validate_json(run.results.manifests[JOB_ID]).cards[0] for run in (stage, without)
    )
    assert (ended.citation, ended.verification_status) == (
        ended_as_ever.citation,
        ended_as_ever.verification_status,
    )
    line = stages_of(caplog)
    assert [line[name] for name in ("ended", "outcome", "articles")] == [
        line_as_ever[name] for name in ("ended", "outcome", "articles")
    ]
    assert line["seconds"]["parts"]["cite"] == (0 if cite is None else calls * A_CALL.total_seconds())
    assert line["usd"]["parts"]["cite"] == (None if cost is None else pytest.approx(cost / 1_000_000))


async def test_a_cut_job_whose_counting_breaks_ends_as_it_would_have(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """And what a job keeps of itself and of its card has no field of the counts."""
    caplog.set_level(logging.INFO, logger="debate_core.application.cut_jobs")

    def broken(*_: object, **__: object) -> None:
        raise RuntimeError("made up")

    counted = Stage()
    as_ever = await counted.run()
    monkeypatch.setattr(runner, "find_line", broken)
    uncounted = Stage()

    ended = await uncounted.run()

    assert replace(ended, claim_id=as_ever.claim_id) == as_ever
    assert f"cut job {JOB_ID}: stages: not recorded" in caplog.text
    assert {kept.name for kept in fields(CutJobEnd)} == {
        "at",
        "cost",
        "failure",
        "passage",
        "every_word_underlined",
        "joins_distant_parts",
        "cite_gaps",
        "stopped_by",
        "anthropic_cost",
    }
    assert counted.records == uncounted.records
    assert "stages" not in counted.results.manifests[JOB_ID].decode()


def _with_topic(topic: str) -> CutJob:
    return replace(a_cut_job(), topic_id=topic)

"""The cut worker's composition root: the only module of this package that builds an adapter (`v1-e42-t02`).

ADR-0021. :class:`CutWorker` is built once per process, from the function's environment and the committed
`config/cut_worker.toml`, and refuses to start on settings or routes a web cut may not run with. Each job
then gets a pipeline of its own: `find`'s and `cut`'s services, composed as `debate_cli.container` composes
them, over a temporary directory that is deleted when the job ends.

**One pipeline.** The services are the CLI's. Only the wiring is written again, since one delivery package
may not import another, and `tests/test_cut_job_parity.py` holds the two to the same card.

**What differs from the CLI, all of it from the ADR.** The model router signs Bedrock's calls with the
function's role. It may send the card's prompts to Anthropic, when the routing file names it for them, and
nothing else (:mod:`~debate_core.application.cut_jobs.allowed_calls`, `v1-e42-t14`). There is no replay
default, because a worker exists to make real calls.
Four search providers are built and no feeds. The provider keys come from Parameter Store, read once a job
has been claimed. No draft prompt is wired. A card type is offered, and selects with the
promoted typed `card.select`, only while `config/promoted.yaml` pins one (v1-e09-t34). A card
with every word underlined is asked about again at the promoted `card.mark_again` (v1-e09-t68).
While a version of `cite.choose` is promoted, a card's cite takes the author's credentials from its answer
and nothing else, and the step reads the article alone: no page it links to is asked for (v1-e42-t10).

**The seams.** :class:`WorkerSeams` is what a test replaces: the AWS clients, the HTTP transports and the
Bedrock factory. Everything between them runs as it does in the function.
"""

from __future__ import annotations

import asyncio
import logging
import re
import tempfile
import uuid
from collections.abc import AsyncGenerator, Awaitable, Callable
from contextlib import aclosing, asynccontextmanager, nullcontext
from dataclasses import dataclass, field
from datetime import UTC, datetime
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Any, Final

from pydantic import SecretStr

from debate_core.application import card_selection
from debate_core.application.article_fetch import ArticleFetch
from debate_core.application.article_service import ArticleService
from debate_core.application.budget import BudgetRun, RunSpend
from debate_core.application.card_selection import CardSelector
from debate_core.application.card_service import CardService
from debate_core.application.citation_service import CitationService
from debate_core.application.cite_choice import CiteChooser, cite_chooser
from debate_core.application.claim_reading import ClaimReader
from debate_core.application.cut_jobs.allowed_calls import ROUTED_CARD_PROMPTS, CardPromptsOnly
from debate_core.application.cut_jobs.limits import MoneyForACard
from debate_core.application.cut_jobs.record import CutJob
from debate_core.application.cut_jobs.runner import CutJobRunner, CutPipeline, ModelNotSetUp
from debate_core.application.cut_jobs.worker_settings import load_cut_worker_settings
from debate_core.application.errors import NotFound, StoreError, error_code_of
from debate_core.application.evidence_verifier import EvidenceVerifier
from debate_core.application.export_service import ExportService
from debate_core.application.federated_dedupe import DedupeStage
from debate_core.application.federated_ranking import (
    FEDERATED_RANKING_CONFIG_PATH,
    FederatedRankStage,
    load_federated_ranking_config,
)
from debate_core.application.federated_search import FederatedSearchService, SearchTopics
from debate_core.application.federated_search_articles import ArticleMatchingStage
from debate_core.application.federated_search_types import StagesInOrder
from debate_core.application.find_meter import cost_of_a_call
from debate_core.application.ports.card_edit_log import CardEditEntry
from debate_core.application.ports.cite_pages import CitePages
from debate_core.application.ports.model_router import ModelRouter
from debate_core.application.query_expansion import (
    ARGUMENT_TAXONOMY_PATH,
    QueryExpansionStage,
    load_argument_taxonomy,
)
from debate_core.application.settings import ConfigurationError, SearchProviderName, Settings
from debate_core.application.snapshot_service import SnapshotService
from debate_core.application.structured_output import StructuredOutputGuard
from debate_core.domain.base import new_id
from debate_core.domain.model_contracts import ModelProvider
from debate_core.evidence.docx_renderer import render_cards_docx
from debate_core.evidence.format_profile import load_format_profiles
from debate_core.integrations.bedrock import bedrock_router_factory
from debate_core.integrations.cite_pages import CITE_PAGES_DIRECTORY, FileCitePages
from debate_core.integrations.claude_platform import (
    claude_http_client,
    claude_key_answer,
    claude_model_router,
)
from debate_core.integrations.cloudwatch_audit import CloudWatchAuditSink, build_logs_client
from debate_core.integrations.crossref_doi import (
    CROSSREF_CACHE_DIRECTORY,
    FileDoiCache,
    crossref_doi_client,
)
from debate_core.integrations.cut_jobs import (
    DynamoDbCutJobStore,
    S3CutResultStore,
    build_dynamodb_client,
    build_result_bucket_client,
)
from debate_core.integrations.discovery.crossref import crossref_factory
from debate_core.integrations.discovery.federal_register import federal_register_factory
from debate_core.integrations.discovery.feed_config import (
    load_feed_directory,
    search_topic_ids,
    topic_providers,
)
from debate_core.integrations.discovery.govinfo import govinfo_factory
from debate_core.integrations.discovery.openalex import openalex_factory
from debate_core.integrations.discovery.registry import ProviderRegistry
from debate_core.integrations.html_extractor import TrafilaturaExtractor
from debate_core.integrations.http_fetcher import HttpArticleFetcher
from debate_core.integrations.local import (
    FsSnapshotStore,
    SqliteArticleRepository,
    SqliteCardRepository,
    SqliteDatabase,
    SqliteSearchRepository,
)
from debate_core.integrations.models.factory import RealRouterFactory, build_model_router
from debate_core.integrations.models.least_for_a_card import least_for_a_card
from debate_core.integrations.models.model_mode import ModelMode
from debate_core.integrations.models.prompt_registry import DEFAULT_PROMPT_DIRECTORY, PromptRegistry
from debate_core.integrations.models.routing_policy import RoutingPolicy
from debate_core.integrations.models.usage import PRICING_FILE_NAME, ModelPricing, UsageLog, UsageRecord
from debate_core.integrations.page_blocks import PageTextPassageCheck
from debate_core.integrations.page_metadata import PageMetadata
from debate_core.integrations.page_pdf import SHORT_TEXT_CHARACTERS
from debate_core.integrations.parameter_store import build_ssm_client, read_secure_parameter
from debate_core.integrations.pdf_extractor import PdfExtractor
from debate_core.integrations.secrets_manager import quiet_wire_log
from debate_core.retrieval.extraction import ContentTypeDispatcher
from debate_workers.configuration import CutWorkerConfiguration

__all__ = ["CutWorker", "WorkerSeams"]

logger = logging.getLogger(__name__)

_FORMAT_PROFILES: Final = Path("config") / "format_profiles"
_FEEDS: Final = Path("config") / "feeds"
_SENT_IN_A_HEADER: Final = re.compile(r"[!-~]+")
"""What a key can hold: one line of visible ASCII. Anything else could not be sent as one."""
_CARD_FORMAT: Final = "team-default"
"""The format `find` cuts in when it is not told another."""


@dataclass(frozen=True, slots=True)
class WorkerSeams:
    """What a test puts in place of the outside. Each default is the real thing."""

    dynamodb: Any = None
    s3: Any = None
    logs: Any = None
    ssm: Any = None
    article_transport: Any = None
    resolver: Any = None
    """What looks a link's host up, and `network_backend` what connects to it, both beneath the fetcher's
    address check. With `article_transport` None, the fetcher is the one the function runs."""
    network_backend: Any = None
    crossref_transport: Any = None
    discovery_transport: Any = None
    bedrock: Callable[[PromptRegistry], RealRouterFactory] = field(default=bedrock_router_factory)
    anthropic_transport: Any = None
    """The network beneath Anthropic's own SDK, which is the real one (`v1-e42-t14`)."""
    clock: Callable[[], datetime] = field(default=lambda: datetime.now(UTC))
    sleep: Callable[[float], Awaitable[None]] = field(default=asyncio.sleep)
    """How the article fetcher waits between two requests to one host."""


class _Clock:
    def __init__(self, now: Callable[[], datetime]) -> None:
        self._now = now

    def now(self) -> datetime:
        return self._now()


class _Ids:
    def new_id(self) -> str:
        return new_id()


class _NoCardEdits:
    """A card the worker has just cut has no edits, and none is made here."""

    async def append(self, entry: CardEditEntry) -> None:
        raise NotImplementedError("the cut worker edits no card")

    async def entries_for(self, card_id: str) -> tuple[CardEditEntry, ...]:
        return ()


class _MeasuredUsageLog(UsageLog):
    """The job's usage log, which also tells the job's meter what each call cost (`v1-e43-t02`)."""

    def append(self, record: UsageRecord) -> Path:
        written = super().append(record)
        cost_of_a_call(record.estimated_cost_usd)
        return written


class CutWorker:
    """Runs one cut job at a time, in one process."""

    def __init__(self, configuration: CutWorkerConfiguration, seams: WorkerSeams | None = None) -> None:
        """Raises :class:`ConfigurationError` when the settings or the routes are not a web cut's."""
        self._configuration = configuration
        self._seams = seams = seams or WorkerSeams()
        self._ssm = seams.ssm
        self._version = _package_version()
        settings = load_cut_worker_settings(configuration.files_root, data_dir=Path(tempfile.gettempdir()))
        policy = RoutingPolicy.from_settings(settings)
        _refuse_other_providers(policy)
        self._calls_anthropic = ModelProvider.ANTHROPIC_API in policy.providers
        """Whether a route needs the key. While none does, the key is never asked for."""
        region = configuration.region
        self._runner = CutJobRunner(
            jobs=DynamoDbCutJobStore(
                seams.dynamodb or build_dynamodb_client(region=region), table=configuration.table
            ),
            results=S3CutResultStore(
                seams.s3 or build_result_bucket_client(region=region), bucket=configuration.result_bucket
            ),
            audit=CloudWatchAuditSink(
                client=seams.logs or build_logs_client(profile=None, region=region),
                log_group=configuration.audit_log_group,
                log_stream=f"tub-cut-{seams.clock():%Y-%m-%d}-{uuid.uuid4().hex}",
                create_stream=True,
            ),
            clock=seams.clock,
            open_pipeline=self.open_pipeline,
            version=self._version,
        )

    async def run(self, job_id: str) -> CutJob | None:
        """Run the job, and return it ended; None when it was not there to be claimed."""
        return await self._runner.run(job_id)

    async def check_anthropic_key(self) -> str:
        """`accepted`, `refused`, `not-reached` or `no-key`: whether Anthropic takes the stored key.

        One list of models, which is not billed and holds none of our text. It reads no job, tally or switch,
        so it answers while cutting is off and whether or not a route needs the key.
        """
        try:
            key = await asyncio.to_thread(self._anthropic_key)
        except ModelNotSetUp:
            return "no-key"
        async with claude_http_client(self._seams.anthropic_transport) as http:
            return (await claude_key_answer(key, http)).value

    @asynccontextmanager
    async def open_pipeline(
        self,
        *,
        watch: Callable[[ModelRouter], ModelRouter],
        watch_pages: Callable[[CitePages], CitePages],
    ) -> AsyncGenerator[CutPipeline]:
        """The services one claimed job runs with, over a directory of its own."""
        anthropic = await asyncio.to_thread(self._anthropic_key) if self._calls_anthropic else None
        openalex, api_data_gov = await asyncio.to_thread(self._provider_keys)
        with tempfile.TemporaryDirectory(prefix="cut-job-", ignore_cleanup_errors=True) as directory:
            settings = load_cut_worker_settings(
                self._configuration.files_root,
                data_dir=Path(directory),
                openalex_api_key=openalex,
                api_data_gov_key=api_data_gov,
                anthropic_api_key=anthropic,
            )
            with SqliteDatabase.open(settings.storage.data_dir) as database:
                async with self._composed(settings, database, watch, watch_pages) as pipeline:
                    yield pipeline

    @asynccontextmanager
    async def _composed(
        self,
        settings: Settings,
        database: SqliteDatabase,
        watch: Callable[[ModelRouter], ModelRouter],
        watch_pages: Callable[[CitePages], CitePages],
    ) -> AsyncGenerator[CutPipeline]:
        root = self._configuration.files_root
        clock, ids = _Clock(self._seams.clock), _Ids()
        taxonomy = load_argument_taxonomy(root / ARGUMENT_TAXONOMY_PATH)
        feeds = load_feed_directory(root / _FEEDS)
        topics = SearchTopics(
            known=tuple(dict.fromkeys((*(topic.id for topic in taxonomy.topics), *search_topic_ids(feeds)))),
            providers=topic_providers(feeds),
        )
        registry = PromptRegistry.load(root / DEFAULT_PROMPT_DIRECTORY)
        usage, budget = _MeasuredUsageLog.for_data_dir(settings.storage.data_dir), BudgetRun()
        articles = SqliteArticleRepository(database)
        snapshots = SnapshotService(
            blobs=FsSnapshotStore(settings.storage.data_dir), clock=clock, id_generator=ids
        )
        fetcher = HttpArticleFetcher(
            settings.http,
            version=self._version,
            clock=clock,
            sleep=self._seams.sleep,
            transport=self._seams.article_transport,
            resolver=self._seams.resolver,
            network_backend=self._seams.network_backend,
        )
        dois = crossref_doi_client(
            settings.http,
            settings.providers,
            version=self._version,
            cache=FileDoiCache(settings.storage.data_dir / CROSSREF_CACHE_DIRECTORY),
            transport=self._seams.crossref_transport,
        )
        providers = self._discovery(settings, clock)
        ranking = load_federated_ranking_config(root / FEDERATED_RANKING_CONFIG_PATH)
        anthropic = claude_http_client(self._seams.anthropic_transport) if self._calls_anthropic else None
        async with fetcher, aclosing(dois), aclosing(providers), anthropic or nullcontext():
            router = self._model_router(settings, registry, usage, budget, anthropic=anthropic)
            guard = StructuredOutputGuard(watch(router), registry)
            yield CutPipeline(
                topics=topics,
                card_types=card_selection.offered_card_types(registry),
                reading=ClaimReader(taxonomy, guard=guard),
                searching=FederatedSearchService(
                    providers,
                    SqliteSearchRepository(database),
                    clock=clock,
                    ids=ids,
                    deadline_seconds=settings.providers.search_deadline_seconds,
                    topics=topics,
                    expand=QueryExpansionStage(taxonomy, clock=clock, guard=None),
                    normalize=DedupeStage(),
                    rank=StagesInOrder(
                        FederatedRankStage(ranking, clock=clock),
                        ArticleMatchingStage(articles, clock=clock, ids=ids),
                    ),
                ),
                fetching=ArticleFetch(
                    articles=ArticleService(
                        articles=articles,
                        snapshots=snapshots,
                        fetcher=fetcher,
                        extractor=_extractor(settings),
                        clock=clock,
                        id_generator=ids,
                        settings=settings.articles,
                        max_user_text_bytes=settings.http.max_response_bytes,
                    ),
                    snapshots=snapshots,
                    connection=fetcher,
                ),
                cutting=CardService(
                    articles=articles,
                    snapshots=snapshots,
                    selector=CardSelector(
                        guard,
                        typed_select_version=card_selection.CARD_SELECT_TYPED_VERSION,
                        mark_again_version=card_selection.CARD_MARK_AGAIN_VERSION,
                    ),
                    citations=CitationService(
                        articles=articles,
                        snapshots=snapshots,
                        edit_log=_NoCardEdits(),
                        doi_metadata=dois,
                        page_metadata=PageMetadata(),
                        # What `cut` gives its own, so an arXiv paper's cite is the same (`v1-e42-t33`).
                        cite_pages=watch_pages(
                            FileCitePages(settings.storage.data_dir / CITE_PAGES_DIRECTORY, fetcher=fetcher)
                        ),
                        # The runbook's commit check reads this line in a deployed worker's source.
                        chooser=cite_chooser(guard),
                        credentials_only=True,
                        linked_pages=False,
                    ),
                    verifier=EvidenceVerifier(articles=articles, snapshots=snapshots, clock=clock),
                    cards=SqliteCardRepository(database),
                    clock=clock,
                    id_generator=ids,
                    passages=PageTextPassageCheck(),
                ),
                export=ExportService(articles=articles, clock=clock, render_docx=render_cards_docx),
                profile=load_format_profiles(root / _FORMAT_PROFILES)[_CARD_FORMAT],
                short_text_characters=SHORT_TEXT_CHARACTERS,
                spend=RunSpend(budget, ledger=usage, clock=clock, local_zone=usage.local_zone),
                anthropic_usd=usage.claude_api_usd if self._calls_anthropic else None,
                money=_money_for_a_card(settings, cite_chooser(guard)),
            )

    def _model_router(
        self,
        settings: Settings,
        registry: PromptRegistry,
        usage: UsageLog,
        budget: BudgetRun,
        *,
        anthropic: Any,
    ) -> ModelRouter:
        """Bedrock, and Anthropic for the card's prompts, behind the usage log and the job's spending limit.

        `anthropic` is the HTTP client of a job whose routes need one. A provider's factory is called only
        when a route names it, so a job on Bedrock alone builds nothing of Anthropic's.
        """

        def card_prompts(policy: RoutingPolicy, *, aws_profile: str | None) -> ModelRouter:
            return CardPromptsOnly(
                claude_model_router(
                    policy,
                    provider=ModelProvider.ANTHROPIC_API,
                    api_key=settings.providers.anthropic_api_key,
                    render_prompt=registry.render,
                    http_client=lambda: anthropic,
                    clock=_Clock(self._seams.clock),
                    sleep=self._seams.sleep,
                )
            )

        return build_model_router(
            settings,
            mode=ModelMode.LIVE,
            environ={},
            real_router={
                ModelProvider.BEDROCK: self._seams.bedrock(registry),
                ModelProvider.ANTHROPIC_API: card_prompts,
            },
            clock=_Clock(self._seams.clock),
            run=budget,
            usage_log=usage,
            cassette_dir=settings.storage.data_dir / "model-cassettes",
        )

    def _discovery(self, settings: Settings, clock: _Clock) -> ProviderRegistry:
        """The four search providers a web cut may ask: Semantic Scholar has no adapter here."""
        factories = {
            name: factory(
                settings.http, version=self._version, clock=clock, transport=self._seams.discovery_transport
            )
            for name, factory in (
                (SearchProviderName.OPENALEX, openalex_factory),
                (SearchProviderName.CROSSREF, crossref_factory),
                (SearchProviderName.FEDERAL_REGISTER, federal_register_factory),
                (SearchProviderName.GOVINFO, govinfo_factory),
            )
        }
        return ProviderRegistry.from_settings(settings.providers, factories, clock=clock)

    def _provider_keys(self) -> tuple[SecretStr | None, SecretStr | None]:
        """OpenAlex's and api.data.gov's keys, each None when it is not there to be read."""
        return (
            self._provider_key(self._configuration.openalex_key_parameter),
            self._provider_key(self._configuration.api_data_gov_key_parameter),
        )

    def _anthropic_key(self) -> SecretStr:
        """The key to Anthropic's own service, or :class:`ModelNotSetUp` when none is there that a request
        could carry."""
        parameter = self._configuration.anthropic_key_parameter
        key = None if parameter is None else self._provider_key(parameter)
        if key is None or _SENT_IN_A_HEADER.fullmatch(key.get_secret_value()) is None:
            raise ModelNotSetUp
        return key

    def _provider_key(self, parameter: str) -> SecretStr | None:
        """The key in `parameter`, or None when there is none. A search goes on without its key: OpenAlex then
        allows fewer, and GovInfo is not asked. A model route cannot (:meth:`_anthropic_key`)."""
        if self._ssm is None:
            self._ssm = build_ssm_client(region=self._configuration.region)
        try:
            with quiet_wire_log():
                value = read_secure_parameter(self._ssm, parameter).strip()
        except (NotFound, StoreError) as problem:
            logger.warning("the provider key %s was not read: %s", parameter, error_code_of(problem))
            return None
        if not value or "placeholder" in value.lower():
            logger.warning("the provider key %s is not set", parameter)
            return None
        return SecretStr(value)


def _extractor(settings: Settings) -> ContentTypeDispatcher:
    limits = settings.articles
    return ContentTypeDispatcher(
        html=TrafilaturaExtractor(
            minimum_characters=limits.html_fallback_minimum_characters, max_bytes=limits.html_max_bytes
        ),
        pdf=PdfExtractor(
            max_bytes=limits.pdf_max_bytes,
            max_pages=limits.pdf_max_pages,
            max_stream_bytes=limits.pdf_max_stream_bytes,
        ),
    )


def _money_for_a_card(settings: Settings, chooser: CiteChooser | None) -> MoneyForACard | None:
    """What a job's own limit must have left for one more article, by the routes and prices its calls have."""
    models = settings.models
    least = least_for_a_card(
        RoutingPolicy.from_settings(settings),
        ModelPricing.load(models.routing_file.parent / PRICING_FILE_NAME),
        cite_version=chooser.prompt_version if chooser is not None else None,
    )
    if least is None or models.budget_usd_per_run is None:
        return None
    return MoneyForACard(limit_usd=models.budget_usd_per_run, least_usd=least)


def _refuse_other_providers(policy: RoutingPolicy) -> None:
    """Raise :class:`ConfigurationError`, naming the route, unless every call of a web cut goes to Bedrock but
    the card's prompts, which may go to Anthropic's own service (ADR-0023, amended 2026-12-26).

    `model.repair` may have no route of its own to Anthropic: it would take the repair of the sentence's
    reading there. A repair of a card prompt follows that prompt's route.
    """
    for task_class, route in policy.routes.items():
        if route.provider is not ModelProvider.BEDROCK:
            raise ConfigurationError(
                f"routes.{task_class.value}: only a card prompt's own route may leave Bedrock in a web cut, "
                f"and this one names {route.provider.value}"
            )
    for prompt_id, route in policy.prompt_routes.items():
        allowed = {ModelProvider.BEDROCK}
        if prompt_id in ROUTED_CARD_PROMPTS:
            allowed.add(ModelProvider.ANTHROPIC_API)
        if route.provider not in allowed:
            raise ConfigurationError(
                f"prompt_routes.{prompt_id}: a web cut may not send this prompt to {route.provider.value}"
            )


def _package_version() -> str:
    try:
        return version("debate-workers")
    except PackageNotFoundError:
        return "0.0.0+unknown"

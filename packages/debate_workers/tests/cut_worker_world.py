"""Everything around the cut worker, in process: AWS, the search providers, the pages and Bedrock.

The worker under test is `debate_workers.container.CutWorker` itself, over the committed
`config/cut_worker.toml`, the production routing file and the promoted prompts. Its table, bucket
and parameters are moto's. OpenAlex answers with the page list `find`'s own tests use, whose pages the
HTTP cassettes hold, and the other three providers answer with nothing. Bedrock is :class:`BedrockStandIn`,
which answers with offsets written by hand and never with a page's words. Anthropic is
:class:`AnthropicStandIn`, at the network's edge: its own SDK builds each request and reads each answer.
"""

from __future__ import annotations

import asyncio
import json
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, Final

import boto3
import httpx
import httpx2
from pydantic import BaseModel
from tests.fixtures.card.every_page_router import EVERY_PAGE_MARKUP, EVERY_PAGE_SELECTION, EveryPageRouter
from tests.fixtures.citation.citation_world import JOURNAL_DOI, CrossrefAnswers
from tests.fixtures.http.cassettes import ReplayTransport, cassette_names, load_cassette

from debate_core.application.cite_choice import CITE_CHOOSE_PROMPT_ID
from debate_core.application.claim_reading import CLAIM_PROMPT_ID
from debate_core.application.cut_jobs.record import CutJob
from debate_core.application.ports.model_router import ModelRouter
from debate_core.application.structured_output import repaired_prompt_id
from debate_core.domain.model_contracts import (
    EmbeddingResponse,
    ModelParams,
    ModelPrompt,
    ModelResponse,
    ModelUsage,
    RerankResponse,
    TaskClass,
)
from debate_core.evidence.selection_contract import (
    CARD_MARK_AGAIN_PROMPT_ID,
    CARD_MARKUP_PROMPT_ID,
    CARD_SELECT_PROMPT_ID,
)

# Imported here, before pytest-socket is armed: urllib3, through trafilatura, opens a socket to look for
# IPv6 when it is first imported.
from debate_core.integrations import html_extractor as html_extractor
from debate_core.integrations.cut_jobs import DynamoDbCutJobStore, S3CutResultStore
from debate_core.integrations.models.factory import RealRouterFactory
from debate_core.integrations.models.prompt_registry import PromptRegistry
from debate_core.integrations.models.routing_policy import RoutingPolicy
from debate_core.testing.contracts.cut_job_store import JOB_ID, a_cut_job, reserve
from debate_core.testing.fakes.model_router import ScriptedModelRouter
from debate_workers.configuration import CutWorkerConfiguration
from debate_workers.container import CutWorker, WorkerSeams

REPOSITORY_ROOT: Final = Path(__file__).resolve().parents[3]
EVERY_WORD: Final[dict[str, Any]] = {
    "spans": [
        {
            "paragraph": 2,
            "first_sentence": 1,
            "last_sentence": 2,
            "first_word": None,
            "last_word": None,
            "style": "underline",
            "purpose": None,
        }
    ],
    "rationale": "All of it is the claim.",
}
"""A `card.markup` 2.x answer that underlines the news page's second paragraph whole."""
OPENALEX_WORKS: Final = (
    REPOSITORY_ROOT
    / "packages"
    / "debate_cli"
    / "tests"
    / "fixtures"
    / "search"
    / "openalex_auto_cut.body.json"
)
NOW: Final = datetime(2026, 10, 21, 12, 0, tzinfo=UTC)
"""The worker's clock: after every recorded page's date."""

TOPIC: Final = "ld-2027-jan-feb-military-ai"
SENTENCE: Final = "Autonomous weapons lower the threshold for war"
NEWS_PAGE: Final = (
    "https://www.dailymeridian.example/science/2026/09/14/mammoth-revival-years-away?utm_source=newsletter"
)
JOURNAL_PDF: Final = "https://journal.synthetic-conservation.example/doi/pdf/10.5555/jscs.2026.0012"
THINK_TANK_PAGE: Final = "https://www.harwell-institute.example/research/opportunity-cost-of-de-extinction"
PAYWALLED_PAGE: Final = "https://www.harborreview.example/politics/2026/10/inside-the-tariff-talks"

TABLE: Final = "cut-jobs-test"
BUCKET: Final = "cut-results-test"
AUDIT_LOG_GROUP: Final = "/tub-audit-test"
OPENALEX_PARAMETER: Final = "/tub-cut-test/openalex-api-key"
API_DATA_GOV_PARAMETER: Final = "/tub-cut-test/api-data-gov-key"
ANTHROPIC_PARAMETER: Final = "/tub-cut-test/anthropic-key"
OPENALEX_KEY: Final = "oa-K3y-7Qd2"
API_DATA_GOV_KEY: Final = "dg-K3y-9Rf4"
ANTHROPIC_KEY: Final = "an-K3y-5Tb8"

ENVIRONMENT: Final[Mapping[str, str]] = {
    "TUB_CUT_TABLE": TABLE,
    "TUB_CUT_RESULT_BUCKET": BUCKET,
    "TUB_AUDIT_LOG_GROUP": AUDIT_LOG_GROUP,
    "TUB_CUT_OPENALEX_KEY_PARAMETER": OPENALEX_PARAMETER,
    "TUB_CUT_API_DATA_GOV_KEY_PARAMETER": API_DATA_GOV_PARAMETER,
    "TUB_CUT_ANTHROPIC_KEY_PARAMETER": ANTHROPIC_PARAMETER,
    "TUB_CUT_FILES_ROOT": str(REPOSITORY_ROOT),
    "AWS_REGION": "us-east-1",
}
"""The function's whole environment, as v1-e42-t08's Terraform sets it."""

READING: Final[dict[str, Any]] = {
    "queries": ["autonomous weapons threshold for war", "military AI escalation risk"],
    "argument": "threshold-for-war",
    "need": "link",
}


@dataclass(frozen=True)
class AskedModel:
    """One call Bedrock was sent."""

    task_class: TaskClass
    model: str
    prompt: str
    variables: str


@dataclass
class BedrockStandIn:
    """What answers in Bedrock's place, and every call it was sent.

    `factory` replaces `bedrock_router_factory`. A call is billed at `input_tokens` in and `output_tokens`
    out on its own route, so its cost comes from the committed routing and pricing files.
    """

    calls: list[AskedModel] = field(default_factory=list[AskedModel])
    raises: Exception | None = None
    """What every call raises in place of an answer."""
    reading: dict[str, Any] = field(default_factory=lambda: READING)
    """What `search.claim` and its repair are answered with."""
    selection: dict[str, Any] | None = None
    """What `card.select` is answered with, in place of the second paragraph whole."""
    markup: dict[str, Any] | None = None
    """What `card.markup` is answered with, in place of the first four words."""
    marked_again: dict[str, Any] | None = None
    """What `card.mark_again` is answered with. It has no answer of its own."""
    cite: Callable[[ModelPrompt], dict[str, Any]] | Exception | None = None
    """What answers `cite.choose` and its repair, from `cite.choose`'s prompt as it was sent, or what each of
    the two raises. None is an answer that chooses nothing."""
    input_tokens: int = 1000
    output_tokens: int = 100
    billed: dict[str, tuple[int, int]] = field(default_factory=dict[str, tuple[int, int]])
    """The tokens in and out of one prompt's calls, where they are not the two above. A repair's are those of
    the prompt it repairs."""
    profiles: list[str | None] = field(default_factory=list[str | None])
    """The AWS profile each router was asked to sign with."""

    def factory(self, registry: PromptRegistry) -> RealRouterFactory:
        def build(policy: RoutingPolicy, *, aws_profile: str | None) -> ModelRouter:
            self.profiles.append(aws_profile)
            return _StandInRouter(self, policy)

        return build


class _StandInRouter:
    def __init__(self, stand_in: BedrockStandIn, policy: RoutingPolicy) -> None:
        self._stand_in = stand_in
        self._policy = policy
        self._cards = EveryPageRouter()
        self._scripted = ScriptedModelRouter()
        self._cite_prompt: ModelPrompt | None = None

    async def generate_structured[OutputT: BaseModel](
        self,
        task_class: TaskClass,
        prompt: ModelPrompt,
        schema: type[OutputT],
        params: ModelParams | None = None,
    ) -> ModelResponse[OutputT]:
        route = self._policy.resolve(task_class, params)
        self._stand_in.calls.append(
            AskedModel(
                task_class,
                route.model_id,
                f"{prompt.prompt_id}@{prompt.prompt_version}",
                json.dumps(prompt.variables, sort_keys=True),
            )
        )
        if self._stand_in.raises is not None:
            raise self._stand_in.raises
        asked = repaired_prompt_id(prompt) or prompt.prompt_id
        scripted = {
            CITE_CHOOSE_PROMPT_ID: self._cite(prompt) if asked == CITE_CHOOSE_PROMPT_ID else None,
            CLAIM_PROMPT_ID: self._stand_in.reading,
            CARD_SELECT_PROMPT_ID: self._stand_in.selection,
            CARD_MARKUP_PROMPT_ID: self._stand_in.markup,
            CARD_MARK_AGAIN_PROMPT_ID: self._stand_in.marked_again,
        }.get(asked if asked in (CITE_CHOOSE_PROMPT_ID, CLAIM_PROMPT_ID) else prompt.prompt_id)
        if scripted is None:
            answered = await self._cards.generate_structured(task_class, prompt, schema, params)
        else:
            self._scripted.enqueue(scripted)
            answered = await self._scripted.generate_structured(task_class, prompt, schema, params)
        tokens_in, tokens_out = self._stand_in.billed.get(
            asked, (self._stand_in.input_tokens, self._stand_in.output_tokens)
        )
        usage = ModelUsage(input_tokens=tokens_in, output_tokens=tokens_out, latency_ms=1.0)
        return answered.model_copy(update={"route": route, "usage": usage})

    def _cite(self, prompt: ModelPrompt) -> dict[str, Any]:
        if prompt.prompt_id == CITE_CHOOSE_PROMPT_ID:
            self._cite_prompt = prompt
        answer = self._stand_in.cite
        if isinstance(answer, Exception):
            raise answer
        assert self._cite_prompt is not None
        return {} if answer is None else answer(self._cite_prompt)

    async def embed(self, texts: Sequence[str]) -> EmbeddingResponse:
        raise AssertionError("a web cut embeds nothing")

    async def rerank(self, query: str, documents: Sequence[str]) -> RerankResponse:
        raise AssertionError("a web cut reranks nothing")


@dataclass
class AnthropicStandIn:
    """What answers in place of Anthropic's own service, beneath its SDK, and every request it was sent.

    Each request takes the next of `replies`: a response, an error to raise, or None for the answer its
    schema asks for. Past the last, every request gets that answer.
    """

    replies: list[httpx2.Response | Exception | None] = field(
        default_factory=list[httpx2.Response | Exception | None]
    )
    requests: list[httpx2.Request] = field(default_factory=list[httpx2.Request])
    input_tokens: int = 1000
    output_tokens: int = 100

    def handle(self, request: httpx2.Request) -> httpx2.Response:
        self.requests.append(request)
        reply = self.replies.pop(0) if self.replies else None
        if isinstance(reply, Exception):
            raise reply
        return reply or self.answer(self._asked_for(request))

    def _asked_for(self, request: httpx2.Request) -> dict[str, Any]:
        properties = json.loads(request.content)["output_config"]["format"]["schema"]["properties"]
        return EVERY_PAGE_SELECTION if "passages" in properties else EVERY_PAGE_MARKUP

    def answer(self, answer: object, *, stop_reason: str = "end_turn", **fields: Any) -> httpx2.Response:
        """A 200 with one message, billed at `input_tokens` in and `output_tokens` out."""
        body: dict[str, Any] = {
            "id": "msg_0001",
            "type": "message",
            "role": "assistant",
            "model": "claude-sonnet-5-6",
            "content": [{"type": "text", "text": json.dumps(answer)}],
            "stop_reason": stop_reason,
            "stop_sequence": None,
            "usage": {"input_tokens": self.input_tokens, "output_tokens": self.output_tokens},
            **fields,
        }
        return httpx2.Response(200, json=body, headers={"request-id": "req_0001"})


@dataclass
class AuditLog:
    """CloudWatch Logs, by the two calls the worker's role allows. moto's refuses a record dated before
    the last two weeks, as the service does, and this world's clock stands still."""

    streams: list[str] = field(default_factory=list[str])
    messages: list[str] = field(default_factory=list[str])

    def create_log_stream(self, *, logGroupName: str, logStreamName: str) -> None:  # noqa: N803 - boto3's
        assert logGroupName == AUDIT_LOG_GROUP
        self.streams.append(logStreamName)

    def put_log_events(
        self,
        *,
        logGroupName: str,  # noqa: N803
        logStreamName: str,  # noqa: N803
        logEvents: list[dict[str, Any]],  # noqa: N803
    ) -> dict[str, Any]:
        assert logGroupName == AUDIT_LOG_GROUP
        assert logStreamName in self.streams
        self.messages.extend(event["message"] for event in logEvents)
        return {}


@dataclass
class SearchProviders:
    """The four providers' HTTP. OpenAlex answers with the recorded pages, the others with no results."""

    requests: list[httpx.Request] = field(default_factory=list[httpx.Request])
    status: int = 200
    crossref_seconds: float = 0.0
    """How long each of Crossref's answers takes, and how many of its first ones are a 429."""
    crossref_refusals: int = 0
    only_page: str | None = None
    """The one page OpenAlex finds; None for all of them."""

    async def handle(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if self.status != 200:
            return httpx.Response(self.status)
        match request.url.host:
            case "api.openalex.org":
                works = json.loads(OPENALEX_WORKS.read_text(encoding="utf-8"))
                if self.only_page is not None:
                    works["results"] = [
                        work for work in works["results"] if self.only_page in json.dumps(work)
                    ]
                    assert len(works["results"]) == 1
                return httpx.Response(200, json=works)
            case "api.crossref.org":
                await asyncio.sleep(self.crossref_seconds)
                if self.crossref_refusals > 0:
                    self.crossref_refusals -= 1
                    return httpx.Response(429, headers={"Retry-After": "2"})
                empty: dict[str, Any] = {
                    "status": "ok",
                    "message-type": "work-list",
                    "message": {"items": []},
                }
                return httpx.Response(200, json=empty)
            case "www.federalregister.gov":
                return httpx.Response(200, json={"count": 0, "results": []})
            case "api.govinfo.gov":
                return httpx.Response(200, json={"count": 0, "offsetMark": None, "results": []})
            case host:
                raise AssertionError(f"a provider a web cut may not ask: {host}")

    def hosts(self) -> set[str]:
        return {request.url.host for request in self.requests}


async def no_wait(seconds: float) -> None:
    """The fetcher's politeness, taken as waited."""


class CutWorkerWorld:
    """One worker, and all it can reach."""

    def __init__(self) -> None:
        self.bedrock = BedrockStandIn()
        self.anthropic = AnthropicStandIn()
        self.providers = SearchProviders()
        self.crossref = CrossrefAnswers()
        self.crossref.serve(JOURNAL_DOI, "works-10.5555-jscs.2026.0012.json")
        self.pages = ReplayTransport(load_cassette(name) for name in cassette_names())
        self._started = time.monotonic()
        self.passed = timedelta(0)
        """Time a test lets pass at once."""
        self.dynamodb = _client("dynamodb")
        self.s3 = _client("s3")
        self.logs = AuditLog()
        self.ssm = _client("ssm")
        self.dynamodb.create_table(
            TableName=TABLE,
            KeySchema=[
                {"AttributeName": "pk", "KeyType": "HASH"},
                {"AttributeName": "sk", "KeyType": "RANGE"},
            ],
            AttributeDefinitions=[
                {"AttributeName": "pk", "AttributeType": "S"},
                {"AttributeName": "sk", "AttributeType": "S"},
            ],
            BillingMode="PAY_PER_REQUEST",
        )
        self.s3.create_bucket(Bucket=BUCKET)
        self.set_parameter(OPENALEX_PARAMETER, OPENALEX_KEY)
        self.set_parameter(API_DATA_GOV_PARAMETER, API_DATA_GOV_KEY)
        self.set_parameter(ANTHROPIC_PARAMETER, "placeholder")
        self.jobs = DynamoDbCutJobStore(self.dynamodb, table=TABLE)
        self.results = S3CutResultStore(self.s3, bucket=BUCKET)

    @property
    def now(self) -> datetime:
        """:data:`NOW`, and running: the providers pace themselves by the worker's clock."""
        return NOW + self.passed + timedelta(seconds=time.monotonic() - self._started)

    def set_parameter(self, name: str, value: str) -> None:
        self.ssm.put_parameter(Name=name, Value=value, Type="SecureString", Overwrite=True)

    def seams(self, **changes: Any) -> WorkerSeams:
        """The outside as this world has it, with `changes` put in place of parts of it."""
        given: dict[str, Any] = {
            "dynamodb": self.dynamodb,
            "s3": self.s3,
            "logs": self.logs,
            "ssm": self.ssm,
            "article_transport": self.pages,
            "crossref_transport": httpx.MockTransport(self.crossref.handle),
            "discovery_transport": httpx.MockTransport(self.providers.handle),
            "bedrock": self.bedrock.factory,
            "anthropic_transport": httpx2.MockTransport(self.anthropic.handle),
            "clock": lambda: self.now,
            "sleep": no_wait,
        }
        return WorkerSeams(**{**given, **changes})

    def worker(self, *, environment: Mapping[str, str] = ENVIRONMENT, **changes: Any) -> CutWorker:
        return CutWorker(CutWorkerConfiguration.from_environment(environment), self.seams(**changes))

    def queue(self, *, sentence: str = SENTENCE, link: str | None = None, **changes: Any) -> CutJob:
        """Put a job on the table, asked for a few seconds before the worker's clock."""
        fields: dict[str, Any] = {"sentence": sentence, "topic_id": TOPIC, "created_at": self.now, **changes}
        job = replace(a_cut_job(link=link), **fields)
        return reserve(self.jobs, job)

    def run(self, worker: CutWorker | None = None) -> CutJob:
        """Run the queued job to its end, and return it as the table then holds it."""
        asyncio.run((worker or self.worker()).run(JOB_ID))
        return self.stored()

    def stored(self) -> CutJob:
        job = self.jobs.read(JOB_ID)
        assert job is not None
        return job

    def audit_records(self) -> list[dict[str, Any]]:
        return [json.loads(message) for message in self.logs.messages]

    def stored_files(self) -> list[str]:
        return [item["Key"] for item in self.s3.list_objects_v2(Bucket=BUCKET).get("Contents", [])]


def _client(service: str) -> Any:
    return boto3.client(service, region_name="us-east-1")  # pyright: ignore


__all__ = ["JOB_ID", "NOW", "CutWorkerWorld"]

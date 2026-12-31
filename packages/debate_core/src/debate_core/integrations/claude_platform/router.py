"""`ClaudeModelRouter`: the `ModelRouter` for Claude's Messages API, first-party or on AWS.

One adapter serves both Claude providers, and only the client differs
(v1-e05-t23-claude-platform-on-aws-provider):

* `anthropic_api`: the first-party Claude API, the Anthropic client with the API key
  `providers.anthropic_api_key` holds (`DEBATE_PROVIDERS__ANTHROPIC_API_KEY` in `.env`).
* `claude_platform_aws`: Claude Platform on AWS, the AnthropicAWS client, SigV4-signed in the
  route's region for the workspace `models.claude_workspace_id` names.

Every call is routed by the routing file: the model id, region, `max_tokens`, timeout and effort
come from there, and none is written in this module. The router answers `generate_structured`
only; embeddings and rerank stay on Bedrock, which the routing schema enforces, and are refused here.

## Structured output

The Messages API's structured outputs: `output_config.format` is the requested schema's JSON
Schema (as the SDK's `transform_schema` makes it fit the API), so the answer is one text block of
JSON. It is parsed, handed to record mode (:mod:`debate_core.integrations.models.received_answer`),
and validated strictly by :func:`~debate_core.application.structured_output.validate_model_output`,
like every router's answer. An answer that is not JSON, or that the schema refuses, raises
:class:`~debate_core.application.errors.InvalidModelOutput`, which the structured-output guard
repairs (v1-e05-t05). So does an answer that stopped for any reason but `end_turn`: `max_tokens`
(cut off), `refusal` (the model declined: its own kind of that error,
:class:`~debate_core.application.errors.ModelDeclined`, which names the category and never the
explanation), and the rest. The route's effort, when it names one, is sent as `output_config.effort`;
unset sends none and the model's default applies, as on Bedrock.

## Where a call goes, and as whom

Nothing in the environment decides it. Both clients are given their base URL, so
`ANTHROPIC_BASE_URL` and `ANTHROPIC_AWS_BASE_URL` cannot redirect a call; the first-party client is
given its key, so it reads no `ANTHROPIC_API_KEY` or `ant auth` profile; the AWS client is given
its region and workspace id, with the SDK's signer off. This module signs each call instead
(:func:`sign_request`), with keys from a botocore session over `models.aws_profile` that reads no
profile from the environment, exactly as Bedrock's client does, so `AWS_PROFILE` cannot choose the
role a call is made as, nor fail it. The SDK's own signer could not promise that: it builds a boto3
session that reads `AWS_PROFILE` even when given keys. The keys are read again before each call, so
a refreshed SSO session is picked up as Bedrock's is.

## Retries

The SDK's own retries are off (`max_retries=0`), so the route's `max_attempts` is the only bound. A
429 and a 5xx (529, overloaded, among them) are sent again, waiting what a 429's `Retry-After`
asks for when it says, and otherwise the full-jitter backoff Bedrock waits. A `Retry-After` longer
than :data:`MAX_RETRY_WAIT_SECONDS` is not waited out: the call fails as rate-limited, carrying the
wait. A spent limit is never sent again, whatever its status. Nothing else is retried
(:mod:`debate_core.integrations.claude_platform.failures`).
"""

from __future__ import annotations

import asyncio
import contextlib
import json
import logging
import threading
import time
from collections.abc import Callable, Generator, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, Final, Protocol, cast, override

import anthropic
import botocore.session
import httpx2
from botocore.auth import SigV4Auth
from botocore.awsrequest import AWSRequest
from botocore.credentials import Credentials
from botocore.exceptions import BotoCoreError, NoCredentialsError
from pydantic import BaseModel, JsonValue, SecretStr

from debate_core.application.errors import (
    InvalidModelOutput,
    ModelDeclined,
    ModelUnavailableError,
    OutputProblem,
)
from debate_core.application.model_errors import describe_problems
from debate_core.application.ports.providers import Clock
from debate_core.application.structured_output import validate_model_output
from debate_core.domain.model_contracts import (
    EmbeddingResponse,
    ModelParams,
    ModelPrompt,
    ModelProvider,
    ModelRequest,
    ModelResponse,
    ModelUsage,
    RerankResponse,
    ResolvedRoute,
    TaskClass,
)
from debate_core.integrations.bedrock.prompt_rendering import PromptRenderer, refuse_unregistered_prompt
from debate_core.integrations.bedrock.router import (
    DEFAULT_BACKOFF_BASE_SECONDS,
    DEFAULT_BACKOFF_CAP_SECONDS,
    Jitter,
    Sleep,
    full_jitter,
)
from debate_core.integrations.claude_platform.errors import missing_api_key, missing_workspace_id
from debate_core.integrations.claude_platform.failures import (
    RATE_LIMITED_STATUS,
    is_retried,
    translate_claude_error,
    translate_credential_error,
)
from debate_core.integrations.models.cached_tokens import cached_input_tokens
from debate_core.integrations.models.received_answer import hand_over_answer
from debate_core.integrations.models.routing_policy import CLAUDE_PROVIDERS, RoutingPolicy
from debate_core.integrations.retry_after import retry_after_seconds

__all__ = [
    "ACCEPTED_STOP_REASON",
    "ANTHROPIC_API_URL",
    "CLAUDE_PLATFORM_URL",
    "MAX_RETRY_WAIT_SECONDS",
    "NOT_JSON",
    "SIGNER_LOGGER",
    "SIGNING_SERVICE",
    "UNFINISHED_ANSWER",
    "AwsKeys",
    "ClaudeModelRouter",
    "CredentialSource",
    "SignedClaudePlatformClient",
    "messages_request",
    "profile_credentials",
    "sign_request",
]

SIGNING_SERVICE: Final = "aws-external-anthropic"
"""The SigV4 service name Claude Platform on AWS calls are signed for."""

ANTHROPIC_API_URL: Final = "https://api.anthropic.com"
"""Where every anthropic_api call goes, given to the client so no environment variable moves it."""

CLAUDE_PLATFORM_URL: Final = "https://aws-external-anthropic.{region}.api.aws"
"""Where a claude_platform_aws call in `region` goes: the SDK's own template, given explicitly."""

MAX_RETRY_WAIT_SECONDS: Final = 60.0
"""Longest `Retry-After` a call waits out before its next attempt. A longer one fails the call."""

ACCEPTED_STOP_REASON: Final = "end_turn"
"""The one stop reason a structured answer may come with. Any other is not a finished answer."""

UNFINISHED_ANSWER: Final = "unfinished_answer"
"""The problem type of an answer that stopped for a reason other than :data:`ACCEPTED_STOP_REASON`."""

NOT_JSON: Final = "json_invalid"
"""The problem type of an answer whose text is not one JSON document."""

_NO_PROFILE_FROM_THE_ENVIRONMENT: Final = {"profile": (None, None, None, None)}
"""botocore's `profile` session variable with no environment variable behind it (as Bedrock's)."""


@dataclass(frozen=True, slots=True)
class AwsKeys:
    """The keys one Claude Platform on AWS call is signed with. Never logged, never stored."""

    access_key: str
    secret_key: str
    session_token: str | None

    def __repr__(self) -> str:
        return "AwsKeys(<redacted>)"


class CredentialSource(Protocol):
    """Reads the AWS keys the next call is signed with; may refresh an SSO session to do it."""

    def __call__(self) -> AwsKeys:
        """The keys, or a botocore credential error."""
        ...


def profile_credentials(profile: str | None) -> CredentialSource:
    """The keys of `profile` (`models.aws_profile`), from a session that reads no `AWS_PROFILE`.

    The botocore session is built once and keeps botocore's own refresh of an SSO or assumed-role
    session; each call reads its current keys. With no profile the keys come from the rest of
    botocore's chain, as Bedrock's do.
    """
    session = botocore.session.Session(session_vars=_NO_PROFILE_FROM_THE_ENVIRONMENT, profile=profile)

    def read() -> AwsKeys:
        credentials = session.get_credentials()
        if credentials is None:
            raise NoCredentialsError()
        frozen = credentials.get_frozen_credentials()
        if frozen.access_key is None or frozen.secret_key is None:
            raise NoCredentialsError()
        return AwsKeys(frozen.access_key, frozen.secret_key, frozen.token)

    return read


def messages_request(
    route: ResolvedRoute, user: str, system: str | None, schema: type[BaseModel]
) -> dict[str, Any]:
    """The `messages.create` arguments for one structured call on `route`.

    `max_tokens` is required by the Messages API, and the routing schema requires it on a Claude
    route; a hand-built route without one is refused here, before anything is sent. So is a
    temperature: the API version the SDK sends (2026-10-21) refuses one on every model, the SDK's
    `create` no longer takes one, and the routing schema refuses one on a Claude route. A call that
    asks for one is refused before anything is sent, rather than sent without it and reported with it.
    """
    if route.max_tokens is None:
        raise ValueError(f"route {route.task_class.value} has no max_tokens, which the Messages API requires")
    if route.temperature is not None:
        raise ValueError(
            f"a {route.provider.value} call takes no temperature: the Messages API refuses one on every "
            "model; leave ModelParams.temperature unset"
        )
    output_config: dict[str, Any] = {
        "format": {"type": "json_schema", "schema": anthropic.transform_schema(schema.model_json_schema())}
    }
    if route.effort is not None:
        output_config["effort"] = route.effort.value
    request: dict[str, Any] = {
        "model": route.model_id,
        "max_tokens": route.max_tokens,
        "messages": [{"role": "user", "content": user}],
        "output_config": output_config,
        "timeout": route.timeout_seconds,
    }
    if system is not None:
        request["system"] = system
    return request


SIGNER_LOGGER: Final = "botocore.auth"
"""botocore's signer, which logs the canonical request at DEBUG: the session token is in it."""


class _QuietOnThisThread(logging.Filter):
    """Drops a record while this thread is signing; every other thread's records pass."""

    def __init__(self) -> None:
        super().__init__()
        self._local = threading.local()

    @property
    def signing(self) -> bool:
        return bool(getattr(self._local, "signing", False))

    @signing.setter
    def signing(self, value: bool) -> None:
        self._local.signing = value

    @override
    def filter(self, record: logging.LogRecord) -> bool:
        return not self.signing


_QUIET_SIGNER: Final = _QuietOnThisThread()
logging.getLogger(SIGNER_LOGGER).addFilter(_QUIET_SIGNER)


@contextlib.contextmanager
def _quiet_signer_log() -> Generator[None]:
    """Drop what botocore's signer logs on this thread until the block ends, as Secrets Manager's
    adapter drops its wire log (v1-e40-t02)."""
    _QUIET_SIGNER.signing = True
    try:
        yield
    finally:
        _QUIET_SIGNER.signing = False


def sign_request(request: httpx2.Request, keys: AwsKeys, region: str) -> None:
    """Add the SigV4 headers that sign `request` with `keys` for Claude Platform on AWS in `region`.

    What the SDK's own signer does, with the keys it is given and nothing else: the SDK's signer
    builds a `boto3.Session` with no profile, which reads `AWS_PROFILE`, and a profile the AWS
    config lacks fails every call (found 2026-12-11, anthropic 2.20.0). The `connection` header is
    left unsigned, as the SDK leaves it, because a proxy may drop it. botocore's signer logs the
    canonical request, session token included, at DEBUG; that log is dropped while it signs.
    """
    headers = {name: value for name, value in request.headers.items() if name.lower() != "connection"}
    aws_request = AWSRequest(
        method=request.method.upper(), url=str(request.url), headers=headers, data=request.read()
    )
    signer = SigV4Auth(
        Credentials(keys.access_key, keys.secret_key, keys.session_token), SIGNING_SERVICE, region
    )
    with _quiet_signer_log():
        signer.add_auth(aws_request)
    request.headers.update(dict(aws_request.prepare().headers.items()))


class SignedClaudePlatformClient(anthropic.AsyncAnthropicAWS):
    """The AnthropicAWS client with the SDK's signer off (`skip_auth`) and :func:`sign_request` on.

    `skip_auth` also keeps the SDK from reading an API key or credentials from the environment; the
    workspace id, region and base URL are given, so none is read from there either.
    """

    def __init__(
        self,
        *,
        keys: AwsKeys,
        aws_region: str,
        workspace_id: str | None,
        base_url: str,
        max_retries: int,
        http_client: httpx2.AsyncClient,
    ) -> None:
        super().__init__(
            aws_region=aws_region,
            workspace_id=workspace_id,
            skip_auth=True,
            base_url=base_url,
            max_retries=max_retries,
            http_client=http_client,
        )
        self._signing_keys = keys

    @override
    async def _prepare_request(self, request: httpx2.Request) -> None:
        await super()._prepare_request(request)
        sign_request(request, self._signing_keys, cast("str", self.aws_region))


type HttpClientFactory = Callable[[], httpx2.AsyncClient]
"""Builds the HTTP client the SDK sends through. Tests pass one over a mock transport."""


class ClaudeModelRouter:
    """A `ModelRouter` that calls Claude's Messages API for the routes of one Claude provider.

    `provider` is `anthropic_api` or `claude_platform_aws`; a call routed elsewhere is refused.
    `api_key` is `providers.anthropic_api_key` and `workspace_id` is `models.claude_workspace_id`;
    the one `provider` needs is required here, so a missing setting fails when the router is built,
    before any call. `aws_profile` is `models.aws_profile`, whose keys sign a Claude Platform on AWS
    call (`credentials` replaces that source in tests). `render_prompt` turns a registered prompt
    into text, as Bedrock's router does. `http_client` builds the HTTP client the SDK sends through,
    one per event loop; a test passes one over a mock transport. `clock` dates the answer and reads
    a dated `Retry-After`; `sleep` and `jitter` are the backoff's wait and its random part.
    """

    def __init__(
        self,
        policy: RoutingPolicy,
        *,
        provider: ModelProvider,
        api_key: SecretStr | None = None,
        workspace_id: str | None = None,
        aws_profile: str | None = None,
        credentials: CredentialSource | None = None,
        render_prompt: PromptRenderer = refuse_unregistered_prompt,
        http_client: HttpClientFactory | None = None,
        clock: Clock | None = None,
        sleep: Sleep = asyncio.sleep,
        jitter: Jitter = full_jitter,
        backoff_base_seconds: float = DEFAULT_BACKOFF_BASE_SECONDS,
        backoff_cap_seconds: float = DEFAULT_BACKOFF_CAP_SECONDS,
    ) -> None:
        if provider not in CLAUDE_PROVIDERS:
            raise ValueError(
                f"a Claude router serves claude_platform_aws or anthropic_api, not {provider.value}"
            )
        if backoff_base_seconds <= 0 or backoff_cap_seconds < backoff_base_seconds:
            raise ValueError("the backoff needs a positive base no larger than its cap")
        if provider is ModelProvider.ANTHROPIC_API and api_key is None:
            raise missing_api_key()
        if provider is ModelProvider.CLAUDE_PLATFORM_AWS and not workspace_id:
            raise missing_workspace_id()
        self._policy = policy
        self._provider = provider
        self._api_key = api_key
        self._workspace_id = workspace_id
        self._credentials = credentials
        self._aws_profile = aws_profile
        self._render_prompt = render_prompt
        self._http_client_factory: HttpClientFactory = http_client or anthropic.DefaultAsyncHttpxClient
        self._clock = clock
        self._sleep = sleep
        self._jitter = jitter
        self._backoff_base_seconds = backoff_base_seconds
        self._backoff_cap_seconds = backoff_cap_seconds
        self._http_clients: dict[int, httpx2.AsyncClient] = {}
        self._api_clients: dict[int, anthropic.AsyncAnthropic] = {}

    @property
    def provider(self) -> ModelProvider:
        """The Claude provider this router calls."""
        return self._provider

    # ----------------------------------------------------------------------------------------
    # The port
    # ----------------------------------------------------------------------------------------

    async def generate_structured[OutputT: BaseModel](
        self,
        task_class: TaskClass,
        prompt: ModelPrompt,
        schema: type[OutputT],
        params: ModelParams | None = None,
    ) -> ModelResponse[OutputT]:
        ModelRequest.build(task_class, prompt, schema, params)  # refuses a scoring class first
        route = self._policy.resolve(task_class, params)
        if route.provider is not self._provider:
            raise ValueError(
                f"{task_class.value} routes to {route.provider.value}; "
                f"this router calls {self._provider.value}"
            )
        rendered = self._render_prompt(prompt)
        request = messages_request(route, rendered.user, rendered.system, schema)
        invoked_at = self._now()
        message, latency_ms = await self._send(route, task_class, request)
        usage = _usage_of(message, route, latency_ms)
        output = _structured_output(message, schema, prompt, route, usage)
        return ModelResponse[schema](
            output=output,
            route=route,
            usage=usage,
            prompt_id=prompt.prompt_id,
            prompt_version=prompt.prompt_version,
            provider_request_id=_request_id(message),
            invoked_at=invoked_at,
        )

    async def embed(self, texts: Sequence[str]) -> EmbeddingResponse:  # noqa: ARG002 - the port's signature
        raise ValueError(f"{self._provider.value} does not embed; route embeddings to bedrock")

    async def rerank(self, query: str, documents: Sequence[str]) -> RerankResponse:  # noqa: ARG002
        raise ValueError(f"{self._provider.value} does not rerank; route rerank to bedrock")

    # ----------------------------------------------------------------------------------------
    # Clients and attempts
    # ----------------------------------------------------------------------------------------

    async def _client_for(self, route: ResolvedRoute) -> anthropic.AsyncAnthropic:
        """The SDK client one call on `route` goes through, over this event loop's HTTP client.

        The first-party client is built once per loop. The AWS client is built for each call, with
        the keys read just before it, so a refreshed session is signed with; building one sends
        nothing and reads no environment variable that could change where or as whom it calls.
        """
        loop = id(asyncio.get_running_loop())
        http = self._http_clients.get(loop)
        if http is None:
            http = self._http_client_factory()
            self._http_clients[loop] = http
        if self._provider is ModelProvider.ANTHROPIC_API:
            client = self._api_clients.get(loop)
            if client is None:
                key = cast("SecretStr", self._api_key).get_secret_value()
                client = anthropic.AsyncAnthropic(
                    api_key=key, base_url=ANTHROPIC_API_URL, max_retries=0, http_client=http
                )
                self._api_clients[loop] = client
            return client
        if route.region is None:  # a loaded claude_platform_aws route always has one
            raise ValueError(
                f"route {route.task_class.value} has no region to call Claude Platform on AWS in"
            )
        keys = await asyncio.to_thread(self._read_keys, route)
        return SignedClaudePlatformClient(
            keys=keys,
            aws_region=route.region,
            workspace_id=self._workspace_id,
            base_url=CLAUDE_PLATFORM_URL.format(region=route.region),
            max_retries=0,
            http_client=http,
        )

    def _read_keys(self, route: ResolvedRoute) -> AwsKeys:
        if self._credentials is None:
            try:
                self._credentials = profile_credentials(self._aws_profile)
            except BotoCoreError as error:
                raise translate_credential_error(error, self._provider, route.model_id) from error
        try:
            return self._credentials()
        except BotoCoreError as error:
            raise translate_credential_error(error, self._provider, route.model_id) from error

    async def _send(
        self, route: ResolvedRoute, task_class: TaskClass, request: dict[str, Any]
    ) -> tuple[anthropic.types.Message, float]:
        """Send `request` until it succeeds, fails for good, or uses up the route's attempts.

        Returns the message and the wall-clock milliseconds of the attempt that succeeded.
        """
        max_attempts = self._policy.route_for(task_class).max_attempts
        attempt = 1
        while True:
            client = await self._client_for(route)
            started = time.perf_counter()
            try:
                # `create(**request)` is typed by its `stream` overloads; the answer is checked below.
                answer = cast("object", await client.messages.create(**request))  # pyright: ignore[reportUnknownMemberType]
            except anthropic.AnthropicError as error:
                asked = self._asked_wait(error)
                wait = self._wait_before_retry(error, asked, attempt) if attempt < max_attempts else None
                if wait is not None:
                    await self._sleep(wait)
                    attempt += 1
                    continue
                raise translate_claude_error(
                    error, self._provider, route.model_id, attempts=attempt, retry_after_seconds=asked
                ) from error
            if not isinstance(answer, anthropic.types.Message):  # a body the SDK could not read as one
                raise ModelUnavailableError(
                    self._provider.value, route.model_id, "answered with a response that is not a message"
                )
            return answer, (time.perf_counter() - started) * 1000

    def _asked_wait(self, error: anthropic.AnthropicError) -> float | None:
        """The wait a rate-limited response's `Retry-After` asks for, or `None`."""
        if not isinstance(error, anthropic.APIStatusError) or error.status_code != RATE_LIMITED_STATUS:
            return None
        return retry_after_seconds(error.response.headers.get("retry-after"), now=self._now())

    def _wait_before_retry(
        self, error: anthropic.AnthropicError, asked: float | None, attempt: int
    ) -> float | None:
        """How long to wait after failed attempt `attempt` before the next, or `None` for no next."""
        if not is_retried(error):
            return None
        if asked is not None:
            return asked if asked <= MAX_RETRY_WAIT_SECONDS else None
        return self._backoff(attempt)

    def _backoff(self, attempt: int) -> float:
        """The wait after failed attempt number `attempt` (1-based): full jitter under a doubling ceiling."""
        ceiling = min(self._backoff_cap_seconds, self._backoff_base_seconds * 2 ** (attempt - 1))
        return self._jitter(ceiling)

    def _now(self) -> datetime:
        return self._clock.now() if self._clock is not None else datetime.now(UTC)


# --------------------------------------------------------------------------------------------
# Reading responses
# --------------------------------------------------------------------------------------------


def _usage_of(message: anthropic.types.Message, route: ResolvedRoute, latency_ms: float) -> ModelUsage:
    """The call's tokens: every input token, cached or not, and every output token.

    No call caches a prompt today, so the input is `input_tokens`. A cached prompt's tokens are added at
    the input price, which is too high for tokens read from a cache and too low for tokens written to one
    (:mod:`debate_core.integrations.models.cached_tokens`, which warns of them).
    """
    usage = message.usage
    cached = cached_input_tokens(
        route.model_id, read=usage.cache_read_input_tokens, written=usage.cache_creation_input_tokens
    )
    return ModelUsage(
        input_tokens=usage.input_tokens + cached, output_tokens=usage.output_tokens, latency_ms=latency_ms
    )


def _structured_output[OutputT: BaseModel](
    message: anthropic.types.Message,
    schema: type[OutputT],
    prompt: ModelPrompt,
    route: ResolvedRoute,
    usage: ModelUsage,
) -> OutputT:
    """The schema instance the message's JSON carries, or `InvalidModelOutput` naming no value."""

    def refuse(
        problem: OutputProblem, kind: type[InvalidModelOutput] = InvalidModelOutput
    ) -> InvalidModelOutput:
        return kind(
            prompt.prompt_id,
            prompt.prompt_version,
            describe_problems((problem,)),
            model_id=route.model_id,
            problems=(problem,),
            usage=usage,
        )

    text = "".join(block.text for block in message.content if block.type == "text")
    answer: JsonValue | None
    try:
        answer = cast("JsonValue", json.loads(text)) if text.strip() else None
        parsed = True
    except ValueError:
        answer, parsed = text, False
    hand_over_answer(answer)
    stop_reason = message.stop_reason
    if stop_reason != ACCEPTED_STOP_REASON:
        detail = ""
        declined = stop_reason == "refusal"
        if declined and message.stop_details is not None and message.stop_details.category:
            detail = f" (category {message.stop_details.category})"
        raise refuse(
            OutputProblem(
                loc=(),
                type=UNFINISHED_ANSWER,
                msg=f"the model stopped with {stop_reason!r}{detail}, which is not a finished answer",
            ),
            ModelDeclined if declined else InvalidModelOutput,
        )
    if not parsed:
        raise refuse(OutputProblem(loc=(), type=NOT_JSON, msg="the answer's text is not one JSON document"))
    return validate_model_output(schema, answer, prompt=prompt, model_id=route.model_id, usage=usage)


def _request_id(message: anthropic.types.Message) -> str | None:
    request_id = getattr(message, "_request_id", None)
    return request_id if isinstance(request_id, str) and request_id else None

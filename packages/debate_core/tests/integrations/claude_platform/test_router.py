"""The Claude router, against Messages API responses replayed by a mock transport (v1-e05-t23, ac3).

Nothing here reaches the network: every request goes to an `httpx2.MockTransport` that answers
with a response this module writes, in the shape the Messages API returns, and records the request
so a test can read what the SDK would have sent. The SDK itself is real, so what is checked is what
would leave the machine: the host, the headers, the signature's key and the body.

The identifiers are invented. `KEY` and the AWS keys are sentinels, short enough that no error
shortens them (pydantic cuts long inputs), and no test prints one.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Callable, Iterator, Sequence
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import anthropic
import httpx2
import pytest
from botocore.exceptions import NoCredentialsError
from pydantic import BaseModel, ConfigDict, SecretStr

from debate_core.application.errors import (
    InvalidModelOutput,
    ModelAccessDenied,
    ModelDeclined,
    ModelRequestRejected,
    ModelSpendLimitReached,
    ModelTimedOut,
    ModelUnavailableError,
    ProviderRateLimited,
)
from debate_core.application.settings import ConfigurationError
from debate_core.domain.model_contracts import (
    ModelParams,
    ModelPrompt,
    ModelProvider,
    RenderedPrompt,
    TaskClass,
)
from debate_core.integrations.claude_platform.router import (
    ANTHROPIC_API_URL,
    MAX_RETRY_WAIT_SECONDS,
    NOT_JSON,
    UNFINISHED_ANSWER,
    AwsKeys,
    ClaudeModelRouter,
    profile_credentials,
)
from debate_core.integrations.models.received_answer import receiving_answer
from debate_core.integrations.models.routing_policy import RoutingPolicy
from debate_core.testing.fakes.clock_and_ids import FixedClock

pytestmark = pytest.mark.anyio

KEY = "kq7Zt3sentA1"
"""The API key sentinel."""
WORKSPACE = "wrkspc_t23Q"
ACCESS_KEY = "AKIDt23sentB2"
SECRET_KEY = "scrt23sentC3"
SESSION_TOKEN = "tokt23sentD4"
OTHER_ACCESS_KEY = "AKIDothersE5"
"""Keys of a profile no call may be signed with: what `AWS_PROFILE` names."""
SECRETS = (KEY, SECRET_KEY, SESSION_TOKEN)

REGION = "us-west-2"
NOW = datetime(2026, 12, 11, 12, 0, tzinfo=UTC)
PROMPT = ModelPrompt(
    prompt_id="test.choose-passage", prompt_version="2.1.0", variables={"tag": "Tariffs fail"}
)
RENDERED = RenderedPrompt(user="Choose the passage.", system="You cut cards.")
ANSWER = {"paragraph_id": 4, "start_offset": 10, "end_offset": 90}

ROUTING = {
    "routes": {
        "complex_reasoning": {
            "provider": "claude_platform_aws",
            "model_id": "claude-model-a",
            "region": REGION,
            "max_tokens": 4096,
            "timeout_seconds": 120,
            "effort": "medium",
        },
        "high_volume": {
            "provider": "anthropic_api",
            "model_id": "claude-model-b",
            "max_tokens": 1024,
            "timeout_seconds": 30,
            "max_attempts": 3,
        },
        "deep_audit": {
            "provider": "anthropic_api",
            "model_id": "claude-model-c",
            "max_tokens": 2048,
            "timeout_seconds": 60,
            "effort": "high",
            "max_attempts": 1,
        },
        "embeddings": {
            "provider": "bedrock",
            "model_id": "provider-embedder",
            "region": "us-east-1",
            "timeout_seconds": 30,
        },
    }
}


class PassageChoice(BaseModel):
    """Name the passage that supports the tag, by paragraph and offsets."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    paragraph_id: int
    start_offset: int
    end_offset: int


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture(autouse=True)
def no_ambient_claude_settings(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Environment variables that would move a call, or sign it as someone else, if they were read.

    Every test runs with them set to something wrong, so a test passes only if none is read.
    """
    config = tmp_path / "aws-config"
    config.write_text(
        f"[profile other]\naws_access_key_id = {OTHER_ACCESS_KEY}\naws_secret_access_key = other\n"
        f"[profile t23-profile]\naws_access_key_id = {ACCESS_KEY}\naws_secret_access_key = {SECRET_KEY}\n"
        f"aws_session_token = {SESSION_TOKEN}\n",
        encoding="utf-8",
    )
    (tmp_path / "aws-credentials").write_text("", encoding="utf-8")
    wrong = {
        "AWS_CONFIG_FILE": str(config),
        "AWS_SHARED_CREDENTIALS_FILE": str(tmp_path / "aws-credentials"),
        "AWS_PROFILE": "other",
        "AWS_DEFAULT_PROFILE": "other",
        "AWS_REGION": "eu-north-1",
        "ANTHROPIC_API_KEY": "ambient-api-key",
        "ANTHROPIC_AUTH_TOKEN": "ambient-auth-token",
        "ANTHROPIC_BASE_URL": "https://elsewhere.invalid",
        "ANTHROPIC_AWS_BASE_URL": "https://elsewhere-aws.invalid",
        "ANTHROPIC_AWS_API_KEY": "ambient-aws-api-key",
        "ANTHROPIC_AWS_WORKSPACE_ID": "wrkspc_ambient",
    }
    for name, value in wrong.items():
        monkeypatch.setenv(name, value)
    for name in ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY", "AWS_SESSION_TOKEN"):
        monkeypatch.delenv(name, raising=False)


# ---------------------------------------------------------------------------------------------
# The Messages API, as a mock transport plays it
# ---------------------------------------------------------------------------------------------

type Reply = httpx2.Response | Exception


def message(
    text: str | None = None,
    *,
    answer: object = ANSWER,
    stop_reason: str = "end_turn",
    blocks: Sequence[dict[str, Any]] = (),
    usage: dict[str, int] | None = None,
    stop_details: dict[str, Any] | None = None,
    request_id: str = "req_0001",
) -> httpx2.Response:
    """A 200 carrying one message: `blocks`, then one text block of `text` (or `answer` as JSON)."""
    content = [*blocks, {"type": "text", "text": json.dumps(answer) if text is None else text}]
    body: dict[str, Any] = {
        "id": "msg_0001",
        "type": "message",
        "role": "assistant",
        "model": "claude-model",
        "content": content,
        "stop_reason": stop_reason,
        "stop_sequence": None,
        "usage": usage or {"input_tokens": 120, "output_tokens": 30},
    }
    if stop_details is not None:
        body["stop_details"] = stop_details
    return httpx2.Response(200, json=body, headers={"request-id": request_id})


def failure(
    status: int, kind: str, *, headers: dict[str, str] | None = None, text: str | None = None, **more: Any
) -> httpx2.Response:
    """An error response as the Messages API writes one."""
    body = {"type": "error", "error": {"type": kind, "message": text or f"synthetic {kind}", **more}}
    return httpx2.Response(status, json=body, headers={"request-id": "req_failed", **(headers or {})})


class MessagesApi:
    """Answers each request with the next reply, and keeps every request it was sent."""

    def __init__(self, replies: Sequence[Reply] = ()) -> None:
        self.replies = list(replies)
        self.requests: list[httpx2.Request] = []

    def handle(self, request: httpx2.Request) -> httpx2.Response:
        self.requests.append(request)
        if not self.replies:
            raise AssertionError("the mock Messages API was sent more requests than it was given replies")
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply

    def http_client(self) -> httpx2.AsyncClient:
        return httpx2.AsyncClient(transport=httpx2.MockTransport(self.handle))

    def body(self, index: int = -1) -> dict[str, Any]:
        return json.loads(self.requests[index].content)


class Waits:
    """The backoff's sleep and jitter, recorded instead of taken."""

    def __init__(self) -> None:
        self.slept: list[float] = []
        self.ceilings: list[float] = []

    async def sleep(self, seconds: float) -> None:
        self.slept.append(seconds)

    def jitter(self, ceiling: float) -> float:
        self.ceilings.append(ceiling)
        return ceiling / 2


@pytest.fixture
def policy() -> RoutingPolicy:
    return RoutingPolicy.model_validate(ROUTING)


@pytest.fixture
def waits() -> Waits:
    return Waits()


type MakeRouter = Callable[..., ClaudeModelRouter]


def render(prompt: ModelPrompt) -> RenderedPrompt:
    del prompt
    return RENDERED


@pytest.fixture
def make_router(policy: RoutingPolicy, waits: Waits) -> MakeRouter:
    def build(
        api: MessagesApi, provider: ModelProvider = ModelProvider.ANTHROPIC_API, **overrides: Any
    ) -> ClaudeModelRouter:
        fields: dict[str, Any] = {
            "api_key": SecretStr(KEY),
            "workspace_id": WORKSPACE,
            "credentials": lambda: AwsKeys(ACCESS_KEY, SECRET_KEY, SESSION_TOKEN),
            "render_prompt": render,
            "http_client": api.http_client,
            "clock": FixedClock(NOW),
            "sleep": waits.sleep,
            "jitter": waits.jitter,
        } | overrides
        return ClaudeModelRouter(policy, provider=provider, **fields)

    return build


async def choose(router: ClaudeModelRouter, task_class: TaskClass = TaskClass.HIGH_VOLUME) -> Any:
    return await router.generate_structured(task_class, PROMPT, PassageChoice)


# ---------------------------------------------------------------------------------------------
# Where a call goes, and as whom
# ---------------------------------------------------------------------------------------------


async def test_an_anthropic_api_call_goes_to_the_claude_api_with_the_key_setting(
    make_router: MakeRouter,
) -> None:
    """ANTHROPIC_BASE_URL and ANTHROPIC_API_KEY are set to something else, and neither is read."""
    api = MessagesApi([message()])

    await choose(make_router(api))

    (request,) = api.requests
    assert str(request.url) == f"{ANTHROPIC_API_URL}/v1/messages"
    credential = request.headers.get("authorization", "") + request.headers.get("x-api-key", "")
    assert KEY in credential
    assert "ambient" not in credential


async def test_a_claude_platform_call_goes_to_its_region_for_the_workspace_setting(
    make_router: MakeRouter,
) -> None:
    """ANTHROPIC_AWS_BASE_URL, ANTHROPIC_AWS_WORKSPACE_ID and AWS_REGION are wrong, and none is read."""
    api = MessagesApi([message()])

    await choose(make_router(api, ModelProvider.CLAUDE_PLATFORM_AWS), TaskClass.COMPLEX_REASONING)

    (request,) = api.requests
    assert str(request.url) == f"https://aws-external-anthropic.{REGION}.api.aws/v1/messages"
    assert request.headers["anthropic-workspace-id"] == WORKSPACE
    assert "x-api-key" not in request.headers


async def test_a_claude_platform_call_is_signed_with_the_keys_it_was_given(make_router: MakeRouter) -> None:
    """SigV4 for aws-external-anthropic in the route's region, with the given keys; `AWS_PROFILE`
    names a profile with other keys, and the SDK's own signer would have read it."""
    api = MessagesApi([message()])

    await choose(make_router(api, ModelProvider.CLAUDE_PLATFORM_AWS), TaskClass.COMPLEX_REASONING)

    (request,) = api.requests
    authorization = request.headers["authorization"]
    assert authorization.startswith("AWS4-HMAC-SHA256 Credential=")
    scope = authorization.split("Credential=", 1)[1].split(",", 1)[0].split("/")
    assert (scope[0], scope[2], scope[3], scope[4]) == (
        ACCESS_KEY,
        REGION,
        "aws-external-anthropic",
        "aws4_request",
    )
    assert request.headers["x-amz-security-token"] == SESSION_TOKEN
    signed = authorization.split("SignedHeaders=", 1)[1].split(",", 1)[0].split(";")
    assert {"host", "x-amz-date", "anthropic-workspace-id", "x-amz-security-token"} <= set(signed)
    assert OTHER_ACCESS_KEY not in authorization


async def test_the_router_signs_with_the_models_aws_profile_and_never_aws_profile(
    make_router: MakeRouter,
) -> None:
    """With no credential source given, the keys are `aws_profile`'s, read from the AWS config."""
    api = MessagesApi([message()])
    router = make_router(api, ModelProvider.CLAUDE_PLATFORM_AWS, credentials=None, aws_profile="t23-profile")

    await choose(router, TaskClass.COMPLEX_REASONING)

    authorization = api.requests[0].headers["authorization"]
    assert f"Credential={ACCESS_KEY}/" in authorization


def test_profile_credentials_read_the_named_profile_and_not_aws_profile() -> None:
    keys = profile_credentials("t23-profile")()

    assert (keys.access_key, keys.secret_key, keys.session_token) == (ACCESS_KEY, SECRET_KEY, SESSION_TOKEN)
    assert SECRET_KEY not in repr(keys)


def test_without_a_profile_aws_profile_is_still_not_read(monkeypatch: pytest.MonkeyPatch) -> None:
    """No `models.aws_profile`: botocore's chain without its profile variables. `AWS_PROFILE` names
    `other`, which has keys; the config has no default profile, so there are none to read."""
    monkeypatch.setenv("AWS_EC2_METADATA_DISABLED", "true")

    with pytest.raises(NoCredentialsError):
        profile_credentials(None)()


async def test_an_aws_credential_failure_is_access_denied_and_nothing_is_sent(
    make_router: MakeRouter,
) -> None:
    def no_credentials() -> AwsKeys:
        raise NoCredentialsError()

    api = MessagesApi([])
    router = make_router(api, ModelProvider.CLAUDE_PLATFORM_AWS, credentials=no_credentials)

    with pytest.raises(ModelAccessDenied, match="no usable AWS credentials") as raised:
        await choose(router, TaskClass.COMPLEX_REASONING)

    assert raised.value.hint is not None and "aws sso login" in raised.value.hint
    assert api.requests == []


async def test_a_profile_the_aws_config_lacks_is_access_denied_naming_the_setting(
    make_router: MakeRouter,
) -> None:
    api = MessagesApi([])
    router = make_router(api, ModelProvider.CLAUDE_PLATFORM_AWS, credentials=None, aws_profile="no-such-t23")

    with pytest.raises(ModelAccessDenied, match="models.aws_profile names is not defined"):
        await choose(router, TaskClass.COMPLEX_REASONING)

    assert api.requests == []


def test_an_anthropic_api_router_needs_the_key_setting(policy: RoutingPolicy) -> None:
    with pytest.raises(ConfigurationError, match="DEBATE_PROVIDERS__ANTHROPIC_API_KEY") as raised:
        ClaudeModelRouter(policy, provider=ModelProvider.ANTHROPIC_API)

    assert raised.value.field == "providers.anthropic_api_key"


def test_a_claude_platform_router_needs_the_workspace_setting(policy: RoutingPolicy) -> None:
    with pytest.raises(ConfigurationError) as raised:
        ClaudeModelRouter(policy, provider=ModelProvider.CLAUDE_PLATFORM_AWS, api_key=SecretStr(KEY))

    assert raised.value.field == "models.claude_workspace_id"


def test_a_claude_router_serves_a_claude_provider_only(policy: RoutingPolicy) -> None:
    with pytest.raises(ValueError, match="not bedrock"):
        ClaudeModelRouter(policy, provider=ModelProvider.BEDROCK)


async def test_a_class_routed_to_the_other_claude_provider_is_refused_before_sending(
    make_router: MakeRouter,
) -> None:
    api = MessagesApi([])

    with pytest.raises(ValueError, match="routes to claude_platform_aws"):
        await choose(make_router(api), TaskClass.COMPLEX_REASONING)

    assert api.requests == []


async def test_embeddings_and_rerank_are_refused(make_router: MakeRouter) -> None:
    router = make_router(MessagesApi([]))

    with pytest.raises(ValueError, match="route embeddings to bedrock"):
        await router.embed(["a text"])
    with pytest.raises(ValueError, match="route rerank to bedrock"):
        await router.rerank("a query", ["a document"])


# ---------------------------------------------------------------------------------------------
# What a call sends
# ---------------------------------------------------------------------------------------------


async def test_the_request_asks_for_the_schema_as_structured_output(make_router: MakeRouter) -> None:
    api = MessagesApi([message()])

    await choose(make_router(api))

    body = api.body()
    assert body["model"] == "claude-model-b"
    assert body["max_tokens"] == 1024
    assert body["system"] == RENDERED.system
    assert body["messages"] == [{"role": "user", "content": RENDERED.user}]
    output_format = body["output_config"]["format"]
    assert output_format["type"] == "json_schema"
    assert set(output_format["schema"]["properties"]) == set(ANSWER)
    assert output_format["schema"]["additionalProperties"] is False


async def test_the_routes_effort_is_sent_and_an_unset_one_is_not(make_router: MakeRouter) -> None:
    api = MessagesApi([message(), message()])
    router = make_router(api)

    await choose(router, TaskClass.DEEP_AUDIT)
    await choose(router, TaskClass.HIGH_VOLUME)

    assert api.body(0)["output_config"]["effort"] == "high"
    assert "effort" not in api.body(1)["output_config"]


async def test_a_temperature_is_refused_before_anything_is_sent(make_router: MakeRouter) -> None:
    """The API version the SDK sends refuses any temperature, and the routing schema sets none, so
    only a call's override can ask for one; it is refused rather than dropped and reported as sent."""
    api = MessagesApi([message()])

    with pytest.raises(ValueError, match="takes no temperature"):
        await make_router(api).generate_structured(
            TaskClass.HIGH_VOLUME, PROMPT, PassageChoice, ModelParams(temperature=0.2)
        )

    assert api.requests == []


async def test_the_routes_timeout_bounds_the_call(make_router: MakeRouter) -> None:
    api = MessagesApi([message()])

    await choose(make_router(api, ModelProvider.CLAUDE_PLATFORM_AWS), TaskClass.COMPLEX_REASONING)

    assert float(api.requests[0].headers["x-stainless-timeout"]) == 120


# ---------------------------------------------------------------------------------------------
# What an answer becomes
# ---------------------------------------------------------------------------------------------


async def test_a_valid_answer_is_the_schemas_instance_with_its_route_usage_and_request_id(
    make_router: MakeRouter, policy: RoutingPolicy
) -> None:
    usage = {
        "input_tokens": 120,
        "output_tokens": 30,
        "cache_read_input_tokens": 7,
        "cache_creation_input_tokens": 3,
    }
    thinking = {"type": "thinking", "thinking": "", "signature": "sig"}
    api = MessagesApi([message(blocks=[thinking], usage=usage, request_id="req_7")])

    response = await choose(make_router(api))

    assert response.output == PassageChoice(**ANSWER)
    assert response.route == policy.resolve(TaskClass.HIGH_VOLUME)
    assert (response.usage.input_tokens, response.usage.output_tokens) == (130, 30)
    assert response.usage.latency_ms >= 0
    assert response.provider_request_id == "req_7"
    assert response.invoked_at == NOW
    assert (response.prompt_id, response.prompt_version) == (PROMPT.prompt_id, PROMPT.prompt_version)


async def test_cached_tokens_are_warned_of_once_for_a_model(
    make_router: MakeRouter, caplog: pytest.LogCaptureFixture, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A write is billed above the input price it is counted at, so the log must say it happened."""
    monkeypatch.setattr("debate_core.integrations.models.cached_tokens._WARNED", set[str]())
    usage = {"input_tokens": 120, "output_tokens": 30, "cache_creation_input_tokens": 3}
    api = MessagesApi([message(usage=usage), message(usage=usage)])
    router = make_router(api)

    await choose(router, TaskClass.DEEP_AUDIT)
    await choose(router, TaskClass.DEEP_AUDIT)

    said = [record.getMessage() for record in caplog.records if record.levelno >= logging.WARNING]
    assert said == [
        "claude-model-c reported cached tokens, which no call here asks for: 0 read and 3 written, "
        "counted as input at the input price"
    ]


async def test_the_answer_is_handed_to_record_mode_before_it_is_validated(make_router: MakeRouter) -> None:
    refused = {"paragraph_id": "four", "start_offset": 10, "end_offset": 90}
    api = MessagesApi([message(answer=refused)])

    with receiving_answer() as received, pytest.raises(InvalidModelOutput):
        await choose(make_router(api))

    assert (received.received, received.answer) == (True, refused)


async def test_an_answer_the_schema_refuses_is_invalid_output_naming_no_value(
    make_router: MakeRouter,
) -> None:
    marker = "t23-refused-value"
    api = MessagesApi([message(answer={"paragraph_id": marker, "start_offset": 0, "end_offset": 1})])

    with pytest.raises(InvalidModelOutput) as raised:
        await choose(make_router(api))

    assert raised.value.prompt_id == PROMPT.prompt_id
    assert raised.value.usage is not None and raised.value.usage.output_tokens == 30
    assert marker not in str(raised.value)


async def test_an_answer_that_is_not_json_is_invalid_output(make_router: MakeRouter) -> None:
    api = MessagesApi([message("Paragraph four, offsets ten to ninety.")])

    with pytest.raises(InvalidModelOutput) as raised:
        await choose(make_router(api))

    assert [problem.type for problem in raised.value.problems] == [NOT_JSON]
    assert "Paragraph four" not in str(raised.value)


@pytest.mark.parametrize(
    "stop_reason", ["max_tokens", "refusal", "pause_turn", "model_context_window_exceeded"]
)
async def test_an_answer_that_did_not_finish_is_invalid_output_with_its_usage(
    make_router: MakeRouter, stop_reason: str
) -> None:
    api = MessagesApi([message(stop_reason=stop_reason)])

    with pytest.raises(InvalidModelOutput) as raised:
        await choose(make_router(api))

    assert [problem.type for problem in raised.value.problems] == [UNFINISHED_ANSWER]
    assert stop_reason in str(raised.value)
    assert isinstance(raised.value, ModelDeclined) is (stop_reason == "refusal")
    assert raised.value.usage is not None and raised.value.usage.input_tokens == 120


async def test_a_refusal_names_its_category_and_never_its_explanation(make_router: MakeRouter) -> None:
    details = {"type": "refusal", "category": "cyber", "explanation": "t23-explanation-text"}
    api = MessagesApi([message(stop_reason="refusal", stop_details=details)])

    with pytest.raises(InvalidModelOutput) as raised:
        await choose(make_router(api))

    assert type(raised.value) is ModelDeclined
    assert "category cyber" in str(raised.value)
    assert "t23-explanation-text" not in str(raised.value)


# ---------------------------------------------------------------------------------------------
# Failures and retries
# ---------------------------------------------------------------------------------------------


async def test_a_rate_limited_call_waits_what_retry_after_asks_and_is_sent_again(
    make_router: MakeRouter, waits: Waits
) -> None:
    api = MessagesApi([failure(429, "rate_limit_error", headers={"retry-after": "7"}), message()])

    response = await choose(make_router(api))

    assert response.output == PassageChoice(**ANSWER)
    assert (len(api.requests), waits.slept, waits.ceilings) == (2, [7.0], [])


async def test_a_dated_retry_after_is_measured_from_the_routers_clock(
    make_router: MakeRouter, waits: Waits
) -> None:
    when = (NOW + timedelta(seconds=12)).strftime("%a, %d %b %Y %H:%M:%S GMT")
    api = MessagesApi([failure(429, "rate_limit_error", headers={"retry-after": when}), message()])

    await choose(make_router(api))

    assert waits.slept == [12.0]


@pytest.mark.parametrize(
    ("status", "kind"), [(500, "api_error"), (503, "api_error"), (529, "overloaded_error")]
)
async def test_an_unavailable_or_overloaded_call_is_retried_with_the_backoff(
    make_router: MakeRouter, waits: Waits, status: int, kind: str
) -> None:
    api = MessagesApi([failure(status, kind), failure(status, kind), message()])

    await choose(make_router(api))

    assert len(api.requests) == 3
    assert waits.ceilings == [1.0, 2.0]
    assert waits.slept == [0.5, 1.0]


async def test_a_rate_limit_that_outlasts_the_attempts_is_provider_rate_limited(
    make_router: MakeRouter, waits: Waits
) -> None:
    api = MessagesApi([failure(429, "rate_limit_error", headers={"retry-after": "2"}) for _ in range(3)])

    with pytest.raises(ProviderRateLimited) as raised:
        await choose(make_router(api))

    assert len(api.requests) == 3
    assert waits.slept == [2.0, 2.0]
    assert raised.value.retry_after_seconds == 2.0
    assert "after 3 attempts" in str(raised.value)


async def test_a_retry_after_longer_than_the_cap_fails_at_once_carrying_the_wait(
    make_router: MakeRouter, waits: Waits
) -> None:
    """Longer than a student, or a command, would wait."""
    asked = MAX_RETRY_WAIT_SECONDS + 1
    api = MessagesApi([failure(429, "rate_limit_error", headers={"retry-after": str(int(asked))})])

    with pytest.raises(ProviderRateLimited) as raised:
        await choose(make_router(api))

    assert (len(api.requests), waits.slept) == (1, [])
    assert raised.value.retry_after_seconds == asked


async def test_a_route_with_one_attempt_is_sent_once_and_the_sdk_does_not_retry(
    make_router: MakeRouter, waits: Waits
) -> None:
    api = MessagesApi([failure(529, "overloaded_error"), message()])

    with pytest.raises(ModelUnavailableError, match="HTTP 529"):
        await choose(make_router(api), TaskClass.DEEP_AUDIT)

    assert len(api.requests) == 1
    assert api.requests[0].headers["x-stainless-retry-count"] == "0"
    assert waits.slept == []


@pytest.mark.parametrize(
    ("status", "kind", "error"),
    [
        (400, "invalid_request_error", ModelRequestRejected),
        (402, "billing_error", ModelRequestRejected),
        (404, "not_found_error", ModelRequestRejected),
        (413, "request_too_large", ModelRequestRejected),
        (401, "authentication_error", ModelAccessDenied),
        (403, "permission_error", ModelAccessDenied),
    ],
)
async def test_a_refused_request_is_not_retried(
    make_router: MakeRouter, waits: Waits, status: int, kind: str, error: type[Exception]
) -> None:
    api = MessagesApi([failure(status, kind)])

    with pytest.raises(error) as raised:
        await choose(make_router(api))

    assert (len(api.requests), waits.slept) == (1, [])
    assert str(raised.value).startswith("anthropic_api")


ORGANIZATION_LIMIT = (
    "You have reached your specified API usage limits. You will regain access on 2027-01-01 at 00:00 UTC."
)
WORKSPACE_LIMIT = ORGANIZATION_LIMIT.replace("API usage", "workspace API usage")


@pytest.mark.parametrize(
    "refusal",
    [
        failure(400, "invalid_request_error", text=ORGANIZATION_LIMIT),
        failure(400, "invalid_request_error", text=WORKSPACE_LIMIT),
        failure(
            429,
            "rate_limit_error",
            text="You have reached your API usage limits: your organization has crossed its threshold.",
            details={"error_code": "enforced_spend_limit_reached"},
        ),
        failure(402, "billing_error"),
    ],
    ids=["our-organizations-limit", "our-workspaces-limit", "the-accounts-own-cap", "billing"],
)
async def test_a_spent_limit_is_said_to_be_one_and_is_sent_once(
    make_router: MakeRouter, waits: Waits, refusal: httpx2.Response
) -> None:
    api = MessagesApi([refusal, message()])

    with pytest.raises(ModelSpendLimitReached) as raised:
        await choose(make_router(api))

    assert (len(api.requests), waits.slept) == (1, [])
    assert raised.value.http_status == refusal.status_code


@pytest.mark.parametrize(
    ("status", "kind", "text"),
    [
        (400, "invalid_request_error", "Your specified API usage limits have been reached."),
        (400, "invalid_request_error", f"Error: {ORGANIZATION_LIMIT}"),
        (400, "invalid_request_error", "max_tokens is too large"),
        (400, "another_error", ORGANIZATION_LIMIT),
        (404, "invalid_request_error", ORGANIZATION_LIMIT),
    ],
    ids=["reworded", "not-at-the-start", "an-ordinary-400", "another-type", "another-status"],
)
async def test_a_refusal_short_of_every_sign_of_a_spent_limit_is_an_ordinary_one(
    make_router: MakeRouter, status: int, kind: str, text: str
) -> None:
    with pytest.raises(ModelRequestRejected) as raised:
        await choose(make_router(MessagesApi([failure(status, kind, text=text)])))

    assert type(raised.value) is ModelRequestRejected
    assert (raised.value.http_status, raised.value.error_type) == (status, kind)


@pytest.mark.parametrize(
    ("provider", "task_class", "setting"),
    [
        (ModelProvider.ANTHROPIC_API, TaskClass.HIGH_VOLUME, "DEBATE_PROVIDERS__ANTHROPIC_API_KEY"),
        (ModelProvider.CLAUDE_PLATFORM_AWS, TaskClass.COMPLEX_REASONING, "models.claude_workspace_id"),
    ],
)
async def test_access_denied_names_the_setting_to_check(
    make_router: MakeRouter, provider: ModelProvider, task_class: TaskClass, setting: str
) -> None:
    api = MessagesApi([failure(401, "authentication_error")])

    with pytest.raises(ModelAccessDenied) as raised:
        await choose(make_router(api, provider), task_class)

    assert raised.value.hint is not None and setting in raised.value.hint
    assert str(raised.value).startswith(provider.value)


@pytest.mark.parametrize(
    "transport_error",
    [httpx2.ReadTimeout("synthetic read timeout"), httpx2.ConnectError("synthetic refused connection")],
)
async def test_a_timeout_or_lost_connection_is_unavailable_and_not_retried(
    make_router: MakeRouter, waits: Waits, transport_error: Exception
) -> None:
    api = MessagesApi([transport_error, message()])

    with pytest.raises(ModelUnavailableError) as raised:
        await choose(make_router(api))

    assert (len(api.requests), waits.slept) == (1, [])
    assert isinstance(raised.value, ModelTimedOut) is isinstance(transport_error, httpx2.ReadTimeout)


async def test_no_sdk_error_leaves_the_router(make_router: MakeRouter) -> None:
    api = MessagesApi(
        [httpx2.Response(200, content=b"not json at all", headers={"content-type": "text/plain"})]
    )

    with pytest.raises(ModelUnavailableError, match="not a message") as raised:
        await choose(make_router(api))

    assert not isinstance(raised.value, anthropic.AnthropicError)


# ---------------------------------------------------------------------------------------------
# Logs
# ---------------------------------------------------------------------------------------------


class _Collect(logging.Handler):
    def __init__(self) -> None:
        super().__init__(logging.DEBUG)
        self.text: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.text.append(record.getMessage())


class _DropSecrets(logging.Filter):
    """Keeps pytest's own handlers from printing a leaked secret when a test fails."""

    def filter(self, record: logging.LogRecord) -> bool:
        return not any(secret in record.getMessage() for secret in SECRETS)


@pytest.fixture
def debug_log() -> Iterator[_Collect]:
    root = logging.getLogger()
    collect = _Collect()
    guard = _DropSecrets()
    levels = {name: logging.getLogger(name).level for name in ("", "anthropic", "httpx2", "botocore")}
    for handler in root.handlers:
        handler.addFilter(guard)
    root.addHandler(collect)
    for name in levels:
        logging.getLogger(name).setLevel(logging.DEBUG)
    try:
        yield collect
    finally:
        root.removeHandler(collect)
        for handler in root.handlers:
            handler.removeFilter(guard)
        for name, level in levels.items():
            logging.getLogger(name).setLevel(level)


@pytest.mark.parametrize(
    ("provider", "task_class"),
    [
        (ModelProvider.ANTHROPIC_API, TaskClass.HIGH_VOLUME),
        (ModelProvider.CLAUDE_PLATFORM_AWS, TaskClass.COMPLEX_REASONING),
    ],
)
async def test_debug_logs_carry_no_key_secret_or_session_token(
    make_router: MakeRouter, debug_log: _Collect, provider: ModelProvider, task_class: TaskClass
) -> None:
    api = MessagesApi([message()])

    await choose(make_router(api, provider), task_class)

    logged = "\n".join(debug_log.text)
    assert logged, "nothing was logged at DEBUG, so this test checks nothing"
    leaked = [
        name for name, secret in zip(("key", "secret", "token"), SECRETS, strict=True) if secret in logged
    ]
    assert leaked == []

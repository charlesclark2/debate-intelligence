"""The contract every `ModelRouter` passes, run on the Claude routes (v1-e05-t23, ac2 and ac3).

The router under contract is what `build_model_router` builds for a file that routes the generative
classes to one Claude provider: a dispatcher over the Claude router, whose answers the mock
Messages API replays, and a Bedrock stand-in for embeddings and rerank, which stay on Bedrock. The
route checks are field by field, against the policy.
"""

from __future__ import annotations

import json
from collections.abc import Sequence
from typing import Any

import httpx2
import pytest
from pydantic import BaseModel, SecretStr

from debate_core.application.ports.model_router import ModelRouter
from debate_core.domain.model_contracts import (
    EmbeddingResponse,
    ModelParams,
    ModelPrompt,
    ModelProvider,
    ModelRequest,
    ModelResponse,
    RenderedPrompt,
    RerankResponse,
    TaskClass,
)
from debate_core.integrations.claude_platform.router import AwsKeys, ClaudeModelRouter
from debate_core.integrations.models.provider_dispatch import ProviderDispatchRouter
from debate_core.integrations.models.routing_policy import RoutingPolicy
from debate_core.testing.contracts.model_router import (
    ContractPassage,
    EmbeddingAnswer,
    ModelRouterContract,
    ModelRouterFactory,
    PlannedAnswer,
    RerankAnswer,
    RouteExpectation,
    StructuredAnswer,
    contract_prompt,
    planned_structured,
)
from debate_core.testing.fakes.model_router import ScriptedModelRouter

pytestmark = pytest.mark.anyio


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


def routing(provider: ModelProvider) -> RoutingPolicy:
    """Every generative class on `provider`, embeddings and rerank on Bedrock."""
    region = {"region": "us-west-2"} if provider is ModelProvider.CLAUDE_PLATFORM_AWS else {}
    generative = {
        task_class.value: {
            "provider": provider.value,
            "model_id": f"claude-{task_class.value.replace('_', '-')}",
            "max_tokens": 1024,
            "timeout_seconds": 60,
            **region,
        }
        for task_class in TaskClass
        if task_class.is_generative
    }
    scoring = {
        task_class.value: {
            "provider": "bedrock",
            "model_id": f"provider-{task_class.value}",
            "region": "us-east-1",
            "timeout_seconds": 30,
        }
        for task_class in TaskClass
        if not task_class.is_generative
    }
    return RoutingPolicy.model_validate({"routes": generative | scoring})


class BedrockStandIn:
    """Embeddings and rerank from the scripted fake, reported on the policy's Bedrock route."""

    def __init__(self, policy: RoutingPolicy, scripted: ScriptedModelRouter) -> None:
        self._policy = policy
        self._scripted = scripted

    async def generate_structured[OutputT: BaseModel](
        self,
        task_class: TaskClass,
        prompt: ModelPrompt,
        schema: type[OutputT],
        params: ModelParams | None = None,
    ) -> ModelResponse[OutputT]:
        ModelRequest.build(task_class, prompt, schema, params)  # refuses a scoring class
        raise AssertionError("the Bedrock stand-in answers no generative call")

    async def embed(self, texts: Sequence[str]) -> EmbeddingResponse:
        response = await self._scripted.embed(texts)
        return response.model_copy(update={"route": self._policy.resolve(TaskClass.EMBEDDINGS)})

    async def rerank(self, query: str, documents: Sequence[str]) -> RerankResponse:
        response = await self._scripted.rerank(query, documents)
        return response.model_copy(update={"route": self._policy.resolve(TaskClass.RERANK)})


def _reply(answer: StructuredAnswer) -> httpx2.Response:
    body: dict[str, Any] = {
        "id": "msg_contract",
        "type": "message",
        "role": "assistant",
        "model": "claude-contract",
        "content": [{"type": "text", "text": json.dumps(dict(answer.answer))}],
        "stop_reason": "end_turn",
        "stop_sequence": None,
        "usage": {"input_tokens": 40, "output_tokens": 12},
    }
    return httpx2.Response(200, json=body, headers={"request-id": "req_contract"})


def _rendered(prompt: ModelPrompt) -> RenderedPrompt:
    return RenderedPrompt(user=f"Run {prompt.prompt_id}.")


class _ClaudeContract(ModelRouterContract):
    provider: ModelProvider

    @pytest.fixture
    def policy(self) -> RoutingPolicy:
        return routing(self.provider)

    @pytest.fixture
    def expected_route(self, policy: RoutingPolicy) -> RouteExpectation:
        return policy.resolve

    @pytest.fixture
    def make_router(self, policy: RoutingPolicy) -> ModelRouterFactory:
        def build(answers: Sequence[PlannedAnswer]) -> ModelRouter:
            replies = [_reply(answer) for answer in answers if isinstance(answer, StructuredAnswer)]
            scripted = ScriptedModelRouter(
                [
                    answer.vectors if isinstance(answer, EmbeddingAnswer) else answer.scores
                    for answer in answers
                    if isinstance(answer, EmbeddingAnswer | RerankAnswer)
                ]
            )

            def handle(request: httpx2.Request) -> httpx2.Response:
                del request
                return replies.pop(0)

            claude = ClaudeModelRouter(
                policy,
                provider=self.provider,
                api_key=SecretStr("contract-key"),
                workspace_id="wrkspc_contract",
                credentials=lambda: AwsKeys("AKIDcontract", "contract-secret", None),
                render_prompt=_rendered,
                http_client=lambda: httpx2.AsyncClient(transport=httpx2.MockTransport(handle)),
            )
            return ProviderDispatchRouter(
                policy, {self.provider: claude, ModelProvider.BEDROCK: BedrockStandIn(policy, scripted)}
            )

        return build

    async def test_per_call_overrides_are_reported_on_the_route(
        self, make_router: ModelRouterFactory, expected_route: RouteExpectation | None
    ) -> None:
        """The contract's override test, less its temperature, which a Claude call refuses.

        The Messages API refuses a temperature on every model (the SDK sends API version
        2026-10-21), so the shared test's `temperature=0.5` is refused before anything is sent, and
        the other overrides are reported as the contract requires.
        """
        params = ModelParams(max_tokens=64, timeout_seconds=7)
        router = make_router([planned_structured(TaskClass.HIGH_VOLUME, params=params)])

        response = await router.generate_structured(
            TaskClass.HIGH_VOLUME, contract_prompt(), ContractPassage, params
        )

        assert (response.route.max_tokens, response.route.timeout_seconds) == (64, 7)
        assert expected_route is not None
        assert response.route == expected_route(TaskClass.HIGH_VOLUME, params)
        with pytest.raises(ValueError, match="takes no temperature"):
            await make_router([]).generate_structured(
                TaskClass.HIGH_VOLUME, contract_prompt(), ContractPassage, ModelParams(temperature=0.5)
            )


class TestAnthropicApiRoutesContract(_ClaudeContract):
    """The generative classes on the first-party Claude API."""

    provider = ModelProvider.ANTHROPIC_API


class TestClaudePlatformAwsRoutesContract(_ClaudeContract):
    """The generative classes on Claude Platform on AWS."""

    provider = ModelProvider.CLAUDE_PLATFORM_AWS

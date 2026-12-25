"""A card.select answer that stops before it is finished goes to the repair and is never accepted
(v1-e09-t36-card-select-measured-on-sonnet-5-6, ac2).

Claude Sonnet 5.6 can stop a structured answer two ways Sonnet 5.5's card.select recordings seldom or
never met: `schema_enforcement_failed`, new with it (the output never matched the schema), and
`max_tokens`, because its thinking cannot be turned off and counts toward the limit. Both come as a 200,
and the text beside them can be cut short, empty or, by luck, a whole answer that fits the schema
(https://platform.claude.com/docs/en/build-with-claude/structured-outputs/output-that-never-matches, read
2026-12-21). So each stop is tried with all three, the last being the one a check of the text alone
would accept.

The path is the one a recording takes: the real prompt registry, `config/candidate_routing.claude-5-6.yaml`,
the Claude adapter over the real SDK, record mode, and the structured-output guard. Only the transport is
a mock: nothing reaches the network, and no answer here is a model's.
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any, Final

import httpx2
import pytest
from pydantic import SecretStr

from debate_core.application.model_errors import ModelOutputError, ValidationPolicy
from debate_core.application.settings import find_repository_root
from debate_core.application.structured_output import (
    REPAIR_PROMPT_ID,
    StructuredOutputGuard,
    StructuredResult,
)
from debate_core.domain.model_contracts import ModelPrompt, ModelProvider, TaskClass
from debate_core.evidence.selection_contract import CardSelection
from debate_core.integrations.claude_platform.router import ClaudeModelRouter
from debate_core.integrations.models.model_mode import ModelMode
from debate_core.integrations.models.prompt_registry import PromptRegistry
from debate_core.integrations.models.record_replay import RecordReplayModelRouter
from debate_core.integrations.models.routing_policy import RoutingPolicy

REPOSITORY_ROOT = find_repository_root(Path(__file__).parent)

pytestmark = [
    pytest.mark.anyio,
    pytest.mark.skipif(REPOSITORY_ROOT is None, reason="not running from a source checkout"),
]

NO_CI: Final[Mapping[str, str]] = {}
"""Record mode is refused when CI is true; these recordings are of a mock and go to a temporary folder."""


def _selection(paragraph: int, tag: str) -> dict[str, Any]:
    return {
        "passages": [{"first_paragraph": paragraph, "last_paragraph": paragraph}],
        "tag": {"text": tag, "argument_role": "link", "need_alignment": "direct", "confidence": 0.5},
        "rationale": "Invented for this test.",
        "confidence": 0.5,
    }


STOPPED: Final = _selection(1, "The stopped answer")
"""A whole answer that fits the schema: only its stop reason says it is not one."""
REPAIRED: Final = _selection(2, "The repaired answer")

STOPPED_CONTENT: Final[dict[str, list[dict[str, Any]]]] = {
    "whole-json": [{"type": "text", "text": json.dumps(STOPPED)}],
    "cut-short-json": [{"type": "text", "text": json.dumps(STOPPED)[:60]}],
    "no-content": [],
}
STOP_REASONS: Final = ("schema_enforcement_failed", "max_tokens")

every_stop = pytest.mark.parametrize("stop_reason", STOP_REASONS)
every_content = pytest.mark.parametrize("content", list(STOPPED_CONTENT.values()), ids=list(STOPPED_CONTENT))


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


def reply(content: Sequence[Mapping[str, Any]], stop_reason: str) -> httpx2.Response:
    return httpx2.Response(
        200,
        json={
            "id": "msg_invented",
            "type": "message",
            "role": "assistant",
            "model": "claude-sonnet-5-6",
            "content": list(content),
            "stop_reason": stop_reason,
            "stop_sequence": None,
            "stop_details": None,
            "usage": {"input_tokens": 100, "output_tokens": 40},
        },
    )


def finished(answer: Mapping[str, Any]) -> httpx2.Response:
    return reply([{"type": "text", "text": json.dumps(answer)}], "end_turn")


class MessagesApi:
    """Answers each request with the next reply and keeps what it was sent."""

    def __init__(self, *replies: httpx2.Response) -> None:
        self.replies = list(replies)
        self.requests: list[httpx2.Request] = []

    def handle(self, request: httpx2.Request) -> httpx2.Response:
        self.requests.append(request)
        return self.replies.pop(0)

    def bodies(self) -> list[dict[str, Any]]:
        return [json.loads(request.content) for request in self.requests]


@pytest.fixture(scope="module")
def registry() -> PromptRegistry:
    assert REPOSITORY_ROOT is not None
    return PromptRegistry.load(REPOSITORY_ROOT / "prompts")


def recording(api: MessagesApi, registry: PromptRegistry, cassettes: Path) -> RecordReplayModelRouter:
    """Record mode over the Claude adapter, on the candidate file's card.select route."""
    assert REPOSITORY_ROOT is not None
    policy = RoutingPolicy.load(REPOSITORY_ROOT / "config" / "candidate_routing.claude-5-6.yaml")
    adapter = ClaudeModelRouter(
        policy.for_prompt("card.select"),
        provider=ModelProvider.ANTHROPIC_API,
        api_key=SecretStr("kq7Zt3sentA1"),
        render_prompt=registry.render,
        http_client=lambda: httpx2.AsyncClient(transport=httpx2.MockTransport(api.handle)),
    )
    return RecordReplayModelRouter(adapter, mode=ModelMode.RECORD, cassette_dir=cassettes, environ=NO_CI)


async def select(
    router: RecordReplayModelRouter, registry: PromptRegistry, version: str = "1.2.0"
) -> StructuredResult[CardSelection]:
    variables: dict[str, Any] = {
        "research_need": "An invented need",
        "numbered_snapshot": "[P1] One.\n\n[P2] Two.",
    }
    if version == "1.4.0":
        variables["card_type"] = "link"
    return await StructuredOutputGuard(router, registry).generate(
        TaskClass.COMPLEX_REASONING,
        ModelPrompt(prompt_id="card.select", prompt_version=version, variables=variables),
        CardSelection,
        policy=ValidationPolicy(fail_closed=True),
    )


@every_stop
@every_content
@pytest.mark.parametrize("version", ["1.2.0", "1.4.0"])
async def test_a_stopped_answer_is_repaired_and_the_repair_is_what_is_kept(
    registry: PromptRegistry, tmp_path: Path, stop_reason: str, content: list[dict[str, Any]], version: str
) -> None:
    api = MessagesApi(reply(content, stop_reason), finished(REPAIRED))

    result = await select(recording(api, registry, tmp_path), registry, version)

    assert result.output == CardSelection.model_validate(REPAIRED)
    assert [attempt.prompt_id for attempt in result.attempts] == ["card.select", REPAIR_PROMPT_ID]
    # The repair is told why, and goes to the same model at the same effort.
    first, repair = api.bodies()
    assert stop_reason in repair["messages"][0]["content"]
    assert (repair["model"], repair["output_config"]["effort"]) == (
        first["model"],
        first["output_config"]["effort"],
    )


@every_stop
async def test_an_answer_whose_repair_stops_too_is_refused(
    registry: PromptRegistry, tmp_path: Path, stop_reason: str
) -> None:
    whole = STOPPED_CONTENT["whole-json"]
    api = MessagesApi(reply(whole, stop_reason), reply(whole, stop_reason))

    with pytest.raises(ModelOutputError):
        await select(recording(api, registry, tmp_path), registry)

    assert len(api.requests) == 2


@every_stop
@every_content
async def test_a_recorded_stop_replays_as_a_stop_never_as_the_answer_beside_it(
    registry: PromptRegistry, tmp_path: Path, stop_reason: str, content: list[dict[str, Any]]
) -> None:
    """A cassette holds what the model said, so a replay must still know it was not finished."""
    api = MessagesApi(reply(content, stop_reason), finished(REPAIRED))
    recorded = await select(recording(api, registry, tmp_path), registry)

    replayed = await select(
        RecordReplayModelRouter(None, mode=ModelMode.REPLAY, cassette_dir=tmp_path), registry
    )

    assert replayed.output == recorded.output == CardSelection.model_validate(REPAIRED)
    assert replayed.attempts == recorded.attempts


async def test_every_call_names_the_model_and_its_effort_and_asks_for_no_fallback(
    registry: PromptRegistry, tmp_path: Path
) -> None:
    """Sonnet 5.6's default effort is medium, so an unsent one would be measured as medium. The API retries
    a refused request on another model only when the request carries `fallbacks`, a beta field."""
    api = MessagesApi(reply([], "max_tokens"), finished(REPAIRED))

    await select(recording(api, registry, tmp_path), registry)

    assert [(body["model"], body["output_config"]["effort"]) for body in api.bodies()] == [
        ("claude-sonnet-5-6", "high"),
        ("claude-sonnet-5-6", "high"),
    ]
    assert all("fallbacks" not in body and "thinking" not in body for body in api.bodies())
    assert all("anthropic-beta" not in request.headers for request in api.requests)

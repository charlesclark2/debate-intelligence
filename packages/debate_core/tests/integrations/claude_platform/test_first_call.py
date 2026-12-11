"""The operator's first call on each Claude route, against a mock transport (v1-e05-t23, ac8).

The adapter is the real one and the SDK is real; every request goes to an `httpx2.MockTransport`.
What is checked is what the operator would see: one call per model, its outcome, tokens and priced
cost, and never the key or the model's answer.
"""

from __future__ import annotations

import asyncio
import json
from datetime import date
from pathlib import Path
from typing import Any

import httpx2
import pytest
import yaml
from pydantic import SecretStr

from debate_core.application.settings import Settings
from debate_core.domain.model_contracts import ModelProvider, RenderedPrompt
from debate_core.integrations.claude_platform import first_call
from debate_core.integrations.claude_platform.errors import missing_api_key
from debate_core.integrations.claude_platform.first_call import (
    ACCEPTED,
    Finding,
    render_table,
    render_totals,
    run_first_call,
)
from debate_core.integrations.claude_platform.router import ClaudeModelRouter
from debate_core.integrations.models.routing_policy import RoutingPolicy
from debate_core.integrations.models.usage import PRICING_FILE_NAME, ModelPrice, ModelPricing

KEY = "kq7Zt3firstF6"
"""The API key sentinel; no output may hold it."""
SECRET_ANSWER = "ultramarine"
"""The colour each mock answer names; no output may hold it either."""

ROUTING: dict[str, Any] = {
    "version": 1,
    "routes": {
        "complex_reasoning": {
            "provider": "anthropic_api",
            "model_id": "claude-model-a",
            "max_tokens": 16384,
            "timeout_seconds": 600,
            "effort": "medium",
        },
        "deep_audit": {
            "provider": "anthropic_api",
            "model_id": "claude-model-a",
            "max_tokens": 16384,
            "timeout_seconds": 600,
        },
        "high_volume": {
            "provider": "anthropic_api",
            "model_id": "claude-model-b",
            "max_tokens": 2048,
            "timeout_seconds": 60,
        },
        "embeddings": {
            "provider": "bedrock",
            "model_id": "provider-embedder",
            "region": "us-east-1",
            "timeout_seconds": 30,
        },
    },
}

PRICES = ModelPricing(
    {
        "claude-model-a": ModelPrice(
            input_usd_per_1k_tokens=0.002,
            output_usd_per_1k_tokens=0.01,
            as_of=date(2026, 12, 11),
            source="https://example.invalid/pricing",
        )
    }
)


class MessagesApi:
    """Answers every request with `reply`, and keeps each request it was sent."""

    def __init__(self, status: int = 200) -> None:
        self.status = status
        self.requests: list[httpx2.Request] = []

    def handle(self, request: httpx2.Request) -> httpx2.Response:
        self.requests.append(request)
        if self.status != 200:
            body = {"type": "error", "error": {"type": "authentication_error", "message": "bad key"}}
            return httpx2.Response(self.status, json=body, headers={"request-id": "req_failed"})
        body = {
            "id": "msg_0001",
            "type": "message",
            "role": "assistant",
            "model": "claude-model",
            "content": [{"type": "text", "text": json.dumps({"colour": SECRET_ANSWER})}],
            "stop_reason": "end_turn",
            "stop_sequence": None,
            "usage": {"input_tokens": 40, "output_tokens": 12},
        }
        return httpx2.Response(200, json=body, headers={"request-id": "req_0001"})

    def http_client(self) -> httpx2.AsyncClient:
        return httpx2.AsyncClient(transport=httpx2.MockTransport(self.handle))

    def models_called(self) -> list[str]:
        return [json.loads(request.content)["model"] for request in self.requests]


def builder(api: MessagesApi) -> first_call.RouterBuilder:
    def build(policy: RoutingPolicy, provider: ModelProvider) -> ClaudeModelRouter:
        return ClaudeModelRouter(
            policy,
            provider=provider,
            api_key=SecretStr(KEY),
            render_prompt=lambda _: RenderedPrompt(user="Name the colour."),
            http_client=api.http_client,
        )

    return build


def run(api: MessagesApi, pricing: ModelPricing = PRICES) -> list[Finding]:
    policy = RoutingPolicy.model_validate(ROUTING)
    return asyncio.run(run_first_call(policy, pricing, builder(api)))


def test_each_claude_model_is_called_once_and_bedrock_routes_are_left_out() -> None:
    api = MessagesApi()

    findings = run(api)

    assert api.models_called() == ["claude-model-a", "claude-model-b"]
    assert [finding.routes for finding in findings] == [
        ("complex_reasoning", "deep_audit"),
        ("high_volume",),
    ]
    assert all(finding.outcome == ACCEPTED for finding in findings)


def test_every_call_is_capped_at_the_probe_output_limit() -> None:
    api = MessagesApi()

    run(api)

    caps = {json.loads(request.content)["max_tokens"] for request in api.requests}
    assert caps == {first_call.PROBE_MAX_TOKENS}


def test_a_row_prints_tokens_and_priced_cost_and_an_unpriced_model_says_so() -> None:
    table = render_table(run(MessagesApi()))

    # 40 x 0.002/1K + 12 x 0.01/1K = 0.00008 + 0.00012
    assert (
        "| complex_reasoning, deep_audit | anthropic_api | `claude-model-a` | accepted | 40 | 12 "
        "| $0.000200 |" in table
    )
    assert "| high_volume | anthropic_api | `claude-model-b` | accepted | 40 | 12 | not priced |" in table


def test_the_totals_count_billed_tokens_and_unpriced_calls() -> None:
    totals = render_totals(run(MessagesApi()))

    assert totals == (
        "2 of 2 calls accepted and billed, 80 input and 24 output tokens; $0.000200 priced, 1 not priced."
    )


def test_a_refused_call_names_the_translated_error_and_has_no_cost() -> None:
    findings = run(MessagesApi(status=401))

    assert all(finding.outcome.startswith("refused (ModelAccessDenied: ") for finding in findings)
    table = render_table(findings)
    assert "| - | - | - |" in table
    assert "0 of 2 calls accepted" in render_totals(findings)


def test_a_router_that_cannot_be_built_is_a_failed_row_not_a_crash() -> None:
    def no_key(policy: RoutingPolicy, provider: ModelProvider) -> ClaudeModelRouter:
        del policy, provider
        raise missing_api_key()

    findings = asyncio.run(run_first_call(RoutingPolicy.model_validate(ROUTING), PRICES, no_key))

    assert [finding.outcome.split(":")[0] for finding in findings] == [
        "failed (ConfigurationError",
        "failed (ConfigurationError",
    ]
    assert "DEBATE_PROVIDERS__ANTHROPIC_API_KEY" in findings[0].outcome


def patch_builder(monkeypatch: pytest.MonkeyPatch, api: MessagesApi) -> None:
    """Build every router against `api`, whatever the settings hold."""

    def from_settings(settings: Settings) -> first_call.RouterBuilder:
        del settings
        return builder(api)

    monkeypatch.setattr(first_call, "settings_router_builder", from_settings)


def _write_routing(tmp_path: Path, *, priced: bool) -> Path:
    routing = tmp_path / "candidate_routing.yaml"
    routing.write_text(yaml.safe_dump(ROUTING), encoding="utf-8")
    if priced:
        prices = {
            "version": 1,
            "models": {
                model: {
                    "input_usd_per_1k_tokens": 0.002,
                    "output_usd_per_1k_tokens": 0.01,
                    "as_of": "2026-12-11",
                    "source": "https://example.invalid/pricing",
                }
                for model in ("claude-model-a", "claude-model-b")
            },
        }
        (tmp_path / PRICING_FILE_NAME).write_text(yaml.safe_dump(prices), encoding="utf-8")
    return routing


@pytest.mark.parametrize(("status", "exit_code"), [(200, 0), (401, 1)])
def test_main_prints_neither_the_key_nor_the_answer_and_exits_1_unless_every_call_was_accepted(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    status: int,
    exit_code: int,
) -> None:
    api = MessagesApi(status=status)
    patch_builder(monkeypatch, api)
    routing = _write_routing(tmp_path, priced=True)

    assert first_call.main(["--routing-file", str(routing)]) == exit_code

    printed = capsys.readouterr()
    output = printed.out + printed.err
    assert KEY not in output
    assert SECRET_ANSWER not in output
    assert f"priced from {tmp_path / PRICING_FILE_NAME}" in output


def test_main_reads_the_pricing_file_beside_the_routing_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    patch_builder(monkeypatch, MessagesApi())
    routing = _write_routing(tmp_path, priced=False)

    assert first_call.main(["--routing-file", str(routing)]) == 0

    output = capsys.readouterr().out
    assert f"{tmp_path / PRICING_FILE_NAME} (not found)" in output
    assert "$0.000000 priced, 2 not priced." in output


def test_main_exits_1_when_no_route_goes_to_a_claude_provider(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    patch_builder(monkeypatch, MessagesApi())
    bedrock_only = {"version": 1, "routes": {"embeddings": ROUTING["routes"]["embeddings"]}}
    routing = tmp_path / "bedrock_only.yaml"
    routing.write_text(yaml.safe_dump(bedrock_only), encoding="utf-8")

    assert first_call.main(["--routing-file", str(routing)]) == 1
    assert "routes no generative task class to a Claude provider" in capsys.readouterr().out

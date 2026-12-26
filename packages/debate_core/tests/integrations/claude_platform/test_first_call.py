"""The operator's first call on each Claude route, against a mock transport (v1-e05-t23, ac8).

The adapter and the SDK are real, and so is the router every command builds around them: usage log,
pricing and budget. Every request goes to an `httpx2.MockTransport`. What is checked is what the
operator would see: one call per model, its outcome, the tokens and cost its usage records hold,
and never the key or the model's answer.
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import httpx2
import pytest
import yaml
from pydantic import SecretStr

from debate_core.application.ports.model_router import ModelRouter
from debate_core.application.settings import ConfigurationError, Settings, load_settings
from debate_core.domain.model_contracts import ModelProvider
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
from debate_core.integrations.models.factory import RealRouterFactory
from debate_core.integrations.models.routing_policy import RoutingPolicy
from debate_core.integrations.models.usage import PRICING_FILE_NAME, UsageLog

KEY = "kq7Zt3firstF6"
"""The API key sentinel; no output may hold it."""
SECRET_ANSWER = "ultramarine"
"""The colour each mock answer names; no output may hold it either."""
NO_BUDGET: dict[str, Any] = {
    "budget_usd_per_run": None,
    "budget_usd_daily": None,
    "budget_usd_monthly": None,
}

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

PRICE: dict[str, Any] = {
    "input_usd_per_1k_tokens": 0.002,
    "output_usd_per_1k_tokens": 0.01,
    "as_of": "2026-12-11",
    "source": "https://example.invalid/pricing",
}


class MessagesApi:
    """Answers every request with a message, or with `status`'s error, and keeps each request."""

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


class NoBedrock:
    """Bedrock's stand-in: the routing file names it, and no call may reach it."""

    def __init__(self, policy: RoutingPolicy, *, aws_profile: str | None) -> None:
        del policy, aws_profile

    def __getattr__(self, name: str) -> Any:
        raise AssertionError(f"the first call reached Bedrock's {name}")


def routers(api: MessagesApi) -> dict[ModelProvider, RealRouterFactory]:
    def claude(policy: RoutingPolicy, *, aws_profile: str | None) -> ModelRouter:
        del aws_profile
        return ClaudeModelRouter(
            policy,
            provider=ModelProvider.ANTHROPIC_API,
            api_key=SecretStr(KEY),
            render_prompt=first_call._render,  # noqa: SLF001 - the module's own diagnostic prompt  # pyright: ignore[reportPrivateUsage]
            http_client=api.http_client,
        )

    return {ModelProvider.BEDROCK: NoBedrock, ModelProvider.ANTHROPIC_API: claude}  # pyright: ignore[reportReturnType]


def write_routing(directory: Path, *, priced: Sequence[str] = ("claude-model-a",)) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    routing = directory / "candidate_routing.yaml"
    routing.write_text(yaml.safe_dump(ROUTING), encoding="utf-8")
    prices = {"version": 1, "models": dict.fromkeys(priced, PRICE)}
    (directory / PRICING_FILE_NAME).write_text(yaml.safe_dump(prices), encoding="utf-8")
    return routing


def isolated_settings(tmp_path: Path, overrides: Mapping[str, Any] | None = None) -> Settings:
    """The `test` profile, read from no `.env`: never this machine's dev settings or data."""
    return load_settings(overrides=overrides, environment="test", env_file=tmp_path / "no.env")


def settings_for(tmp_path: Path, routing: Path, **models: Any) -> Settings:
    return isolated_settings(
        tmp_path,
        {
            "models": {"provider": "bedrock", "routing_file": routing, **models},
            "storage": {"data_dir": tmp_path / "data"},
        },
    )


def call(
    tmp_path: Path, api: MessagesApi, *, priced: Sequence[str] = ("claude-model-a",), **models: Any
) -> list[Finding]:
    routing = write_routing(tmp_path / "config", priced=priced)
    settings = settings_for(tmp_path, routing, **(NO_BUDGET | models))
    return run_first_call(settings, real_routers=routers(api), environ={})


def usage_lines(tmp_path: Path) -> list[dict[str, Any]]:
    directory = UsageLog.for_data_dir(tmp_path / "data").directory
    return [
        json.loads(line)
        for path in sorted(directory.glob("*.jsonl"))
        for line in path.read_text(encoding="utf-8").splitlines()
    ]


def test_each_claude_model_is_called_once_and_bedrock_routes_are_left_out(tmp_path: Path) -> None:
    api = MessagesApi()

    findings = call(tmp_path, api)

    assert api.models_called() == ["claude-model-a", "claude-model-b"]
    assert [finding.routes for finding in findings] == [
        ("complex_reasoning", "deep_audit"),
        ("high_volume",),
    ]
    assert all(finding.outcome == ACCEPTED for finding in findings)


def test_a_generative_route_to_bedrock_is_not_called(tmp_path: Path) -> None:
    """Bedrock's first call is its own module's; here a Bedrock route is neither called nor a row."""
    routing = {**ROUTING, "routes": dict(ROUTING["routes"])}
    routing["routes"]["deep_audit"] = {
        "provider": "bedrock",
        "model_id": "anthropic.claude-model-c",
        "inference_profile": "us.anthropic.claude-model-c",
        "region": "us-east-1",
        "max_tokens": 16384,
        "timeout_seconds": 600,
    }
    path = write_routing(tmp_path / "config")
    path.write_text(yaml.safe_dump(routing), encoding="utf-8")
    api = MessagesApi()

    findings = run_first_call(
        settings_for(tmp_path, path, **NO_BUDGET), real_routers=routers(api), environ={}
    )

    assert [(finding.routes, finding.model_id) for finding in findings] == [
        (("complex_reasoning",), "claude-model-a"),
        (("high_volume",), "claude-model-b"),
    ]
    assert api.models_called() == ["claude-model-a", "claude-model-b"]


def test_every_call_is_capped_at_the_probe_output_limit(tmp_path: Path) -> None:
    api = MessagesApi()

    call(tmp_path, api)

    caps = {json.loads(request.content)["max_tokens"] for request in api.requests}
    assert caps == {first_call.PROBE_MAX_TOKENS}


def test_each_call_writes_a_usage_record_priced_from_the_file_beside_the_routing_file(
    tmp_path: Path,
) -> None:
    findings = call(tmp_path, MessagesApi())

    lines = usage_lines(tmp_path)
    assert [(line["model_id"], line["prompt_id"]) for line in lines] == [
        ("claude-model-a", "claude.first-call"),
        ("claude-model-b", "claude.first-call"),
    ]
    # 40 x 0.002/1K + 12 x 0.01/1K = 0.00008 + 0.00012; model b has no price.
    assert [line["estimated_cost_usd"] for line in lines] == [pytest.approx(0.0002), None]
    assert [finding.records[0].model_dump(mode="json") for finding in findings] == lines


def test_a_row_prints_the_records_tokens_and_cost_and_an_unpriced_model_says_so(
    tmp_path: Path,
) -> None:
    table = render_table(call(tmp_path, MessagesApi()))

    assert (
        "| complex_reasoning, deep_audit | anthropic_api | `claude-model-a` | accepted | 40 | 12 "
        "| $0.000200 |" in table
    )
    assert "| high_volume | anthropic_api | `claude-model-b` | accepted | 40 | 12 | not priced |" in table


def test_the_totals_count_the_usage_records_and_unpriced_ones(tmp_path: Path) -> None:
    totals = render_totals(call(tmp_path, MessagesApi()))

    assert totals == (
        "2 of 2 calls accepted; 2 usage records, 80 input and 24 output tokens, "
        "$0.000200 priced, 1 not priced."
    )


def test_under_a_budget_an_unpriced_model_is_refused_before_it_is_called(tmp_path: Path) -> None:
    api = MessagesApi()

    findings = call(tmp_path, api, budget_usd_daily=10.0)

    assert api.models_called() == ["claude-model-a"]
    assert findings[0].outcome == ACCEPTED
    assert findings[1].outcome.startswith("failed (UnpricedModelError: ")
    assert findings[1].records == ()
    assert render_table(findings).endswith("| - | - | - |")


def test_a_refused_call_names_the_translated_error_and_has_no_record(tmp_path: Path) -> None:
    findings = call(tmp_path, MessagesApi(status=401), priced=("claude-model-a", "claude-model-b"))

    assert all(finding.outcome.startswith("refused (ModelAccessDenied: ") for finding in findings)
    assert usage_lines(tmp_path) == []
    assert "0 of 2 calls accepted; 0 usage records" in render_totals(findings)


def test_a_router_that_cannot_be_built_stops_before_any_call(tmp_path: Path) -> None:
    def no_key(policy: RoutingPolicy, *, aws_profile: str | None) -> ModelRouter:
        del policy, aws_profile
        raise missing_api_key()

    routing = write_routing(tmp_path / "config")
    settings = settings_for(tmp_path, routing, **NO_BUDGET)
    factories: dict[ModelProvider, RealRouterFactory] = {
        ModelProvider.BEDROCK: NoBedrock,  # pyright: ignore[reportAssignmentType]
        ModelProvider.ANTHROPIC_API: no_key,
    }

    with pytest.raises(ConfigurationError, match="DEBATE_PROVIDERS__ANTHROPIC_API_KEY"):
        run_first_call(settings, real_routers=factories, environ={})


def test_the_diagnostic_routers_bind_the_key_setting_and_refuse_without_it(tmp_path: Path) -> None:
    routing = write_routing(tmp_path / "config")
    policy = RoutingPolicy.load(routing)
    without = settings_for(tmp_path, routing)
    with_key = without.model_copy(
        update={"providers": without.providers.model_copy(update={"anthropic_api_key": SecretStr(KEY)})}
    )

    factory = first_call.diagnostic_routers(with_key)[ModelProvider.ANTHROPIC_API]
    assert isinstance(factory(policy, aws_profile=None), ClaudeModelRouter)
    with pytest.raises(ConfigurationError, match="DEBATE_PROVIDERS__ANTHROPIC_API_KEY"):
        first_call.diagnostic_routers(without)[ModelProvider.ANTHROPIC_API](policy, aws_profile=None)


@pytest.fixture
def main_routing(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """`main` reads the test profile with the provider, budget and data directory a dev run has."""
    routing = write_routing(tmp_path / "config", priced=("claude-model-a", "claude-model-b"))

    def load(*, overrides: Mapping[str, Any] | None = None) -> Settings:
        models = {"provider": "bedrock", **NO_BUDGET, **(overrides or {}).get("models", {})}
        return isolated_settings(tmp_path, {"models": models, "storage": {"data_dir": tmp_path / "data"}})

    monkeypatch.setattr(first_call, "load_settings", load)
    return routing


def stand_in_routers(monkeypatch: pytest.MonkeyPatch, api: MessagesApi) -> None:
    def diagnostic(settings: Settings) -> dict[ModelProvider, RealRouterFactory]:
        del settings
        return routers(api)

    monkeypatch.setattr(first_call, "diagnostic_routers", diagnostic)


@pytest.mark.parametrize(("status", "exit_code"), [(200, 0), (401, 1)])
def test_main_prints_neither_the_key_nor_the_answer_and_exits_1_unless_every_call_was_accepted(
    main_routing: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    status: int,
    exit_code: int,
) -> None:
    stand_in_routers(monkeypatch, MessagesApi(status=status))

    assert first_call.main(["--routing-file", str(main_routing)]) == exit_code

    printed = capsys.readouterr()
    output = printed.out + printed.err
    assert KEY not in output
    assert SECRET_ANSWER not in output
    assert f"priced from {main_routing.parent / PRICING_FILE_NAME}" in output


def test_main_refuses_a_profile_that_answers_from_the_fake(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    routing = write_routing(tmp_path / "config")

    def load(*, overrides: Mapping[str, Any] | None = None) -> Settings:
        return isolated_settings(tmp_path, overrides)

    monkeypatch.setattr(first_call, "load_settings", load)

    assert first_call.main(["--routing-file", str(routing)]) == 1
    assert "answers every call from the fake; run with DEBATE_ENV=dev" in capsys.readouterr().out


def test_main_exits_1_when_no_route_goes_to_a_claude_provider(
    main_routing: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    stand_in_routers(monkeypatch, MessagesApi())
    bedrock_only = {"version": 1, "routes": {"embeddings": ROUTING["routes"]["embeddings"]}}
    routing = main_routing.parent / "bedrock_only.yaml"
    routing.write_text(yaml.safe_dump(bedrock_only), encoding="utf-8")

    assert first_call.main(["--routing-file", str(routing)]) == 1
    assert "routes no generative task class and no prompt to a Claude provider" in capsys.readouterr().out


# ------------------------------------------------------------------------------------------------
# A prompt's own route: dev's card.select and its repair (v1-e09-t14)
# ------------------------------------------------------------------------------------------------

REPOSITORY_CONFIG = Path(__file__).resolve().parents[5] / "config"
DEV_ROUTING_FILE = REPOSITORY_CONFIG / "model_routing.dev.yaml"
CARD_SELECT_ROW = ("card.select", "card.select's repair (model.repair)")
CARD_MARKUP_ROW = ("card.markup", "card.markup's repair (model.repair)")


def dev_prompt_routes() -> list[tuple[tuple[str, str], dict[str, Any]]]:
    """Each row the first call shows for dev's file, with its prompt route, read as plain YAML."""
    routes = yaml.safe_load(DEV_ROUTING_FILE.read_text(encoding="utf-8"))["prompt_routes"]
    return [(CARD_MARKUP_ROW, routes["card.markup"]), (CARD_SELECT_ROW, routes["card.select"])]


def dev_routing(directory: Path) -> Path:
    """Dev's committed routing file, with the committed pricing file beside it."""
    directory.mkdir(parents=True, exist_ok=True)
    routing = directory / DEV_ROUTING_FILE.name
    routing.write_text(DEV_ROUTING_FILE.read_text(encoding="utf-8"), encoding="utf-8")
    pricing = (REPOSITORY_CONFIG / PRICING_FILE_NAME).read_text(encoding="utf-8")
    (directory / PRICING_FILE_NAME).write_text(pricing, encoding="utf-8")
    return routing


def test_dev_s_file_calls_each_prompt_s_own_route_once_and_names_its_repair(tmp_path: Path) -> None:
    """Every class of dev's file is on Bedrock, which is never called; its two prompt routes are."""
    rows = dev_prompt_routes()
    api = MessagesApi()
    routing = dev_routing(tmp_path / "config")

    findings = run_first_call(
        settings_for(tmp_path, routing, **NO_BUDGET), real_routers=routers(api), environ={}
    )

    assert [(finding.routes, finding.provider, finding.model_id) for finding in findings] == [
        (row, route["provider"], route["model_id"]) for row, route in rows
    ]
    assert [finding.outcome for finding in findings] == [ACCEPTED, ACCEPTED]
    assert api.models_called() == [route["model_id"] for _, route in rows]
    sent = [json.loads(request.content) for request in api.requests]
    assert [body["output_config"]["effort"] for body in sent] == [route["effort"] for _, route in rows]
    assert [body["max_tokens"] for body in sent] == [first_call.PROBE_MAX_TOKENS] * 2


def test_dev_s_probes_are_recorded_as_their_prompt_at_version_first_call_and_priced(tmp_path: Path) -> None:
    """Under dev's budget each call is priced at its prompt's own route, from the file beside the routing."""
    routing = dev_routing(tmp_path / "config")

    findings = run_first_call(
        settings_for(tmp_path, routing, budget_usd_daily=1.0), real_routers=routers(MessagesApi()), environ={}
    )

    assert [finding.outcome for finding in findings] == [ACCEPTED, ACCEPTED]
    assert [
        (line["prompt_id"], line["prompt_version"], line["model_id"], line["estimated_cost_usd"] is not None)
        for line in usage_lines(tmp_path)
    ] == [(row[0], "first-call", route["model_id"], True) for row, route in dev_prompt_routes()]


def test_main_on_dev_s_file_prints_each_prompt_s_row_and_exits_0(
    main_routing: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    stand_in_routers(monkeypatch, MessagesApi())
    routing = dev_routing(main_routing.parent / "dev")

    assert first_call.main(["--routing-file", str(routing)]) == 0

    output = capsys.readouterr().out
    for row, route in dev_prompt_routes():
        assert f"| {', '.join(row)} | {route['provider']} | `{route['model_id']}` | accepted |" in output
    assert KEY not in output
    assert SECRET_ANSWER not in output


def test_a_prompt_route_to_a_model_a_class_route_calls_joins_that_row(tmp_path: Path) -> None:
    """Each model is asked once: card.select's route to claude-model-b is high_volume's target too."""
    routing = {
        **ROUTING,
        "prompt_routes": {
            "card.select": {
                "provider": "anthropic_api",
                "model_id": "claude-model-b",
                "max_tokens": 16384,
                "timeout_seconds": 600,
                "effort": "high",
            }
        },
    }
    path = write_routing(tmp_path / "config")
    path.write_text(yaml.safe_dump(routing), encoding="utf-8")
    api = MessagesApi()

    findings = run_first_call(
        settings_for(tmp_path, path, **NO_BUDGET), real_routers=routers(api), environ={}
    )

    assert [(finding.routes, finding.model_id) for finding in findings] == [
        (("complex_reasoning", "deep_audit"), "claude-model-a"),
        (("high_volume", *CARD_SELECT_ROW), "claude-model-b"),
    ]
    assert api.models_called() == ["claude-model-a", "claude-model-b"]


def test_model_repair_s_own_route_is_named_for_the_repairs_it_serves(tmp_path: Path) -> None:
    routing = {
        "version": 1,
        "routes": {
            "complex_reasoning": {
                "provider": "bedrock",
                "model_id": "anthropic.claude-model-c",
                "region": "us-east-1",
                "max_tokens": 16384,
                "timeout_seconds": 600,
            }
        },
        "prompt_routes": {
            "model.repair": {
                "provider": "anthropic_api",
                "model_id": "claude-model-e",
                "max_tokens": 8192,
                "timeout_seconds": 300,
            }
        },
    }
    path = write_routing(tmp_path / "config")
    path.write_text(yaml.safe_dump(routing), encoding="utf-8")
    api = MessagesApi()

    findings = run_first_call(
        settings_for(tmp_path, path, **NO_BUDGET), real_routers=routers(api), environ={}
    )

    assert [(finding.routes, finding.model_id) for finding in findings] == [
        (("model.repair (each repair of a prompt without a route of its own)",), "claude-model-e")
    ]
    assert api.models_called() == ["claude-model-e"]

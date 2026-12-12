"""What a composition root passes as `real_router`, and what it builds (v1-e05-t23, ac2 and ac3).

`real_routers(registry, settings)` is one factory per provider. These tests build them for real,
with the SDK installed and nothing sent: building a router reads no credential and calls nothing.
"""

from __future__ import annotations

import importlib
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest
from pydantic import SecretStr

from debate_core.application.settings import ConfigurationError, Settings, load_settings
from debate_core.domain.model_contracts import ModelProvider
from debate_core.integrations import claude_platform
from debate_core.integrations.claude_platform import (
    ClaudeNotInstalledError,
    claude_router_factories,
    real_routers,
    require_claude_sdk,
)
from debate_core.integrations.claude_platform.router import ClaudeModelRouter
from debate_core.integrations.models.factory import build_model_router
from debate_core.integrations.models.prompt_registry import PromptRegistry
from debate_core.integrations.models.routing_policy import RoutingPolicy

KEY = "kq7Zt3sentA1"
WORKSPACE = "wrkspc_t23Q"

ROUTING = """
version: 1
routes:
  complex_reasoning:
    provider: claude_platform_aws
    model_id: claude-model-a
    region: us-west-2
    max_tokens: 4096
    timeout_seconds: 60
  high_volume:
    provider: anthropic_api
    model_id: claude-model-b
    max_tokens: 1024
    timeout_seconds: 60
"""


@pytest.fixture
def registry(tmp_path: Path) -> PromptRegistry:
    (tmp_path / "prompts").mkdir()
    return PromptRegistry.load(tmp_path / "prompts")


def settings_for(tmp_path: Path, *, key: str | None = KEY, workspace: str | None = WORKSPACE) -> Settings:
    directory = tmp_path / "config"
    directory.mkdir(exist_ok=True)
    (directory / "model_routing.test.yaml").write_text(ROUTING, encoding="utf-8")
    return load_settings(
        environment="test",
        overrides={
            "models": {
                "provider": "bedrock",
                "routing_file": str(directory / "model_routing.test.yaml"),
                "budget_usd_daily": None,
                "claude_workspace_id": workspace,
            },
            "providers": {"anthropic_api_key": key},
            "storage": {"data_dir": str(tmp_path / "data")},
        },
        env_file=tmp_path / "no.env",
    )


def test_real_routers_has_a_factory_for_every_provider(registry: PromptRegistry, tmp_path: Path) -> None:
    factories = real_routers(registry, settings_for(tmp_path))

    assert set(factories) == {
        ModelProvider.BEDROCK,
        ModelProvider.CLAUDE_PLATFORM_AWS,
        ModelProvider.ANTHROPIC_API,
    }


def test_the_claude_factories_bind_the_key_and_the_workspace_from_the_settings(
    registry: PromptRegistry, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    bound: dict[ModelProvider, dict[str, object]] = {}

    def spy(policy: object, *, provider: ModelProvider, **fields: object) -> object:
        del policy
        bound[provider] = fields
        return object()

    monkeypatch.setattr(claude_platform, "claude_model_router", spy)
    for factory in claude_router_factories(registry, settings_for(tmp_path)).values():
        factory(object(), aws_profile="t23-profile")  # pyright: ignore[reportArgumentType]

    assert set(bound) == {ModelProvider.CLAUDE_PLATFORM_AWS, ModelProvider.ANTHROPIC_API}
    for fields in bound.values():
        assert isinstance(fields["api_key"], SecretStr)
        assert fields["api_key"].get_secret_value() == KEY
        assert (fields["workspace_id"], fields["aws_profile"]) == (WORKSPACE, "t23-profile")
        assert fields["render_prompt"] == registry.render


def test_live_mode_builds_one_claude_router_per_claude_provider(
    registry: PromptRegistry, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The routing file names both Claude providers and no Bedrock route, so Bedrock is not built."""
    settings = settings_for(tmp_path)
    built: list[object] = []
    build_claude = claude_platform.claude_model_router

    def keep(policy: RoutingPolicy, **fields: Any) -> object:
        router = build_claude(policy, **fields)
        built.append(router)
        return router

    monkeypatch.setattr(claude_platform, "claude_model_router", keep)

    build_model_router(settings, mode="live", real_router=real_routers(registry, settings))

    assert all(isinstance(router, ClaudeModelRouter) for router in built)
    assert sorted(router.provider for router in built if isinstance(router, ClaudeModelRouter)) == [
        ModelProvider.ANTHROPIC_API,
        ModelProvider.CLAUDE_PLATFORM_AWS,
    ]


@pytest.mark.parametrize(
    ("missing", "field"),
    [({"key": None}, "providers.anthropic_api_key"), ({"workspace": None}, "models.claude_workspace_id")],
)
def test_a_missing_key_or_workspace_fails_when_the_router_is_built(
    registry: PromptRegistry, tmp_path: Path, missing: dict[str, None], field: str
) -> None:
    settings = settings_for(tmp_path, **missing)

    with pytest.raises(ConfigurationError) as raised:
        build_model_router(settings, mode="live", real_router=real_routers(registry, settings))

    assert raised.value.field == field


def test_a_missing_sdk_is_a_configuration_error_naming_the_extra(monkeypatch: pytest.MonkeyPatch) -> None:
    real_import = importlib.import_module

    def without_anthropic(name: str, package: str | None = None) -> ModuleType:
        if name == "anthropic":
            raise ModuleNotFoundError("No module named 'anthropic'", name="anthropic")
        return real_import(name, package)

    monkeypatch.setattr(importlib, "import_module", without_anthropic)

    with pytest.raises(ClaudeNotInstalledError, match=r"debate-core\[claude\]") as raised:
        require_claude_sdk()

    assert raised.value.field == "models.routing_file"

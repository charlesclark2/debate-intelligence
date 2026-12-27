"""The Claude adapter: Claude's Messages API as a `ModelRouter`, first-party or on AWS (v1-e05-t23).

One adapter, two providers a route may name (:mod:`debate_core.integrations.claude_platform.router`):
`anthropic_api`, the first-party Claude API with the key `providers.anthropic_api_key` holds, and
`claude_platform_aws`, Claude Platform on AWS, signed with `models.aws_profile`'s keys for the
workspace `models.claude_workspace_id` names. The only package in `debate_core` that may import the
Anthropic SDK. The SDK is the `claude` extra (`debate-core[claude]`), not a dependency of
`debate-core` itself, so importing this package imports no SDK: :func:`claude_model_router` is
where it is first needed, and where its absence is reported, as :class:`ClaudeNotInstalledError`.

A composition root passes :func:`real_routers` as `build_model_router`'s `real_router`, one
factory per provider, and the factory builds only the providers the routing file routes to::

    registry = PromptRegistry.load(repository_root / DEFAULT_PROMPT_DIRECTORY)
    router = build_model_router(settings, mode=mode, real_router=real_routers(registry, settings))

So a routing file that names Bedrock only never loads this SDK, and a file naming anthropic_api
with no key set fails when the router is built, naming the setting, before any call.
"""

from __future__ import annotations

import asyncio
import functools
import importlib
from collections.abc import Awaitable, Callable
from typing import TYPE_CHECKING

from pydantic import JsonValue, SecretStr

from debate_core.application.ports.model_router import ModelRouter
from debate_core.application.ports.providers import Clock
from debate_core.application.settings import Settings
from debate_core.domain.model_contracts import ModelProvider
from debate_core.integrations import bedrock
from debate_core.integrations.bedrock.prompt_rendering import PromptRenderer, refuse_unregistered_prompt
from debate_core.integrations.claude_platform.errors import CLAUDE_EXTRA, ClaudeNotInstalledError
from debate_core.integrations.models.factory import RealRouterFactory
from debate_core.integrations.models.prompt_registry import PromptRegistry
from debate_core.integrations.models.routing_policy import CLAUDE_PROVIDERS, RoutingPolicy

if TYPE_CHECKING:
    import httpx2

    from debate_core.integrations.claude_platform.reachability import KeyAnswer

__all__ = [
    "CLAUDE_EXTRA",
    "ClaudeNotInstalledError",
    "claude_http_client",
    "claude_key_answer",
    "claude_model_router",
    "claude_provider_findings",
    "claude_router_factories",
    "real_routers",
    "require_claude_sdk",
]


def require_claude_sdk() -> None:
    """Raise :class:`ClaudeNotInstalledError` unless the Anthropic SDK, with its AWS signing, imports."""
    try:
        for name in ("anthropic", "boto3", "botocore"):
            importlib.import_module(name)
    except ImportError as error:
        raise ClaudeNotInstalledError() from error


def claude_model_router(
    policy: RoutingPolicy,
    *,
    provider: ModelProvider,
    aws_profile: str | None = None,
    api_key: SecretStr | None = None,
    workspace_id: str | None = None,
    render_prompt: PromptRenderer = refuse_unregistered_prompt,
    http_client: Callable[[], httpx2.AsyncClient] | None = None,
    clock: Clock | None = None,
    sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
) -> ModelRouter:
    """The Claude router for `provider`'s routes in a validated policy; a `RealRouterFactory` once bound.

    Raises :class:`ClaudeNotInstalledError` when the SDK is missing, and a configuration error naming
    the setting when `provider` needs a key or a workspace id that is not set. Nothing is sent and no
    credential is read until the first call. A caller that closes its connections when its work ends gives
    `http_client`, and one with a clock of its own `clock` and `sleep`, as the cut worker does for each job.
    """
    require_claude_sdk()
    from debate_core.integrations.claude_platform.router import ClaudeModelRouter  # noqa: PLC0415

    return ClaudeModelRouter(
        policy,
        provider=provider,
        api_key=api_key,
        workspace_id=workspace_id,
        aws_profile=aws_profile,
        render_prompt=render_prompt,
        http_client=http_client,
        clock=clock,
        sleep=sleep,
    )


def claude_http_client(transport: httpx2.AsyncBaseTransport | None = None) -> httpx2.AsyncClient:
    """The HTTP client the SDK sends through, for a caller that closes it. A test gives `transport`."""
    require_claude_sdk()
    import anthropic  # noqa: PLC0415

    return anthropic.DefaultAsyncHttpxClient(transport=transport)


async def claude_key_answer(api_key: SecretStr, http: httpx2.AsyncClient) -> KeyAnswer:
    """What the Claude API says of `api_key`, by one list of models, which is not billed (`v1-e42-t14`)."""
    from debate_core.integrations.claude_platform.reachability import key_answer  # noqa: PLC0415

    return await key_answer(api_key, http)


def claude_router_factories(
    registry: PromptRegistry, settings: Settings
) -> dict[ModelProvider, RealRouterFactory]:
    """One factory per Claude provider, sending each prompt as `registry` renders it.

    The key and the workspace id are bound from `settings` here; `models.aws_profile` is passed by
    `build_model_router` when it calls a factory, as it is for Bedrock's.
    """
    return {
        provider: functools.partial(
            claude_model_router,
            provider=provider,
            api_key=settings.providers.anthropic_api_key,
            workspace_id=settings.models.claude_workspace_id,
            render_prompt=registry.render,
        )
        for provider in sorted(CLAUDE_PROVIDERS)
    }


def real_routers(registry: PromptRegistry, settings: Settings) -> dict[ModelProvider, RealRouterFactory]:
    """Every provider's factory: what a composition root passes as `build_model_router`'s `real_router`.

    Bedrock's is looked up on its module when this is called, so a test that stands in for
    `debate_core.integrations.bedrock.bedrock_router_factory` stands in for it here too.
    """
    return {
        ModelProvider.BEDROCK: bedrock.bedrock_router_factory(registry),
        **claude_router_factories(registry, settings),
    }


def claude_provider_findings(settings: Settings) -> list[JsonValue]:
    """Whether each Claude provider is configured and accepts its credentials: `doctor --claude` (ac7).

    One `GET /v1/models` to each configured provider, which is not billed
    (:mod:`debate_core.integrations.claude_platform.reachability`). Raises
    :class:`ClaudeNotInstalledError` when the SDK is missing.
    """
    require_claude_sdk()
    from debate_core.integrations.claude_platform.reachability import check_claude_providers  # noqa: PLC0415

    return [finding.as_json() for finding in check_claude_providers(settings)]

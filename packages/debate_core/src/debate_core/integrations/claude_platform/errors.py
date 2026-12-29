"""The Claude adapter's own failures, which come before any call: the SDK, a key or a workspace is missing.

Every failure of a model *call* is one of the port's errors in
:mod:`debate_core.application.errors`. This module holds the ones a composition root meets when it
builds the router, and it imports nothing from the Anthropic SDK, so it can be raised where the SDK
is missing.
"""

from __future__ import annotations

from typing import Final

from debate_core.application.settings import ConfigurationError

__all__ = [
    "API_KEY_VARIABLE",
    "CLAUDE_EXTRA",
    "RUNBOOK",
    "ClaudeNotInstalledError",
    "missing_api_key",
    "missing_workspace_id",
]

CLAUDE_EXTRA: Final = "debate-core[claude]"
"""The extra that installs `anthropic[aws]`. The CLI depends on it; a bare `debate-core` does not."""

API_KEY_VARIABLE: Final = "DEBATE_PROVIDERS__ANTHROPIC_API_KEY"
"""Where the first-party API key is read from: the environment, `.env` or the per-user credentials file,
never a committed file."""

RUNBOOK: Final = "docs/runbooks/claude-api-provider.md"
"""The runbook that says how to set either provider up."""


class ClaudeNotInstalledError(ConfigurationError):
    """A route names a Claude provider and a real call was asked for, but the SDK is not installed.

    A configuration error, because the cure is an install, never a retry: install the extra, or
    route the class to Bedrock, or replay recorded cassettes, which never builds this adapter.
    """

    def __init__(self) -> None:
        super().__init__(
            f"a route names claude_platform_aws or anthropic_api, and calling Claude needs the "
            f"anthropic SDK, which is not installed: install {CLAUDE_EXTRA} (`uv sync --all-packages "
            f"--extra claude`, or `pip install '{CLAUDE_EXTRA}'`), or route the class to bedrock",
            field="models.routing_file",
        )


def missing_api_key() -> ConfigurationError:
    """An anthropic_api route was asked to call, and no API key is set."""
    return ConfigurationError(
        f"a route names provider anthropic_api, and providers.anthropic_api_key is not set: put "
        f"{API_KEY_VARIABLE} in .env, the environment or this environment's own per-user file, "
        f"~/.debate-research/dev.env or prod.env ({RUNBOOK}), or route the class elsewhere",
        field="providers.anthropic_api_key",
    )


def missing_workspace_id() -> ConfigurationError:
    """A claude_platform_aws route was asked to call, and no workspace id is set."""
    return ConfigurationError(
        "a route names provider claude_platform_aws, and models.claude_workspace_id is not set: set "
        f"DEBATE_MODELS__CLAUDE_WORKSPACE_ID in .env or the environment ({RUNBOOK}), or route the class "
        "elsewhere",
        field="models.claude_workspace_id",
    )

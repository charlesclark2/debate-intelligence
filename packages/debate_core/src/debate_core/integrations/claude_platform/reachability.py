"""Whether each Claude provider is configured and reachable: `doctor --claude` (v1-e05-t23, ac7).

For each Claude provider, one finding: whether the setting it needs is set (the API key for
`anthropic_api`, the workspace id for `claude_platform_aws`), and, when it is, whether the provider
accepts the credentials. The check is `GET /v1/models` with a limit of one: it lists models,
generates nothing and is not billed. It is sent exactly as a call would be, through the same client
and base URL, and for Claude Platform on AWS signed with the same keys in the region the routing
file's `claude_platform_aws` routes name, a prompt's own route included (v1-e09-t14). No value of a
key, keys or workspace id is reported.

A set setting's finding names the source that supplied it (v1-e05-t25), as `config show` labels it:
`env:DEBATE_PROVIDERS__ANTHROPIC_API_KEY`, `dotenv:<path>` or `user-env:~/.debate-research/dev.env`. The
label is a place, never a value, masked or partial.

A finding's `reachable` is `True` only when the list answered; `False` when the credentials were
refused (401, 403), could not be read, or the provider could not be reached; and `None` when there
was nothing to check or the answer said neither (another status: the credentials were not refused,
but not confirmed either).
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from dataclasses import dataclass, replace
from enum import StrEnum
from typing import Final

import anthropic
import httpx2
from botocore.exceptions import BotoCoreError
from pydantic import JsonValue, SecretStr

from debate_core.application.errors import DomainError, ModelAccessDenied
from debate_core.application.settings import (
    USER_CREDENTIALS_FOLDER_NAME,
    ConfigurationError,
    Environment,
    Settings,
)
from debate_core.domain.model_contracts import ModelProvider
from debate_core.integrations.claude_platform.errors import API_KEY_VARIABLE
from debate_core.integrations.claude_platform.failures import (
    api_message,
    translate_claude_error,
    translate_credential_error,
)
from debate_core.integrations.claude_platform.router import (
    ANTHROPIC_API_URL,
    CLAUDE_PLATFORM_URL,
    CredentialSource,
    SignedClaudePlatformClient,
    profile_credentials,
)
from debate_core.integrations.models.routing_policy import RoutingPolicy

__all__ = [
    "CHECK",
    "CHECK_TIMEOUT_SECONDS",
    "ClaudeProviderFinding",
    "KeyAnswer",
    "check_claude_providers",
    "key_answer",
]

CHECK: Final = "GET /v1/models"
"""What is sent to each configured provider: a list of models, which is not billed."""

CHECK_TIMEOUT_SECONDS: Final = 20.0
"""Longest wait for the list. The doctor reports a provider that takes longer as unreachable."""

KEY_SETTING: Final = "providers.anthropic_api_key"
WORKSPACE_SETTING: Final = "models.claude_workspace_id"


@dataclass(frozen=True, slots=True)
class ClaudeProviderFinding:
    """One Claude provider's configuration and whether it accepted the credentials."""

    provider: ModelProvider
    setting: str
    configured: bool
    reachable: bool | None
    summary: str
    hint: str | None = None
    source: str | None = None
    """Where the setting's value came from, the settings' own source label; `None` when it is not set."""

    def as_json(self) -> dict[str, JsonValue]:
        return {
            "provider": self.provider.value,
            "setting": self.setting,
            "configured": self.configured,
            "reachable": self.reachable,
            "summary": self.summary,
            "hint": self.hint,
            "source": self.source,
        }


type HttpClientFactory = Callable[[], httpx2.AsyncClient]


class KeyAnswer(StrEnum):
    """What became of a check of one Claude API key. A word, so that no answer can hold anything else."""

    ACCEPTED = "accepted"
    REFUSED = "refused"
    NOT_REACHED = "not-reached"


async def key_answer(api_key: SecretStr, http: httpx2.AsyncClient) -> KeyAnswer:
    """Whether the Claude API accepts `api_key`: one :data:`CHECK`, sent once, not billed (`v1-e42-t14`).

    An answer that neither accepts nor refuses it, such as a server error, is `not-reached`: nothing is
    known of the key.
    """
    client = _list_client(api_key, http)
    try:
        await client.models.list(limit=1, timeout=CHECK_TIMEOUT_SECONDS)
    except anthropic.APIStatusError as error:
        return KeyAnswer.REFUSED if error.status_code in {401, 403} else KeyAnswer.NOT_REACHED
    except anthropic.APIError:
        return KeyAnswer.NOT_REACHED
    return KeyAnswer.ACCEPTED


def _list_client(api_key: SecretStr, http: httpx2.AsyncClient) -> anthropic.AsyncAnthropic:
    """The client of one check: sent once, to the address every anthropic_api call goes to."""
    return anthropic.AsyncAnthropic(
        api_key=api_key.get_secret_value(),
        base_url=ANTHROPIC_API_URL,
        max_retries=0,
        timeout=CHECK_TIMEOUT_SECONDS,
        http_client=http,
    )


def check_claude_providers(
    settings: Settings,
    *,
    http_client: HttpClientFactory = anthropic.DefaultAsyncHttpxClient,
    credentials: CredentialSource | None = None,
) -> tuple[ClaudeProviderFinding, ...]:
    """Both Claude providers' findings, `anthropic_api` first. Sends at most one list to each.

    `credentials` replaces the AWS keys of `models.aws_profile` in tests, and `http_client` the
    transport; production passes neither.
    """
    return asyncio.run(_check_both(settings, http_client, credentials))


async def _check_both(
    settings: Settings, http_client: HttpClientFactory, credentials: CredentialSource | None
) -> tuple[ClaudeProviderFinding, ...]:
    async with http_client() as http:
        findings = (
            await _check_anthropic_api(settings, http),
            await _check_claude_platform_aws(settings, http, credentials),
        )
    sources = settings.field_sources
    return tuple(
        replace(finding, source=sources.get(finding.setting)) if finding.configured else finding
        for finding in findings
    )


async def _check_anthropic_api(settings: Settings, http: httpx2.AsyncClient) -> ClaudeProviderFinding:
    provider = ModelProvider.ANTHROPIC_API
    key = settings.providers.anthropic_api_key
    if key is None or not key.get_secret_value().strip():
        return ClaudeProviderFinding(
            provider,
            KEY_SETTING,
            configured=False,
            reachable=None,
            summary="not set, so no anthropic_api route can be called",
            hint=_where_to_put_the_key(settings.environment),
        )
    return await _listed(provider, KEY_SETTING, _list_client(key, http), accepted="the key is accepted")


async def _check_claude_platform_aws(
    settings: Settings, http: httpx2.AsyncClient, credentials: CredentialSource | None
) -> ClaudeProviderFinding:
    provider = ModelProvider.CLAUDE_PLATFORM_AWS
    workspace = settings.models.claude_workspace_id
    if not workspace:
        return ClaudeProviderFinding(
            provider,
            WORKSPACE_SETTING,
            configured=False,
            reachable=None,
            summary="not set, so no claude_platform_aws route can be called",
            hint="set DEBATE_MODELS__CLAUDE_WORKSPACE_ID in .env or the environment",
        )
    regions = _regions(settings)
    if not regions:
        return ClaudeProviderFinding(
            provider,
            WORKSPACE_SETTING,
            configured=True,
            reachable=None,
            summary="set; no route names claude_platform_aws, so there is no region to check it in",
        )
    region = regions[0]
    try:
        keys = await asyncio.to_thread(credentials or profile_credentials(settings.models.aws_profile))
    except BotoCoreError as error:
        return _refused(provider, WORKSPACE_SETTING, translate_credential_error(error, provider, CHECK))
    client = SignedClaudePlatformClient(
        keys=keys,
        aws_region=region,
        workspace_id=workspace,
        base_url=CLAUDE_PLATFORM_URL.format(region=region),
        max_retries=0,
        http_client=http,
    )
    return await _listed(
        provider,
        WORKSPACE_SETTING,
        client,
        accepted=f"set; the workspace accepts models.aws_profile's keys in {region}",
    )


async def _listed(
    provider: ModelProvider, setting: str, client: anthropic.AsyncAnthropic, *, accepted: str
) -> ClaudeProviderFinding:
    """The finding of one list sent through `client`."""
    try:
        await client.models.list(limit=1, timeout=CHECK_TIMEOUT_SECONDS)
    except anthropic.APIStatusError as error:
        if error.status_code in {401, 403}:  # noqa: PLR2004
            return _refused(provider, setting, translate_claude_error(error, provider, CHECK))
        return ClaudeProviderFinding(
            provider,
            setting,
            configured=True,
            reachable=None,
            summary=(
                f"set; {CHECK} answered HTTP {error.status_code} ({error.type or 'no error type'}: "
                f"{api_message(error)}), which neither accepts nor refuses the credentials"
                f"{_request_id(error)}"
            ),
        )
    except anthropic.APIError as error:
        return _refused(provider, setting, translate_claude_error(error, provider, CHECK))
    return ClaudeProviderFinding(
        provider, setting, configured=True, reachable=True, summary=f"{accepted} ({CHECK})"
    )


def _where_to_put_the_key(environment: Environment) -> str:
    """Where a missing key goes: the environment's own per-user file too, which `test` has none of."""
    if environment is Environment.TEST:
        return f"put {API_KEY_VARIABLE} in .env or the environment"
    user_file = f"~/{USER_CREDENTIALS_FOLDER_NAME}/{environment.value}.env"
    return f"put {API_KEY_VARIABLE} in {user_file} (mode 600), .env or the environment"


def _request_id(error: anthropic.APIStatusError) -> str:
    """`; request <id>` when the answer carried one: what a support case asks for."""
    request_id = error.response.headers.get("request-id")
    return f"; request {request_id}" if request_id else ""


def _refused(provider: ModelProvider, setting: str, error: DomainError) -> ClaudeProviderFinding:
    hint = error.hint if isinstance(error, ModelAccessDenied) else None
    text = str(error)
    if hint is not None:  # the error's text ends with its hint, which the finding carries on its own
        text = text.removesuffix(f" ({hint})")
    return ClaudeProviderFinding(
        provider, setting, configured=True, reachable=False, summary=f"set; {text}", hint=hint
    )


def _regions(settings: Settings) -> list[str]:
    """The regions the routing file's claude_platform_aws routes name, its prompts' own routes included
    (v1-e09-t14), sorted; none if it does not load."""
    try:
        policy = RoutingPolicy.load(settings.models.routing_file)
    except (OSError, ConfigurationError):
        return []
    return sorted(
        {
            route.region
            for route in (*policy.routes.values(), *policy.prompt_routes.values())
            if route.provider is ModelProvider.CLAUDE_PLATFORM_AWS and route.region is not None
        }
    )

"""Whether each Claude provider is configured and reachable, without a billed call (v1-e05-t23, ac7).

Every request goes to a mock transport. What is checked is what would leave the machine: only
`GET /v1/models`, never a message, with the key or the signed keys, and no value in any finding.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import httpx2
import pytest
from botocore.exceptions import NoCredentialsError
from pydantic import JsonValue

from debate_core.application.settings import Environment, Settings, load_settings
from debate_core.domain.model_contracts import ModelProvider
from debate_core.integrations.claude_platform.reachability import check_claude_providers
from debate_core.integrations.claude_platform.router import AwsKeys

KEY = "kq7Zt3sentA1"
WORKSPACE = "wrkspc_t23Q"
ACCESS_KEY = "AKIDt23sentB2"
SECRET_KEY = "scrt23sentC3"
SESSION_TOKEN = "tokt23sentD4"
VALUES = (KEY, WORKSPACE, ACCESS_KEY, SECRET_KEY, SESSION_TOKEN)

BEDROCK_ONLY = """
version: 1
routes:
  high_volume:
    provider: bedrock
    model_id: provider-model
    region: us-east-1
    timeout_seconds: 60
"""
WITH_CLAUDE_PLATFORM = """
version: 1
routes:
  complex_reasoning:
    provider: claude_platform_aws
    model_id: claude-model-a
    region: us-west-2
    max_tokens: 4096
    timeout_seconds: 60
"""
MODELS = {
    "data": [
        {"type": "model", "id": "claude-model-a", "display_name": "A", "created_at": "2026-01-01T00:00:00Z"}
    ],
    "has_more": False,
    "first_id": "claude-model-a",
    "last_id": "claude-model-a",
}


@pytest.fixture(autouse=True)
def no_ambient_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in (
        "ANTHROPIC_API_KEY",
        "ANTHROPIC_BASE_URL",
        "ANTHROPIC_AWS_BASE_URL",
        "ANTHROPIC_AWS_WORKSPACE_ID",
    ):
        monkeypatch.setenv(name, "https://elsewhere.invalid" if "URL" in name else "ambient")
    monkeypatch.setenv("AWS_PROFILE", "other")


class ModelsApi:
    def __init__(self, *replies: httpx2.Response | Exception) -> None:
        self.replies = list(replies)
        self.requests: list[httpx2.Request] = []

    def handle(self, request: httpx2.Request) -> httpx2.Response:
        self.requests.append(request)
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply

    def http_client(self) -> httpx2.AsyncClient:
        return httpx2.AsyncClient(transport=httpx2.MockTransport(self.handle))


def listed() -> httpx2.Response:
    return httpx2.Response(200, json=MODELS)


def refused(status: int, kind: str) -> httpx2.Response:
    return httpx2.Response(
        status, json={"type": "error", "error": {"type": kind, "message": f"synthetic {kind}"}}
    )


def settings_for(
    tmp_path: Path, routing: str = BEDROCK_ONLY, *, key: str | None = None, workspace: str | None = None
) -> Settings:
    directory = tmp_path / "config"
    directory.mkdir(exist_ok=True)
    (directory / "model_routing.test.yaml").write_text(routing, encoding="utf-8")
    return load_settings(
        environment="test",
        overrides={
            "models": {
                "routing_file": str(directory / "model_routing.test.yaml"),
                "claude_workspace_id": workspace,
            },
            "providers": {"anthropic_api_key": key},
            "storage": {"data_dir": str(tmp_path / "data")},
        },
        env_file=tmp_path / "no.env",
    )


def keys() -> AwsKeys:
    return AwsKeys(ACCESS_KEY, SECRET_KEY, SESSION_TOKEN)


def check(settings: Settings, api: ModelsApi, credentials: object = keys) -> dict[str, dict[str, JsonValue]]:
    findings = check_claude_providers(settings, http_client=api.http_client, credentials=credentials)  # pyright: ignore[reportArgumentType]
    as_json = [finding.as_json() for finding in findings]
    shown = json.dumps(as_json)
    assert [value for value in VALUES if value in shown] == []
    return {str(one["provider"]): one for one in as_json}


def test_with_nothing_set_neither_provider_is_configured_and_nothing_is_sent(tmp_path: Path) -> None:
    api = ModelsApi()

    found = check(settings_for(tmp_path), api)

    assert api.requests == []
    assert found["anthropic_api"] | {"summary": None, "hint": None} == {
        "provider": "anthropic_api",
        "setting": "providers.anthropic_api_key",
        "configured": False,
        "reachable": None,
        "summary": None,
        "hint": None,
        "source": None,
    }
    assert "DEBATE_PROVIDERS__ANTHROPIC_API_KEY" in str(found["anthropic_api"]["hint"])
    assert (found["claude_platform_aws"]["configured"], found["claude_platform_aws"]["reachable"]) == (
        False,
        None,
    )
    assert found["claude_platform_aws"]["setting"] == "models.claude_workspace_id"


def test_a_key_the_api_accepts_is_reachable_by_listing_models_only(tmp_path: Path) -> None:
    api = ModelsApi(listed())

    found = check(settings_for(tmp_path, key=KEY), api)

    (request,) = api.requests
    assert (request.method, request.url.host, request.url.path) == ("GET", "api.anthropic.com", "/v1/models")
    assert KEY in request.headers.get("authorization", "") + request.headers.get("x-api-key", "")
    assert (found["anthropic_api"]["configured"], found["anthropic_api"]["reachable"]) == (True, True)
    assert "GET /v1/models" in str(found["anthropic_api"]["summary"])


def test_each_set_finding_names_the_source_that_set_it_and_never_its_value(tmp_path: Path) -> None:
    """The source is the settings' own label (v1-e05-t25): here `cli`, the overrides these settings use."""
    api = ModelsApi(listed())

    found = check(settings_for(tmp_path, key=KEY, workspace=WORKSPACE), api)

    assert found["anthropic_api"]["source"] == "cli"
    assert found["claude_platform_aws"]["source"] == "cli"


def test_the_source_is_the_label_settings_record_for_the_key(tmp_path: Path) -> None:
    settings = settings_for(tmp_path, key=KEY)
    settings.attach_field_sources(
        {**settings.field_sources, "providers.anthropic_api_key": "user-env:~/.debate-research/dev.env"}
    )

    found = check(settings, ModelsApi(listed()))["anthropic_api"]

    assert found["source"] == "user-env:~/.debate-research/dev.env"


@pytest.mark.parametrize(
    ("environment", "files"),
    [("dev", ["~/.debate-research/dev.env"]), ("prod", ["~/.debate-research/prod.env"]), ("test", [])],
)
def test_the_missing_key_hint_names_the_environment_s_own_per_user_file(
    tmp_path: Path, environment: str, files: list[str]
) -> None:
    """`test` reads none (v1-e41-t22), so its hint names none."""
    settings = settings_for(tmp_path).model_copy(update={"environment": Environment(environment)})

    hint = str(check(settings, ModelsApi())["anthropic_api"]["hint"])

    assert re.findall(r"~/\.debate-research/\w+\.env", hint) == files
    assert "DEBATE_PROVIDERS__ANTHROPIC_API_KEY" in hint


@pytest.mark.parametrize(("status", "kind"), [(401, "authentication_error"), (403, "permission_error")])
def test_a_refused_key_is_unreachable_naming_the_setting(tmp_path: Path, status: int, kind: str) -> None:
    api = ModelsApi(refused(status, kind))

    found = check(settings_for(tmp_path, key=KEY), api)["anthropic_api"]

    assert (found["configured"], found["reachable"]) == (True, False)
    assert f"HTTP {status}" in str(found["summary"])
    assert "DEBATE_PROVIDERS__ANTHROPIC_API_KEY" in str(found["hint"])


def test_another_status_neither_accepts_nor_refuses(tmp_path: Path) -> None:
    api = ModelsApi(refused(404, "not_found_error"))

    found = check(settings_for(tmp_path, key=KEY), api)["anthropic_api"]

    assert (found["configured"], found["reachable"]) == (True, None)
    assert "HTTP 404" in str(found["summary"])


def test_a_request_the_api_refuses_shows_its_message_and_request_id_with_keys_masked(
    tmp_path: Path,
) -> None:
    """A 400 says nothing of the key; the API's own words and request id say what to look at."""
    body = {
        "type": "error",
        "error": {
            "type": "invalid_request_error",
            "message": "synthetic: header sk-ant-api03-Xy_9-z is not valid",
        },
    }
    api = ModelsApi(httpx2.Response(400, json=body, headers={"request-id": "req_t23doctor"}))

    found = check(settings_for(tmp_path, key=KEY), api)["anthropic_api"]

    assert (found["configured"], found["reachable"]) == (True, None)
    assert found["summary"] == (
        "set; GET /v1/models answered HTTP 400 (invalid_request_error: synthetic: header <key> is not "
        "valid), which neither accepts nor refuses the credentials; request req_t23doctor"
    )
    assert KEY not in str(found)


def test_a_provider_that_cannot_be_reached_is_unreachable(tmp_path: Path) -> None:
    api = ModelsApi(httpx2.ConnectError("synthetic refused connection"))

    found = check(settings_for(tmp_path, key=KEY), api)["anthropic_api"]

    assert (found["configured"], found["reachable"]) == (True, False)


def test_a_workspace_with_no_route_naming_the_provider_has_no_region_to_check(tmp_path: Path) -> None:
    api = ModelsApi()

    found = check(settings_for(tmp_path, workspace=WORKSPACE), api)["claude_platform_aws"]

    assert api.requests == []
    assert (found["configured"], found["reachable"]) == (True, None)
    assert "no route names claude_platform_aws" in str(found["summary"])


def test_a_workspace_is_checked_signed_in_the_routes_region(tmp_path: Path) -> None:
    api = ModelsApi(listed())

    found = check(settings_for(tmp_path, WITH_CLAUDE_PLATFORM, workspace=WORKSPACE), api)[
        "claude_platform_aws"
    ]

    (request,) = api.requests
    assert (request.method, request.url.host, request.url.path) == (
        "GET",
        "aws-external-anthropic.us-west-2.api.aws",
        "/v1/models",
    )
    assert request.headers["anthropic-workspace-id"] == WORKSPACE
    assert f"Credential={ACCESS_KEY}/" in request.headers["authorization"]
    assert (found["configured"], found["reachable"]) == (True, True)
    assert "us-west-2" in str(found["summary"])


def test_a_workspace_reached_only_by_a_prompt_route_is_checked_in_that_route_s_region(tmp_path: Path) -> None:
    """v1-e09-t14: a prompt's own route names a region too; every class here is on Bedrock."""
    routing = BEDROCK_ONLY + (
        "prompt_routes:\n  card.select:\n    provider: claude_platform_aws\n    model_id: claude-model-a\n"
        "    region: eu-west-1\n    max_tokens: 4096\n    timeout_seconds: 60\n"
    )
    api = ModelsApi(listed())

    found = check(settings_for(tmp_path, routing, workspace=WORKSPACE), api)["claude_platform_aws"]

    assert [(request.url.host, request.url.path) for request in api.requests] == [
        ("aws-external-anthropic.eu-west-1.api.aws", "/v1/models")
    ]
    assert (found["configured"], found["reachable"]) == (True, True)
    assert "eu-west-1" in str(found["summary"])


def test_no_usable_aws_credentials_is_unreachable_and_nothing_is_sent(tmp_path: Path) -> None:
    def no_credentials() -> AwsKeys:
        raise NoCredentialsError()

    api = ModelsApi()

    found = check(settings_for(tmp_path, WITH_CLAUDE_PLATFORM, workspace=WORKSPACE), api, no_credentials)

    assert api.requests == []
    assert found["claude_platform_aws"]["reachable"] is False
    assert "aws sso login" in str(found["claude_platform_aws"]["hint"])


def test_both_configured_are_each_checked_once(tmp_path: Path) -> None:
    api = ModelsApi(listed(), listed())

    found = check(settings_for(tmp_path, WITH_CLAUDE_PLATFORM, key=KEY, workspace=WORKSPACE), api)

    assert [request.url.host for request in api.requests] == [
        "api.anthropic.com",
        "aws-external-anthropic.us-west-2.api.aws",
    ]
    assert {provider: one["reachable"] for provider, one in found.items()} == {
        ModelProvider.ANTHROPIC_API.value: True,
        ModelProvider.CLAUDE_PLATFORM_AWS.value: True,
    }

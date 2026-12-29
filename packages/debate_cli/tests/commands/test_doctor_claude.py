"""`doctor --claude`: each Claude provider's setting and whether it accepts the credentials (`v1-e05-t23`).

The check itself is :mod:`debate_core.integrations.claude_platform.reachability`'s, tested there; here
it runs over a mock transport, so the command, its rows and its JSON are what is checked, and that a
refused key never fails the command or prints its value. Nothing reaches a network.

Since v1-e05-t25 an installed dev build run outside any checkout finds the key in the per-user file,
`~/.debate-research/dev.env`, and since v1-e09-t50 a stable build finds prod's in `prod.env`. The row names
which source supplied it. Those tests stamp this process
as a published build, run it from a folder no checkout is around, and give it a home folder under
`tmp_path`; no fragment of a key may appear in anything the command prints.
"""

from __future__ import annotations

import json
import os
import re
import sys
import types
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import boto3  # noqa: F401  # plain doctor's integration check imports it; at module top its urllib3 IPv6 probe runs before pytest-socket
import httpx2
import pytest
from tests.fixtures.model_routing import EXAMPLE_ROUTING_FILE
from typer.testing import CliRunner, Result

from debate_cli.app import create_app
from debate_cli.build_info import BuildInfo, settings_loader
from debate_core.application import settings as settings_module
from debate_core.application.settings import Settings, find_repository_root
from debate_core.domain.model_contracts import ModelProvider
from debate_core.integrations import claude_platform
from debate_core.integrations.claude_platform import reachability, real_routers
from debate_core.integrations.claude_platform.router import ClaudeModelRouter
from debate_core.integrations.models.prompt_registry import PromptRegistry
from debate_core.integrations.models.routing_policy import RoutingPolicy

runner = CliRunner()

KEY = "dc-K3y-7Qw2"
OTHER_KEY = "dc-0th-4Rz8"
USER_FILE_SOURCE = "user-env:~/.debate-research/dev.env"
MODELS = {"data": [], "has_more": False, "first_id": None, "last_id": None}


class ModelsApi:
    def __init__(self, *replies: httpx2.Response) -> None:
        self.replies = list(replies)
        self.requests: list[httpx2.Request] = []

    def handle(self, request: httpx2.Request) -> httpx2.Response:
        self.requests.append(request)
        return self.replies.pop(0)


@pytest.fixture(autouse=True)
def installation(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[None]:
    """A dev profile routing to Bedrock only, no AWS config, no .env, no home folder of the operator's."""
    for name in list(os.environ):
        if name.startswith(("DEBATE_", "AWS_", "ANTHROPIC_")):
            monkeypatch.delenv(name, raising=False)
    for name in ("AWS_CONFIG_FILE", "AWS_SHARED_CREDENTIALS_FILE"):
        monkeypatch.setenv(name, os.devnull)
    profiles = tmp_path / "profiles"
    profiles.mkdir()
    (profiles / "dev.toml").write_text(
        f'[storage]\ndata_dir = "{tmp_path / "data"}"\n'
        f'[models]\nrouting_file = "{EXAMPLE_ROUTING_FILE}"\nbudget_usd_daily = 1.0\n',
        encoding="utf-8",
    )
    monkeypatch.setenv("DEBATE_PROFILE_DIR", str(profiles))
    monkeypatch.setenv("DEBATE_ENV", "dev")
    monkeypatch.setattr(settings_module, "user_credentials_directory", lambda: tmp_path / "no-home")
    work = tmp_path / "work"
    work.mkdir()
    monkeypatch.chdir(work)
    yield


@pytest.fixture
def api(monkeypatch: pytest.MonkeyPatch) -> ModelsApi:
    """The Claude API, answering each list with the next reply."""
    answering = ModelsApi()
    check = reachability.check_claude_providers

    def over_the_mock(settings: Settings) -> tuple[reachability.ClaudeProviderFinding, ...]:
        return check(
            settings, http_client=lambda: httpx2.AsyncClient(transport=httpx2.MockTransport(answering.handle))
        )

    monkeypatch.setattr(reachability, "check_claude_providers", over_the_mock)
    return answering


def doctor_json() -> tuple[int, dict[str, Any], Result]:
    result = runner.invoke(create_app(), ["--json", "doctor", "--claude"])
    lines = result.stdout.splitlines()
    assert len(lines) == 1, f"expected one line of JSON on stdout, got {lines!r}\n{result.stderr}"
    return result.exit_code, json.loads(lines[0]), result


def claude_rows() -> tuple[int, list[str], Result]:
    result = runner.invoke(create_app(), ["doctor", "--claude"])
    lines = [
        " ".join(re.sub(r"[│┃┏┓┗┛━─┡┩╇╭╮╰╯┼┬┴├┤┌┐└┘]", " ", line).split())
        for line in result.stdout.splitlines()
    ]
    return result.exit_code, [line for line in lines if line.startswith("Claude ")], result


def test_with_nothing_set_both_rows_say_so_and_nothing_is_sent(api: ModelsApi) -> None:
    exit_code, rows, result = claude_rows()

    assert exit_code == 0, result.stdout + result.stderr
    assert api.requests == []
    assert len(rows) == 2
    assert rows[0].startswith("Claude anthropic_api providers.anthropic_api_key: not set")
    assert rows[1].startswith("Claude claude_platform_aws models.claude_workspace_id: not set")


def test_an_accepted_key_is_reported_in_the_json_without_its_value(
    api: ModelsApi, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("DEBATE_PROVIDERS__ANTHROPIC_API_KEY", KEY)
    api.replies.append(httpx2.Response(200, json=MODELS))

    exit_code, envelope, result = doctor_json()

    assert exit_code == 0
    (found, _) = envelope["data"]["claude_providers"]
    assert (found["provider"], found["configured"], found["reachable"]) == ("anthropic_api", True, True)
    assert [request.url.path for request in api.requests] == ["/v1/models"]
    assert KEY not in result.stdout + result.stderr


def test_a_refused_key_never_fails_the_command(api: ModelsApi, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DEBATE_PROVIDERS__ANTHROPIC_API_KEY", KEY)
    body = {"type": "error", "error": {"type": "authentication_error", "message": "synthetic refusal"}}
    api.replies.append(httpx2.Response(401, json=body))

    exit_code, _, result = claude_rows()

    shown = " ".join(re.sub(r"[│┃┏┓┗┛━─┡┩╇╭╮╰╯┼┬┴├┤┌┐└┘]", " ", result.stdout).split())
    assert exit_code == 0, result.stdout + result.stderr
    assert "HTTP 401" in shown
    assert "DEBATE_PROVIDERS__ANTHROPIC_API_KEY" in shown.replace(" ", "")
    assert shown.count("the Claude API refused the key") == 1
    assert KEY not in result.stdout + result.stderr


def test_plain_doctor_has_no_claude_rows_and_sends_nothing(api: ModelsApi) -> None:
    result = runner.invoke(create_app(), ["--json", "doctor"])

    assert "claude_providers" not in json.loads(result.stdout.splitlines()[0])["data"]
    assert api.requests == []


# ---------------------------------------------------------------------------------------------
# An installed build outside any checkout, with the key in the per-user file (v1-e05-t25)
# ---------------------------------------------------------------------------------------------


def installed_build(monkeypatch: pytest.MonkeyPatch, channel: str) -> None:
    """Make this process a published build of `channel`, as test_installation.py does; DEBATE_ENV unset."""
    info = BuildInfo(
        version="1.2.0.dev7",
        channel=channel,
        commit="0" * 40,
        tag="v1.2.0-dev.7" if channel == "dev" else "v1.2.0",
        built_at="2026-12-14T12:00:00Z",
        run_id="1",
    )
    module = types.ModuleType("debate_cli._build_info")
    module.BUILD_INFO = info.as_dict()  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "debate_cli._build_info", module)
    monkeypatch.delenv("DEBATE_ENV")


def per_user_file(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, line: str, environment: str = "dev"
) -> Path:
    """`~/.debate-research/<environment>.env` in a home folder under tmp_path, owner-only, holding `line`."""
    home = tmp_path / "home"
    folder = home / ".debate-research"
    folder.mkdir(parents=True, exist_ok=True)
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setattr(settings_module, "user_credentials_directory", lambda: folder)
    path = folder / f"{environment}.env"
    path.write_text(line + "\n", encoding="utf-8")
    path.chmod(0o600)
    return path


def assert_no_fragment_of(key: str, printed: str) -> None:
    """Not the key, and not a masked or partial form of it: no four characters of it in a row."""
    fragments = {key[start : start + 4] for start in range(len(key) - 3)}
    assert [fragment for fragment in sorted(fragments) if fragment in printed] == []


def sent_key(request: httpx2.Request) -> str:
    return request.headers.get("x-api-key", "") + request.headers.get("authorization", "")


def test_an_installed_build_outside_any_checkout_reaches_anthropic_api_with_the_per_user_key(
    api: ModelsApi, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    installed_build(monkeypatch, "dev")
    per_user_file(monkeypatch, tmp_path, f"DEBATE_PROVIDERS__ANTHROPIC_API_KEY={KEY}")
    api.replies.append(httpx2.Response(200, json=MODELS))
    assert find_repository_root() is None

    exit_code, envelope, result = doctor_json()

    assert exit_code == 0, result.stdout + result.stderr
    (found, _) = envelope["data"]["claude_providers"]
    assert (found["provider"], found["configured"], found["reachable"]) == ("anthropic_api", True, True)
    assert found["source"] == USER_FILE_SOURCE
    (request,) = api.requests
    assert (request.url.host, request.url.path) == ("api.anthropic.com", "/v1/models")
    assert KEY in sent_key(request)
    assert_no_fragment_of(KEY, result.stdout + result.stderr)


def test_the_row_names_the_per_user_file_as_the_key_s_source_and_never_the_key(
    api: ModelsApi, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    installed_build(monkeypatch, "dev")
    per_user_file(monkeypatch, tmp_path, f"DEBATE_PROVIDERS__ANTHROPIC_API_KEY={KEY}")
    api.replies.append(httpx2.Response(200, json=MODELS))

    exit_code, rows, result = claude_rows()

    assert exit_code == 0, result.stdout + result.stderr
    assert rows[0] == (
        "Claude anthropic_api providers.anthropic_api_key from user-env:~/.debate-research/dev.env: "
        "the key is accepted (GET /v1/models)"
    )
    assert_no_fragment_of(KEY, result.stdout + result.stderr)


def test_an_exported_key_wins_over_the_per_user_file_and_is_named_as_the_source(
    api: ModelsApi, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    installed_build(monkeypatch, "dev")
    per_user_file(monkeypatch, tmp_path, f"DEBATE_PROVIDERS__ANTHROPIC_API_KEY={KEY}")
    monkeypatch.setenv("DEBATE_PROVIDERS__ANTHROPIC_API_KEY", OTHER_KEY)
    api.replies.append(httpx2.Response(200, json=MODELS))

    _, envelope, result = doctor_json()

    (found, _) = envelope["data"]["claude_providers"]
    assert found["source"] == "env:DEBATE_PROVIDERS__ANTHROPIC_API_KEY"
    (request,) = api.requests
    assert OTHER_KEY in sent_key(request)
    assert KEY not in sent_key(request)
    for key in (KEY, OTHER_KEY):
        assert_no_fragment_of(key, result.stdout + result.stderr)


def test_a_dotenv_key_wins_over_the_per_user_file_and_is_named_with_its_path(
    api: ModelsApi, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    installed_build(monkeypatch, "dev")
    per_user_file(monkeypatch, tmp_path, f"DEBATE_PROVIDERS__ANTHROPIC_API_KEY={KEY}")
    dotenv = tmp_path / "work" / ".env"
    dotenv.write_text(f"DEBATE_PROVIDERS__ANTHROPIC_API_KEY={OTHER_KEY}\n", encoding="utf-8")
    api.replies.append(httpx2.Response(200, json=MODELS))

    _, envelope, result = doctor_json()

    (found, _) = envelope["data"]["claude_providers"]
    assert found["source"] == f"dotenv:{dotenv}"
    (request,) = api.requests
    assert OTHER_KEY in sent_key(request)
    for key in (KEY, OTHER_KEY):
        assert_no_fragment_of(key, result.stdout + result.stderr)


def test_with_no_key_anywhere_the_dev_hint_names_the_per_user_file(
    api: ModelsApi, monkeypatch: pytest.MonkeyPatch
) -> None:
    installed_build(monkeypatch, "dev")

    _, envelope, _ = doctor_json()

    (found, _) = envelope["data"]["claude_providers"]
    assert (found["configured"], found["source"]) == (False, None)
    assert "~/.debate-research/dev.env" in str(found["hint"])
    assert api.requests == []


def test_an_installed_prod_build_checks_the_key_in_its_own_per_user_file_and_never_shows_it(
    api: ModelsApi, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    installed_build(monkeypatch, "stable")
    per_user_file(monkeypatch, tmp_path, f"DEBATE_PROVIDERS__ANTHROPIC_API_KEY={KEY}", environment="prod")
    api.replies.append(httpx2.Response(200, json=MODELS))

    exit_code, envelope, result = doctor_json()

    assert exit_code == 0, result.stdout + result.stderr
    (found, _) = envelope["data"]["claude_providers"]
    assert (found["reachable"], found["source"]) == (True, "user-env:~/.debate-research/prod.env")
    (request,) = api.requests
    assert KEY in sent_key(request)
    assert_no_fragment_of(KEY, result.stdout + result.stderr)


ANTHROPIC_API_ROUTING = {
    "version": 1,
    "routes": {
        "high_volume": {
            "provider": "anthropic_api",
            "model_id": "claude-model-b",
            "max_tokens": 1024,
            "timeout_seconds": 60,
        }
    },
}


def test_an_installed_build_s_anthropic_api_router_is_bound_to_the_per_user_key(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """What a live call would send: the router the composition root builds holds the file's key."""
    installed_build(monkeypatch, "dev")
    per_user_file(monkeypatch, tmp_path, f"DEBATE_PROVIDERS__ANTHROPIC_API_KEY={KEY}")
    settings = settings_loader()()
    (tmp_path / "prompts").mkdir()
    registry = PromptRegistry.load(tmp_path / "prompts")
    bound: list[object] = []
    build = claude_platform.claude_model_router

    def keep(policy: RoutingPolicy, **fields: Any) -> object:
        bound.append(fields["api_key"].get_secret_value())
        return build(policy, **fields)

    monkeypatch.setattr(claude_platform, "claude_model_router", keep)

    router = real_routers(registry, settings)[ModelProvider.ANTHROPIC_API](
        RoutingPolicy.model_validate(ANTHROPIC_API_ROUTING), aws_profile=None
    )

    assert settings.field_sources["providers.anthropic_api_key"] == USER_FILE_SOURCE
    assert isinstance(router, ClaudeModelRouter)
    assert router.provider is ModelProvider.ANTHROPIC_API
    assert bound == [KEY]

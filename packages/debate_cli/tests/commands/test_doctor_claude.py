"""`doctor --claude`: each Claude provider's setting and whether it accepts the credentials (`v1-e05-t23`).

The check itself is :mod:`debate_core.integrations.claude_platform.reachability`'s, tested there; here
it runs over a mock transport, so the command, its rows and its JSON are what is checked, and that a
refused key never fails the command or prints its value. Nothing reaches a network.
"""

from __future__ import annotations

import json
import os
import re
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import boto3  # noqa: F401  # plain doctor's integration check imports it; at module top its urllib3 IPv6 probe runs before pytest-socket
import httpx2
import pytest
from tests.fixtures.model_routing import EXAMPLE_ROUTING_FILE
from typer.testing import CliRunner, Result

from debate_cli.app import create_app
from debate_core.application import settings as settings_module
from debate_core.application.settings import Settings
from debate_core.integrations.claude_platform import reachability

runner = CliRunner()

KEY = "dc-K3y-7Qw2"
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

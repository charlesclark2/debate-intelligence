"""The two settings the Claude providers read (v1-e05-t23): the API key and the workspace id.

`providers.anthropic_api_key` is the first-party Claude API's key (`DEBATE_PROVIDERS__ANTHROPIC_API_KEY`),
a secret like every provider key: from the environment, the `.env` or dev's per-user credentials file
(v1-e05-t25), redacted wherever settings are shown, and refused by name in prod's per-user file.
`models.claude_workspace_id` is the Claude Platform on AWS workspace (`DEBATE_MODELS__CLAUDE_WORKSPACE_ID`),
which no committed profile may carry. The sentinels are short and distinct, so a leak is not hidden by
Pydantic's truncation.
"""

from __future__ import annotations

import json
import os
import tomllib
from collections.abc import Iterator
from pathlib import Path
from typing import cast

import pytest
import yaml

from debate_core.application.settings import (
    Environment,
    find_repository_root,
    load_settings,
    user_credential_exclusions,
    user_credential_variables,
)

KEY_SENTINEL = "kq7Zt3sentA1"
WORKSPACE_SENTINEL = "wrkspc_t23Q"
REPOSITORY_ROOT = find_repository_root(Path(__file__).parent)


@pytest.fixture(autouse=True)
def no_inherited_settings(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    for name in list(os.environ):
        if name.startswith("DEBATE_"):
            monkeypatch.delenv(name, raising=False)
    yield


def test_the_key_and_the_workspace_are_read_from_the_dotenv(tmp_path: Path) -> None:
    dotenv = tmp_path / ".env"
    dotenv.write_text(
        f"DEBATE_PROVIDERS__ANTHROPIC_API_KEY={KEY_SENTINEL}\nDEBATE_MODELS__CLAUDE_WORKSPACE_ID={WORKSPACE_SENTINEL}\n",
        encoding="utf-8",
    )

    settings = load_settings(environment="test", env_file=dotenv)

    key = settings.providers.anthropic_api_key
    assert key is not None and key.get_secret_value() == KEY_SENTINEL
    assert settings.models.claude_workspace_id == WORKSPACE_SENTINEL


def test_neither_is_set_by_default(tmp_path: Path) -> None:
    settings = load_settings(environment="test", env_file=tmp_path / "no.env")

    assert (settings.providers.anthropic_api_key, settings.models.claude_workspace_id) == (None, None)


def test_the_key_is_redacted_wherever_settings_are_shown(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("DEBATE_PROVIDERS__ANTHROPIC_API_KEY", KEY_SENTINEL)
    settings = load_settings(environment="test", env_file=tmp_path / "no.env")

    shown = json.dumps(settings.redacted_dict(), default=str)

    assert KEY_SENTINEL not in shown
    assert KEY_SENTINEL not in repr(settings)
    assert "providers.anthropic_api_key" in settings.redacted_dict()


def test_a_blank_workspace_is_none(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """A variable can override a value but never remove it, so a blank one means none (as aws_profile)."""
    monkeypatch.setenv("DEBATE_MODELS__CLAUDE_WORKSPACE_ID", "  ")

    assert load_settings(environment="test", env_file=tmp_path / "no.env").models.claude_workspace_id is None


def test_dev_s_per_user_file_reads_the_key_and_prod_s_refuses_it_by_name() -> None:
    """The PM's ruling 1(b) of 2026-12-12 (v1-e05-t25): dev's file only, because prod routes never use it."""
    assert "DEBATE_PROVIDERS__ANTHROPIC_API_KEY" in user_credential_variables(Environment.DEV)
    assert "DEBATE_PROVIDERS__ANTHROPIC_API_KEY" not in user_credential_variables(Environment.PROD)
    assert (
        "anthropic_api" in user_credential_exclusions(Environment.PROD)["DEBATE_PROVIDERS__ANTHROPIC_API_KEY"]
    )


@pytest.mark.skipif(REPOSITORY_ROOT is None, reason="not running from a source checkout")
def test_prod_s_routing_file_names_no_anthropic_api_route() -> None:
    """Why prod's per-user file refuses the key: none of prod's routes would use it."""
    assert REPOSITORY_ROOT is not None
    routing = yaml.safe_load(
        (REPOSITORY_ROOT / "config" / "model_routing.prod.yaml").read_text(encoding="utf-8")
    )

    assert set(providers_in(routing)) == {"bedrock"}


def providers_in(document: object) -> Iterator[str]:
    """Every `provider:` value anywhere in a parsed routing file."""
    if isinstance(document, dict):
        for name, value in cast("dict[object, object]", document).items():
            if name == "provider" and isinstance(value, str):
                yield value
            else:
                yield from providers_in(value)
    elif isinstance(document, list):
        for item in cast("list[object]", document):
            yield from providers_in(item)


@pytest.mark.skipif(REPOSITORY_ROOT is None, reason="not running from a source checkout")
def test_no_committed_profile_names_a_workspace_or_a_key() -> None:
    assert REPOSITORY_ROOT is not None
    for path in sorted((REPOSITORY_ROOT / "config" / "profiles").glob("*.toml")):
        document = tomllib.loads(path.read_text(encoding="utf-8"))
        assert "claude_workspace_id" not in document.get("models", {}), path.name
        assert "anthropic_api_key" not in document.get("providers", {}), path.name

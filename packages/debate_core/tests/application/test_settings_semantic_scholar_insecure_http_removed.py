"""Semantic Scholar's HTTP opt-in is removed, and wherever it is still set it is refused with the cure.

`providers.semantic_scholar_insecure_http` (v1-e07-t20) asked Semantic Scholar over plain HTTP while its
HTTPS endpoint refused keys. HTTPS answers keys again (2026-12-02), so the setting is gone. A removed
name is refused at load like any unknown one (`extra="forbid"`, and the per-user file's own list of
names), wherever it is set: an exported variable, the `.env`, a profile or the per-user file. What it
gets beyond an unknown name is the cure: the refusal says the setting was removed, why, and which line
to delete, naming the file when it came from one.

The values set here are `true` and `false`, which are no secret; the per-user file also holds a short
invented key, and every refusal is checked to carry it nowhere. Messages and hints are written out
whole, by hand.
"""

from __future__ import annotations

import os
import traceback
from collections.abc import Iterator
from pathlib import Path
from typing import Final

import pytest

from debate_core.application import settings as settings_module
from debate_core.application.settings import ConfigurationError, load_settings

KEY: Final = "rm-K3y-4Wd8"
VARIABLE: Final = "DEBATE_PROVIDERS__SEMANTIC_SCHOLAR_INSECURE_HTTP"
FIELD: Final = "providers.semantic_scholar_insecure_http"
REMOVED: Final = f"{FIELD} was removed: Semantic Scholar is asked over HTTPS only."
"""The first sentence of every hint for the removed setting."""


@pytest.fixture(autouse=True)
def clean_environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[None]:
    """No `DEBATE_*` variable, and a working folder outside any checkout with no `.env` in it."""
    for name in list(os.environ):
        if name.startswith("DEBATE_"):
            monkeypatch.delenv(name, raising=False)
    work = tmp_path / "work"
    work.mkdir()
    monkeypatch.chdir(work)
    yield


@pytest.fixture
def home(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Path:
    """A home folder under tmp_path, whose `.debate-research` is the per-user folder."""
    folder = tmp_path / "home"
    (folder / ".debate-research").mkdir(parents=True)
    monkeypatch.setenv("HOME", str(folder))
    monkeypatch.setattr(settings_module, "user_credentials_directory", lambda: folder / ".debate-research")
    return folder


@pytest.fixture
def profiles(tmp_path: Path) -> Path:
    directory = tmp_path / "profiles"
    directory.mkdir()
    (directory / "dev.toml").write_text(f'[storage]\ndata_dir = "{tmp_path / "dev"}"\n', encoding="utf-8")
    return directory


def refusal(profiles: Path, env_file: Path) -> ConfigurationError:
    with pytest.raises(ConfigurationError) as caught:
        load_settings(environment="dev", profile_dir=profiles, env_file=env_file)
    error = caught.value
    written = "".join(traceback.format_exception(error)) + repr(vars(error)) + str(error.hint)
    assert KEY not in written
    return error


@pytest.mark.parametrize("value", ["true", "false"])
def test_semantic_scholar_insecure_http_from_a_variable_is_refused_naming_it_and_the_variable_to_unset(
    profiles: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, value: str
) -> None:
    monkeypatch.setenv(VARIABLE, value)

    error = refusal(profiles, tmp_path / "no.env")

    assert str(error) == f"invalid configuration: {FIELD} (from env:{VARIABLE}): no longer a setting"
    assert (error.field, error.source) == (FIELD, f"env:{VARIABLE}")
    assert error.hint == (
        f"{REMOVED} Unset {VARIABLE} in this shell, and delete the line that exports it if a startup file "
        "has one."
    )


def test_semantic_scholar_insecure_http_in_a_dotenv_is_refused_naming_the_file_and_the_line_to_delete(
    profiles: Path, tmp_path: Path
) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text(f"{VARIABLE}=true\n", encoding="utf-8")

    error = refusal(profiles, env_file)

    assert str(error) == f"invalid configuration: {FIELD} (from dotenv:{env_file}): no longer a setting"
    assert error.hint == f"{REMOVED} Delete the {VARIABLE} line from {env_file}."


def test_semantic_scholar_insecure_http_in_a_profile_is_refused_naming_the_profile_file(
    profiles: Path, tmp_path: Path
) -> None:
    profile = profiles / "dev.toml"
    profile.write_text(
        profile.read_text(encoding="utf-8") + "[providers]\nsemantic_scholar_insecure_http = true\n",
        encoding="utf-8",
    )

    error = refusal(profiles, tmp_path / "no.env")

    assert str(error) == f"invalid configuration: {FIELD} (from profile:{profile}): no longer a setting"
    assert (
        error.hint
        == f"{REMOVED} Delete the semantic_scholar_insecure_http line from the profile file {profile}."
    )


@pytest.mark.parametrize("value", ["true", "false"])
def test_semantic_scholar_insecure_http_in_the_per_user_file_is_refused_by_file_and_line_with_the_cure(
    home: Path, profiles: Path, tmp_path: Path, value: str
) -> None:
    """The spelling the operator's own file used (v1-e07-t20's block (a1)): the per-user file refuses it by
    name, as it refuses the caselist token, and says to delete the line rather than to move it."""
    credentials = home / ".debate-research" / "dev.env"
    credentials.write_text(
        f"DEBATE_PROVIDERS__SEMANTIC_SCHOLAR_API_KEY={KEY}\n{VARIABLE}={value}\n", encoding="utf-8"
    )
    credentials.chmod(0o600)

    error = refusal(profiles, tmp_path / "no.env")

    assert str(error) == (
        f"~/.debate-research/dev.env line 2: {VARIABLE} was removed: Semantic Scholar is asked over HTTPS "
        "only. Delete the line."
    )
    assert error.source == "user-env:~/.debate-research/dev.env"


def test_the_removed_name_beside_a_typo_gets_the_cure_and_the_typo_gets_none(
    profiles: Path, tmp_path: Path
) -> None:
    """The cure is for the removed name alone: a typo is refused with Pydantic's sentence and no hint."""
    env_file = tmp_path / ".env"
    env_file.write_text(f"DEBATE_HTTP__MAX_RETRIESS=2\n{VARIABLE}=true\n", encoding="utf-8")

    error = refusal(profiles, env_file)

    assert str(error) == (
        f"invalid configuration: http.max_retriess (from dotenv:{env_file}): Extra inputs are not permitted; "
        f"{FIELD} (from dotenv:{env_file}): no longer a setting"
    )
    assert error.hint == f"{REMOVED} Delete the {VARIABLE} line from {env_file}."


@pytest.mark.parametrize(
    "variable",
    [
        "DEBATE_PROVIDERS__SEMANTIC_SCHOLAR_INSECURE_HTTPS",
        "DEBATE_HTTP__SEMANTIC_SCHOLAR_INSECURE_HTTP",
    ],
)
def test_a_name_near_semantic_scholar_insecure_http_is_an_ordinary_unknown_name(
    profiles: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, variable: str
) -> None:
    monkeypatch.setenv(variable, "true")

    error = refusal(profiles, tmp_path / "no.env")

    assert str(error).endswith("Extra inputs are not permitted")
    assert error.hint is None

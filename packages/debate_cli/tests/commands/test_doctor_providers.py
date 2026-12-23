"""`doctor --providers`: each enabled provider's key or email, and never a failure (`v1-e41-t22`).

Plain `doctor` loads no settings (`scripts/install_channel.sh` and `validate-dev` run it on machines
with none), so the provider rows come with an option, as `--routing-file`'s does. A row says whether
the credential is set and which source set it, never its value; a blank counts as missing. The rows
and the JSON are written out by hand. Every home folder is under `tmp_path`, and the values are
short invented strings that each test asserts reach neither stream. Nothing reaches a network.
"""

from __future__ import annotations

import json
import os
import re
from collections.abc import Iterator
from pathlib import Path
from typing import Any, Final

import boto3  # noqa: F401  # plain doctor's integration check imports it; at module top its urllib3 IPv6 probe runs before pytest-socket
import pytest
from tests.fixtures.model_routing import EXAMPLE_ROUTING_FILE
from typer.testing import CliRunner, Result

from debate_cli.app import create_app
from debate_cli.exit_codes import ExitCode
from debate_core.application import settings as settings_module

runner = CliRunner()

EMAIL = "dp-Em4il-j6V"
KEY = "dp-K3y-3Hs1"
SOURCE = "user-env:~/.debate-research/dev.env"
COMMITTED_ENABLED = '["openalex", "crossref", "rss", "federal_register", "govinfo"]'


@pytest.fixture(autouse=True)
def installation(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[Path]:
    """A dev profile enabling the committed profiles' five providers, a home folder, no AWS config."""
    for name in list(os.environ):
        if name.startswith(("DEBATE_", "AWS_")):
            monkeypatch.delenv(name, raising=False)
    for name in ("AWS_CONFIG_FILE", "AWS_SHARED_CREDENTIALS_FILE"):
        monkeypatch.setenv(name, os.devnull)
    profiles = tmp_path / "profiles"
    profiles.mkdir()
    (profiles / "dev.toml").write_text(
        f'[storage]\ndata_dir = "{tmp_path / "data"}"\n'
        f"[providers]\nenabled = {COMMITTED_ENABLED}\n"
        f'[models]\nrouting_file = "{EXAMPLE_ROUTING_FILE}"\nbudget_usd_daily = 1.0\n',
        encoding="utf-8",
    )
    (profiles / "test.toml").write_text(
        f'allow_network = false\n[models]\nrouting_file = "{EXAMPLE_ROUTING_FILE}"\nbudget_usd_daily = 0.0\n',
        encoding="utf-8",
    )
    monkeypatch.setenv("DEBATE_PROFILE_DIR", str(profiles))
    monkeypatch.setenv("DEBATE_ENV", "dev")
    home = tmp_path / "home"
    (home / ".debate-research").mkdir(parents=True)
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setattr(settings_module, "user_credentials_directory", lambda: home / ".debate-research")
    work = tmp_path / "work"
    work.mkdir()
    monkeypatch.chdir(work)
    yield home


def per_user_file(home: Path, *lines: str, mode: int = 0o600) -> None:
    path = home / ".debate-research" / "dev.env"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    path.chmod(mode)


def doctor_json(*arguments: str) -> tuple[int, dict[str, Any], Result]:
    result = runner.invoke(create_app(), ["--json", "doctor", *arguments])
    lines = result.stdout.splitlines()
    assert len(lines) == 1, f"expected one line of JSON on stdout, got {lines!r}\n{result.stderr}"
    return result.exit_code, json.loads(lines[0]), result


def provider_rows() -> tuple[int, list[str], Result]:
    """The rows from "Credentials file" on, each as `Check Value` with the borders taken off."""
    result = runner.invoke(create_app(), ["doctor", "--providers"])
    lines = [
        " ".join(re.sub(r"[│┃┏┓┗┛━─┡┩╇╭╮╰╯┼┬┴├┤┌┐└┘]", " ", line).split())
        for line in result.stdout.splitlines()
    ]
    lines = [line for line in lines if line]
    start = next(
        (index for index, line in enumerate(lines) if line.startswith("Credentials file")), len(lines)
    )
    return result.exit_code, lines[start:], result


def assert_no_value(result: Result) -> None:
    assert EMAIL not in result.stdout + result.stderr
    assert KEY not in result.stdout + result.stderr


def test_with_nothing_set_each_provider_says_what_a_search_does_without_it() -> None:
    exit_code, rows, _ = provider_rows()

    assert exit_code == ExitCode.OK
    assert rows == [
        "Credentials file ~/.debate-research/dev.env: not there",
        "OpenAlex no OpenAlex key: keyless (a lower daily allowance)",
        "Crossref no contact email: Crossref's public pool",
        "RSS feeds no key needed",
        "Federal Register no key needed",
        "GovInfo no GovInfo key: GovInfo not asked",
    ]


def test_credentials_from_the_per_user_file_are_named_by_source_and_never_shown(installation: Path) -> None:
    per_user_file(
        installation,
        f"DEBATE_PROVIDERS__CONTACT_EMAIL={EMAIL}",
        f"DEBATE_PROVIDERS__OPENALEX_API_KEY={KEY}",
        f"DEBATE_PROVIDERS__API_DATA_GOV_KEY={KEY}",
    )

    exit_code, rows, result = provider_rows()

    assert exit_code == ExitCode.OK
    assert rows == [
        "Credentials file ~/.debate-research/dev.env: read",
        f"OpenAlex API key set ({SOURCE}): with a key",
        f"Crossref contact email set ({SOURCE}): Crossref's polite pool",
        "RSS feeds no key needed",
        "Federal Register no key needed",
        f"GovInfo api.data.gov key set ({SOURCE})",
    ]
    assert_no_value(result)


def test_a_credential_from_a_variable_is_named_by_its_variable(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DEBATE_PROVIDERS__CONTACT_EMAIL", EMAIL)

    _, rows, result = provider_rows()

    assert "Crossref contact email set (env:DEBATE_PROVIDERS__CONTACT_EMAIL): Crossref's polite pool" in rows
    assert_no_value(result)


def test_a_blank_value_counts_as_missing(installation: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    per_user_file(
        installation, f"DEBATE_PROVIDERS__CONTACT_EMAIL={EMAIL}", "DEBATE_PROVIDERS__API_DATA_GOV_KEY=  "
    )
    monkeypatch.setenv("DEBATE_PROVIDERS__CONTACT_EMAIL", "")

    _, rows, _ = provider_rows()

    assert "Crossref no contact email: Crossref's public pool" in rows
    assert "GovInfo no GovInfo key: GovInfo not asked" in rows


SEMANTIC_SCHOLAR_WITHOUT_A_KEY: Final = (
    "Semantic Scholar no Semantic Scholar key: Semantic Scholar not asked; request one through the form on "
    "Semantic Scholar's API page, semanticscholar.org/product/api"
)
"""Semantic Scholar's row without a key: not configured since v1-e07-t20, so not asked, and the cure."""


def test_providers_this_build_has_no_adapter_for_say_so_and_keyless_ones_need_none(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("DEBATE_PROVIDERS__ENABLED", '["govinfo", "gdelt", "google_news", "semantic_scholar"]')

    _, rows, _ = provider_rows()

    assert rows == [
        "Credentials file ~/.debate-research/dev.env: not there",
        SEMANTIC_SCHOLAR_WITHOUT_A_KEY,
        "Google News no key needed",
        "GDELT no adapter in this build",
        "GovInfo no GovInfo key: GovInfo not asked",
    ]


@pytest.mark.parametrize("environment", ["dev", "prod"])
def test_on_the_committed_profile_a_student_without_keys_sees_each_provider_and_what_a_search_does(
    monkeypatch: pytest.MonkeyPatch, environment: str
) -> None:
    """Both committed profiles enable Semantic Scholar, dev since v1-e07-t20 and prod since v1-e07-t26, so a
    student without its key sees it named not asked, with the cure, on either. Dev alone enables Google
    News, which needs no key (v1-e07-t09, the PM's scope amendment of 2026-12-12), and CRS, which needs the
    key GovInfo does (v1-e07-t34)."""
    from debate_core.application.settings import find_repository_root

    root = find_repository_root(Path(__file__).parent)
    assert root is not None
    monkeypatch.setenv("DEBATE_PROFILE_DIR", str(root / "config" / "profiles"))
    monkeypatch.setenv("DEBATE_ENV", environment)

    exit_code, rows, _ = provider_rows()

    assert exit_code == ExitCode.OK
    assert rows == [
        f"Credentials file ~/.debate-research/{environment}.env: not there",
        "OpenAlex no OpenAlex key: keyless (a lower daily allowance)",
        "Crossref no contact email: Crossref's public pool",
        SEMANTIC_SCHOLAR_WITHOUT_A_KEY,
        "RSS feeds no key needed",
        *(["Google News no key needed"] if environment == "dev" else []),
        "Federal Register no key needed",
        "GovInfo no GovInfo key: GovInfo not asked",
        *(["CRS (Congress.gov) no CRS key: CRS not asked"] if environment == "dev" else []),
    ]


def test_a_semantic_scholar_key_is_named_by_its_source_and_a_blank_one_counts_as_missing(
    installation: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Semantic Scholar has an adapter since v1-e07-t04: its row says whether its key is set, and since
    v1-e07-t20 that without one it is not asked, with the cure."""
    monkeypatch.setenv("DEBATE_PROVIDERS__ENABLED", '["semantic_scholar"]')
    per_user_file(installation, f"DEBATE_PROVIDERS__SEMANTIC_SCHOLAR_API_KEY={KEY}")

    _, keyed, result = provider_rows()
    monkeypatch.setenv("DEBATE_PROVIDERS__SEMANTIC_SCHOLAR_API_KEY", "  ")
    _, blank, _ = provider_rows()

    assert keyed[1:] == [f"Semantic Scholar API key set ({SOURCE}): asked at one request every 1.1 seconds"]
    assert blank[1:] == [SEMANTIC_SCHOLAR_WITHOUT_A_KEY]
    assert_no_value(result)


REMOVED_OPT_IN: Final = "DEBATE_PROVIDERS__SEMANTIC_SCHOLAR_INSECURE_HTTP"
"""Semantic Scholar's HTTP opt-in (v1-e07-t20), removed in v1-e07-t26: refused wherever it is still set."""


@pytest.mark.parametrize("value", ["true", "false"])
def test_a_per_user_file_still_setting_semantic_scholar_insecure_http_stops_doctor_providers_with_the_cure(
    installation: Path, monkeypatch: pytest.MonkeyPatch, value: str
) -> None:
    monkeypatch.setenv("DEBATE_PROVIDERS__ENABLED", '["openalex", "semantic_scholar"]')
    per_user_file(
        installation, f"DEBATE_PROVIDERS__SEMANTIC_SCHOLAR_API_KEY={KEY}", f"{REMOVED_OPT_IN}={value}"
    )

    exit_code, envelope, as_json = doctor_json("--providers")
    as_table = runner.invoke(create_app(), ["doctor", "--providers"])

    assert exit_code == ExitCode.DOMAIN_FAILURE
    assert envelope["error"]["code"] == "CONFIGURATION_ERROR"
    assert envelope["error"]["message"] == (
        f"~/.debate-research/dev.env line 2: {REMOVED_OPT_IN} was removed: Semantic Scholar is asked over "
        "HTTPS only. Delete the line."
    )
    assert as_table.exit_code == ExitCode.DOMAIN_FAILURE
    assert "Delete the line." in " ".join(as_table.output.split())
    assert_no_value(as_json)
    assert_no_value(as_table)


def test_semantic_scholar_insecure_http_from_a_variable_stops_doctor_providers_naming_the_variable_to_unset(
    installation: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("DEBATE_PROVIDERS__ENABLED", '["semantic_scholar"]')
    monkeypatch.setenv(REMOVED_OPT_IN, "true")
    per_user_file(installation, f"DEBATE_PROVIDERS__SEMANTIC_SCHOLAR_API_KEY={KEY}")

    exit_code, envelope, result = doctor_json("--providers")

    assert exit_code == ExitCode.DOMAIN_FAILURE
    assert envelope["error"]["message"] == (
        f"invalid configuration: providers.semantic_scholar_insecure_http (from env:{REMOVED_OPT_IN}): "
        "no longer a setting"
    )
    assert envelope["error"]["hint"] == (
        "providers.semantic_scholar_insecure_http was removed: Semantic Scholar is asked over HTTPS only. "
        f"Unset {REMOVED_OPT_IN} in this shell, and delete the line that exports it if a startup file "
        "has one."
    )
    assert_no_value(result)


def test_with_a_semantic_scholar_key_doctor_names_no_provider_as_asked_over_http(
    installation: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The `Warning` row and the JSON's `asked_over_http` (v1-e07-t20) are gone with the opt-in."""
    monkeypatch.setenv("DEBATE_PROVIDERS__ENABLED", '["openalex", "semantic_scholar"]')
    per_user_file(installation, f"DEBATE_PROVIDERS__SEMANTIC_SCHOLAR_API_KEY={KEY}")

    exit_code, rows, result = provider_rows()
    _, envelope, as_json = doctor_json("--providers")

    assert exit_code == ExitCode.OK
    assert rows == [
        "Credentials file ~/.debate-research/dev.env: read",
        "OpenAlex no OpenAlex key: keyless (a lower daily allowance)",
        f"Semantic Scholar API key set ({SOURCE}): asked at one request every 1.1 seconds",
    ]
    assert "asked_over_http" not in envelope["data"]["providers"]
    assert_no_value(result)
    assert_no_value(as_json)


def test_with_no_provider_enabled_one_row_says_so(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DEBATE_PROVIDERS__ENABLED", "[]")

    _, rows, _ = provider_rows()

    assert rows == [
        "Credentials file ~/.debate-research/dev.env: not there",
        "Providers none enabled (providers.enabled)",
    ]


def test_the_test_environment_reads_no_per_user_file(
    installation: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    per_user_file(installation, f"DEBATE_PROVIDERS__CONTACT_EMAIL={EMAIL}")
    monkeypatch.setenv("DEBATE_ENV", "test")

    exit_code, rows, result = provider_rows()

    assert exit_code == ExitCode.OK
    assert rows == [
        "Credentials file not read in the test environment",
        "Providers none enabled (providers.enabled)",
    ]
    assert_no_value(result)


def test_the_json_carries_the_rows_under_providers(installation: Path) -> None:
    per_user_file(installation, f"DEBATE_PROVIDERS__CONTACT_EMAIL={EMAIL}")

    exit_code, envelope, result = doctor_json("--providers")

    assert exit_code == ExitCode.OK
    assert envelope["data"]["providers"] == {
        "credentials_file": {"path": "~/.debate-research/dev.env", "state": "read"},
        "enabled": [
            {
                "provider": "openalex",
                "label": "OpenAlex",
                "credential": "DEBATE_PROVIDERS__OPENALEX_API_KEY",
                "set": False,
                "source": "default",
                "summary": "no OpenAlex key: keyless (a lower daily allowance)",
            },
            {
                "provider": "crossref",
                "label": "Crossref",
                "credential": "DEBATE_PROVIDERS__CONTACT_EMAIL",
                "set": True,
                "source": SOURCE,
                "summary": f"contact email set ({SOURCE}): Crossref's polite pool",
            },
            {
                "provider": "rss",
                "label": "RSS feeds",
                "credential": None,
                "set": None,
                "source": None,
                "summary": "no key needed",
            },
            {
                "provider": "federal_register",
                "label": "Federal Register",
                "credential": None,
                "set": None,
                "source": None,
                "summary": "no key needed",
            },
            {
                "provider": "govinfo",
                "label": "GovInfo",
                "credential": "DEBATE_PROVIDERS__API_DATA_GOV_KEY",
                "set": False,
                "source": "default",
                "summary": "no GovInfo key: GovInfo not asked",
            },
        ],
    }
    assert_no_value(result)


def test_plain_doctor_has_no_providers_key_and_reads_no_per_user_file(installation: Path) -> None:
    """A refused per-user file would stop any settings load; plain doctor loads none, so it passes."""
    per_user_file(installation, f"DEBATE_PROVIDERS__CONTACT_EMAIL={EMAIL}", mode=0o644)

    exit_code, envelope, result = doctor_json()

    assert exit_code == ExitCode.OK
    assert "providers" not in envelope["data"]
    assert_no_value(result)


def test_a_refused_per_user_file_stops_doctor_providers_as_it_stops_every_command(installation: Path) -> None:
    per_user_file(installation, f"DEBATE_PROVIDERS__CONTACT_EMAIL={EMAIL}", mode=0o644)

    exit_code, envelope, result = doctor_json("--providers")

    assert exit_code == ExitCode.DOMAIN_FAILURE
    assert envelope["error"]["message"] == (
        "~/.debate-research/dev.env has permissions -rw-r--r--, so someone other than its owner can read or "
        "change it, and it was not read. Run: chmod 600 ~/.debate-research/dev.env"
    )
    assert_no_value(result)

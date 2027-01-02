"""The settings a cut job runs with, and what its worker refuses to start on (`v1-e42-t02`, ac6)."""

from __future__ import annotations

import re
import shutil
import tomllib
from pathlib import Path

import pytest
from pydantic import SecretStr

from debate_core.application.cut_jobs.worker_settings import (
    CUT_WORKER_PROVIDERS,
    CUT_WORKER_SETTINGS_PATH,
    load_cut_worker_settings,
)
from debate_core.application.settings import ConfigurationError, HttpSettings, Settings
from debate_core.domain.refused_link_hosts import REFUSED_LINK_HOSTS
from debate_workers.configuration import CutWorkerConfiguration

from .cut_worker_world import ENVIRONMENT, REPOSITORY_ROOT

COMMITTED = REPOSITORY_ROOT / CUT_WORKER_SETTINGS_PATH


def load(root: Path = REPOSITORY_ROOT) -> Settings:
    return load_cut_worker_settings(root, data_dir=Path("/tmp/cut-job"))


def test_the_committed_cut_job_settings_hold_what_the_adr_fixes() -> None:
    settings = load()

    assert settings.http.strict_links is True
    assert set(settings.http.refused_hosts) == set(REFUSED_LINK_HOSTS)
    assert settings.http.max_response_bytes == 5 * 1024 * 1024
    assert set(settings.providers.enabled) == CUT_WORKER_PROVIDERS
    assert {name.value for name in CUT_WORKER_PROVIDERS} == {
        "openalex",
        "crossref",
        "federal_register",
        "govinfo",
    }
    assert settings.models.budget_usd_per_run == 0.75
    assert settings.models.routing_file == REPOSITORY_ROOT / "config" / "model_routing.prod.yaml"


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("DEBATE_HTTP__STRICT_LINKS", "false"),
        ("DEBATE_HTTP__REFUSED_HOSTS", "[]"),
        ("DEBATE_HTTP__MAX_RESPONSE_BYTES", "50000000"),
        ("DEBATE_MODELS__ROUTING_FILE", "config/model_routing.dev.yaml"),
        ("DEBATE_MODELS__BUDGET_USD_PER_RUN", "50"),
        ("DEBATE_PROVIDERS__ENABLED", '["semantic_scholar"]'),
        ("DEBATE_PROVIDERS__SEMANTIC_SCHOLAR_API_KEY", "ss-key"),
        ("DEBATE_PROVIDERS__CONTACT_EMAIL", "someone@example.org"),
        ("DEBATE_ENV", "dev"),
    ],
)
def test_no_variable_in_the_environment_changes_a_cut_jobs_settings(
    name: str, value: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    committed = load()
    monkeypatch.setenv(name, value)

    assert load() == committed


def test_a_dotenv_file_changes_no_cut_jobs_settings(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    committed = load()
    (tmp_path / ".env").write_text("DEBATE_HTTP__STRICT_LINKS=false\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)

    assert load() == committed


def test_a_cut_jobs_keys_reach_its_settings_and_stay_out_of_their_text() -> None:
    settings = load_cut_worker_settings(
        REPOSITORY_ROOT,
        data_dir=Path("/tmp/cut-job"),
        openalex_api_key=SecretStr("oa-K3y"),
        api_data_gov_key=SecretStr("dg-K3y"),
    )

    assert settings.providers.openalex_api_key == SecretStr("oa-K3y")
    assert settings.providers.api_data_gov_key == SecretStr("dg-K3y")
    assert "K3y" not in repr(settings)


def root_with(tmp_path: Path, old: str, new: str) -> Path:
    text = COMMITTED.read_text(encoding="utf-8")
    assert text.count(old) == 1, old
    (tmp_path / "config").mkdir()
    (tmp_path / CUT_WORKER_SETTINGS_PATH).write_text(text.replace(old, new), encoding="utf-8")
    shutil.copy(REPOSITORY_ROOT / "config" / "model_routing.prod.yaml", tmp_path / "config")
    return tmp_path


@pytest.mark.parametrize(
    ("old", "new", "named"),
    [
        ("strict_links = true", "strict_links = false", "http.strict_links"),
        ("strict_links = true\n", "\n", "http.strict_links"),
        ('  "tabroom.com",\n', "", "tabroom.com"),
        ('  "wfbdebate.org",\n', "", "wfbdebate.org"),
        ("max_response_bytes = 5242880", "max_response_bytes = 5242881", "http.max_response_bytes"),
        ('"govinfo"]', '"govinfo", "semantic_scholar"]', "providers.enabled"),
        ('"govinfo"]', '"govinfo", "rss"]', "providers.enabled"),
        ('["openalex", "crossref", "federal_register", "govinfo"]', "[]", "providers.enabled"),
        ("[models]", 'openalex_api_key = "oa-S3cret"\n[models]', "providers.openalex_api_key"),
        ("[models]", 'contact_email = "coach@example.org"\n[models]', "providers.contact_email"),
        ("[models]", '[models]\nprovider = "anthropic_api"', "models.provider"),
        ("[models]", '[models]\naws_profile = "debate-dev"', "models.aws_profile"),
        ("budget_usd_per_run = 0.75", "", "models.budget_usd_per_run"),
        ("[models]", '[models]\ncard_select_version = "9.9.9"', "models.card_select_version"),
        (
            "[models]",
            "[models]\ncard_markup_whole_sentences = true",
            "models.card_markup_whole_sentences",
        ),
        ("[models]", '[models]\ncard_mark_again_version = "1.0.0"', "models.card_mark_again_version"),
        ("[models]", '[models]\ncard_select_again_version = "1.0.0"', "models.card_select_again_version"),
        ("[models]", '[models]\ncite_choose_version = "1.1.0"', "models.cite_choose_version"),
        ("[models]", '[storage]\ndata_dir = "/tmp"\n[models]', "storage"),
        ("strict_links = true", "strict_links = [", "settings file did not read"),
        ("budget_usd_per_run = 0.75", 'budget_usd_per_run = "S3cret-value"', "budget_usd_per_run"),
    ],
)
def test_a_cut_job_worker_refuses_a_settings_file_that_loosens_the_adr(
    tmp_path: Path, old: str, new: str, named: str
) -> None:
    with pytest.raises(ConfigurationError) as refused:
        load(root_with(tmp_path, old, new))

    message = str(refused.value)
    assert named in message
    for value in ("S3cret", "coach@example.org"):
        assert value not in message


def test_the_cut_job_settings_file_names_nothing_of_one_environment() -> None:
    text = COMMITTED.read_text(encoding="utf-8")
    values = tomllib.loads(text)

    assert set(values) == {"http", "providers", "models"}
    written = repr(values).lower()
    for word in ("dev", "bucket", "table", "arn:", "/debate-", "profile", "parameter", "key", "@"):
        assert word not in written, word
    # `prod` is there once, in the routing file's name, which both environments' workers read (ADR-0021 (3)).
    assert re.findall(r"\S*prod\S*", written) == ["'config/model_routing.prod.yaml',"]


def test_strict_links_and_the_refused_hosts_are_off_for_everything_but_a_cut_job() -> None:
    assert (HttpSettings().strict_links, HttpSettings().refused_hosts) == (False, ())


@pytest.mark.parametrize(
    "missing", [name for name in ENVIRONMENT if name not in {"AWS_REGION", "TUB_CUT_ANTHROPIC_KEY_PARAMETER"}]
)
def test_a_cut_job_worker_names_the_variable_it_lacks(missing: str) -> None:
    with pytest.raises(ConfigurationError, match=missing):
        CutWorkerConfiguration.from_environment({**ENVIRONMENT, missing: "  "})

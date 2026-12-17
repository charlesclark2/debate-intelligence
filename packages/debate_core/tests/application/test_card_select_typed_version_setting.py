"""`models.card_select_typed_version`: the card.select version dev cuts with when the card's type is known
(v1-e09-t17).

The PM's ruling Q18 A (2026-12-17), after the oracle experiment went by Q1 B: a dev-only setting names the
version that reads the type, in v1-e09-t16's pattern. Dev's profile names 1.4.0, the version the go was
measured on. Prod and test leave it unset, prod refuses it, and unset sends no type.
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from pathlib import Path

import pytest

from debate_core.application.settings import ConfigurationError, Settings, load_settings


@pytest.fixture(autouse=True)
def no_inherited_settings(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """No DEBATE_* variable from the shell running the suite reaches these settings."""
    for name in list(os.environ):
        if name.startswith("DEBATE_"):
            monkeypatch.delenv(name, raising=False)
    yield


def settings_of(environment: str, tmp_path: Path, **models: object) -> Settings:
    overrides: dict[str, object] = {"storage": {"data_dir": str(tmp_path / "data")}}
    if models:
        overrides["models"] = models
    return load_settings(environment=environment, overrides=overrides, env_file=tmp_path / "no.env")


def test_dev_s_committed_profile_selects_a_typed_card_with_card_select_1_4_0(tmp_path: Path) -> None:
    assert settings_of("dev", tmp_path).models.card_select_typed_version == "1.4.0"


def test_dev_s_untyped_cuts_keep_the_card_select_version_they_had(tmp_path: Path) -> None:
    assert settings_of("dev", tmp_path).models.card_select_version == "1.2.0"


@pytest.mark.parametrize("environment", ["prod", "test"])
def test_prod_and_test_profiles_leave_the_card_select_typed_version_unset(
    environment: str, tmp_path: Path
) -> None:
    assert settings_of(environment, tmp_path).models.card_select_typed_version is None


def test_dev_takes_a_card_select_typed_version_from_its_variable(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("DEBATE_MODELS__CARD_SELECT_TYPED_VERSION", "1.5.0")

    assert settings_of("dev", tmp_path).models.card_select_typed_version == "1.5.0"


def test_a_card_select_typed_version_must_be_a_version(tmp_path: Path) -> None:
    with pytest.raises(
        ConfigurationError, match=r"models\.card_select_typed_version.*'latest' is not a MAJOR\.MINOR\.PATCH"
    ):
        settings_of("dev", tmp_path, card_select_typed_version="latest")


def test_prod_refuses_a_card_select_typed_version_and_names_it_both_ways(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("DEBATE_MODELS__CARD_SELECT_TYPED_VERSION", "1.4.0")

    with pytest.raises(ConfigurationError) as refused:
        settings_of("prod", tmp_path)

    message = str(refused.value)
    assert "models.card_select_typed_version" in message
    assert "DEBATE_MODELS__CARD_SELECT_TYPED_VERSION" in message
    assert "config/promoted.yaml" in message
    assert refused.value.field == "models.card_select_typed_version"


def test_prod_refuses_a_card_select_typed_version_set_in_its_overrides(tmp_path: Path) -> None:
    with pytest.raises(ConfigurationError) as refused:
        settings_of("prod", tmp_path, card_select_typed_version="1.4.0")

    assert refused.value.field == "models.card_select_typed_version"

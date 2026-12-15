"""`models.card_select_version`: the card.select version dev cuts with (v1-e09-t16).

The PM's ruling (2026-12-14, Q2): a dev-only setting names the card.select version, committed unset until
the operator had recorded the candidates and the PM had ruled under the spec's rule. The PM ruled the move
on 2026-12-15 (provisionally): `config/profiles/dev.toml` names 1.2.0. Prod and test leave it unset, prod
refuses it, and the promotion manifest's pin and the constant pinned with it stay at 1.1.0.
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from pathlib import Path

import pytest

from debate_core.application.card_selection import CARD_SELECT_VERSION
from debate_core.application.settings import ConfigurationError, Settings, load_settings
from debate_core.integrations.models.promotion_manifest import PROMOTION_MANIFEST_PATH, PromotionManifest

REPOSITORY_ROOT = Path(__file__).resolve().parents[4]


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


def test_dev_s_committed_profile_cuts_with_card_select_1_2_0(tmp_path: Path) -> None:
    """The PM's ruling of 2026-12-15: dev moves to the one candidate that met the rule, provisionally."""
    assert settings_of("dev", tmp_path).models.card_select_version == "1.2.0"


@pytest.mark.parametrize("environment", ["prod", "test"])
def test_prod_and_test_profiles_leave_the_card_select_version_unset(environment: str, tmp_path: Path) -> None:
    assert settings_of(environment, tmp_path).models.card_select_version is None


def test_dev_takes_a_card_select_version_from_its_variable(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("DEBATE_MODELS__CARD_SELECT_VERSION", "1.3.0")

    assert settings_of("dev", tmp_path).models.card_select_version == "1.3.0"


def test_a_card_select_version_must_be_a_version(tmp_path: Path) -> None:
    with pytest.raises(
        ConfigurationError, match=r"models\.card_select_version.*'latest' is not a MAJOR\.MINOR\.PATCH"
    ):
        settings_of("dev", tmp_path, card_select_version="latest")


def test_prod_refuses_a_card_select_version_and_names_it_both_ways(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("DEBATE_MODELS__CARD_SELECT_VERSION", "1.3.0")

    with pytest.raises(ConfigurationError) as refused:
        settings_of("prod", tmp_path)

    message = str(refused.value)
    assert "models.card_select_version" in message
    assert "DEBATE_MODELS__CARD_SELECT_VERSION" in message
    assert "config/promoted.yaml" in message
    assert refused.value.field == "models.card_select_version"


def test_the_promotion_manifest_still_pins_card_select_at_1_1_0_with_the_cut_s_default() -> None:
    manifest = PromotionManifest.read(REPOSITORY_ROOT / PROMOTION_MANIFEST_PATH)

    assert manifest.version_of("card.select") == CARD_SELECT_VERSION == "1.1.0"

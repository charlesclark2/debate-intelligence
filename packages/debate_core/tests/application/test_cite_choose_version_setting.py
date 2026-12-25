"""`models.cite_choose_version`: the cite.choose version dev's cut asks for its cite, or none (v1-e09-t20).

The PM's ruling (2026-12-15, Q8): `cite.choose` goes into dev's cut only after ac2's rule passes, behind a
dev-only setting added unset first, in v1-e09-t16's pattern for card.select. ac2's rule passed on the
operator's recordings of 2026-12-17 (docs/data/cite-accuracy.md), so dev's profile names 1.0.0 and dev's cut
asks it for every cite; prod and test leave it unset, and prod refuses it.
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from pathlib import Path

import pytest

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


def test_dev_asks_cite_choose_1_1_0_since_the_credentials_rule_passed(tmp_path: Path) -> None:
    """Moved from 1.0.0 once the operator's recording passed ac3's rule of v1-e09-t42, on 2026-12-25."""
    assert settings_of("dev", tmp_path).models.cite_choose_version == "1.1.0"


@pytest.mark.parametrize("environment", ["prod", "test"])
def test_prod_and_test_profiles_leave_the_cite_choose_version_unset(environment: str, tmp_path: Path) -> None:
    assert settings_of(environment, tmp_path).models.cite_choose_version is None


def test_dev_takes_a_cite_choose_version_from_its_variable(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("DEBATE_MODELS__CITE_CHOOSE_VERSION", "1.0.0")

    assert settings_of("dev", tmp_path).models.cite_choose_version == "1.0.0"


def test_a_cite_choose_version_must_be_a_version(tmp_path: Path) -> None:
    with pytest.raises(
        ConfigurationError, match=r"models\.cite_choose_version.*'latest' is not a MAJOR\.MINOR\.PATCH"
    ):
        settings_of("dev", tmp_path, cite_choose_version="latest")


def test_prod_refuses_a_cite_choose_version_and_names_it_both_ways(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("DEBATE_MODELS__CITE_CHOOSE_VERSION", "1.0.0")

    with pytest.raises(ConfigurationError) as refused:
        settings_of("prod", tmp_path)

    message = str(refused.value)
    assert "models.cite_choose_version" in message
    assert "DEBATE_MODELS__CITE_CHOOSE_VERSION" in message
    assert "harvested" in message
    assert refused.value.field == "models.cite_choose_version"


def test_prod_still_refuses_a_card_markup_version_when_both_are_set(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The cite refusal sits beside t13's markup refusal; it does not replace it."""
    monkeypatch.setenv("DEBATE_MODELS__CARD_MARKUP_VERSION", "1.3.0")
    monkeypatch.setenv("DEBATE_MODELS__CITE_CHOOSE_VERSION", "1.0.0")

    with pytest.raises(ConfigurationError) as refused:
        settings_of("prod", tmp_path)

    assert refused.value.field == "models.card_markup_version"


def test_the_promotion_manifest_pins_no_cite_choose_version() -> None:
    """Dev-only until wired: prod's manifest names no version, and the prompt is a draft (Q5, Q8)."""
    manifest = PromotionManifest.read(REPOSITORY_ROOT / PROMOTION_MANIFEST_PATH)

    assert manifest.version_of("cite.choose") is None

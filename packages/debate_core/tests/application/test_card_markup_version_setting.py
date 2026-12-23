"""`models.card_markup_version`: the card.markup version dev cuts with (v1-e09-t13).

The PM's ruling (2026-12-15, Q7): a dev-only setting names the card.markup version, in v1-e09-t16's pattern
for card.select. Dev's profile names 2.0.0 by the PM's ruling of 2026-12-23 (v1-e09-t18). Prod's and test's
leave it unset, prod refuses it, and the promotion manifest's pin and the constant pinned with it stay at
1.1.0.
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from pathlib import Path

import pytest

from debate_core.application.card_selection import CARD_MARKUP_VERSION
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


@pytest.mark.parametrize(("environment", "version"), [("dev", "2.0.0"), ("prod", None), ("test", None)])
def test_only_dev_s_committed_profile_names_a_card_markup_version(
    environment: str, version: str | None, tmp_path: Path
) -> None:
    """v1-e09-t18: dev marks up by sentence and word number; prod and test keep the promoted version."""
    assert settings_of(environment, tmp_path).models.card_markup_version == version


def test_dev_takes_a_card_markup_version_from_its_variable(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("DEBATE_MODELS__CARD_MARKUP_VERSION", "1.3.0")

    assert settings_of("dev", tmp_path).models.card_markup_version == "1.3.0"


def test_a_card_markup_version_must_be_a_version(tmp_path: Path) -> None:
    with pytest.raises(
        ConfigurationError, match=r"models\.card_markup_version.*'latest' is not a MAJOR\.MINOR\.PATCH"
    ):
        settings_of("dev", tmp_path, card_markup_version="latest")


def test_prod_refuses_a_card_markup_version_and_names_it_both_ways(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("DEBATE_MODELS__CARD_MARKUP_VERSION", "1.3.0")

    with pytest.raises(ConfigurationError) as refused:
        settings_of("prod", tmp_path)

    message = str(refused.value)
    assert "models.card_markup_version" in message
    assert "DEBATE_MODELS__CARD_MARKUP_VERSION" in message
    assert "config/promoted.yaml" in message
    assert refused.value.field == "models.card_markup_version"


def test_prod_still_refuses_a_card_select_version_when_both_are_set(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The markup refusal sits beside t16's select refusal; it does not replace it."""
    monkeypatch.setenv("DEBATE_MODELS__CARD_SELECT_VERSION", "1.2.0")

    with pytest.raises(ConfigurationError) as refused:
        settings_of("prod", tmp_path)

    assert refused.value.field == "models.card_select_version"


def test_the_promotion_manifest_still_pins_card_markup_at_1_1_0_with_the_cut_s_default() -> None:
    manifest = PromotionManifest.read(REPOSITORY_ROOT / PROMOTION_MANIFEST_PATH)

    assert manifest.version_of("card.markup") == CARD_MARKUP_VERSION == "1.1.0"

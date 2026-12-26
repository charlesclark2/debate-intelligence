"""The tub's reading of the committed files behind the Cut a card form (`v1-e42-t04`)."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest
import yaml
from tests.fixtures.card.card_world import REPOSITORY_ROOT

from debate_core.application import card_selection
from debate_core.application.cut_jobs.model_company import ModelCompany
from debate_core.application.errors import StoreUnavailable
from debate_core.evidence.card_types import CardType
from debate_core.integrations.cut_jobs.choice_files import CutChoiceFiles

ROUTING = "config/model_routing.prod.yaml"


@pytest.fixture
def files(tmp_path: Path) -> Path:
    """What the tub's image holds, as `scripts/tub_deploy.sh` stages it."""
    shutil.copytree(REPOSITORY_ROOT / "prompts", tmp_path / "prompts")
    (tmp_path / "config").mkdir()
    for name in ("config/cut_worker.toml", "config/argument_taxonomy.yaml", ROUTING):
        shutil.copy(REPOSITORY_ROOT / name, tmp_path / name)
    return tmp_path


def test_todays_committed_files_offer_topics_and_no_card_type_and_send_a_web_cut_to_amazon(
    files: Path,
) -> None:
    choices = CutChoiceFiles(files)()

    assert choices.sent_to is ModelCompany.AMAZON
    assert choices.card_types == ()
    assert "policy-2026-27-nhi" in {topic.topic_id for topic in choices.topics}


@pytest.mark.parametrize("prompt", ["card.select", "card.markup"])
def test_either_article_prompt_on_an_anthropic_route_makes_the_web_cut_anthropics(
    files: Path, prompt: str
) -> None:
    development = yaml.safe_load((REPOSITORY_ROOT / "config/model_routing.dev.yaml").read_text())
    routes = yaml.safe_load((files / ROUTING).read_text())
    routes["prompt_routes"] = {prompt: development["prompt_routes"][prompt]}
    (files / ROUTING).write_text(yaml.safe_dump(routes))

    assert CutChoiceFiles(files)().sent_to is ModelCompany.ANTHROPIC


def test_a_typed_version_once_pinned_puts_its_card_types_on_the_web_form(
    files: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(card_selection, "CARD_SELECT_TYPED_VERSION", "1.4.0")

    choices = CutChoiceFiles(files)()

    assert CardType.LINK in choices.card_types
    assert CardType.KRITIK in choices.types_not_offered


@pytest.mark.parametrize("missing", ["prompts", "config/cut_worker.toml", ROUTING])
def test_a_missing_file_stops_web_cutting_until_it_reads_and_then_is_read_once(
    files: Path, missing: str
) -> None:
    choices = CutChoiceFiles(files)
    (files / missing).rename(files / "elsewhere")
    with pytest.raises(StoreUnavailable):
        choices()

    (files / "elsewhere").rename(files / missing)
    first = choices()
    shutil.rmtree(files / "prompts")

    assert choices() is first

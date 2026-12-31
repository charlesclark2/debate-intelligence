"""`config/landscape/position_summaries.yaml`: what summaries are accepted, and what gets none (`v1-e32-t70`).

Read on every landscape run. It is a file of its own, so a change to it changes no taxonomy version and sends
no card to a model again. A directory with no such file, such as one a test plants, accepts nothing: no
summary is printed or asked for. An id, a topic or a kind the taxonomies do not have is refused, since a
position misspelled here would keep its wrong summary on the page.
"""

from __future__ import annotations

from pathlib import Path
from typing import Final

from pydantic import ValidationError

from debate_core.application.ports.taxonomy_repository import TaxonomyConfigError, TaxonomyRepository
from debate_core.domain.landscape_summaries import LeftOutPosition, SummaryRules
from debate_core.integrations.landscape.yaml_taxonomy_repository import read_config_file

__all__ = ["POSITION_SUMMARIES_FILE", "load_summary_rules"]

POSITION_SUMMARIES_FILE: Final = "position_summaries.yaml"


def load_summary_rules(config_dir: Path, taxonomies: TaxonomyRepository) -> SummaryRules:
    """The coach's file in `config_dir`, checked against the taxonomies beside it; an empty one without it."""
    path = config_dir / POSITION_SUMMARIES_FILE
    if not path.is_file():
        return SummaryRules()
    try:
        rules = SummaryRules.model_validate(read_config_file(path))
    except ValidationError as error:
        raise TaxonomyConfigError(str(path), str(error)) from error
    topics = {
        topic.id: taxonomies.taxonomy(topic.id)
        for topic in taxonomies.topic_map().topics
        if topic.taxonomy_version is not None
    }
    known = {one.id for taxonomy in topics.values() for one in taxonomy.positions}
    for one in rules.left_out:
        if isinstance(one, LeftOutPosition):
            if one.position not in known:
                raise TaxonomyConfigError(str(path), f"{one.position} is a position of no taxonomy here")
        elif one.topic not in topics:
            raise TaxonomyConfigError(str(path), f"{one.topic} is a topic with no taxonomy here")
    return rules

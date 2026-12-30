"""What the landscape pages call a topic (`v1-e39-t39`): `LD: De-extinction`.

The event and the words are `config/argument_taxonomy.yaml`'s, which the tub's image carries for the Cut a
card form (:mod:`debate_core.application.cut_jobs.choices`), so the site calls a topic by the same words in
both places. The landscape's own `topics.yaml` has no name for the Policy topic.
"""

from __future__ import annotations

import logging
from collections.abc import Mapping
from pathlib import Path

from debate_core.application.cut_jobs.choices import event_name
from debate_core.application.query_expansion import InvalidArgumentTaxonomy, load_argument_taxonomy

__all__ = ["landscape_topic_names"]

logger = logging.getLogger(__name__)


def landscape_topic_names(taxonomy: Path) -> Mapping[str, str]:
    """Each topic's name by its id, its subject's first letter a capital.

    None while the file can't be read: every topic is then shown by its id, and the pages still work.
    """
    try:
        topics = load_argument_taxonomy(taxonomy).topics
    except InvalidArgumentTaxonomy as problem:
        logger.error("the landscape pages show topics by their ids: %s", problem)
        return {}
    subjects = {topic.id: (event_name(topic.format), topic.variables["topic"]) for topic in topics}
    return {topic: f"{event}: {words[:1].upper()}{words[1:]}" for topic, (event, words) in subjects.items()}

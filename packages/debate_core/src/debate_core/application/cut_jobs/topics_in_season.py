"""Which topics the Cut a card form offers on a day (`v1-e42-t36`).

`config/argument_taxonomy.yaml` says which topics there are, and `config/landscape/topics.yaml` when each is
debated. A topic is offered from :data:`OFFERED_AHEAD` before the first day of its earliest caselist range
until the last day of its last one, both days included: debaters start cutting when a topic is announced,
about a month ahead. Its tournament entries don't count. They say which topic a disclosure is on, and a few
start before the topic does.

**An event is never left without a topic.** Where none of an event's topics is offered on a day, the one that
ended last stays. Before the event's first topic is near, when none has ended, that first one is offered.

A topic with no dates is offered: nothing says that it is over. `tests/config` refuses one in the committed
files.

This decides what the form shows and nothing else. A cut is never refused, hidden or changed because its topic
has left the form, and the worker, `find` and `search` know every topic.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Final

from debate_core.domain.argument_taxonomy import TopicPreset
from debate_core.domain.caselist import Event
from debate_core.domain.landscape import TopicMap

__all__ = ["OFFERED_AHEAD", "topics_in_season", "topics_without_dates"]

OFFERED_AHEAD: Final = timedelta(days=30)
"""How long before its first day a topic is offered."""


@dataclass(frozen=True, slots=True)
class _Debated:
    """A topic's first and last day, over all its caselist ranges."""

    first: date
    last: date

    def is_offered_on(self, day: date) -> bool:
        return self.first - OFFERED_AHEAD <= day <= self.last


def topics_in_season(topics: Iterable[TopicPreset], dates: TopicMap, day: date) -> tuple[TopicPreset, ...]:
    """Those of `topics` the form offers on `day`: events in the order given, and an event's newest first."""
    debated = {
        topic.id: _Debated(
            min(one.effective_from for one in topic.caselists),
            max(one.effective_to for one in topic.caselists),
        )
        for topic in dates.topics
    }
    by_event: dict[Event, list[TopicPreset]] = {}
    for topic in topics:
        by_event.setdefault(topic.format, []).append(topic)
    return tuple(topic for own in by_event.values() for topic in _of_one_event(own, debated, day))


def _of_one_event(
    topics: Sequence[TopicPreset], debated: Mapping[str, _Debated], day: date
) -> Sequence[TopicPreset]:
    undated = [topic for topic in topics if topic.id not in debated]
    dated = sorted(
        (topic for topic in topics if topic.id in debated),
        key=lambda topic: debated[topic.id].first,
        reverse=True,
    )
    offered = undated + [topic for topic in dated if debated[topic.id].is_offered_on(day)]
    if offered:
        return offered
    ended = [topic for topic in dated if debated[topic.id].last < day]
    return [max(ended, key=lambda topic: debated[topic.id].last)] if ended else dated[-1:]


def topics_without_dates(topics: Iterable[TopicPreset], dates: TopicMap) -> tuple[str, ...]:
    """The ids of those of `topics` that `dates` doesn't know, which are offered every day."""
    dated = {topic.id for topic in dates.topics}
    return tuple(topic.id for topic in topics if topic.id not in dated)

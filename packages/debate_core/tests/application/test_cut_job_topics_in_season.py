"""Which topics the Cut a card form offers on a day (`v1-e42-t36`), over a made-up season."""

from __future__ import annotations

from datetime import date, timedelta

import pytest

from debate_core.application.cut_jobs.topics_in_season import topics_in_season
from debate_core.domain.argument_taxonomy import ReviewStatus, TopicPreset
from debate_core.domain.caselist import Event
from debate_core.domain.landscape import TopicMap


def preset(topic_id: str, event: Event = Event.LD) -> TopicPreset:
    return TopicPreset(
        id=topic_id, format=event, review=ReviewStatus.COACH_REVIEWED, variables={"topic": topic_id}
    )


def ranges(*days: tuple[str, str]) -> list[dict[str, str]]:
    return [{"caselist": "hsld99", "from": first, "to": last} for first, last in days]


DATES = TopicMap.model_validate(
    {
        "topics": [
            {
                "id": "policy",
                "event": "POLICY",
                "caselists": [{"caselist": "hspolicy99", "from": "2098-07-01", "to": "2099-06-30"}],
            },
            {"id": "autumn", "event": "LD", "caselists": ranges(("2098-09-01", "2098-10-31"))},
            {
                "id": "winter",
                "event": "LD",
                "caselists": ranges(("2098-11-20", "2098-12-10"), ("2098-12-15", "2098-12-31")),
                "tournaments": [
                    {
                        "caselist": "hsld99",
                        "name": "The Harbor City Classic",
                        "spellings": ["harborcity"],
                        "from": "2098-11-03",
                        "to": "2098-11-03",
                    }
                ],
            },
            {"id": "spring", "event": "LD", "caselists": ranges(("2099-03-01", "2099-04-30"))},
        ]
    }
)
TOPICS = (preset("autumn"), preset("policy", Event.POLICY), preset("winter"), preset("spring"))
"""In the taxonomy's order, which is neither the events' nor the dates'."""


def offered(day: str, topics: tuple[TopicPreset, ...] = TOPICS) -> list[str]:
    return [topic.id for topic in topics_in_season(topics, DATES, date.fromisoformat(day))]


@pytest.mark.parametrize(
    ("day", "ld"),
    [
        pytest.param("2098-07-01", ["autumn"], id="before-the-events-first-topic-is-near"),
        pytest.param("2098-10-20", ["autumn"], id="31-days-before-a-range"),
        pytest.param("2098-10-21", ["winter", "autumn"], id="30-days-before-a-range-newer-first"),
        pytest.param("2098-10-31", ["winter", "autumn"], id="last-day-of-a-range"),
        pytest.param("2098-11-01", ["winter"], id="day-after-a-range"),
        pytest.param("2098-11-19", ["winter"], id="day-before-a-range"),
        pytest.param("2098-11-20", ["winter"], id="first-day-of-a-range"),
        pytest.param("2098-12-12", ["winter"], id="between-two-ranges-of-one-topic"),
        pytest.param("2098-12-31", ["winter"], id="last-day-of-the-last-range"),
        pytest.param("2099-01-29", ["winter"], id="gap-the-last-to-end-stays"),
        pytest.param("2099-01-30", ["spring"], id="gap-over-once-the-next-is-30-days-off"),
        pytest.param("2099-08-01", ["spring"], id="after-the-events-last-topic"),
    ],
)
def test_the_cut_form_offers_an_events_topics_in_season_and_never_none(day: str, ld: list[str]) -> None:
    assert offered(day) == [*ld, "policy"]


def test_a_topic_not_in_the_cut_forms_config_yet_does_not_take_the_ended_ones_place() -> None:
    assert offered("2099-03-15", TOPICS[:3]) == ["winter", "policy"]


def test_a_topic_with_no_dates_is_on_the_cut_form_every_day() -> None:
    undated = (*TOPICS, preset("undated"))
    day = date(2098, 7, 1)
    while day < date(2099, 9, 1):
        assert "undated" in offered(day.isoformat(), undated), day
        day += timedelta(days=30)

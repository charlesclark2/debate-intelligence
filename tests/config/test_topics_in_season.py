"""The Cut a card form's topics over the committed config (`v1-e42-t36`)."""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

from debate_core.application.cut_jobs.topics_in_season import topics_in_season
from debate_core.application.query_expansion import load_argument_taxonomy
from debate_core.application.tub.landscape_topic_names import landscape_topic_names
from debate_core.integrations.landscape.yaml_taxonomy_repository import load_topic_map

CONFIG = Path(__file__).resolve().parents[2] / "config"
TOPICS = load_argument_taxonomy(CONFIG / "argument_taxonomy.yaml").topics
DATES = load_topic_map(CONFIG / "landscape" / "topics.yaml")


def test_every_topic_of_the_argument_taxonomy_has_its_dates_in_topics_yaml() -> None:
    """Without them the form offers the topic for ever. The March and April topic goes in both files."""
    dated = {topic.id: topic.event for topic in DATES.topics}

    assert {topic.id: topic.format for topic in TOPICS}.items() <= dated.items()


def test_every_topic_that_can_have_a_landscape_report_has_a_name_for_the_landscape_pages() -> None:
    """`v1-e39-t39`. A topic with a `taxonomy_version` can have a report; without a preset it shows its id."""
    names = landscape_topic_names(CONFIG / "argument_taxonomy.yaml")

    assert {topic.id for topic in DATES.topics if topic.taxonomy_version is not None} <= names.keys()
    assert names["policy-2026-27-nhi"] == "Policy: National health insurance"
    assert names["ld-2026-nov-dec-de-extinction"] == "LD: De-extinction"


def test_every_event_with_a_topic_has_one_on_the_cut_form_every_day() -> None:
    """From a year before the first topic to a year after the last."""
    events = {topic.format for topic in TOPICS}
    ranges = {topic.id: topic.caselists for topic in DATES.topics}
    day = min(one.effective_from for topic in TOPICS for one in ranges[topic.id]) - timedelta(days=365)
    end = max(one.effective_to for topic in TOPICS for one in ranges[topic.id]) + timedelta(days=365)
    while day <= end:
        offered = topics_in_season(TOPICS, DATES, day)
        assert {topic.format for topic in offered} == events, day
        day += timedelta(days=1)


def test_the_cut_form_on_days_of_the_2026_27_season() -> None:
    """Written by hand from the dates in topics.yaml. Tournament entries, from 2026-11-03, move nothing."""
    nhi, de_extinction, military_ai = (
        "policy-2026-27-nhi",
        "ld-2026-nov-dec-de-extinction",
        "ld-2027-jan-feb-military-ai",
    )
    expected = {
        date(2026, 11, 28): [nhi, de_extinction],
        date(2026, 11, 29): [nhi, military_ai, de_extinction],
        date(2026, 12, 21): [nhi, military_ai, de_extinction],
        date(2026, 12, 22): [nhi, military_ai],
        date(2026, 12, 29): [nhi, military_ai],
    }

    assert {day: [topic.id for topic in topics_in_season(TOPICS, DATES, day)] for day in expected} == expected

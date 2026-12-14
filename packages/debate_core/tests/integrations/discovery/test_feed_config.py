"""The coach's feed lists: the committed starter set loads, and a mistake fails naming the file."""

from __future__ import annotations

from pathlib import Path
from typing import Final

import pytest

from debate_core.application.settings import SearchProviderName
from debate_core.integrations.discovery.feed_config import (
    FeedConfig,
    FeedConfigError,
    FeedReview,
    FeedSource,
    feeds_of,
    load_feed_config,
    load_feed_directory,
    topic_providers,
)

REPOSITORY: Final = Path(__file__).resolve().parents[5]
CONFIG_FEEDS: Final = REPOSITORY / "config" / "feeds"


def write(directory: Path, name: str, text: str) -> Path:
    path = directory / name
    path.write_text(text, encoding="utf-8")
    return path


VALID: Final = """\
topic: politics
description: A test topic.
feeds:
  - url: https://news.example.org/rss/politics.xml
    publisher: Example Courier
    review: awaiting_coach_review
"""


def test_every_committed_feed_list_loads() -> None:
    topics = load_feed_directory(CONFIG_FEEDS)
    assert {topic.topic for topic in topics} >= {"politics", "health-insurance"}


COACH_REVIEWED_FEEDS: Final = {
    ("politics", "https://feeds.npr.org/1014/rss.xml", "NPR"),
    ("politics", "https://www.pbs.org/newshour/feeds/rss/politics", "PBS NewsHour"),
    ("politics", "https://rss.politico.com/politics-news.xml", "Politico"),
    ("politics", "https://thehill.com/homenews/feed/", "The Hill"),
    ("health-insurance", "https://kffhealthnews.org/feed/", "KFF Health News"),
    ("health-insurance", "https://feeds.npr.org/1128/rss.xml", "NPR"),
    ("health-insurance", "https://www.statnews.com/feed/", "STAT"),
    ("health-insurance", "https://www.healthcaredive.com/feeds/news/", "Healthcare Dive"),
    ("health-insurance", "https://www.kff.org/feed/", "KFF"),
    ("health-insurance", "https://thehill.com/policy/healthcare/feed/", "The Hill"),
}
"""The feeds the coach reviewed or chose on 2026-11-04 (v1-e07-t14's PM context).

Seven of the eight starter feeds, kept: Roll Call was the eighth, and the PM dropped it on
2026-11-05 because its dates carry no time zone. Then the three health-policy outlets the coach
asked for whose feeds passed the operator's feed check of 2026-11-05.
"""


GOOGLE_NEWS_TOPICS: Final = frozenset({"military-ai"})
"""The topics that turn Google News on: military AI alone, the PM's scope amendment of 2026-12-12
(v1-e07-t09), for the Blake Tournament. Only the dev profile enables the provider."""


AWAITING_COACH_REVIEW_FEEDS: Final = {
    ("military-ai", "https://www.defenseone.com/rss/all/", "Defense One"),
    ("military-ai", "https://breakingdefense.com/feed/", "Breaking Defense"),
    ("military-ai", "https://defensescoop.com/feed/", "DefenseScoop"),
    ("military-ai", "https://warontherocks.com/feed/", "War on the Rocks"),
    ("military-ai", "https://www.justsecurity.org/feed/", "Just Security"),
    ("military-ai", "https://www.wired.com/feed/rss", "Wired"),
    ("military-ai", "https://www.technologyreview.com/feed/", "MIT Technology Review"),
    ("military-ai", "https://thedefensepost.com/feed/", "The Defense Post"),
    ("military-ai", "https://www.theguardian.com/technology/artificialintelligenceai/rss", "The Guardian"),
    ("military-ai", "https://www.theguardian.com/world/drones/rss", "The Guardian"),
    ("military-ai", "https://rss.politico.com/defense.xml", "Politico"),
    ("military-ai", "https://cset.georgetown.edu/feed/", "CSET"),
    ("military-ai", "https://arstechnica.com/ai/feed/", "Ars Technica"),
    ("military-ai", "https://www.theverge.com/rss/ai-artificial-intelligence/index.xml", "The Verge"),
    ("military-ai", "https://www.scmp.com/rss/318199/feed", "South China Morning Post"),
    ("military-ai", "https://rss.nytimes.com/services/xml/rss/nyt/World.xml", "The New York Times"),
    ("military-ai", "https://rss.nytimes.com/services/xml/rss/nyt/Technology.xml", "The New York Times"),
    ("military-ai", "https://www.defensenews.com/unmanned/feed/", "Defense News"),
    ("military-ai", "https://www.defensenews.com/feed/", "Defense News"),
    ("military-ai", "https://www.foreignaffairs.com/rss.xml", "Foreign Affairs"),
    ("military-ai", "https://www.atlanticcouncil.org/feed/", "Atlantic Council"),
    ("military-ai", "https://theintercept.com/feed/", "The Intercept"),
    ("military-ai", "https://www.military.com/feed/", "Military.com"),
    ("military-ai", "https://feeds.businessinsider.com/custom/all", "Business Insider"),
    ("military-ai", "https://lieber.westpoint.edu/feed/", "Lieber Institute, Articles of War"),
    (
        "military-ai",
        "https://theconversation.com/topics/artificial-intelligence-ai-90/articles.atom",
        "The Conversation",
    ),
    ("military-ai", "https://responsiblestatecraft.org/feeds/feed.rss", "Responsible Statecraft"),
}
"""The defense and tech outlets proposed for the military AI topic (v1-e07-t09, the PM's scope amendment
of 2026-12-12): each feed found on the outlet's own home page and passed by the operator's feed check of
2026-12-12, configured as proposed until the coach's review keeps or strikes it. The twenty after MIT
Technology Review were added under the PM's scope amendment of 2026-12-12 to v1-e07-t28, from the PM's
survey of that day, each passed by the feed check of the same day."""


def test_every_committed_feed_is_coach_reviewed_or_proposed_and_google_news_is_on_only_for_military_ai() -> (
    None
):
    """Every committed feed is one the coach kept or one proposed for review, and says which: nothing
    claims a review the coach has not given."""
    committed: set[tuple[str, str, str, FeedReview]] = set()
    for topic in load_feed_directory(CONFIG_FEEDS):
        assert topic.feeds or topic.government_providers, (
            f"{topic.topic} lists no feeds and no government source"
        )
        assert topic.google_news.enabled is (topic.topic in GOOGLE_NEWS_TOPICS), topic.topic
        committed |= {(topic.topic, feed.url, feed.publisher, feed.review) for feed in topic.feeds}
    assert committed == {(*feed, FeedReview.COACH_REVIEWED) for feed in COACH_REVIEWED_FEEDS} | {
        (*feed, FeedReview.AWAITING_COACH_REVIEW) for feed in AWAITING_COACH_REVIEW_FEEDS
    }


def test_the_military_ai_topic_asks_govinfo_and_crs_and_reads_the_proposed_feeds() -> None:
    """v1-e08-t30, the PM's agreement of 2026-12-07: GovInfo, no Federal Register; v1-e07-t12, the PM's
    ruling of 2026-12-11: CRS too; v1-e07-t09, the PM's scope amendment of 2026-12-12: the proposed
    defense and tech feeds, all awaiting the coach's review."""
    [military_ai] = [topic for topic in load_feed_directory(CONFIG_FEEDS) if topic.topic == "military-ai"]
    assert {(military_ai.topic, feed.url, feed.publisher) for feed in military_ai.feeds} == (
        AWAITING_COACH_REVIEW_FEEDS
    )
    assert (military_ai.search_topics, military_ai.government_providers) == (
        ("ld-2027-jan-feb-military-ai",),
        (SearchProviderName.GOVINFO, SearchProviderName.CRS),
    )
    assert topic_providers(load_feed_directory(CONFIG_FEEDS))["ld-2027-jan-feb-military-ai"] == frozenset(
        {"govinfo", "crs"}
    )


def test_only_the_wordpress_feeds_name_a_paging_parameter() -> None:
    """v1-e07-t28: the five first military AI outlets whose sites run WordPress, and the seven added feeds
    the PM's survey found paging by `?paged`, page their feeds by `paged`; no other feed is paged."""
    paged = [
        (topic.topic, feed.url, feed.paging_parameter)
        for topic in load_feed_directory(CONFIG_FEEDS)
        for feed in topic.feeds
        if feed.paging_parameter is not None
    ]
    assert sorted(paged) == [
        ("military-ai", "https://arstechnica.com/ai/feed/", "paged"),
        ("military-ai", "https://breakingdefense.com/feed/", "paged"),
        ("military-ai", "https://cset.georgetown.edu/feed/", "paged"),
        ("military-ai", "https://defensescoop.com/feed/", "paged"),
        ("military-ai", "https://thedefensepost.com/feed/", "paged"),
        ("military-ai", "https://theintercept.com/feed/", "paged"),
        ("military-ai", "https://warontherocks.com/feed/", "paged"),
        ("military-ai", "https://www.atlanticcouncil.org/feed/", "paged"),
        ("military-ai", "https://www.defensenews.com/feed/", "paged"),
        ("military-ai", "https://www.defensenews.com/unmanned/feed/", "paged"),
        ("military-ai", "https://www.justsecurity.org/feed/", "paged"),
        ("military-ai", "https://www.technologyreview.com/feed/", "paged"),
    ]


def test_a_valid_file_loads(tmp_path: Path) -> None:
    config = load_feed_config(write(tmp_path, "politics.yaml", VALID))
    assert config.feeds == (
        FeedSource(
            url="https://news.example.org/rss/politics.xml",
            publisher="Example Courier",
            review=FeedReview.AWAITING_COACH_REVIEW,
        ),
    )
    assert config.google_news.enabled is False
    assert (config.google_news.language, config.google_news.country, config.google_news.edition) == (
        "en-US",
        "US",
        "US:en",
    )


@pytest.mark.parametrize(
    ("text", "complaint"),
    [
        pytest.param(VALID + "goggle_news:\n  enabled: true\n", "goggle_news", id="unknown-key"),
        pytest.param(VALID.replace("https://news", "ftp://news"), "absolute http", id="not-http"),
        pytest.param(
            VALID.replace("https://news.example.org/rss/politics.xml", "/rss/politics.xml"),
            "absolute http",
            id="relative",
        ),
        pytest.param(VALID.replace("awaiting_coach_review", "verified"), "review", id="unknown-review"),
        pytest.param(
            VALID.replace("topic: politics", "topic: health-insurance"), "does not match", id="topic-not-file"
        ),
        pytest.param(
            VALID
            + "  - url: https://news.example.org/rss/politics.xml\n"
            + "    publisher: Again\n    review: coach_reviewed\n",
            "listed twice",
            id="duplicate",
        ),
        pytest.param("topic: [unclosed\n", "cannot be read", id="not-yaml"),
    ],
)
def test_a_mistake_fails_the_load_naming_the_file(tmp_path: Path, text: str, complaint: str) -> None:
    path = write(tmp_path, "politics.yaml", text)
    with pytest.raises(FeedConfigError, match=complaint) as raised:
        load_feed_config(path)
    assert str(path) in str(raised.value)


def test_a_missing_directory_is_an_error(tmp_path: Path) -> None:
    with pytest.raises(FeedConfigError, match="no such feed directory"):
        load_feed_directory(tmp_path / "absent")


def test_a_feed_on_two_topics_is_read_once() -> None:
    shared = FeedSource(url="https://a.example.org/feed", publisher="A", review=FeedReview.COACH_REVIEWED)
    other = FeedSource(url="https://b.example.org/feed", publisher="B", review=FeedReview.COACH_REVIEWED)
    first = FeedConfig(topic="one", description="One.", feeds=(shared,))
    second = FeedConfig(topic="two", description="Two.", feeds=(other, shared))
    assert feeds_of((first, second)) == (shared, other)

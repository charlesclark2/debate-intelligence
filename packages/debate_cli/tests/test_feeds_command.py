"""`debate-research feeds seed`, through Typer's runner and the real composition root (v1-e07-t28).

The container builds the seed from settings and the committed `config/feeds/` files; only the transport
is replaced, under `discovery_transport`, by :class:`Publishers`, which answers the committed military AI
feed URLs with hand-written bodies (invented headlines and `.example` article links, nothing from a real
feed) and records every request. Nothing here reaches the network. Expected values are written by hand
from those bodies (working agreement 6).
"""

from __future__ import annotations

import json
import os
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from email.utils import format_datetime
from pathlib import Path
from typing import Any, Final

import httpx
import pytest
from typer.testing import CliRunner, Result

from debate_cli.app import create_app
from debate_cli.container import ServiceContainer
from debate_cli.exit_codes import ExitCode

runner = CliRunner()

NOW: Final = datetime(2026, 12, 12, 15, tzinfo=UTC)
WORDPRESS_FEEDS: Final = {
    "Breaking Defense": "https://breakingdefense.com/feed/",
    "DefenseScoop": "https://defensescoop.com/feed/",
    "War on the Rocks": "https://warontherocks.com/feed/",
    "Just Security": "https://www.justsecurity.org/feed/",
    "MIT Technology Review": "https://www.technologyreview.com/feed/",
}
UNPAGED_FEEDS: Final = {
    "Defense One": "https://www.defenseone.com/rss/all/",
    "Wired": "https://www.wired.com/feed/rss",
}
HEADLINE: Final = "Invented headline for the seed command"


def rss(*days: int, slug: str) -> httpx.Response:
    """A feed page whose entries were published `days` before :data:`NOW`."""
    items = "".join(
        f"<item><title>{HEADLINE} {slug} {day}</title><link>https://articles.example/{slug.lower().replace(' ', '-')}/{day}</link>"
        f"<pubDate>{format_datetime(NOW - timedelta(days=day))}</pubDate></item>"
        for day in days
    )
    body = f'<?xml version="1.0"?><rss version="2.0"><channel><title>{slug}</title>{items}</channel></rss>'
    return httpx.Response(200, headers={"content-type": "application/rss+xml"}, content=body.encode())


def robots_url(feed: str) -> str:
    parts = httpx.URL(feed)
    return f"{parts.scheme}://{parts.host}/robots.txt"


@dataclass
class Publishers:
    """The military AI outlets' answers by URL; anything else is refused and recorded as unrecorded."""

    answers: dict[str, httpx.Response] = field(default_factory=dict[str, httpx.Response])
    requests: list[str] = field(default_factory=list[str])
    unrecorded: list[str] = field(default_factory=list[str])

    def handle(self, request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        self.requests.append(url)
        answer = self.answers.get(url)
        if answer is None:
            self.unrecorded.append(url)
            return httpx.Response(599)
        return answer


@pytest.fixture
def publishers(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Publishers]:
    for name in [name for name in os.environ if name.startswith("DEBATE_")]:
        monkeypatch.delenv(name)
    monkeypatch.setenv("DEBATE_ENV", "test")
    monkeypatch.setenv("DEBATE_STORAGE__DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("DEBATE_HTTP__PER_HOST_INTERVAL_SECONDS", "0")
    monkeypatch.setenv("COLUMNS", "250")
    served = Publishers()
    transport = httpx.MockTransport(served.handle)
    build = ServiceContainer.__init__

    def with_transport(self: ServiceContainer, **arguments: Any) -> None:
        build(self, **arguments)
        self.override("clock", lambda: NOW)
        self.override("discovery_transport", transport)

    monkeypatch.setattr(ServiceContainer, "__init__", with_transport)
    yield served
    assert served.unrecorded == [], "a request no answer was written for"


def invoke(*arguments: str) -> Result:
    return runner.invoke(create_app(), list(arguments))


def envelope(result: Result) -> dict[str, Any]:
    lines = result.stdout.splitlines()
    assert len(lines) == 1, f"JSON output must be exactly one line on stdout, got: {result.stdout!r}"
    document: dict[str, Any] = json.loads(lines[0])
    return document


def every_outlet_answers(publishers: Publishers) -> None:
    """Robots.txt published nowhere (404), two pages for each WordPress feed, then WordPress's 404."""
    for feed in (*WORDPRESS_FEEDS.values(), *UNPAGED_FEEDS.values()):
        publishers.answers[robots_url(feed)] = httpx.Response(404)
    for slug, feed in WORDPRESS_FEEDS.items():
        publishers.answers[feed] = rss(0, 1, 2, slug=slug)
        publishers.answers[f"{feed}?paged=2"] = rss(6, 13, slug=slug)
        publishers.answers[f"{feed}?paged=3"] = httpx.Response(404)
    publishers.answers[UNPAGED_FEEDS["Defense One"]] = rss(0, 3, slug="Defense One")
    publishers.answers[UNPAGED_FEEDS["Wired"]] = rss(0, 1, 2, 45, slug="Wired")


def test_feeds_seed_reports_counts_and_days_per_military_ai_feed(
    publishers: Publishers, tmp_path: Path
) -> None:
    every_outlet_answers(publishers)
    result = invoke("--json", "feeds", "seed", "--topic", "military-ai")
    assert result.exit_code == ExitCode.OK, result.output
    document = envelope(result)
    rows = {row["publisher"]: row for row in document["data"]["feeds"]}
    for publisher in WORDPRESS_FEEDS:
        assert rows[publisher] == {
            "publisher": publisher,
            "paged": True,
            "stop": "page_refused",
            "pages": 2,
            "entries_read": 5,
            "entries_kept": 5,
            "days_reached": 13,
            "reason": "HTTP 404: the provider refused the request",
        }
    assert rows["Defense One"] == {
        "publisher": "Defense One",
        "paged": False,
        "stop": "not_paged",
        "pages": 1,
        "entries_read": 2,
        "entries_kept": 2,
        "days_reached": 3,
        "reason": None,
    }
    assert (rows["Wired"]["stop"], rows["Wired"]["entries_read"], rows["Wired"]["entries_kept"]) == (
        "reached_thirty_days",
        4,
        3,
    )
    assert document["data"]["requests"] == 7 + 5 * 3 + 2
    assert HEADLINE not in result.stdout
    assert "articles.example" not in result.stdout
    history = tmp_path / "data" / "feed_history"
    assert len(list(history.glob("*.json"))) == 7


def test_feeds_seed_asks_nothing_but_the_feeds_their_older_pages_and_robots_txt(
    publishers: Publishers,
) -> None:
    every_outlet_answers(publishers)
    invoke("--json", "feeds", "seed", "--topic", "military-ai")
    allowed = {
        *(robots_url(feed) for feed in (*WORDPRESS_FEEDS.values(), *UNPAGED_FEEDS.values())),
        *UNPAGED_FEEDS.values(),
        *(f"{feed}{suffix}" for feed in WORDPRESS_FEEDS.values() for suffix in ("", "?paged=2", "?paged=3")),
    }
    assert set(publishers.requests) == allowed
    assert len(publishers.requests) == len(allowed)


def test_feeds_seed_prints_a_table_for_a_person(publishers: Publishers) -> None:
    every_outlet_answers(publishers)
    result = invoke("feeds", "seed", "--topic", "military-ai")
    assert result.exit_code == ExitCode.OK, result.output
    assert "Feed history seed" in result.stdout
    assert "page refused" in result.stdout
    assert HEADLINE not in result.stdout


def test_feeds_seed_refuses_a_topic_no_file_names_before_any_request(publishers: Publishers) -> None:
    result = invoke("--json", "feeds", "seed", "--topic", "milatary-ai")
    assert result.exit_code == ExitCode.USAGE_ERROR
    assert "no feed topic is named 'milatary-ai'" in result.output
    assert "military-ai" in result.output
    assert publishers.requests == []

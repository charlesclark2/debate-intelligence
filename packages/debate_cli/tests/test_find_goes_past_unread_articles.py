"""A find goes on past the articles it can't read, offline, through the real app and container (v1-e43-t13).

The search finds 40 made-up items, 20 for each of the reading's two queries, so the ranking has 20 results
past the 20 a search keeps. Every article is a made-up page. Which of them can be read is decided by
the order they are asked for in, which is rank order. No page supports the sentence, so a find goes on until
one of its limits ends it. The walk's own rules are `test_batch_cut_service_reading_limits.py`'s.
"""

from __future__ import annotations

import asyncio
import json
from collections.abc import Collection, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Final

import httpx
import pytest
from tests.fixtures.card.every_page_router import EveryPageRouter
from tests.fixtures.pdf_pages.journal_pages import ABSTRACT, article_page, in_paragraphs

from debate_cli.exit_codes import ExitCode
from debate_core.integrations.local import SqliteSearchRepository
from debate_core.testing.fakes.model_router import ScriptedModelRouter

from .test_find_command import READING, find_into, report_of
from .test_search_command import FEED_URL, RecordedProviders, Seams
from .test_search_command import cutting as cutting  # noqa: F401 - a fixture
from .test_search_command import seams as seams  # noqa: F401 - a fixture

TITLES: Final = ("Autonomous weapons and the threshold for war", "Military AI and the risk of escalation")
"""A title for each of the reading's queries: the feed's adapter gives an item to the queries it matches."""


def made_up_item(number: int, titles: Sequence[str] = TITLES) -> str:
    return (
        f"<item><title>{titles[number % 2]}, part {number}</title>"
        f"<link>https://made-up-{number}.example/article</link>"
        f"<pubDate>{14 - number // 4:02} Sep 2026 12:00:00 GMT</pubDate></item>"
    )


@dataclass
class MadeUpFeed(RecordedProviders):
    """OpenAlex finds nothing, and the feed has 40 items, 20 for each query."""

    works_body: str = "openalex_empty.body.json"
    items: int = 40
    titles: Sequence[str] = TITLES

    async def handle(self, request: httpx.Request) -> httpx.Response:
        if str(request.url) != FEED_URL or self.feed_status != 200:
            return await super().handle(request)
        items = "".join(made_up_item(number, self.titles) for number in range(self.items))
        feed = f'<rss version="2.0"><channel><title>The Example Courier</title>{items}</channel></rss>'
        return httpx.Response(200, headers={"content-type": "application/rss+xml"}, content=feed.encode())


class MadeUpArticles(httpx.AsyncBaseTransport):
    """An article at every address: the ones asked for in the places `refused` answer HTTP 403, and those in
    the places `short` are an abstract's length."""

    def __init__(self, *, refused: Collection[int], short: Collection[int] = ()) -> None:
        self._refused = refused
        self._short = short
        self.asked: list[str] = []
        self.unrecorded: list[str] = []

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        if request.url.path == "/robots.txt":
            return httpx.Response(404, request=request)
        self.asked.append(str(request.url))
        if len(self.asked) in self._refused:
            return httpx.Response(403, request=request)
        page = article_page(
            in_paragraphs(" ".join([ABSTRACT] * (1 if len(self.asked) in self._short else 6)))
        )
        return httpx.Response(200, headers={"content-type": "text/html"}, content=page, request=request)


@pytest.fixture
def finding(cutting: Seams) -> Seams:  # noqa: F811 - the imported fixture
    cutting.providers = MadeUpFeed()
    cutting.router = ScriptedModelRouter([READING])
    cutting.card_router = EveryPageRouter(tangential=range(1, 100))
    return cutting


def test_a_find_with_12_of_its_first_20_unreadable_goes_on_until_it_has_read_20(
    finding: Seams, tmp_path: Path
) -> None:
    """The 20th is read too, and is too short to count."""
    finding.articles = MadeUpArticles(refused=range(3, 15), short=[20])  # pyright: ignore[reportAttributeAccessIssue]
    out = tmp_path / "bundle.docx"

    result = find_into(out)

    assert result.exit_code == ExitCode.AUTO_CUT_SHORT, result.output
    report = report_of(out)
    assert [entry["rank"] for entry in report["entries"]] == list(range(1, 34))
    assert [entry["rank"] for entry in report["entries"] if entry["access_status"] == "ACCESSIBLE"] == [
        1,
        2,
        *range(15, 34),
    ]
    assert report["stop_reason"] == "READ_LIMIT_REACHED"
    assert report["articles"] == {
        "tried": 33,
        "read": 20,
        "could_not_be_read": 12,
        "held_too_little_text": 1,
        "most_read": 20,
        "most_tried": 40,
    }
    assert (
        "Articles: 33 tried, 20 read, 12 could not be read, 1 held too little text to count. "
        "Stopped: it read as many articles as one run may."
    ) in result.stdout.splitlines()


def test_a_find_that_can_read_nothing_tries_all_40_once_and_its_search_keeps_20(
    finding: Seams, tmp_path: Path
) -> None:
    """A 403 is recorded on each Article, so a second find asks for none of the 40 again."""
    finding.router = ScriptedModelRouter([READING, READING])
    finding.articles = articles = MadeUpArticles(refused=range(1, 100))  # pyright: ignore[reportAttributeAccessIssue]
    out = tmp_path / "bundle.docx"

    result = find_into(out, json_output=True)
    asked = list(articles.asked)
    find_into(out)

    assert len(asked) == 40
    assert articles.asked == asked
    details = json.loads(result.stdout)["error"]["details"]
    assert details["auto_cut"]["stop_reason"] == "ALL_REMAINING_INACCESSIBLE"
    assert details["auto_cut"]["articles"]["tried"] == 40
    assert [shown["rank"] for shown in details["search"]["results"]] == list(range(1, 21))
    stored = SqliteSearchRepository(finding.containers[-1].database)
    assert len(asyncio.run(stored.list_results(details["auto_cut"]["search_id"]))) == 20

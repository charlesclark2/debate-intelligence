"""A find goes on past the articles it can't read, offline, through the real app and container (v1-e43-t13).

The search answers with 40 made-up works, 20 for each of the reading's two queries, so the ranking has 20
results past the 20 a search keeps. Every article is a made-up page. Which of them can be read is decided by
the order they are asked for in, which is rank order. No page supports the sentence, so a find goes on until
one of its limits ends it. The walk's own rules are `test_batch_cut_service_reading_limits.py`'s.
"""

from __future__ import annotations

import json
from collections.abc import Collection
from pathlib import Path
from typing import Any, Final

import httpx
import pytest
from tests.fixtures.card.every_page_router import EveryPageRouter
from tests.fixtures.pdf_pages.journal_pages import ABSTRACT, article_page, in_paragraphs

from debate_cli.exit_codes import ExitCode
from debate_core.testing.fakes.model_router import ScriptedModelRouter

from .test_find_command import READING, find_into, report_of
from .test_search_command import Seams
from .test_search_command import cutting as cutting  # noqa: F401 - a fixture
from .test_search_command import seams as seams  # noqa: F401 - a fixture

TITLES: Final = ("Autonomous weapons and the threshold for war", "Military AI and the risk of escalation")
"""A title for each of the reading's queries: OpenAlex's adapter gives a work to the queries it matches."""


def made_up_work(number: int) -> dict[str, Any]:
    """The nth of the search's works; the more it is cited, the higher it ranks among its query's."""
    return {
        "id": f"https://openalex.org/W44200{number:05}",
        "doi": None,
        "display_name": f"{TITLES[number % 2]}, part {number}",
        "publication_date": "2026-09-14",
        "type": "article",
        "cited_by_count": 400 - 10 * number,
        "open_access": {"is_oa": False, "oa_status": "closed", "oa_url": None},
        "best_oa_location": None,
        "primary_location": {
            "is_oa": False,
            "landing_page_url": f"https://made-up-{number}.example/article",
            "source": {"id": "https://openalex.org/S4219000001", "display_name": "Meadow", "type": "journal"},
        },
        "authorships": [],
        "abstract_inverted_index": None,
    }


class MadeUpArticles(httpx.AsyncBaseTransport):
    """An article at every address: the ones asked for in the places `refused` answer HTTP 403."""

    def __init__(self, *, refused: Collection[int]) -> None:
        self._refused = refused
        self.asked: list[str] = []
        self.unrecorded: list[str] = []

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        if request.url.path == "/robots.txt":
            return httpx.Response(404, request=request)
        self.asked.append(str(request.url))
        if len(self.asked) in self._refused:
            return httpx.Response(403, request=request)
        page = article_page(in_paragraphs(" ".join([ABSTRACT] * 6)))
        return httpx.Response(200, headers={"content-type": "text/html"}, content=page, request=request)


@pytest.fixture
def finding(cutting: Seams, tmp_path: Path) -> Seams:  # noqa: F811 - the imported fixture
    works = tmp_path / "works.json"
    works.write_text(json.dumps({"meta": {}, "results": [made_up_work(number) for number in range(40)]}))
    cutting.providers.works_body = str(works)
    cutting.router = ScriptedModelRouter([READING])
    cutting.card_router = EveryPageRouter(tangential=range(1, 100))
    return cutting


def test_a_find_with_12_of_its_first_20_unreadable_goes_on_until_it_has_read_20(
    finding: Seams, tmp_path: Path
) -> None:
    finding.articles = MadeUpArticles(refused=range(3, 15))  # pyright: ignore[reportAttributeAccessIssue]
    out = tmp_path / "bundle.docx"

    result = find_into(out)

    assert result.exit_code == ExitCode.AUTO_CUT_SHORT, result.output
    entries = report_of(out)["entries"]
    read = [entry["rank"] for entry in entries if entry["access_status"] == "ACCESSIBLE"]
    assert len(read) == 20
    assert [entry["rank"] for entry in entries] == list(range(1, 33))

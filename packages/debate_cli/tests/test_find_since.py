"""`find --since DATE` leaves out older articles, and a find with no date is as it was (v1-e43-t16).

Offline, through the real app and container. OpenAlex's stand-in answers with made-up works whatever date it
was asked for, as a source that sends older articles anyway. Every page refuses the tool, so a find tries
every result once and no model is asked to cut. Which day a date can mean is `test_age_limit.py`'s.
"""

from __future__ import annotations

import json
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Final

import httpx
import pytest

from debate_cli.exit_codes import ExitCode
from debate_core.application.errors import ProviderUnavailable
from debate_core.testing.fakes.model_router import ScriptedModelRouter

from .test_find_command import QUERIES, READING, SENTENCE, find_into
from .test_find_goes_past_unread_articles import MadeUpArticles, MadeUpFeed
from .test_search_command import OPENALEX_HOST, Seams, joined
from .test_search_command import cutting as cutting  # noqa: F401 - a fixture
from .test_search_command import seams as seams  # noqa: F401 - a fixture

OLD: Final = "2019-05-01"
DATES: Final = (*[OLD] * 6, "2026-01-01", None, *[f"2026-09-{day:02}" for day in range(1, 13)])
"""Works 1 to 6 are old, the 7th is from "2026", the 8th has no date, and the 9th to the 20th are recent."""
BY_PLACE: Final = [1, 9, 2, *range(10, 21), 3, 4, 5, 7, 6, 8]
"""OpenAlex's own order counts when it was asked several queries in one call, and age counts beside it."""
BY_AGE: Final = [*range(20, 8, -1), 7, 1, 2, 3, 4, 5, 6, 8]


@dataclass
class MadeUpWorks(MadeUpFeed):
    """OpenAlex answers with one work for each of `dates`, in order, and the feed has nothing."""

    items: int = 0
    dates: Sequence[str | None] = field(default=DATES)

    async def handle(self, request: httpx.Request) -> httpx.Response:
        if request.url.host != OPENALEX_HOST:
            return await super().handle(request)
        self.requests.append(request)
        works = [
            {
                "id": f"https://openalex.org/W{number}",
                "display_name": f"{QUERIES[0]} and {QUERIES[1]}, part {number}",
                "publication_date": day,
                "type": "article",
                "primary_location": {"landing_page_url": f"https://made-up-{number}.example/article"},
            }
            for number, day in enumerate(self.dates, start=1)
        ]
        return httpx.Response(200, json={"meta": {"count": len(works)}, "results": works})

    def asked(self) -> list[dict[str, str]]:
        """What OpenAlex was asked, without the fields of a work it was told to send."""
        return [
            {name: value for name, value in request.url.params.items() if name != "select"}
            for request in self.requests
            if request.url.host == OPENALEX_HOST
        ]


@pytest.fixture
def finding(cutting: Seams) -> Seams:  # noqa: F811 - the imported fixture
    cutting.providers = MadeUpWorks()
    cutting.router = ScriptedModelRouter([READING])
    cutting.articles = MadeUpArticles(refused=range(1, 100))  # pyright: ignore[reportAttributeAccessIssue]
    return cutting


def details_of(stdout: str) -> dict[str, Any]:
    details: dict[str, Any] = json.loads(stdout)["error"]["details"]
    return details


def listed(details: dict[str, Any]) -> list[int]:
    """The numbers of the works a find lists, in its order."""
    return [int(result["title"].rsplit(" ", 1)[1]) for result in details["search"]["results"]]


@pytest.mark.parametrize(
    ("reading", "query", "order"),
    [
        (READING | {"need": "uniqueness"}, joined(*QUERIES), BY_PLACE),
        (READING | {"need": "answers"}, joined(*QUERIES), BY_PLACE),
        (ProviderUnavailable("bedrock", "unreachable"), SENTENCE, BY_AGE),
    ],
    ids=["uniqueness", "answers", "not read"],
)
def test_a_find_with_no_date_asks_and_lists_what_it_did_before_there_was_one(
    finding: Seams, tmp_path: Path, reading: Any, query: str, order: list[int]
) -> None:
    """Passes on the code before `--since` too, which is where the list was taken from."""
    finding.router = ScriptedModelRouter([reading])
    assert isinstance(finding.providers, MadeUpWorks)

    result = find_into(tmp_path / "bundle.docx", json_output=True)

    assert result.exit_code == ExitCode.AUTO_CUT_SHORT, result.output
    assert finding.providers.asked() == [{"search": query, "per_page": "20"}]
    assert listed(details_of(result.stdout)) == order

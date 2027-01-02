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
from .test_find_counts_its_articles import lines_of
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
    """What it asks and lists was pinned on the code before `--since`. Only the one line is new."""
    finding.router = ScriptedModelRouter([reading])
    assert isinstance(finding.providers, MadeUpWorks)

    result = find_into(tmp_path / "bundle.docx", json_output=True)

    assert result.exit_code == ExitCode.AUTO_CUT_SHORT, result.output
    assert finding.providers.asked() == [{"search": query, "per_page": "20"}]
    assert listed(details_of(result.stdout)) == order
    assert age_lines(result.stderr) == [
        "Age limit: none. If your sentence is about how things stand now, add --since and a date."
    ]
    (line,) = lines_of(tmp_path)
    assert line["left_out_for_age"] == 0


def age_lines(stderr: str) -> list[str]:
    starts = ("Age limit:", "Left out for age:", "Only ", "No article ", "No date:")
    return [line for line in stderr.splitlines() if line.startswith(starts)]


def test_a_find_with_a_date_asks_for_it_leaves_out_the_older_ones_sent_anyway_and_counts_them(
    finding: Seams, tmp_path: Path
) -> None:
    """The 7th is from "2026", which can mean a day after the date, and the 8th has none: both are kept."""
    assert isinstance(finding.providers, MadeUpWorks)

    result = find_into(tmp_path / "bundle.docx", "--since", "2026-03-01", json_output=True)

    assert result.exit_code == ExitCode.AUTO_CUT_SHORT, result.output
    assert finding.providers.asked() == [
        {"search": joined(*QUERIES), "per_page": "20", "filter": "from_publication_date:2026-03-01"}
    ]
    details = details_of(result.stdout)
    assert sorted(listed(details)) == list(range(7, 21))
    assert [shown["rank"] for shown in details["search"]["results"]] == list(range(1, 15))
    assert age_lines(result.stderr) == [
        "Age limit: 2026-03-01, the date you gave.",
        "Left out for age: 6 older articles. The sources were asked only for newer ones, so most old "
        "articles never came.",
        "No date: 1 article. It was kept. Check when it was written.",
    ]
    assert details["claim"]["age_limit"] == {
        "since": "2026-03-01",
        "left_out_for_age": 6,
        "dated": 13,
        "undated": 1,
    }
    (line,) = lines_of(tmp_path)
    assert (line["left_out_for_age"], line["articles"]["found"], line["articles"]["tried"]) == (6, 14, 14)
    assert "2026-03-01" not in json.dumps(line)


NONE_LATER: Final = "No article from 2026-10-21 or later was found. Try an earlier date."


@pytest.mark.parametrize(
    ("dates", "feed_status", "exit_code", "ended", "said"),
    [
        (
            ["2026-10-21", "2026-10-20", None, None],
            200,
            ExitCode.AUTO_CUT_SHORT,
            "ALL_REMAINING_INACCESSIBLE",
            [
                "Left out for age: 1 older article.",
                "Only 1 article is from 2026-10-21 or later. An earlier date would bring more.",
                "No date: 2 articles. They were kept. Check when they were written.",
            ],
        ),
        (
            ["2026-10-20", OLD],
            200,
            ExitCode.NO_RESULTS,
            "NOTHING_FOUND",
            ["Left out for age: 2 older articles.", NONE_LATER],
        ),
        (
            ["2026-10-20"],
            500,
            ExitCode.AUTO_CUT_SHORT,
            "CANDIDATES_EXHAUSTED",
            ["Left out for age: 1 older article.", NONE_LATER],
        ),
        ([], 200, ExitCode.NO_RESULTS, "NOTHING_FOUND", ["Left out for age: 0 older articles.", NONE_LATER]),
    ],
    ids=["one left", "none left", "none left and a source failed", "nothing came"],
)
def test_a_date_of_today_that_leaves_few_or_none_is_kept_and_the_find_says_so(
    finding: Seams,
    tmp_path: Path,
    dates: list[str | None],
    feed_status: int,
    exit_code: ExitCode,
    ended: str,
    said: list[str],
) -> None:
    """No model is asked to cut: every page refuses the tool, and with none left none is opened."""
    finding.providers = MadeUpWorks(dates=dates, feed_status=feed_status)

    result = find_into(tmp_path / "bundle.docx", "--since", "2026-10-21")

    assert result.exit_code == exit_code, result.output
    limit, left_out, *rest = age_lines(result.stderr)
    assert limit == "Age limit: 2026-10-21, the date you gave."
    assert [left_out.split(" The sources")[0], *rest] == said
    (line,) = lines_of(tmp_path)
    assert line["ended"] == ended
    assert line["prompts"] == {"search.claim": ["1.0.0"]}

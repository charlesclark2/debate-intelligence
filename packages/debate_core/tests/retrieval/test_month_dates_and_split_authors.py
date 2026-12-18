"""What the cite eval found the harvester missing on the golden pages (v1-e09-t20, ruling Q9).

* A year and month in the URL's path (`/2024/06/`) is a date at month precision: `published_months`, a
  heuristic, never given a day. A whole date in the path stays a day.
* A meta author tag that names several people joined by ";" names each of them.
* A JSON-LD string carrying an HTML entity (`&#8217;`) is read as the character it stands for; `raw`
  keeps the text as the page wrote it.
* :func:`combine_candidates` adds a second reader's candidates after the first's.

Every page and URL is invented.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from datetime import UTC, datetime
from typing import Final

import pytest

from debate_core.domain.enums import CitationFieldSource
from debate_core.retrieval.citation_harvest import (
    CitationCandidates,
    Harvested,
    combine_candidates,
    harvest_page,
    harvest_url,
)

HEURISTIC: Final = CitationFieldSource.HEURISTIC
URL: Final = "https://tidewater.example/briefs/harbor-dredging"


def page(head: str) -> bytes:
    return f"<html><head>{head}</head><body><p>Silt is rising.</p></body></html>".encode()


def json_ld(node: Mapping[str, object]) -> str:
    document = json.dumps({"@context": "https://schema.org", **node})
    return f'<script type="application/ld+json">{document}</script>'


def test_a_year_and_month_in_the_url_path_is_a_month_never_a_day() -> None:
    found = harvest_url("https://tidewater.example/2024/06/harbor-dredging-costs")
    assert found.published_months == (Harvested(datetime(2024, 6, 1, tzinfo=UTC), HEURISTIC, "2024/06"),)
    assert found.published_at == ()


def test_a_whole_date_in_the_url_path_stays_a_day_and_is_no_month() -> None:
    found = harvest_url("https://tidewater.example/2024/06/03/harbor-dredging-costs")
    assert [candidate.value for candidate in found.published_at] == [datetime(2024, 6, 3, tzinfo=UTC)]
    assert found.published_months == ()


@pytest.mark.parametrize(
    "path",
    [
        "/2024/13/harbor",  # no thirteenth month
        "/2024/00/harbor",
        "/2024/6/harbor",  # one digit: an ID as likely as a month
        "/202406/harbor",
        "/archive/2024/harbor",  # a year alone is not a month
        "/2024/06",  # the last segment: a page named 06, not a month folder
    ],
)
def test_a_path_that_names_no_month_folder_gives_no_month(path: str) -> None:
    assert harvest_url(f"https://tidewater.example{path}").published_months == ()


def test_a_page_reads_the_month_of_its_retrieved_url_and_its_canonical_link() -> None:
    found = harvest_page(
        page('<link rel="canonical" href="https://tidewater.example/2023/11/harbor">'),
        content_type="text/html",
        retrieved_url=URL,
    )
    assert [candidate.raw for candidate in found.published_months] == ["2023/11"]


def test_a_meta_author_tag_naming_several_people_names_each() -> None:
    found = harvest_page(
        page('<meta name="author" content="Liesl Marrow; Tomas Ebbe">'),
        content_type="text/html",
        retrieved_url=URL,
    )
    assert found.authors == (
        Harvested(("Liesl Marrow", "Tomas Ebbe"), CitationFieldSource.META_TAG, "Liesl Marrow, Tomas Ebbe"),
    )


def test_a_meta_author_tag_written_last_name_first_is_one_name() -> None:
    found = harvest_page(
        page('<meta name="author" content="Marrow, Liesl">'), content_type="text/html", retrieved_url=URL
    )
    assert [candidate.value for candidate in found.authors] == [("Marrow, Liesl",)]


def test_a_json_ld_entity_is_read_as_its_character_and_raw_keeps_it() -> None:
    node = {
        "@type": "NewsArticle",
        "headline": "No, the harbor isn&#8217;t deep enough",
        "author": {"@type": "Person", "name": "Liesl O&#8217;Marrow"},
        "publisher": {"@type": "Organization", "name": "Tide &amp; Shore"},
    }
    found = harvest_page(page(json_ld(node)), content_type="text/html", retrieved_url=URL)
    assert found.title[0] == Harvested(
        "No, the harbor isn’t deep enough",
        CitationFieldSource.JSON_LD,
        "No, the harbor isn&#8217;t deep enough",
    )
    assert found.authors[0].value == ("Liesl O’Marrow",)
    assert found.publication[0].value == "Tide & Shore"


def test_a_json_ld_string_with_no_entity_is_unchanged() -> None:
    node = {"@type": "NewsArticle", "headline": "Five & dime: 3 < 4"}
    found = harvest_page(page(json_ld(node)), content_type="text/html", retrieved_url=URL)
    assert found.title[0] == Harvested(
        "Five & dime: 3 < 4", CitationFieldSource.JSON_LD, "Five & dime: 3 < 4"
    )


def test_combined_candidates_keep_the_firsts_order_then_add_the_seconds_once() -> None:
    day = Harvested(datetime(2024, 6, 3, tzinfo=UTC), CitationFieldSource.JSON_LD, "2024-06-03")
    other_day = Harvested(datetime(2024, 6, 9, tzinfo=UTC), HEURISTIC, "htmldate: 2024-06-09")
    month = Harvested(datetime(2024, 6, 1, tzinfo=UTC), HEURISTIC, "2024/06")
    title = Harvested("Harbor Dredging Costs", HEURISTIC, "Harbor Dredging Costs")
    first = CitationCandidates(published_at=(day,), published_months=(month,), dois=("10.5555/a",))
    second = CitationCandidates(
        published_at=(other_day, day),
        published_months=(month,),
        title=(title,),
        dois=("10.5555/b", "10.5555/a"),
    )
    combined = combine_candidates(first, second)
    assert combined.published_at == (day, other_day)
    assert combined.published_months == (month,)
    assert combined.title == (title,)
    assert combined.dois == ("10.5555/a", "10.5555/b")

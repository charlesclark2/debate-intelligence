"""Which articles are older than a date, and what the rank stage does with them (v1-e43-t16)."""

from __future__ import annotations

import asyncio
from datetime import UTC, date, datetime

import pytest

from debate_core.application.age_limit import latest_day
from debate_core.application.federated_dedupe import merge_group
from debate_core.application.federated_ranking import FederatedRankStage
from debate_core.application.federated_search_types import SearchRequest, SearchState
from debate_core.domain import SearchFilters
from debate_core.domain.enums import DatePrecision
from debate_core.testing.fakes.clock_and_ids import FixedClock

from .test_federated_ranking import NOW, TEST_CONFIG, record

ULID = "01K7AAAAAAAAAAAAAAAAAAAAAA"


@pytest.mark.parametrize(
    ("published", "precision", "latest"),
    [
        (date(2026, 3, 2), None, date(2026, 3, 2)),
        (date(2026, 1, 1), None, date(2026, 12, 31)),
        (date(2026, 1, 1), DatePrecision.DAY, date(2026, 1, 1)),
        (date(2026, 1, 1), DatePrecision.MONTH, date(2026, 1, 31)),
        (date(2024, 2, 1), DatePrecision.MONTH, date(2024, 2, 29)),
        (date(2026, 1, 1), DatePrecision.YEAR, date(2026, 12, 31)),
    ],
)
def test_a_date_is_read_as_the_latest_day_it_can_mean(
    published: date, precision: DatePrecision | None, latest: date
) -> None:
    midnight = datetime(published.year, published.month, published.day, tzinfo=UTC)

    assert latest_day(midnight, precision) == latest


def test_only_a_request_that_asks_for_it_leaves_older_articles_out_and_they_take_no_place() -> None:
    """`search --since` and `daily` don't ask, so they list what a source sends, as they did."""
    since = datetime(2026, 6, 1, tzinfo=UTC)
    days = [datetime(2026, 5, 31, 23, 59, tzinfo=UTC), since, datetime(2026, 7, 1, tzinfo=UTC), None]
    articles = [
        merge_group(
            [
                record(
                    url=f"https://example.org/{number}", published_at=day, citation_count=900 * (number == 0)
                )
            ]
        )
        for number, day in enumerate(days)
    ]
    stage = FederatedRankStage(TEST_CONFIG, clock=FixedClock(NOW))

    def ranked(leave_out_older: bool) -> SearchState:
        request = SearchRequest(
            query="carbon tax",
            filters=SearchFilters(since=since, max_results=2),
            leave_out_older=leave_out_older,
        )
        state = SearchState.start(ULID, request).evolve(merged_candidates=tuple(articles))
        return asyncio.run(stage.run(state))

    def places(state: SearchState) -> list[tuple[int, str, float]]:
        every = (*state.ranked_candidates, *state.further_ranked)
        return [(entry.rank, entry.candidate.url[-1], entry.total_score) for entry in every]

    asked, as_it_was = ranked(True), ranked(False)

    assert [(rank, url) for rank, url, _ in places(as_it_was)] == [(1, "0"), (2, "2"), (3, "1"), (4, "3")]
    assert [(rank, url) for rank, url, _ in places(asked)] == [(1, "2"), (2, "1"), (3, "3")]
    assert len(asked.ranked_candidates) == 2
    scores = {url: score for _, url, score in places(as_it_was)}
    assert all(score == scores[url] for _, url, score in places(asked))
    assert (asked.left_out_for_age, as_it_was.left_out_for_age) == (1, 0)

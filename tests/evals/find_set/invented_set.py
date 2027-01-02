"""An invented find test set for the tests: made-up sentences and articles, each carrying a marked word, so a
test can say no output holds one (v1-e43-t01). Nothing here is the coach's."""

from __future__ import annotations

import json
from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Any, Final

from tests.evals.find_set.saved_search import AskedAgain, SavedReading, SavedSearch
from tests.evals.find_set.split import DOUBTFUL, event_of, topic_of

from debate_core.application.skipped_queries import SkipReason
from debate_core.domain.discovery import (
    CandidateResult,
    ProviderOutcome,
    ProviderQuery,
    ProviderResponse,
    ProviderStatus,
)
from debate_core.domain.search import SearchFilters

MARKS: Final = ("zqsentence", "zqtitle", "zqlink", "zqsnippet", "zqoutlet", "zqquery")
"""The words no command may print: one in every sentence, title, link, snippet, outlet and query."""
SEARCHED_AT: Final = datetime(2026, 12, 30, 12, tzinfo=UTC)


def sentences_file(count: int, **changed: Any) -> bytes:
    """A sentences file of `count`; `changed` replaces fields of sentence 4, a doubtful one."""
    rows = [
        {
            "number": number,
            "event": event_of(number),
            "topic_id": topic_of(number),
            "doubtful": number in DOUBTFUL,
            "sentence": f"Zqsentence number {number} says that kettles whistle louder in winter",
        }
        for number in range(1, count + 1)
    ]
    rows[3] |= changed
    return json.dumps({"sentences": rows}).encode()


def article(provider: str, number: int, place: int) -> CandidateResult:
    """From the 26th on, an article says the sentence's own words that no query has, and is years old, so the
    sentence match puts it first and today's ranking leaves it out."""
    late = place > 25
    return CandidateResult(
        provider=provider,
        title=f"Zqtitle {provider} {number} {place} on kettles",
        url=f"https://zqlink.example/{provider}/{number}/{place}",
        publication="Zqoutlet Review",
        snippet="Zqsnippet kettles in the winter" + (" number says that whistle louder" if late else ""),
        published_at=datetime(2001 if late else 2026, 1, 1 + place, tzinfo=UTC),
    )


def answered(provider: str, query: str, results: Sequence[CandidateResult]) -> ProviderStatus:
    return ProviderStatus(
        provider=provider,
        query=ProviderQuery(query=query),
        outcome=ProviderOutcome.OK,
        elapsed_ms=1,
        response=ProviderResponse(provider=provider, results=tuple(results), elapsed_ms=1),
    )


def saved_search(number: int, *, results: int = 30, still_missing: bool = False) -> SavedSearch:
    """Sentence `number`'s search: OpenAlex answered, Crossref failed and answered when asked again, unless it
    is `still_missing`."""
    query = f"zqquery kettles winter {number}"
    failed = ProviderStatus(
        provider="crossref",
        query=ProviderQuery(query=query),
        outcome=ProviderOutcome.RATE_LIMITED,
        elapsed_ms=1,
        error=f"crossref refused {query}",
    )
    answer = answered("crossref", query, [article("crossref", number, place) for place in range(5)])
    return SavedSearch(
        number=number,
        event=event_of(number),
        topic_id=topic_of(number),
        sentence=f"Zqsentence number {number} says that kettles whistle louder in winter",
        reading=SavedReading(
            queries=(query,), argument=None, need=None, prompt="search.claim@1", model_id="m"
        ),
        created_at=SEARCHED_AT,
        filters=SearchFilters(),
        statuses=(
            answered("openalex", query, [article("openalex", number, place) for place in range(results)]),
            failed,
        ),
        asked_together=(),
        asked_again=(
            AskedAgain(
                place=1,
                tries=(SkipReason.RATE_LIMITED if still_missing else None,),
                status=failed if still_missing else answer,
                at=SEARCHED_AT,
            ),
        ),
        commit="0" * 40,
        ranking_sha256="0" * 64,
    )

"""Which of a search's queries each provider skipped, and why (v1-e08-t32, the PM's ruling Q3).

Every status here is written by hand in the shape the wrapper and the adapters record it: a 429 from the
provider is `rate_limited` with its `HTTP 429` reason; a query the wrapper held back is `rate_limited`
with :data:`RATE_LIMIT_HOLD_REASON`; a query a pace answered too late is an `ok` answer, partial, whose
error says :data:`NOT_ASKED_REASON`.
"""

from __future__ import annotations

import pytest

from debate_core.application.errors import (
    ProviderCircuitOpen,
    ProviderRateLimited,
    ProviderTimedOut,
    ProviderUnavailable,
)
from debate_core.application.skipped_queries import (
    NOT_ASKED_REASON,
    RATE_LIMIT_HOLD_REASON,
    SkippedProvider,
    SkipReason,
    calls_by_kind,
    second_try_note,
    skipped_queries,
)
from debate_core.domain.discovery import ProviderOutcome, ProviderQuery, ProviderResponse, ProviderStatus

QUERIES = tuple(ProviderQuery(query=f"query {number}") for number in range(4))


def failed(provider: str, number: int, outcome: ProviderOutcome, error: Exception) -> ProviderStatus:
    return ProviderStatus(
        provider=provider, query=QUERIES[number], outcome=outcome, elapsed_ms=1.0, error=str(error)
    )


def answered(provider: str, number: int, *, error: str | None = None) -> ProviderStatus:
    response = ProviderResponse(provider=provider, elapsed_ms=1.0, partial=error is not None, error=error)
    return ProviderStatus(
        provider=provider,
        query=QUERIES[number],
        outcome=ProviderOutcome.OK,
        elapsed_ms=1.0,
        response=response,
    )


def answered_429(provider: str, number: int) -> ProviderStatus:
    error = ProviderRateLimited(provider, "HTTP 429", retry_after_seconds=2.0)
    return failed(provider, number, ProviderOutcome.RATE_LIMITED, error)


def held(provider: str, number: int) -> ProviderStatus:
    error = ProviderRateLimited(provider, RATE_LIMIT_HOLD_REASON, retry_after_seconds=1.5)
    return failed(provider, number, ProviderOutcome.RATE_LIMITED, error)


def test_a_provider_that_answered_one_429_and_held_the_rest_is_counted_by_each_reason() -> None:
    statuses = [answered_429("crossref", 0), *(held("crossref", number) for number in (1, 2, 3))]

    assert skipped_queries(statuses) == (
        SkippedProvider(
            provider="crossref", queries=4, skipped=((SkipReason.RATE_LIMITED, 1), (SkipReason.HELD, 3))
        ),
    )


def test_every_way_a_query_goes_unanswered_has_its_reason_in_a_fixed_order() -> None:
    """Written in the reverse of the fixed order, so an order taken from the statuses would fail."""
    statuses = [
        answered("openalex", 0, error=f"openalex: {NOT_ASKED_REASON}: the pace is one a second"),
        failed("openalex", 1, ProviderOutcome.ERROR, ProviderUnavailable("openalex", "HTTP 503")),
        failed(
            "openalex",
            2,
            ProviderOutcome.BREAKER_OPEN,
            ProviderCircuitOpen("openalex", retry_at=None),
        ),
        failed("openalex", 3, ProviderOutcome.TIMEOUT, ProviderTimedOut("openalex", 10.0)),
        held("openalex", 0),
        answered_429("openalex", 1),
    ]

    (skipped,) = skipped_queries(statuses)

    assert skipped.skipped == (
        (SkipReason.RATE_LIMITED, 1),
        (SkipReason.HELD, 1),
        (SkipReason.TIMED_OUT, 1),
        (SkipReason.BREAKER_OPEN, 1),
        (SkipReason.FAILED, 1),
        (SkipReason.NOT_ASKED, 1),
    )
    assert skipped.queries == 6


@pytest.mark.parametrize(
    "status",
    [
        answered("rss", 0),
        answered("rss", 0, error="rss: 2 of 5 feeds failed"),
        ProviderStatus(
            provider="govinfo",
            query=QUERIES[0],
            outcome=ProviderOutcome.NOT_CONFIGURED,
            elapsed_ms=0.0,
            error="govinfo: no api.data.gov key",
        ),
    ],
    ids=["answered in full", "answered in part for another reason", "not configured"],
)
def test_a_provider_that_skipped_no_query_is_not_named(status: ProviderStatus) -> None:
    """An answer is not a skip, even a partial one whose shortfall is not a query left unsent, and a
    provider missing configuration is named with its cure in the footer, not here."""
    assert skipped_queries([status]) == ()


def test_providers_are_named_in_the_order_the_search_first_asked_each() -> None:
    statuses = [
        answered("openalex", 0),
        answered_429("semantic_scholar", 0),
        answered_429("crossref", 0),
        answered("openalex", 1),
        held("semantic_scholar", 1),
        answered("crossref", 1),
    ]

    assert skipped_queries(statuses) == (
        SkippedProvider(
            provider="semantic_scholar",
            queries=2,
            skipped=((SkipReason.RATE_LIMITED, 1), (SkipReason.HELD, 1)),
        ),
        SkippedProvider(provider="crossref", queries=2, skipped=((SkipReason.RATE_LIMITED, 1),)),
    )


def test_the_calls_by_kind_name_each_source_with_its_counts_and_no_query_or_error_text() -> None:
    """What the cut worker logs of a search (v1-e43-t12). A query answered on its second try is told from
    one answered on its first, by the note its answer carries."""
    refusal = ProviderRateLimited("crossref", "HTTP 429 (no other request open)", retry_after_seconds=2.0)
    second_try = ProviderStatus(
        provider="crossref",
        query=QUERIES[2],
        outcome=ProviderOutcome.OK,
        elapsed_ms=1.0,
        response=ProviderResponse(provider="crossref", elapsed_ms=1.0, notes=(second_try_note(refusal),)),
    )
    statuses = [
        answered("openalex", 0),
        answered("crossref", 0),
        answered("openalex", 1),
        second_try,
        answered_429("crossref", 3),
        answered(
            "crossref", 1, error=f"crossref: {NOT_ASKED_REASON}: the public pool allows 1 query a second"
        ),
        failed("govinfo", 0, ProviderOutcome.NOT_CONFIGURED, ProviderUnavailable("govinfo", "no key")),
    ]

    assert calls_by_kind(statuses) == (
        "openalex 2 answered; crossref 1 answered, 1 answered on a second try, 1 rate_limited, 1 not_asked; "
        "govinfo 1 not_configured"
    )
    assert calls_by_kind(()) == "none"

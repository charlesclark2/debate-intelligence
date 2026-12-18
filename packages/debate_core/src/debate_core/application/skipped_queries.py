"""Which of a search's queries each provider skipped, and why (v1-e08-t32, the PM's ruling Q3).

On the coach's first find, 2026-12-14, Crossref and Semantic Scholar each answered one query 429 and
held the rest back, and what that cost the search was only in the provider footer, printed under the
cut table a minute later. `search` and `find` now say it on the line after `Ranked`, from
:func:`skipped_queries`: for each provider that left a query unanswered, how many of its queries were
skipped for each :class:`SkipReason`.

A query is skipped when it was asked and got no answer, or an answer that says it was never sent:

* answered 429 by the provider (:attr:`SkipReason.RATE_LIMITED`);
* not sent because the wrapper was holding off as the provider asked
  (:attr:`SkipReason.HELD`, a `rate_limited` call whose reason is :data:`RATE_LIMIT_HOLD_REASON`);
* timed out, refused by an open breaker, or failed;
* not sent because its pace's turn would have come too late (:attr:`SkipReason.NOT_ASKED`, an `ok`
  answer, partial, whose error is :data:`NOT_ASKED_REASON`).

A provider missing only configuration is not skipped here: the footer names it with its cure. An answer
that is partial for another reason (some of a provider's feeds failed) is not a skipped query either.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from enum import StrEnum
from typing import Final

from debate_core.domain.discovery import ProviderOutcome, ProviderStatus

__all__ = [
    "NOT_ASKED_REASON",
    "RATE_LIMIT_HOLD_REASON",
    "SkipReason",
    "SkippedProvider",
    "skipped_queries",
]

RATE_LIMIT_HOLD_REASON: Final = "holding off as the provider asked"
"""What the wrapper's rate-limit hold answers a call it refuses, before any `Retry-After` seconds."""

NOT_ASKED_REASON: Final = "not asked"
"""What a paced adapter's answer to a query its pace never sent begins with, after the provider's name."""


class SkipReason(StrEnum):
    """Why a provider skipped one query, in the order a line names them."""

    RATE_LIMITED = "rate_limited"
    """The provider answered it 429."""

    HELD = "held"
    """Not sent: the wrapper was holding off, as a 429 had asked."""

    TIMED_OUT = "timed_out"
    """Asked, and not answered in time."""

    BREAKER_OPEN = "breaker_open"
    """Not sent: the provider's breaker was open after repeated failures."""

    FAILED = "failed"
    """Asked, and the provider failed."""

    NOT_ASKED = "not_asked"
    """Not sent: its turn at the provider's pace would have come too late."""


_ORDER: Final = tuple(SkipReason)

_BY_OUTCOME: Final = {
    ProviderOutcome.TIMEOUT: SkipReason.TIMED_OUT,
    ProviderOutcome.BREAKER_OPEN: SkipReason.BREAKER_OPEN,
    ProviderOutcome.ERROR: SkipReason.FAILED,
}


@dataclass(frozen=True, slots=True)
class SkippedProvider:
    """One provider that skipped at least one of its queries."""

    provider: str
    queries: int
    """Every query the search asked it."""

    skipped: tuple[tuple[SkipReason, int], ...]
    """How many queries it skipped for each reason, in :class:`SkipReason`'s order, none at zero."""


def skipped_queries(statuses: Iterable[ProviderStatus]) -> tuple[SkippedProvider, ...]:
    """Each provider that skipped a query, in the order the search first asked each."""
    asked: dict[str, int] = {}
    counts: dict[str, dict[SkipReason, int]] = {}
    for status in statuses:
        asked[status.provider] = asked.get(status.provider, 0) + 1
        reason = _skip_reason(status)
        if reason is not None:
            reasons = counts.setdefault(status.provider, {})
            reasons[reason] = reasons.get(reason, 0) + 1
    return tuple(
        SkippedProvider(
            provider=provider,
            queries=asked[provider],
            skipped=tuple((reason, reasons[reason]) for reason in _ORDER if reason in reasons),
        )
        for provider, reasons in counts.items()
    )


def _skip_reason(status: ProviderStatus) -> SkipReason | None:
    """Why `status`'s query was skipped, or None when it was answered or the provider is not configured."""
    if status.outcome is ProviderOutcome.OK:
        response = status.response
        if response is not None and response.partial and _reason(status, response.error) == NOT_ASKED_REASON:
            return SkipReason.NOT_ASKED
        return None
    if status.outcome is ProviderOutcome.RATE_LIMITED:
        held = _reason(status, status.error) == RATE_LIMIT_HOLD_REASON
        return SkipReason.HELD if held else SkipReason.RATE_LIMITED
    return _BY_OUTCOME.get(status.outcome)


def _reason(status: ProviderStatus, error: str | None) -> str | None:
    """The first clause of `error`, without the provider's name before it: `not asked` of
    `crossref: not asked: the public pool allows …`, `holding off as the provider asked` of
    `crossref: holding off as the provider asked (retry after 1.0s)`."""
    if error is None:
        return None
    text = error.removeprefix(f"{status.provider}: ")
    return text.split(":", 1)[0].split(" (", 1)[0]

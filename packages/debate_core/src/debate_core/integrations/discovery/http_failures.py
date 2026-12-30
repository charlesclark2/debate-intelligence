"""One mapping from an HTTP answer to the port's error types, for every discovery adapter.

Each adapter talks to a different API, but they all refuse in HTTP, and the circuit breaker and
the rate-limit hold in :mod:`~debate_core.integrations.discovery.resilience` only work if every
adapter says "rate limited" and "unavailable" the same way. An adapter calls
:func:`provider_error_for_status` with the status and headers of a response it is not going to
read, and raises what comes back:

| Status | Error |
|---|---|
| 1xx, 2xx, 3xx | none: the adapter reads the response (a 304 is how a conditional `GET` says "unchanged") |
| 429 | :class:`~debate_core.application.errors.ProviderRateLimited`, with the `Retry-After` it stated |
| 408, 5xx | :class:`~debate_core.application.errors.ProviderUnavailable` |
| any other 4xx | :class:`~debate_core.application.errors.ProviderUnavailable`, "refused the request" |

An adapter that sends no conditional request and follows no redirect, as the government ones do
(v1-e07-t07), has nothing to read in a `3xx` either: it raises :func:`redirect_failure`, which names
only the host the answer points to, never its path, query or user.

A `429` may carry `facts` in brackets after its status, for the two sources whose 429s are looked into
(v1-e43-t12). :func:`rate_limit_facts` writes them from counts and numbers alone.

Plain values in, so this module has no HTTP library of its own: `response.status_code` and
`response.headers` from httpx are what an adapter passes. The messages carry the status and
nothing from the request, because a request URL can carry a key or a contact email.

The limits an answer states in `x-rate-limit-limit`, `x-rate-limit-interval` and `x-concurrency-limit` are
read by :func:`stated_limits`, for Crossref's pace and for the facts.

The `Retry-After` itself is read by :func:`~debate_core.integrations.retry_after.retry_after_seconds`,
the one reader every HTTP adapter shares (`v1-e07-t08`). This module still answers to the name,
because the discovery tests have always imported it from here.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import Final
from urllib.parse import urlsplit

from debate_core.application.errors import ProviderError, ProviderRateLimited, ProviderUnavailable
from debate_core.integrations.retry_after import retry_after_seconds

__all__ = [
    "StatedLimits",
    "provider_error_for_status",
    "rate_limit_facts",
    "redirect_failure",
    "retry_after_seconds",
    "stated_limits",
]

_COUNT: Final = re.compile(r"[0-9]{1,6}")
_SECONDS: Final = re.compile(r"([0-9]{1,6}(?:\.[0-9]{1,3})?)s?")


@dataclass(frozen=True, slots=True)
class StatedLimits:
    """The limits one answer's headers state; `None` for one it does not state readably."""

    requests: int | None = None
    interval_seconds: float | None = None
    concurrency: int | None = None


def stated_limits(headers: Mapping[str, str]) -> StatedLimits:
    """What `headers` state: positive whole numbers, and an interval in positive seconds, `1s` or `1`."""
    interval = _SECONDS.fullmatch((_header(headers, "x-rate-limit-interval") or "").strip())
    seconds = float(interval.group(1)) if interval is not None else 0.0
    return StatedLimits(
        requests=_count(_header(headers, "x-rate-limit-limit")),
        interval_seconds=seconds if seconds > 0 else None,
        concurrency=_count(_header(headers, "x-concurrency-limit")),
    )


def _count(value: str | None) -> int | None:
    matched = _COUNT.fullmatch((value or "").strip())
    return int(matched.group()) or None if matched is not None else None


def rate_limit_facts(
    headers: Mapping[str, str],
    *,
    others_open: int,
    seconds_since_last: float | None,
    keyless_message: bool | None = None,
) -> str:
    """What is known of a request answered 429, in plain words and numbers.

    How many of our other requests were open when it was sent, how long after the last one that was, the
    limits the answer stated, and, when `keyless_message` is given, whether it was the source's message for
    callers without a key. Never the answer's own text, an address, a key or the query.
    """
    others = "no other request" if others_open == 0 else f"{others_open} other request"
    facts = [f"{others}{'s' if others_open > 1 else ''} open"]
    facts.append(
        "the first one sent"
        if seconds_since_last is None
        else f"{seconds_since_last:.1f} s after the last one was sent"
    )
    limits = stated_limits(headers)
    stated: list[str] = []
    if limits.requests is not None and limits.interval_seconds is not None:
        each = limits.interval_seconds
        stated.append(f"{limits.requests} {'a second' if each == 1 else f'every {each:g} seconds'}")
    if limits.concurrency is not None:
        stated.append(f"{limits.concurrency} at once")
    facts.append(f"stated limits of {' and '.join(stated)}" if stated else "stated no limits")
    if keyless_message is not None:
        facts.append(f"{'' if keyless_message else 'not '}the message for callers without a key")
    return ", ".join(facts)


def provider_error_for_status(
    provider: str, status: int, headers: Mapping[str, str], *, now: datetime, facts: str | None = None
) -> ProviderError | None:
    """The error a response with this status means, or `None` when the adapter should read it.

    `headers` is looked up without regard to case, so a plain `dict` works as well as httpx's
    case-insensitive headers. `facts` (:func:`rate_limit_facts`) follow a 429's status in brackets.
    """
    if status < 400:
        return None
    if status == 429:
        wait = retry_after_seconds(_header(headers, "retry-after"), now=now)
        message = "HTTP 429" if facts is None else f"HTTP 429 ({facts})"
        return ProviderRateLimited(provider, message, retry_after_seconds=wait)
    if status == 408 or status >= 500:
        return ProviderUnavailable(provider, f"HTTP {status}")
    return ProviderUnavailable(provider, f"HTTP {status}: the provider refused the request")


def redirect_failure(provider: str, status: int, headers: Mapping[str, str]) -> ProviderUnavailable:
    """A `3xx` as a refusal: :class:`ProviderUnavailable` naming only the host `Location` points to."""
    host = urlsplit(_header(headers, "location") or "").hostname
    where = f" to {host}" if host else ""
    return ProviderUnavailable(provider, f"HTTP {status}: redirected{where}")


def _header(headers: Mapping[str, str], name: str) -> str | None:
    for key, value in headers.items():
        if key.lower() == name:
            return value
    return None

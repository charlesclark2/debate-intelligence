#!/usr/bin/env python3
"""Compare Semantic Scholar's relevance search with its bulk search on three queries (`v1-e07-t25`).

Semantic Scholar's tutorial recommends `/graph/v1/paper/search/bulk` over `/graph/v1/paper/search`
"in most cases", and the adapter asks relevance search. This measures, with the operator's own key,
what bulk search would change for a debate search: how many papers each endpoint finds, how far
their papers overlap, where one's papers rank in the other's list, how long each answer took and how
large it was, and how many of the papers carry the fields the adapter reads. It sends **seven
requests**, nothing more:

* each of :data:`COMPARISON_QUERIES` to relevance search, exactly as the adapter asks it
  (:func:`~debate_core.integrations.discovery.semantic_scholar.paper_search_parameters`) but with
  `limit=100`, the endpoint's most, so ranks past the default 20 can be compared;
* each of them to bulk search, sorted by `citationCount:desc` (the documented sorts are `paperId`,
  the default, `publicationDate` and `citationCount`; bulk search has no relevance order), with the
  same fields and date window;
* the three joined with `|` (bulk search's OR) in one bulk request, without a window, to see what
  one request for a whole expanded search would bring back.

The requests go one at a time, each sent :data:`SECONDS_BETWEEN_REQUESTS` after the previous answer
came back, so never faster than the key's one request a second. The first answer that is not `200`
stops the run: nothing more is sent, and its status, `Retry-After` and message are printed.

**It prints counts, ranks, seconds and bytes only**: never a title, an author, an abstract or a paper
id. A paper is compared by its paper id inside this process.

**The key** is `providers.semantic_scholar_api_key` as the dev settings load it, and the run refuses
to start unless it came from the per-user credentials file (`~/.debate-research/dev.env`). It goes
only in the `x-api-key` header over HTTPS, and is never printed: every printed message has it
replaced first.

**It refuses to start** on a Wednesday (the operator's no-live-calls day), when any `DEBATE_*`
variable is set (one could replace the per-user file's key or the environment), or when the person's
HTTP opt-in is on. It writes nothing and reads no store.

    .venv/bin/python scripts/compare_semantic_scholar_searches.py
"""

from __future__ import annotations

import os
import sys
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any, Final, cast

import httpx

from debate_core.application.settings import Settings, load_settings
from debate_core.domain.discovery import ProviderQuery
from debate_core.domain.search import SearchFilters
from debate_core.integrations.discovery.semantic_scholar import (
    API_KEY_HEADER,
    MAX_PER_REQUEST,
    PAPER_SEARCH_URL,
    REQUESTED_FIELDS,
    paper_search_parameters,
    searchable_query,
)

PAPER_BULK_SEARCH_URL: Final = "https://api.semanticscholar.org/graph/v1/paper/search/bulk"
"""Bulk search, over HTTPS."""

BULK_SORT: Final = "citationCount:desc"
"""The bulk sort compared: most cited first. The default, `paperId`, orders by an opaque id."""

SECONDS_BETWEEN_REQUESTS: Final = 2.0
"""The wait after one answer before the next request: twice the key's one request a second."""

REQUEST_TIMEOUT_SECONDS: Final = 30.0
"""How long one request may take before the run stops."""

ADAPTER_DEFAULT_RESULTS: Final = 20
"""What a search keeps from one provider unless `--max-results` says otherwise (`SearchFilters`)."""

RANKS_SHOWN: Final = 10
"""How many of one endpoint's first papers have their rank in the other's list printed."""

PER_USER_SOURCE_PREFIX: Final = "user-env:"
"""The source label of a setting read from the per-user credentials file."""


@dataclass(frozen=True, slots=True)
class ComparisonQuery:
    """One query compared on both endpoints: a label to print, the text, and its date window in days."""

    label: str
    text: str
    window_days: int | None


COMPARISON_QUERIES: Final = (
    ComparisonQuery("typed query, no window", "carbon capture subsidies", None),
    ComparisonQuery("impact template, any age", "economic decline causes war", None),
    ComparisonQuery("link template, five-year window", "national health insurance cost economy", 1826),
)
"""A typed query (the one t20's keyed diagnostic asked) and two of the taxonomy's template shapes."""


@dataclass(slots=True)
class Measured:
    """What one request brought back, as counts: never a title, an author or an id printed."""

    name: str
    status: int
    seconds: float
    size_bytes: int
    total: int | None = None
    paper_ids: list[str] = field(default_factory=list[str])
    continues: bool = False
    with_field: dict[str, int] = field(default_factory=dict[str, int])
    rate_headers: dict[str, str] = field(default_factory=dict[str, str])
    refusal: str | None = None


def refusal_to_start(now: datetime, environ: Mapping[str, str]) -> str | None:
    """Why the run must not start now, or `None`: a Wednesday, or a `DEBATE_*` variable set."""
    if now.weekday() == 2:
        return "STOP: today is a Wednesday; run this on another day"
    names = sorted(name for name in environ if name.startswith("DEBATE_"))
    if names:
        return f"STOP: unset {', '.join(names)} first; this run reads the key from the per-user file only"
    return None


def key_from_per_user_file(settings: Settings) -> tuple[str | None, str]:
    """The dev key, if the per-user file set it and the HTTP opt-in is off; otherwise why not."""
    if settings.providers.semantic_scholar_insecure_http:
        return None, "STOP: the HTTP opt-in is on; delete its line from ~/.debate-research/dev.env first"
    source = settings.field_sources.get("providers.semantic_scholar_api_key", "default")
    secret = settings.providers.semantic_scholar_api_key
    key = secret.get_secret_value().strip() if secret is not None else ""
    if not key:
        return None, f"STOP: no Semantic Scholar key is set (source: {source})"
    if not source.startswith(PER_USER_SOURCE_PREFIX):
        return None, f"STOP: the key came from {source}, not the per-user file"
    return key, f"key: set, from {source}"


def window_start(now: datetime, days: int | None) -> datetime | None:
    return None if days is None else now - timedelta(days=days)


def relevance_parameters(query: ComparisonQuery, now: datetime) -> dict[str, str]:
    """The adapter's own parameters for `query`, asking the endpoint's most results."""
    filters = SearchFilters(since=window_start(now, query.window_days), max_results=MAX_PER_REQUEST)
    return paper_search_parameters(ProviderQuery(query=query.text, filters=filters))


def bulk_parameters(text: str, since: datetime | None) -> dict[str, str]:
    """Bulk search's parameters: the same text, window and fields, most cited first."""
    parameters = {"query": text}
    if since is not None:
        parameters["publicationDateOrYear"] = f"{since.date().isoformat()}:"
    parameters["fields"] = ",".join(REQUESTED_FIELDS)
    parameters["sort"] = BULK_SORT
    return parameters


def joined_bulk_query(queries: Sequence[ComparisonQuery]) -> str:
    """Every query, made searchable, in parentheses and joined by bulk search's OR."""
    return " | ".join(f"({searchable_query(query.text)})" for query in queries)


def _redacted(text: str, key: str) -> str:
    return text.replace(key, "***") if key else text


def _fields_present(papers: Sequence[Mapping[str, Any]]) -> dict[str, int]:
    """How many papers carry each field the adapter reads, with a value that is not empty."""
    counts: dict[str, int] = {}
    for name in ("abstract", "publicationDate", "venue", "citationCount", "openAccessPdf"):
        counts[name] = sum(1 for paper in papers if paper.get(name) not in (None, "", {}, []))
    counts["DOI"] = sum(
        1
        for paper in papers
        if isinstance(paper.get("externalIds"), dict) and paper["externalIds"].get("DOI")
    )
    return counts


def measure(client: httpx.Client, name: str, url: str, parameters: Mapping[str, str], key: str) -> Measured:
    """Send one request and keep what it brought back as counts."""
    started = time.monotonic()
    try:
        response = client.get(url, params=dict(parameters), headers={API_KEY_HEADER: key})
    except httpx.HTTPError as error:
        return Measured(
            name, 0, time.monotonic() - started, 0, refusal=f"transport failure: {type(error).__name__}"
        )
    seconds = time.monotonic() - started
    rate_headers = {
        header: response.headers[header]
        for header in response.headers
        if header.lower().startswith("x-ratelimit") or header.lower() == "retry-after"
    }
    measured = Measured(name, response.status_code, seconds, len(response.content), rate_headers=rate_headers)
    try:
        document = response.json()
    except ValueError:
        document = None
    envelope = cast(Mapping[str, Any], document) if isinstance(document, dict) else {}
    if response.status_code != 200:
        message = envelope.get("message") or envelope.get("error") or response.reason_phrase
        measured.refusal = _redacted(str(message)[:200], key)
        return measured
    data = envelope.get("data")
    papers = (
        [paper for paper in cast(list[Any], data) if isinstance(paper, dict)]
        if isinstance(data, list)
        else []
    )
    total = envelope.get("total")
    measured.total = total if isinstance(total, int) else None
    measured.paper_ids = [str(paper.get("paperId")) for paper in papers if paper.get("paperId")]
    measured.continues = bool(envelope.get("token")) or envelope.get("next") is not None
    measured.with_field = _fields_present(cast(list[Mapping[str, Any]], papers))
    return measured


def ranks_in(first: Sequence[str], other: Sequence[str], count: int) -> str:
    """The 1-based rank in `other` of each of `first`'s first `count` papers, `-` when absent."""
    where = {paper_id: rank for rank, paper_id in enumerate(other, start=1)}
    return " ".join(str(where.get(paper_id, "-")) for paper_id in first[:count])


def overlap(first: Sequence[str], other: Sequence[str]) -> int:
    return len(set(first) & set(other))


def describe(measured: Measured) -> list[str]:
    lines = [
        f"{measured.name}: HTTP {measured.status}, {measured.seconds:.2f} s, {measured.size_bytes} bytes"
    ]
    if measured.refusal is not None:
        lines.append(f"  refused: {measured.refusal}")
    else:
        lines.append(
            f"  total {measured.total}, returned {len(measured.paper_ids)}, "
            f"more to fetch: {'yes' if measured.continues else 'no'}"
        )
        present = ", ".join(f"{name} {count}" for name, count in measured.with_field.items())
        lines.append(f"  papers with: {present}")
    if measured.rate_headers:
        headers = ", ".join(f"{name}: {value}" for name, value in sorted(measured.rate_headers.items()))
        lines.append(f"  headers: {headers}")
    return lines


def compare_lines(label: str, relevance: Measured, bulk: Measured) -> list[str]:
    """How one query's two lists compare, by counts and ranks only."""
    top_relevance = relevance.paper_ids[:ADAPTER_DEFAULT_RESULTS]
    top_bulk = bulk.paper_ids[:ADAPTER_DEFAULT_RESULTS]
    in_bulk = ranks_in(relevance.paper_ids, bulk.paper_ids, RANKS_SHOWN)
    in_relevance = ranks_in(bulk.paper_ids, relevance.paper_ids, RANKS_SHOWN)
    return [
        f"compare, {label}:",
        f"  first {ADAPTER_DEFAULT_RESULTS} of each in common: {overlap(top_relevance, top_bulk)}",
        f"  relevance's first {ADAPTER_DEFAULT_RESULTS} anywhere in bulk's {len(bulk.paper_ids)}: "
        f"{overlap(top_relevance, bulk.paper_ids)}",
        f"  relevance's {len(relevance.paper_ids)} anywhere in bulk's {len(bulk.paper_ids)}: "
        f"{overlap(relevance.paper_ids, bulk.paper_ids)}",
        f"  bulk's first {ADAPTER_DEFAULT_RESULTS} anywhere in relevance's {len(relevance.paper_ids)}: "
        f"{overlap(top_bulk, relevance.paper_ids)}",
        f"  relevance's first {RANKS_SHOWN}, rank in bulk: {in_bulk}",
        f"  bulk's first {RANKS_SHOWN}, rank in relevance: {in_relevance}",
    ]


def run(
    key: str,
    now: datetime,
    *,
    client: httpx.Client,
    wait: Callable[[float], None] = time.sleep,
    write: Callable[[str], None] = print,
) -> int:
    """Send the seven requests, one at a time, and print the comparison; 1 if any was refused."""
    planned: list[tuple[str, str, dict[str, str]]] = []
    for number, query in enumerate(COMPARISON_QUERIES, start=1):
        planned.append((f"query {number} relevance", PAPER_SEARCH_URL, relevance_parameters(query, now)))
        text = searchable_query(query.text)
        since = window_start(now, query.window_days)
        planned.append((f"query {number} bulk", PAPER_BULK_SEARCH_URL, bulk_parameters(text, since)))
    planned.append(
        (
            "all three joined, bulk",
            PAPER_BULK_SEARCH_URL,
            bulk_parameters(joined_bulk_query(COMPARISON_QUERIES), None),
        )
    )

    results: dict[str, Measured] = {}
    for index, (name, url, parameters) in enumerate(planned):
        if index:
            wait(SECONDS_BETWEEN_REQUESTS)
        measured = measure(client, name, url, parameters, key)
        for line in describe(measured):
            write(line)
        results[name] = measured
        if measured.refusal is not None:
            write(f"stopped after {index + 1} of {len(planned)} requests: nothing more was sent")
            return 1

    for number, query in enumerate(COMPARISON_QUERIES, start=1):
        relevance, bulk = results[f"query {number} relevance"], results[f"query {number} bulk"]
        for line in compare_lines(f"query {number} ({query.label})", relevance, bulk):
            write(line)
    joined = results["all three joined, bulk"].paper_ids
    first = ADAPTER_DEFAULT_RESULTS
    for number in range(1, len(COMPARISON_QUERIES) + 1):
        relevance_ids = results[f"query {number} relevance"].paper_ids
        bulk_ids = results[f"query {number} bulk"].paper_ids
        write(
            f"joined bulk's {len(joined)} hold of query {number}'s relevance first {first}: "
            f"{overlap(relevance_ids[:first], joined)}; joined bulk's first {first} "
            f"from query {number}'s bulk list: {overlap(joined[:first], bulk_ids)}"
        )
    write(f"requests sent: {len(planned)}")
    return 0


def main(transport: httpx.BaseTransport | None = None) -> int:
    now = datetime.now(UTC)
    refusal = refusal_to_start(datetime.now().astimezone(), os.environ)
    if refusal is not None:
        print(refusal)
        return 2
    settings = load_settings(environment="dev")
    key, said = key_from_per_user_file(settings)
    print(said)
    if key is None:
        return 2
    with httpx.Client(
        headers={"User-Agent": settings.http.user_agent("search-comparison")},
        timeout=REQUEST_TIMEOUT_SECONDS,
        follow_redirects=False,
        trust_env=False,
        transport=transport,
    ) as client:
        return run(key, now, client=client)


if __name__ == "__main__":
    sys.exit(main())

"""What `debate-research search` prints: the results table, the provider footer and the JSON (`v1-e08-t05`).

Rendering only. The ranking, the merging and the status are `debate_core`'s, read off the
:class:`~debate_core.application.federated_search_types.SearchOutcome`; nothing here reorders, drops or
scores a result.

## The footer

One line per provider the search selected, in the order it asked them, under a heading that names the
search's status. Every provider is named whatever happened to it, so a partial result is never silent:

* `openalex: ok, 12 results` (and `from 7 queries` when the query was expanded). A provider asked
  every query of the search in one call, OpenAlex or the feeds, counts each work it returned once,
  however many of the queries it answered, and so does the JSON's `providers` entry; `provider_calls`
  still give each query the count of the works attributed to it (`v1-e08-t19`,
  :func:`~debate_core.application.federated_search.results_returned`);
* `rss: partial, 4 results: 2 of 10 feeds failed: …`, a provider that answered only part of the search;
* `rss: ok, 4 results: not counted as partial: Roll Call failing since 2026-11-02: …`, a shortfall the
  provider names without making its answer partial: a feed that has failed on every read for days
  (`v1-e07-t14`). It goes after the provider's other reasons, in the JSON's `reasons` too;
* `openalex: timeout: no answer within 10s`, or `error`, `rate limited`, `breaker open`,
  `not configured`, each with the provider's own reason, and `on 2 of 7 queries` when only some of
  its calls failed;
* `govinfo: not configured: not counted as partial: no api.data.gov key (…); get a free key at
  api.data.gov/signup to ask GovInfo`, a provider missing only configuration, which the search left
  out of its status (`v1-e07-t15`, `v1-e07-t23`). The outcome names it (`uncounted`); this module only
  says so, in the footer and in the JSON's `reasons`. Named with `--providers` it counts, and its line
  has the same reason and cure without `not counted as partial`.

Every provider is asked over HTTPS, so no line names one as asked over HTTP: Semantic Scholar's HTTP
opt-in, its footer line and the JSON's `asked_over_http` (`v1-e07-t20`) were removed in `v1-e07-t26`.

## When no provider was asked

Every provider selected was not configured, or none was selected, so nothing was asked
(`NO_PROVIDER_ENABLED`, exit 1). The message names each selected provider on a line of its own, its
footer line, so each says its own state in `debate_core`'s words: `not enabled in settings
(providers.enabled); enable it in providers.enabled`, or enabled without its key, with its reason and
cure (`v1-e07-t23`). The panel prints the same lines once, under `no provider was asked`.

The hint adds what those lines leave out, in the words for the hint `debate_core` chose
(:func:`~debate_core.application.federated_search.no_provider_advice`, `v1-e07-t24`): none when every
provider is enabled and unbuilt and each line names its cure; `Name enabled providers with --providers.`
when they are all enabled but a line names no cure; the `providers.enabled` clause naming only the
providers not enabled when the others are unbuilt; and the hint as before otherwise.

## When a search is partial

`SEARCH_PARTIAL`'s message, `N of M providers did not answer in full: …`, counts the providers the status
counts and names those that made it partial
(:func:`~debate_core.application.federated_search.partial_providers`), so it agrees with a report's
`partial_providers` (`v1-e07-t24`). A provider the status left out is in the footer, not the message.

## Dates

The table's Date column shows what is known: `2022-05-17`, or `2023-03` and `2021` for a date a
provider knows only to its month or year (Crossref's, v1-e07-t03). `--json` gives `published_at` as the
period's first instant, and beside it `date_precision` (v1-e08-t12): `day`, `month` or `year`, or null
when the result is undated, so a JSON reader can tell a year from a first of January. It is the merged
candidate's precision; a dated result whose providers name none (OpenAlex, the feeds) is known to the
day, as :attr:`~debate_core.domain.discovery.CandidateResult.date_precision` defines. Nothing here turns
a year or a month into a day.

## Narrowing (v1-e08-t15)

After the footer, up to five narrower searches the page's shared OpenAlex keywords suggest, each a
command to copy, and the same as `narrowing` in the JSON
(:mod:`debate_cli.presenters.search_narrowing`). An expanded search, or a page whose results share no
keyword, prints none, and its `narrowing` is an empty list.

## Subjects (v1-e08-t27)

Each result in the JSON, and so in a `--save` file, carries its `subjects`: every record's, a name once
ignoring case (:func:`~debate_core.application.search_narrowing.result_subjects`), each with its `name`,
`scheme` and `id`. A result with none has no `subjects` key, so every other key, and every file saved
before, reads as it did. `search --within` matches a saved file's titles and subjects
(:mod:`debate_cli.presenters.search_within_presenter`).

## No evidence text

A search returns sources, not cards. Neither surface prints a snippet, an abstract or a feed's
description: a result carries its identifiers, its metadata, the providers that found it, the seven
features and the explanation.
"""

from __future__ import annotations

from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass
from typing import Final

from debate_cli.exit_codes import ExitCode
from debate_cli.output import CliOutput, CommandFailure, JsonValue, TableSpec
from debate_cli.presenters.search_narrowing import SearchCommandLine, narrowing_json, narrowing_lines
from debate_core.application.federated_ranking import RankedCandidate
from debate_core.application.federated_search import (
    NoProviderAdvice,
    NoProviderHint,
    counted_providers,
    no_provider_advice,
    partial_providers,
    results_returned,
)
from debate_core.application.federated_search_types import SearchOutcome
from debate_core.application.search_narrowing import narrowing_for, result_subjects
from debate_core.application.skipped_queries import SkippedProvider, SkipReason, skipped_queries
from debate_core.domain import AccessStatus, Article, SearchStatus
from debate_core.domain.argument_taxonomy import AGENDA_VARIABLE
from debate_core.domain.discovery import CandidateResult, DatePrecision, ProviderOutcome, ProviderStatus
from debate_core.domain.search import SearchExpansion

__all__ = [
    "NO_PROVIDER_ASKED",
    "NO_PROVIDER_ENABLED_CODE",
    "NO_RESULTS_CODE",
    "RESULT_COLUMNS",
    "RESULT_KEYS",
    "SEARCH_FAILED_CODE",
    "SEARCH_PARTIAL_CODE",
    "SKIP_WORDS",
    "WHERE_ENABLED",
    "ProviderSummary",
    "SearchProgress",
    "display_date",
    "footer_lines",
    "generic_links_line",
    "no_provider_asked_message",
    "no_provider_hint",
    "outcome_failure",
    "outcome_returned",
    "outcome_summaries",
    "partial_message",
    "provider_calls_json",
    "provider_summaries",
    "results_table",
    "search_payload",
    "skipped_json",
    "skipped_line",
    "status_footer_lines",
]

SEARCH_PARTIAL_CODE = "SEARCH_PARTIAL"
NO_RESULTS_CODE = "NO_RESULTS"
SEARCH_FAILED_CODE = "SEARCH_FAILED"
NO_PROVIDER_ENABLED_CODE = "NO_PROVIDER_ENABLED"
NO_PROVIDER_ASKED: Final = "no provider was asked"

RESULT_COLUMNS: Final = ("Rank", "Title", "Publisher / venue", "Date", "Type", "Access", "Why")
"""The results table's columns, a search's and `search --within`'s alike."""

RESULT_KEYS: Final = (
    "rank",
    "provider_order",
    "score",
    "lexical_score",
    "features",
    "contributions",
    "explanation",
    "title",
    "url",
    "canonical_url",
    "publication",
    "authors",
    "published_at",
    "date_precision",
    "source_type",
    "open_access",
    "open_access_url",
    "citation_count",
    "identifiers",
    "providers",
    "provider_record_ids",
    "matched_on",
    "field_sources",
    "article_id",
    "access_status",
    "subjects",
)
"""Every key a result in the JSON may have, in the order it is written; `subjects` only when it has some.
`search --within` prints a saved result's keys from this list alone, so it never prints a key a search
does not, such as an abstract a hand-edited file might hold (v1-e08-t27)."""

_OUTCOME_WORDS = {
    ProviderOutcome.OK: "ok",
    ProviderOutcome.TIMEOUT: "timeout",
    ProviderOutcome.ERROR: "error",
    ProviderOutcome.RATE_LIMITED: "rate limited",
    ProviderOutcome.BREAKER_OPEN: "breaker open",
    ProviderOutcome.NOT_CONFIGURED: "not configured",
}

_HEADINGS = {
    SearchStatus.COMPLETE: "Providers: COMPLETE",
    SearchStatus.PARTIAL: "Providers: PARTIAL, results may be missing",
    SearchStatus.FAILED: "Providers: FAILED",
}


# ------------------------------------------------------------------------------------------------
# Per provider
# ------------------------------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class ProviderSummary:
    """How one provider did across every query the search asked it."""

    provider: str
    outcome: str
    """`ok`, `partial`, or the outcome of its first call that did not answer, in words."""
    queries: int
    failed: int
    """Calls that did not answer: the outcome was anything but `ok`."""
    results: int
    """The results it returned, before the search merged one source found by several providers: a
    provider asked several queries in one call counts each work once (v1-e08-t19)."""
    reasons: tuple[str, ...]
    """Each distinct reason it gave, without its name in front, in the order it gave them."""

    def line(self) -> str:
        """The footer line: `rss: ok, 2 results`, `openalex: timeout: no answer within 10s`."""
        noun = "result" if self.results == 1 else "results"
        if self.outcome in ("ok", "partial"):
            text = f"{self.provider}: {self.outcome}, {self.results} {noun}"
            if self.queries > 1:
                text += f" from {self.queries} queries"
        else:
            text = f"{self.provider}: {self.outcome}"
            if self.queries > 1:
                text += f" on {self.failed} of {self.queries} queries"
        return text + (f": {'; '.join(self.reasons)}" if self.reasons else "")

    def as_json(self) -> dict[str, JsonValue]:
        return {
            "provider": self.provider,
            "outcome": self.outcome,
            "queries": self.queries,
            "failed": self.failed,
            "results": self.results,
            "reasons": list(self.reasons),
        }


NOT_PARTIAL: Final = "not counted as partial:"
"""What precedes a shortfall the provider reported without making its answer partial (v1-e07-t14), and
the reason of a provider the search's status left out (v1-e07-t15)."""


def _reason(provider: str, text: str | None) -> str | None:
    if not text:
        return None
    return text.removeprefix(f"{provider}: ")


def _each_problem_once(provider: str, texts: Sequence[str | None]) -> list[str]:
    """Partial answers' reasons with a problem an earlier query already gave left out (v1-e07-t36).

    A provider joins the problems of one answer with `"; "`. One every query shares (CRS's updates could
    not be read) is then said once for the search, though another query adds a problem of its own to it.
    """
    said: set[str] = set()
    kept: list[str] = []
    for text in texts:
        problems = [_reason(provider, problem) or "" for problem in (text or "").split("; ")]
        new = [problem for problem in problems if problem and problem not in said]
        said.update(new)
        kept.append("; ".join(new))
    return kept


def provider_summaries(
    statuses: Sequence[ProviderStatus], *, uncounted: Collection[str] = (), returned: Mapping[str, int]
) -> tuple[ProviderSummary, ...]:
    """One summary per provider, in the order the search first asked each.

    The reasons of a provider in `uncounted`, which the search's status left out, follow
    :data:`NOT_PARTIAL`. A problem several partial answers share is said once. Each provider's results
    are `returned`'s count for it, `debate_core`'s
    (:func:`~debate_core.application.federated_search.results_returned`).
    """
    grouped: dict[str, list[ProviderStatus]] = {}
    for status in statuses:
        grouped.setdefault(status.provider, []).append(status)
    summaries: list[ProviderSummary] = []
    for provider, calls in grouped.items():
        failed = [call for call in calls if call.outcome is not ProviderOutcome.OK]
        answered = [call for call in calls if call.response is not None]
        partial = [call for call in answered if call.response is not None and call.response.partial]
        if failed:
            outcome = _OUTCOME_WORDS[failed[0].outcome]
            texts = [call.error for call in failed]
        elif partial:
            outcome = "partial"
            texts = _each_problem_once(
                provider, [call.response.error for call in partial if call.response is not None]
            )
        else:
            outcome = "ok"
            texts = []
        reasons = tuple(dict.fromkeys(reason for text in texts if (reason := _reason(provider, text))))
        if failed and provider in uncounted:
            reasons = tuple(f"{NOT_PARTIAL} {reason}" for reason in reasons)
        notes = (note for call in answered if call.response is not None for note in call.response.notes)
        reasons += tuple(dict.fromkeys(f"{NOT_PARTIAL} {note}" for note in notes))
        summaries.append(
            ProviderSummary(
                provider=provider,
                outcome=outcome,
                queries=len(calls),
                failed=len(failed),
                results=returned[provider],
                reasons=reasons,
            )
        )
    return tuple(summaries)


def outcome_returned(outcome: SearchOutcome) -> dict[str, int]:
    """How many results each provider returned in the search, as `debate_core` counts them (v1-e08-t19)."""
    return results_returned(outcome.provider_statuses, asked_together=outcome.asked_together)


def outcome_summaries(outcome: SearchOutcome) -> tuple[ProviderSummary, ...]:
    """:func:`provider_summaries` over the search's calls."""
    return provider_summaries(
        outcome.provider_statuses, uncounted=outcome.uncounted, returned=outcome_returned(outcome)
    )


def footer_lines(outcome: SearchOutcome) -> list[str]:
    """The provider status footer: a heading naming the status, then one line per provider."""
    return status_footer_lines(
        outcome.status,
        outcome.provider_statuses,
        uncounted=outcome.uncounted,
        returned=outcome_returned(outcome),
    )


def status_footer_lines(
    status: SearchStatus,
    statuses: Sequence[ProviderStatus],
    *,
    uncounted: Collection[str] = (),
    returned: Mapping[str, int],
) -> list[str]:
    """The footer over any calls: one search's, or every search of a daily digest (v1-e08-t07)."""
    summaries = provider_summaries(statuses, uncounted=uncounted, returned=returned)
    return [_HEADINGS[status], *(f"  {summary.line()}" for summary in summaries)]


def provider_calls_json(statuses: Sequence[ProviderStatus]) -> list[JsonValue]:
    """Every call as the JSON's `provider_calls`: its provider, query, outcome, results and error."""
    return [
        {
            "provider": status.provider,
            "query": status.query.query,
            "outcome": status.outcome.value,
            "elapsed_ms": status.elapsed_ms,
            "results": len(status.response.results) if status.response is not None else 0,
            "partial": status.response.partial if status.response is not None else False,
            "error": status.error or (status.response.error if status.response is not None else None),
        }
        for status in statuses
    ]


# ------------------------------------------------------------------------------------------------
# Results
# ------------------------------------------------------------------------------------------------


def _articles_by_rank(outcome: SearchOutcome) -> dict[int, Article]:
    return {result.rank: article for result, article in zip(outcome.results, outcome.articles, strict=True)}


def display_date(ranked: RankedCandidate) -> str:
    """The date to the precision known: `2022-05-17`, `2023-03` or `2021` (v1-e07-t03), or `undated`."""
    published, precision = ranked.candidate.published_at, ranked.candidate.date_precision
    if published is None:
        return "undated"
    if precision is DatePrecision.YEAR:
        return f"{published.year:04d}"
    if precision is DatePrecision.MONTH:
        return f"{published.year:04d}-{published.month:02d}"
    return published.date().isoformat()


def _date_precision(ranked: RankedCandidate) -> str | None:
    """How much of `published_at` is known: `day`, `month` or `year`, or None when undated (v1-e08-t12).

    A dated candidate that names no precision is known to the day (every provider before Crossref).
    """
    published, precision = ranked.candidate.published_at, ranked.candidate.date_precision
    if published is None:
        return None
    return (precision or DatePrecision.DAY).value


def _access(ranked: RankedCandidate, article: Article | None) -> str:
    """The access a person can expect: an Article's measured status, else the providers' open-access hint."""
    if article is not None and article.access_status is not AccessStatus.UNKNOWN:
        return article.access_status.value
    if ranked.candidate.open_access:
        return "UNKNOWN (open access)"
    return "UNKNOWN"


def _provider_order(ranked: RankedCandidate, candidates: Sequence[CandidateResult]) -> int | None:
    """Where the source first appears in what the providers returned, in fan-out order, from 1.

    The baseline v1-e08-t03 measures the ranking against ("raw provider order"): the merged
    candidates' first appearance, query by query and provider by provider.
    """
    positions = [candidates.index(member) + 1 for member in ranked.candidate.members if member in candidates]
    return min(positions) if positions else None


def _result_json(
    ranked: RankedCandidate, article: Article | None, candidates: Sequence[CandidateResult]
) -> dict[str, JsonValue]:
    candidate = ranked.candidate
    entry: dict[str, JsonValue] = {
        "rank": ranked.rank,
        "provider_order": _provider_order(ranked, candidates),
        "score": ranked.total_score,
        "lexical_score": ranked.lexical_score,
        "features": dict(ranked.features),
        "contributions": dict(ranked.contributions),
        "explanation": ranked.explanation,
        "title": candidate.title,
        "url": candidate.url,
        "canonical_url": candidate.canonical_url,
        "publication": candidate.publication,
        "authors": list(candidate.authors),
        "published_at": candidate.published_at.isoformat() if candidate.published_at else None,
        "date_precision": _date_precision(ranked),
        "source_type": candidate.source_type.value,
        "open_access": candidate.open_access,
        "open_access_url": candidate.open_access_url,
        "citation_count": candidate.citation_count,
        "identifiers": candidate.identifiers.model_dump(mode="json"),
        "providers": list(candidate.providers),
        "provider_record_ids": {
            member.provider: member.provider_record_id
            for member in candidate.members
            if member.provider_record_id is not None
        },
        "matched_on": [rule.value for rule in candidate.matched_on],
        "field_sources": dict(candidate.field_sources),
        "article_id": article.article_id if article is not None else None,
        "access_status": article.access_status.value if article is not None else None,
    }
    subjects = result_subjects(candidate)
    if subjects:
        entry["subjects"] = [
            {"name": subject.name, "scheme": subject.scheme.value, "id": subject.provider_id}
            for subject in subjects
        ]
    return entry


def search_payload(
    outcome: SearchOutcome, *, command_line: SearchCommandLine | None = None
) -> dict[str, JsonValue]:
    """The search as JSON: `data` on exit 0, `error.details` otherwise. Never a snippet or an abstract.

    `narrowing`'s commands keep `command_line`'s options; without one, the query's alone.
    """
    search = outcome.search
    articles = _articles_by_rank(outcome)
    return {
        "search_id": search.search_id,
        "query": search.query,
        "status": search.status.value,
        "filters": search.filters.model_dump(mode="json"),
        "expansion": search.expansion.model_dump(mode="json") if search.expansion is not None else None,
        "results": [
            _result_json(ranked, articles.get(ranked.rank), outcome.candidates)
            for ranked in outcome.ranked_candidates
        ],
        "narrowing": narrowing_json(narrowing_for(outcome), command_line or SearchCommandLine()),
        "providers": [summary.as_json() for summary in outcome_summaries(outcome)],
        "provider_calls": provider_calls_json(outcome.provider_statuses),
        "provider_health": [health.model_dump(mode="json") for health in outcome.provider_health],
    }


def generic_links_line(expansion: SearchExpansion) -> str | None:
    """The line saying a politics DA link search's queries are generic, and why; None when they are not
    (v1-e08-t23)."""
    if not expansion.generic_links:
        return None
    if AGENDA_VARIABLE not in expansion.variables:
        return (
            "Link queries are generic: no agenda item. Name the bill with --agenda to pair it with the "
            "plan's mechanisms."
        )
    if expansion.topic_id is None:
        return (
            "Link queries are generic: the agenda item is paired with a topic's plan mechanisms, and no "
            "--topic was given."
        )
    return f"Link queries are generic: topic {expansion.topic_id} has no agenda-item link template."


def results_table(outcome: SearchOutcome, *, command_line: SearchCommandLine | None = None) -> TableSpec:
    """The ranked rows, then the expansion's line, the provider status footer and the narrowing lines."""
    articles = _articles_by_rank(outcome)
    count = len(outcome.ranked_candidates)
    title = f'{count} {"result" if count == 1 else "results"} for "{outcome.search.query}"'
    if outcome.status is SearchStatus.PARTIAL:
        title = f"PARTIAL: {title}"
    rows = [
        (
            str(ranked.rank),
            ranked.candidate.title,
            ranked.candidate.publication or "",
            display_date(ranked),
            ranked.candidate.source_type.value.lower(),
            _access(ranked, articles.get(ranked.rank)),
            ranked.explanation,
        )
        for ranked in outcome.ranked_candidates
    ]
    below: list[str] = []
    expansion = outcome.search.expansion
    if expansion is not None:
        suggested = sum(1 for query in expansion.queries if query.origin.value == "model")
        below.append(
            f"Expanded for {expansion.argument} / {expansion.need} (taxonomy {expansion.taxonomy_version}): "
            f"{len(expansion.queries)} queries" + (f", {suggested} from a model" if suggested else "")
        )
        generic = generic_links_line(expansion)
        if generic is not None:
            below.append(generic)
    below.extend(footer_lines(outcome))
    below.extend(narrowing_lines(outcome, narrowing_for(outcome), command_line or SearchCommandLine()))
    return TableSpec(
        title=title,
        columns=RESULT_COLUMNS,
        rows=rows,
        lines_below=below,
    )


# ------------------------------------------------------------------------------------------------
# Outcomes that are not a plain success
# ------------------------------------------------------------------------------------------------


def _named(summaries: Sequence[ProviderSummary]) -> str:
    return ", ".join(f"{summary.provider} ({summary.outcome})" for summary in summaries)


def no_provider_asked_message(heading: str, summaries: Sequence[ProviderSummary]) -> tuple[str, str | None]:
    """The message of a search, or a digest, that asked no provider, and the panel's line in its place.

    `heading`, then each selected provider's footer line on a line of its own, which says the state
    `debate_core` recorded for it (`v1-e07-t23`). The panel prints `heading` alone, because its details
    are those lines. With no provider selected at all, one line says so, for both.
    """
    if not summaries:
        return f"{heading}: no provider is enabled; enable one in providers.enabled", None
    return heading + ":" + "".join(f"\n  {summary.line()}" for summary in summaries), heading


def partial_message(
    statuses: Sequence[ProviderStatus], *, uncounted: Collection[str] = (), returned: Mapping[str, int]
) -> str:
    """`N of M providers did not answer in full: …`, over the providers the status counts (v1-e07-t24).

    Names the providers :func:`~debate_core.application.federated_search.partial_providers` names, so
    the message agrees with a report's `partial_providers`; the uncounted ones stay in the footer.
    """
    summaries = {
        summary.provider: summary
        for summary in provider_summaries(statuses, uncounted=uncounted, returned=returned)
    }
    counted = counted_providers(statuses, uncounted=uncounted)
    missing = [summaries[name] for name in partial_providers(statuses, uncounted=uncounted)]
    return f"{len(missing)} of {len(counted)} providers did not answer in full: {_named(missing)}"


WHERE_ENABLED: Final = "(config/profiles/<env>.toml, or DEBATE_PROVIDERS__ENABLED)"
"""Where `providers.enabled` is set, which no provider's line says."""

_NAME_OTHERS: Final = "Name enabled providers with --providers"


def no_provider_hint(advice: NoProviderAdvice) -> str | None:
    """`search`'s hint when it asked no provider, in the words for the hint `debate_core` chose
    (v1-e07-t24); None when each provider's line names its cure."""
    match advice.hint:
        case NoProviderHint.SETTINGS:
            return f"{_NAME_OTHERS}, or enable them in providers.enabled {WHERE_ENABLED}."
        case NoProviderHint.NOT_ENABLED_ONES:
            names = ", ".join(advice.not_enabled)
            return f"{_NAME_OTHERS}, or enable {names} in providers.enabled {WHERE_ENABLED}."
        case NoProviderHint.NAMED_PROVIDERS:
            return f"{_NAME_OTHERS}."
        case NoProviderHint.NONE:
            return None


def outcome_failure(
    outcome: SearchOutcome, payload: dict[str, JsonValue], exit_code: ExitCode
) -> CommandFailure:
    """The failure a search that did not end `OK` reports, carrying the whole search as its details."""
    summaries = outcome_summaries(outcome)
    panel = {summary.provider: summary.line().removeprefix(f"{summary.provider}: ") for summary in summaries}
    if exit_code is ExitCode.SEARCH_PARTIAL:
        return CommandFailure(
            code=SEARCH_PARTIAL_CODE,
            message=partial_message(
                outcome.provider_statuses, uncounted=outcome.uncounted, returned=outcome_returned(outcome)
            ),
            exit_code=exit_code,
            details=payload,
            panel_details=panel,
            hint="The results are what the other providers found. The same search later may find more.",
        )
    if exit_code is ExitCode.NO_RESULTS:
        return CommandFailure(
            code=NO_RESULTS_CODE,
            message=f'every provider asked answered, and nothing matched "{outcome.search.query}"',
            exit_code=exit_code,
            details=payload,
            panel_details=panel,
            hint="Try fewer words, an earlier --since, or --argument with --need.",
        )
    if exit_code is ExitCode.RETRIEVAL_FAILURE:
        return CommandFailure(
            code=SEARCH_FAILED_CODE,
            message=f"no provider answered: {_named(summaries)}",
            exit_code=exit_code,
            details=payload,
            panel_details=panel,
            hint="Nothing was found because nothing answered. The same search may work later.",
        )
    message, panel_message = no_provider_asked_message(NO_PROVIDER_ASKED, summaries)
    return CommandFailure(
        code=NO_PROVIDER_ENABLED_CODE,
        message=message,
        exit_code=exit_code,
        details=payload,
        panel_details=panel,
        panel_message=panel_message,
        hint=no_provider_hint(
            no_provider_advice(
                outcome.provider_statuses, not_enabled=outcome.not_enabled, unbuilt=outcome.unbuilt
            )
        ),
    )


SKIP_WORDS: Final[Mapping[SkipReason, str]] = {
    SkipReason.RATE_LIMITED: "answered HTTP 429",
    SkipReason.HELD: "not sent while holding off as it asked",
    SkipReason.TIMED_OUT: "timed out",
    SkipReason.BREAKER_OPEN: "not sent while its breaker was open",
    SkipReason.FAILED: "failed",
    SkipReason.NOT_ASKED: "not sent in time at its pace",
}
"""How the `Skipped:` line says each :class:`SkipReason` (v1-e08-t32)."""


def skipped_line(skipped: Sequence[SkippedProvider]) -> str:
    """`Skipped: crossref: 1 of 4 queries answered HTTP 429, 3 not sent while holding off as it asked`,
    one clause per provider, joined by semicolons."""
    clauses: list[str] = []
    for provider in skipped:
        noun = "query" if provider.queries == 1 else "queries"
        (first, first_count), *rest = provider.skipped
        parts = [f"{first_count} of {provider.queries} {noun} {SKIP_WORDS[first]}"]
        parts += [f"{count} {SKIP_WORDS[reason]}" for reason, count in rest]
        clauses.append(f"{provider.provider}: {', '.join(parts)}")
    return "Skipped: " + "; ".join(clauses)


def skipped_json(skipped: Sequence[SkippedProvider]) -> dict[str, JsonValue]:
    """The `skipped` event's data: each provider, its queries, and how many it skipped for each reason."""
    return {
        "providers": [
            {
                "provider": provider.provider,
                "queries": provider.queries,
                "skipped": {reason.value: count for reason, count in provider.skipped},
            }
            for provider in skipped
        ]
    }


class SearchProgress:
    """The search's progress lines on stderr: before it asks the providers, once it has ranked, and, when
    a provider skipped a query, which and why (v1-e08-t32)."""

    def __init__(self, output: CliOutput, command: str) -> None:
        self._output = output
        self._command = command

    def searching(self, query: str, providers: Sequence[str] | None) -> None:
        asked = ", ".join(providers) if providers else "every enabled provider"
        self._output.event_line(
            self._command,
            "searching",
            {"query": query, "providers": list(providers) if providers else None},
            text=f'Searching {asked} for "{query}"',
        )

    def searched(self, outcome: SearchOutcome) -> None:
        count = len(outcome.ranked_candidates)
        self._output.event_line(
            self._command,
            "searched",
            {"status": outcome.status.value, "results": len(outcome.ranked_candidates)},
            text=f"Ranked {count} {'source' if count == 1 else 'sources'} ({outcome.status.value.lower()})",
        )
        skipped = skipped_queries(outcome.provider_statuses)
        if skipped:
            self._output.event_line(
                self._command, "skipped", skipped_json(skipped), text=skipped_line(skipped)
            )
